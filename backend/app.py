"""
app.py - CareerBuilder Flask application factory.

All route logic lives in backend/routes/:
  auth_routes.py     — /api/auth/*
  job_routes.py      — /api/upload, /api/recommend, /api/bookmarks, /api/tracker
  recruiter_routes.py— /api/recruit_candidates, /api/shortlist, /api/recruiter/*
  user_routes.py     — /api/user/profile, /api/get_notifications, /api/chat
"""

from __future__ import annotations

import json
import logging
import os
from urllib.parse import quote as _url_quote

from dotenv import load_dotenv
from flask import Flask, jsonify, request
from flask_compress import Compress
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))

from db import get_db_connection, migrate_db, reset_db  # noqa: E402
from model import init_job_embeddings  # noqa: E402
from scraper import load_scraped_jobs, scrape_all_jobs  # noqa: E402

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger(__name__)

# ── App setup ──────────────────────────────────────────────────────────────────

app = Flask(__name__)
Compress(app)
CORS(app,
     origins=[
         "http://localhost:3000", "http://127.0.0.1:3000",
         "http://localhost:3001", "http://127.0.0.1:3001",
         "http://10.75.5.233:3000", "http://10.75.5.233:3001",
     ],
     supports_credentials=True)

limiter = Limiter(
    app=app,
    key_func=get_remote_address,
    default_limits=[],
    storage_uri="memory://",
)

# Run DB migrations at startup
migrate_db()

# ── Static job data ────────────────────────────────────────────────────────────

_JOBS_PATH = os.path.join(os.path.dirname(__file__), "jobs.json")
with open(_JOBS_PATH, "r", encoding="utf-8") as _fh:
    JOBS_DB: list[dict] = json.load(_fh)

for job in JOBS_DB:
    job["source"] = job.get("source") or "LinkedIn"
    if not job.get("applyUrl"):
        job["applyUrl"] = (
            f"https://www.linkedin.com/jobs/search/"
            f"?keywords={_url_quote(job.get('title', '') + ' ' + job.get('company', ''))}"
            f"&location={_url_quote(job.get('location', 'India'))}"
        )
    job.setdefault("url", job["applyUrl"])

log.info("Loaded %d jobs from jobs.json.", len(JOBS_DB))
init_job_embeddings(JOBS_DB)
log.info("Job embeddings precomputed — %d jobs ready.", len(JOBS_DB))

# ── Shared helpers (passed to blueprints) ──────────────────────────────────────

_IS_PRODUCTION  = os.getenv("FLASK_ENV", "development") == "production"
_COOKIE_MAX_AGE = 60 * 60 * 24 * 7  # 7 days


def _build_live_keyword(skills: list[str] | None = None, explicit_keyword: str = "") -> str:
    if explicit_keyword.strip():
        return explicit_keyword.strip()
    safe_skills = [s.lower().strip() for s in (skills or []) if isinstance(s, str) and s.strip()]
    if not safe_skills:
        return "software developer"
    keyword = " ".join(safe_skills[:3])
    if not any(role in keyword for role in ("developer", "engineer", "scientist", "designer", "analyst")):
        keyword = f"{keyword} developer"
    return keyword


def _get_live_job_pool(keyword: str, refresh: bool) -> tuple[list[dict], str, str | None]:
    scraper_enabled = os.getenv("SCRAPER_ENABLED", "false").lower() == "true"
    if not scraper_enabled:
        cached_jobs = load_scraped_jobs(keyword=keyword)
        if cached_jobs:
            return cached_jobs, "live-cache", None
        return [], "static", None

    if not refresh:
        cached_jobs = load_scraped_jobs(keyword=keyword)
        if cached_jobs:
            return cached_jobs, "live-cache", None
    try:
        live_jobs = scrape_all_jobs(keyword=keyword)
        if live_jobs:
            return live_jobs, "live", None
        cached_jobs = load_scraped_jobs(keyword=keyword)
        if cached_jobs:
            return cached_jobs, "live-cache", "Live scraping returned no jobs — using cached results."
        return [], "live", "Live scraping returned no jobs and no cache is available."
    except Exception as exc:
        cached_jobs = load_scraped_jobs(keyword=keyword)
        if cached_jobs:
            return cached_jobs, "live-cache", f"Live scraping failed, so cached jobs were used: {exc}"
        return [], "live-error", f"Live scraping failed and no cache was available: {exc}"


# ── Register blueprints ────────────────────────────────────────────────────────

from routes.auth_routes import auth_bp, init_limiter as _auth_init_limiter  # noqa: E402
import routes.auth_routes as _auth_mod  # noqa: E402

_auth_mod.IS_PRODUCTION  = _IS_PRODUCTION
_auth_mod.COOKIE_MAX_AGE = _COOKIE_MAX_AGE
_auth_init_limiter(limiter)
app.register_blueprint(auth_bp)
app.view_functions["auth.auth_login"] = limiter.limit("5 per minute")(app.view_functions["auth.auth_login"])

