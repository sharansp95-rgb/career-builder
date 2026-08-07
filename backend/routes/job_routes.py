"""
routes/job_routes.py — Upload, recommend, bookmarks, tracker endpoints.
"""
from __future__ import annotations

import json
import logging
import time

import PyPDF2
from flask import Blueprint, jsonify, request, send_file

from db import cleanup_old_resume_versions, get_db_connection
from input_sanitizer import sanitize_optional_text, sanitize_text, sanitize_text_list
from kanban import add_kanban_card, get_kanban_board, move_kanban_card, remove_kanban_card
from auth import (
    require_auth,
    require_role,
)
from model import extract_skills, is_likely_resume, rank_jobs

log = logging.getLogger(__name__)

job_bp = Blueprint("job", __name__)

# Populated by app.py after import
JOBS_DB: list[dict] = []
_limiter = None
_get_live_job_pool = None
_build_live_keyword = None


def init_job_routes(jobs_db: list[dict], limiter, get_live_pool, build_keyword) -> None:
    global JOBS_DB, _limiter, _get_live_job_pool, _build_live_keyword
    JOBS_DB = jobs_db
    _limiter = limiter
    _get_live_job_pool = get_live_pool
    _build_live_keyword = build_keyword


# ── Upload ─────────────────────────────────────────────────────────────────────

@job_bp.route("/api/upload", methods=["POST"])
@require_auth
@require_role("job_seeker")
def upload_resume():
    if "file" not in request.files:
        return jsonify({"error": "No file uploaded"}), 400

    file = request.files["file"]
    if not file.filename or file.filename == "":
        return jsonify({"error": "No file selected"}), 400
    if not file.filename.lower().endswith(".pdf"):
        return jsonify({"error": "Only PDF files are accepted"}), 400

    magic = file.read(4)
    file.seek(0)
    if magic != b"%PDF":
        return jsonify({"error": "Invalid file. Only PDF files are accepted."}), 400

    file_bytes = file.read()
    if len(file_bytes) > 5 * 1024 * 1024:
        return jsonify({"error": "File too large. Maximum size is 5 MB"}), 400
    file.seek(0)

    try:
        t_parse = time.perf_counter()
        reader = PyPDF2.PdfReader(file)
        text = ""
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"
        log.info("[BENCH] pdf_parse (pages=%d): %.3fs", len(reader.pages), time.perf_counter() - t_parse)

        if not text.strip():
            return jsonify({"error": "Could not extract text from this PDF"}), 422
        text, text_error = sanitize_text(text, field="resume text", max_length=15000)
        if text_error:
            return jsonify({"error": text_error}), 400

        ok, reason = is_likely_resume(text)
        if not ok:
            return jsonify({"error": "uploaded_file_not_resume", "message": reason}), 422

        skills = extract_skills(text)
        added_skills: list[str] = []
        removed_skills: list[str] = []

        conn = get_db_connection()
        try:
            skills_json = json.dumps(skills)
            prev_row = conn.execute(
                "SELECT skills_json FROM resume_versions WHERE user_id=? ORDER BY uploaded_at DESC, id DESC LIMIT 1",
                (request.user_id,),
            ).fetchone()
            prev_skills = set(json.loads(prev_row["skills_json"])) if prev_row and prev_row["skills_json"] else set()
            current_skills = set(skills)
            added_skills = sorted(current_skills - prev_skills)
            removed_skills = sorted(prev_skills - current_skills)
            existing = conn.execute("SELECT id FROM resumes WHERE user_id=?", (request.user_id,)).fetchone()
            if existing:
                conn.execute(
                    "UPDATE resumes SET resume_text=?, skills=?, file_name=?, file_data=?, uploaded_at=CURRENT_TIMESTAMP WHERE user_id=?",
                    (text, skills_json, file.filename, file_bytes, request.user_id),
                )
            else:
                conn.execute(
                    "INSERT INTO resumes (user_id, resume_text, skills, file_name, file_data) VALUES (?, ?, ?, ?, ?)",
                    (request.user_id, text, skills_json, file.filename, file_bytes),
                )
            conn.execute(
                "INSERT INTO resume_versions (user_id, resume_text, skills_json, added_skills_json, removed_skills_json, file_name) VALUES (?, ?, ?, ?, ?, ?)",
                (request.user_id, text, skills_json, json.dumps(added_skills), json.dumps(removed_skills), file.filename),
            )
            conn.commit()
        except Exception as db_exc:
            log.error("Failed to save resume to DB: %s", db_exc)
        finally:
            conn.close()

        cleanup_old_resume_versions(request.user_id)

        return jsonify({
            "message": "Resume processed successfully",
            "extracted_text_preview": f"{text[:200].strip()} …",
            "skills": skills,
            "skill_diff": {"added": added_skills, "removed": removed_skills},
        }), 200
    except Exception as exc:
        return jsonify({"error": f"Failed to process PDF: {exc}"}), 500


