"""
routes/recruiter_routes.py — Recruiter-facing endpoints.
"""
from __future__ import annotations

import json
import logging

from flask import Blueprint, jsonify, request

from db import get_db_connection
from input_sanitizer import sanitize_text, sanitize_text_list
from auth import (
    get_shortlisted_candidates_for_recruiter,
    insert_notification,
    require_auth,
    require_role,
    send_shortlist_email,
)
from model import rank_candidates

log = logging.getLogger(__name__)

recruiter_bp = Blueprint("recruiter", __name__)
_limiter = None


def init_limiter(limiter) -> None:
    global _limiter
    _limiter = limiter


@recruiter_bp.route("/api/recruit_candidates", methods=["POST"])
@require_auth
@require_role("recruiter")
def recruit_candidates():
    if _limiter:
        _limiter.limit("10 per minute")(lambda: None)()
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "Request body must be JSON"}), 400
    if not data.get("jobDescription"):
        return jsonify({"error": "Missing jobDescription"}), 400
    job_description, error = sanitize_text(data.get("jobDescription"), field="jobDescription", max_length=10000)
    if error:
        return jsonify({"error": error}), 400

    page      = max(1, int(data.get("page", 1)))
    page_size = max(1, min(int(data.get("per_page", data.get("page_size", 10))), 50))

    try:
        job_title_val = job_description[:80]
        snippet_val   = job_title_val[:120]
        try:
            _conn = get_db_connection()
            _conn.execute(
                "INSERT INTO recent_searches (user_id, job_title, snippet) VALUES (?, ?, ?)",
                (request.user_id, job_title_val, snippet_val),
            )
            _conn.commit()
            _conn.close()
        except Exception as exc:
            log.warning("Failed to save recent search: %s", exc)

        db_candidates: list[dict] = []
        try:
            conn = get_db_connection()
            try:
                rows = conn.execute(
                    "SELECT users.id, users.name, users.email, resumes.resume_text, resumes.skills "
                    "FROM resumes JOIN users ON resumes.user_id = users.id"
                ).fetchall()
                for row in rows:
                    try:
                        skills = json.loads(row["skills"]) if row["skills"] else []
                    except (json.JSONDecodeError, TypeError):
                        skills = []
                    db_candidates.append({
                        "id":          str(row["id"]),
                        "name":        row["name"],
                        "email":       row["email"],
                        "resume_text": row["resume_text"] or "",
                        "skills":      skills,
                    })
            finally:
                conn.close()
        except Exception as db_exc:
            log.error("DB query failed in recruit_candidates: %s", db_exc)

        if not db_candidates:
            return jsonify({
                "candidates": [],
                "page":       page,
                "page_size":  page_size,
                "total":      0,
                "has_more":   False,
            }), 200

        ranked = rank_candidates(job_description, db_candidates, count=len(db_candidates))
        total  = len(ranked)
        start  = (page - 1) * page_size
        end    = start + page_size

        return jsonify({
            "candidates": ranked[start:end],
            "page":       page,
            "page_size":  page_size,
            "total":      total,
            "has_more":   end < total,
        }), 200
    except Exception as exc:
        log.error("Recruitment ranking failed: %s", exc)
        return jsonify({"error": "Failed to rank candidates"}), 500


@recruiter_bp.route("/api/shortlist", methods=["POST"])
@require_auth
@require_role("recruiter")
def shortlist_candidate():
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "Request body must be JSON"}), 400
    for field in ["candidate_id", "job_title", "company", "recruiter_name", "recruiter_email"]:
        if not data.get(field):
            return jsonify({"error": f"{field} is required"}), 400
    job_title, err = sanitize_text(data.get("job_title"), field="job_title", max_length=200)
    if err:
        return jsonify({"error": err}), 400
    company, err = sanitize_text(data.get("company"), field="company", max_length=160)
    if err:
        return jsonify({"error": err}), 400
    recruiter_name, err = sanitize_text(data.get("recruiter_name"), field="recruiter_name", max_length=120)
    if err:
        return jsonify({"error": err}), 400
    recruiter_email, err = sanitize_text(data.get("recruiter_email"), field="recruiter_email", max_length=254)
    if err:
        return jsonify({"error": err}), 400

    raw_skills = data.get("required_skills", [])
    if isinstance(raw_skills, list) and raw_skills:
        cleaned_skills, skill_error = sanitize_text_list(raw_skills, field="required_skills")
        if skill_error:
            return jsonify({"error": skill_error}), 400
        required_skills_str = ", ".join(cleaned_skills)
    else:
        required_skills_str, _ = sanitize_text(raw_skills or "", field="required_skills", max_length=1000)
        required_skills_str = required_skills_str or ""

    try:
        # Check if already shortlisted for the same position by the same recruiter
        conn = get_db_connection()
        try:
            existing = conn.execute(
                "SELECT 1 FROM notifications WHERE user_id=? AND job_title=? AND company=? AND recruiter_email=?",
                (str(data["candidate_id"]), job_title, company, recruiter_email),
            ).fetchone()
            if existing:
                return jsonify({"error": "Candidate is already shortlisted for this position."}), 400
        finally:
            conn.close()

        notif = insert_notification(
            user_id         = str(data["candidate_id"]),
            job_title       = job_title,
            company         = company,
            required_skills = required_skills_str,
            recruiter_email = recruiter_email,
            recruiter_name  = recruiter_name,
        )

        import threading
        threading.Thread(
            target=send_shortlist_email,
            kwargs={
                "candidate_id":    str(data["candidate_id"]),
                "job_title":       job_title,
                "company":         company,
                "skills":          required_skills_str,
                "recruiter_email": recruiter_email,
            },
            daemon=True,
        ).start()

        return jsonify({"success": True, "message": "Candidate shortlisted", "notification_id": notif["id"]}), 200
    except Exception as exc:
        log.error("Failed to shortlist candidate: %s", exc)
        return jsonify({"error": f"Failed to shortlist candidate: {exc}"}), 500


@recruiter_bp.route("/api/recruiter/recent-searches", methods=["GET"])
@require_auth
@require_role("recruiter")
def get_recent_searches():
    conn = get_db_connection()
    try:
        rows = conn.execute(
            "SELECT id, job_title, snippet, searched_at FROM recent_searches WHERE user_id=? ORDER BY searched_at DESC LIMIT 5",
            (int(request.user_id),),
        ).fetchall()
        return jsonify({"searches": [dict(r) for r in rows]}), 200
    finally:
        conn.close()


@recruiter_bp.route("/api/recruiter/shortlisted", methods=["GET"])
@require_auth
@require_role("recruiter")
def get_shortlisted():
    try:
        data = get_shortlisted_candidates_for_recruiter(request.user_email)
        return jsonify({"shortlisted": data}), 200
    except Exception as exc:
        log.error("Failed to fetch shortlisted candidates: %s", exc)
        return jsonify({"error": "Failed to fetch shortlisted candidates"}), 500