from routes.job_routes import job_bp, init_job_routes  # noqa: E402

init_job_routes(JOBS_DB, limiter, _get_live_job_pool, _build_live_keyword)
app.register_blueprint(job_bp)
app.view_functions["job.recommend_jobs"] = limiter.limit("10 per minute")(app.view_functions["job.recommend_jobs"])

from routes.recruiter_routes import init_limiter as _recruiter_init_limiter, recruiter_bp  # noqa: E402

_recruiter_init_limiter(limiter)
app.register_blueprint(recruiter_bp)
app.view_functions["recruiter.recruit_candidates"] = limiter.limit("10 per minute")(app.view_functions["recruiter.recruit_candidates"])

from routes.user_routes import init_limiter as _user_init_limiter, user_bp  # noqa: E402

_user_init_limiter(limiter)
app.register_blueprint(user_bp)
app.view_functions["user.chat"] = limiter.limit("20 per minute")(app.view_functions["user.chat"])

from routes.review_routes import review_bp  # noqa: E402

app.register_blueprint(review_bp)

# ── Global error handler & response standardiser ───────────────────────────────

@app.errorhandler(Exception)
def handle_global_exception(exc):
    from werkzeug.exceptions import HTTPException
    if isinstance(exc, HTTPException):
        raise exc
    if request.path.startswith("/api/"):
        log.error("Unhandled API Exception on %s: %s", request.path, exc, exc_info=True)
        return jsonify({"success": False, "message": "Internal server error"}), 500
    raise exc


@app.after_request
def standardize_api_response(response):
    if not request.path.startswith("/api/") or request.path.startswith("/api/auth/"):
        return response
    if response.is_json:
        data = response.get_json()
        if isinstance(data, dict):
            if "success" in data and "message" in data:
                return response
            success = response.status_code < 400
            if not success:
                message = data.pop("error", data.get("message", "Error"))
                response.set_data(json.dumps({
                    "success": False,
                    "message": message,
                    "data": data if data else None,
                }))
            else:
                message = data.pop("message", "Operation successful")
                data.pop("success", None)
                response.set_data(json.dumps({
                    "success": True,
                    "message": message,
                    "data": data,
                }))
    return response


# ── Health & utility ───────────────────────────────────────────────────────────

@app.route("/", methods=["GET"])
def index():
    return jsonify({"message": "CareerBuilder API is running!"}), 200


@app.route("/health", methods=["GET"])
def health_check():
    return jsonify({"status": "healthy"}), 200


@app.route("/api/stats", methods=["GET"])
def get_stats():
    conn = get_db_connection()
    try:
        total_users    = conn.execute("SELECT COUNT(*) FROM users WHERE is_verified=1").fetchone()[0]
        total_companies = len({j.get("company", "") for j in JOBS_DB if j.get("company")})

        cached_rows = conn.execute("SELECT data FROM recommendation_cache").fetchall()
        scores: list[float] = []
        for row in cached_rows:
            try:
                recs = json.loads(row["data"]).get("recommendations", [])
                scores.extend(r["matchScore"] for r in recs if "matchScore" in r)
            except Exception:
                pass
        avg_score = round(sum(scores) / len(scores)) if scores else 0

        return jsonify({
            "total_jobs":      len(JOBS_DB),
            "total_users":     total_users,
            "total_companies": total_companies,
            "avg_match_score": avg_score,
        }), 200
    finally:
        conn.close()


@app.route("/api/dev/reset-db", methods=["POST"])
def dev_reset_db():
    if _IS_PRODUCTION:
        return jsonify({"error": "Not allowed in production"}), 403
    try:
        reset_db()
        return jsonify({"message": "Database reset successful"}), 200
    except Exception as exc:
        log.error("Failed to reset DB: %s", exc)
        return jsonify({"error": "Internal server error during reset"}), 500


# ── Entry point ────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    from db import get_db_connection as _gdb
    try:
        _c = _gdb()
        table_count = _c.execute(
            "SELECT count(*) FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
        ).fetchone()[0]
        _c.close()
    except Exception:
        table_count = 0

    scraper_mode = os.getenv("SCRAPER_ENABLED", "false").lower() == "true"
    front_url    = os.environ.get("FRONTEND_URL", "http://localhost:3000")

    log.info("=== CareerBuilder Backend Started ===")
    log.info("  BERT model loaded: all-MiniLM-L6-v2 (CPU, 384-dim)")
    log.info("  Job embeddings precomputed: %d jobs", len(JOBS_DB))
    log.info("  Scraper mode: %s", "LIVE" if scraper_mode else "STATIC (jobs.json)")
    log.info("  Database: users.db (%d tables)", table_count)
    log.info("  CORS origin: %s", front_url)
    log.info("=====================================")

    app.run(host="0.0.0.0", port=5001)