# ── Resume download ─────────────────────────────────────────────────────────────

@job_bp.route("/api/resume/download", methods=["GET"])
@require_auth
@require_role("job_seeker")
def download_resume():
    import io
    conn = get_db_connection()
    try:
        row = conn.execute(
            "SELECT file_name, file_data FROM resumes WHERE user_id=?", (request.user_id,)
        ).fetchone()
    finally:
        conn.close()

    if not row or not row["file_data"]:
        return jsonify({"error": "No resume file found. Upload your resume first."}), 404

    filename = row["file_name"] or "resume.pdf"
    return send_file(
        io.BytesIO(row["file_data"]),
        mimetype="application/pdf",
        as_attachment=True,
        download_name=filename,
    )


# ── Recommend ──────────────────────────────────────────────────────────────────

@job_bp.route("/api/recommend", methods=["POST"])
@require_auth
@require_role("job_seeker")
def recommend_jobs():
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "Request body must be JSON"}), 400

    count = max(1, min(int(data.get("count", 5)), 20))

    resume_text = ""
    skills: list[str] = []

    if "resume_text" in data and data["resume_text"]:
        resume_text, error = sanitize_text(data["resume_text"], field="resume_text", max_length=15000)
        if error:
            return jsonify({"error": error}), 400
        skills = extract_skills(resume_text)
    elif "skills" in data and data["skills"]:
        skills, error = sanitize_text_list(data["skills"], field="skills")
        if error:
            return jsonify({"error": error}), 400
        resume_text = "Candidate with skills: " + ", ".join(skills)
    else:
        conn = get_db_connection()
        try:
            resume_row = conn.execute("SELECT resume_text, skills FROM resumes WHERE user_id=?", (request.user_id,)).fetchone()
            if resume_row:
                resume_text = resume_row["resume_text"]
                skills = json.loads(resume_row["skills"])
            else:
                return jsonify({"error": "Provide either 'skills' or 'resume_text', or upload a resume first"}), 400
        finally:
            conn.close()

    job_source = str(data.get("job_source", "static")).strip().lower()
    refresh_live_jobs = bool(data.get("refresh_live_jobs", False))
    live_keyword = _build_live_keyword(
        skills=skills,
        explicit_keyword=sanitize_optional_text(data.get("keyword", ""), max_length=120),
    )

    try:
        warning = None
        source = "static"
        job_pool: list[dict] | None = None

        if job_source in {"live", "hybrid"}:
            live_jobs, live_source, live_warning = _get_live_job_pool(
                keyword=live_keyword, refresh=refresh_live_jobs,
            )
            warning = live_warning

            if job_source == "hybrid":
                if live_jobs:
                    live_sources = {j.get("source") for j in live_jobs}
                    missing_sources = {j.get("source") for j in JOBS_DB} - live_sources
                    if missing_sources:
                        supplement = [j for j in JOBS_DB if j.get("source") in missing_sources]
                        job_pool = live_jobs + supplement
                    else:
                        job_pool = live_jobs
                    source = "hybrid"
                else:
                    source = "static"
                    if warning is None:
                        warning = "Live scraping returned no jobs — curated fallback used."
            else:
                if live_jobs:
                    job_pool = live_jobs
                    source = live_source
                else:
                    source = "static"
                    if warning is None:
                        warning = "Live scraping returned no jobs — curated fallback used."

        recommendations = rank_jobs(resume_text, jobs=job_pool, count=count, resume_skills=skills)

        try:
            conn = get_db_connection()
            cache_data = json.dumps({
                "recommendations": recommendations,
                "source": source,
                "keyword": live_keyword if job_source in {"live", "hybrid"} else "",
            })
            conn.execute(
                "INSERT OR REPLACE INTO recommendation_cache (user_id, data, updated_at) VALUES (?, ?, CURRENT_TIMESTAMP)",
                (request.user_id, cache_data),
            )
            conn.commit()
            conn.close()
        except Exception as exc:
            log.error("Failed to cache recommendations: %s", exc)

        return jsonify({
            "recommendations": recommendations,
            "count": len(recommendations),
            "source": source,
            "keyword": live_keyword if job_source in {"live", "hybrid"} else "",
            "warning": warning,
        }), 200
    except Exception as exc:
        log.error("Recommendation failed: %s", exc)
        return jsonify({"error": f"Recommendation failed: {exc}"}), 500


@job_bp.route("/api/recommendations/cached", methods=["GET"])
@require_auth
@require_role("job_seeker")
def get_cached_recommendations():
    try:
        conn = get_db_connection()
        row = conn.execute("SELECT data FROM recommendation_cache WHERE user_id=?", (request.user_id,)).fetchone()
        conn.close()
        if row:
            data = json.loads(row["data"])
            data["success"] = True
            return jsonify(data), 200
        return jsonify({"error": "No cached recommendations found"}), 404
    except Exception as exc:
        log.error("Failed to fetch cached recommendations: %s", exc)
        return jsonify({"error": "Internal server error"}), 500


# ── Bookmarks ──────────────────────────────────────────────────────────────────

@job_bp.route("/api/bookmarks", methods=["GET"])
@require_auth
@require_role("job_seeker")
def get_bookmarks():
    page = max(1, int(request.args.get("page", 1)))
    per_page = max(1, min(int(request.args.get("per_page", 20)), 100))
    offset = (page - 1) * per_page
    conn = get_db_connection()
    try:
        total = conn.execute(
            "SELECT COUNT(*) FROM bookmarks WHERE user_id=?",
            (request.user_id,),
        ).fetchone()[0]
        rows = conn.execute(
            "SELECT id, job_id, job_title, company, created_at FROM bookmarks WHERE user_id=? ORDER BY created_at DESC LIMIT ? OFFSET ?",
            (request.user_id, per_page, offset),
        ).fetchall()
        return jsonify({
            "bookmarks": [dict(r) for r in rows],
            "pagination": {
                "page": page,
                "per_page": per_page,
                "total": total,
                "total_pages": (total + per_page - 1) // per_page,
                "has_more": offset + len(rows) < total,
            },
        }), 200
    finally:
        conn.close()


@job_bp.route("/api/bookmarks", methods=["POST"])
@require_auth
@require_role("job_seeker")
def add_bookmark():
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "Request body must be JSON"}), 400
    if not data.get("id") or not data.get("title") or not data.get("company"):
        return jsonify({"error": "Missing id, title, or company"}), 400
    title, title_error = sanitize_text(data.get("title"), field="title", max_length=200)
    company, company_error = sanitize_text(data.get("company"), field="company", max_length=160)
    if title_error or company_error:
        return jsonify({"error": title_error or company_error}), 400
    conn = get_db_connection()
    try:
        conn.execute(
            "INSERT OR IGNORE INTO bookmarks (user_id, job_id, job_title, company) VALUES (?, ?, ?, ?)",
            (request.user_id, int(data["id"]), title, company),
        )
        conn.commit()
        return jsonify({"message": "Bookmark added"}), 201
    except Exception as exc:
        log.error("Failed to add bookmark: %s", exc)
        return jsonify({"error": "Failed to add bookmark"}), 500
    finally:
        conn.close()


@job_bp.route("/api/bookmarks/<int:job_id>", methods=["DELETE"])
@require_auth
@require_role("job_seeker")
def remove_bookmark(job_id: int):
    conn = get_db_connection()
    try:
        conn.execute("DELETE FROM bookmarks WHERE user_id=? AND job_id=?", (request.user_id, job_id))
        conn.commit()
        return jsonify({"message": "Bookmark removed"}), 200
    finally:
        conn.close()


# ── Tracker (Kanban) ───────────────────────────────────────────────────────────

@job_bp.route("/api/tracker", methods=["GET"])
@require_auth
@require_role("job_seeker")
def tracker_get():
    board = get_kanban_board(request.user_id)
    return jsonify(board), 200


@job_bp.route("/api/tracker", methods=["POST"])
@require_auth
@require_role("job_seeker")
def tracker_add():
    job = request.get_json(silent=True)
    if not job:
        return jsonify({"error": "Request body must be JSON"}), 400
    if not all(k in job for k in ("id", "title", "company")):
        return jsonify({"error": "Missing id, title, or company"}), 400
    title, title_error = sanitize_text(job.get("title"), field="title", max_length=200)
    company, company_error = sanitize_text(job.get("company"), field="company", max_length=160)
    location = sanitize_optional_text(job.get("location", ""), max_length=160)
    if title_error or company_error:
        return jsonify({"error": title_error or company_error}), 400
    job["title"] = title
    job["company"] = company
    job["location"] = location
    result = add_kanban_card(request.user_id, job)
    if result["success"]:
        if result.get("duplicate"):
            return jsonify({"message": "Job already in your tracker"}), 200
        return jsonify({"message": "Job added to tracker"}), 201
    return jsonify({"error": result["error"]}), 400


@job_bp.route("/api/tracker/<int:job_id>", methods=["PATCH"])
@require_auth
@require_role("job_seeker")
def tracker_move(job_id: int):
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "Request body must be JSON"}), 400
    if not data.get("column"):
        return jsonify({"error": "Missing column"}), 400
    result = move_kanban_card(request.user_id, job_id, data["column"])
    if result["success"]:
        return jsonify({"message": "Card moved"}), 200
    return jsonify({"error": result["error"]}), 400


@job_bp.route("/api/tracker/<int:job_id>", methods=["DELETE"])
@require_auth
@require_role("job_seeker")
def tracker_remove(job_id: int):
    remove_kanban_card(request.user_id, job_id)
    return jsonify({"message": "Card removed"}), 200
