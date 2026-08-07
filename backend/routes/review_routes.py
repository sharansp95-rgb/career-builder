"""
routes/review_routes.py — Company review endpoints.
  GET  /api/reviews/<company_name>  → public, no auth required
  POST /api/reviews                 → jwt auth required, job_seeker only
"""
from __future__ import annotations

import logging

from flask import Blueprint, jsonify, request

from auth import require_auth, require_role
from db import get_db_connection
from input_sanitizer import sanitize_text

log = logging.getLogger(__name__)

review_bp = Blueprint("review", __name__)


@review_bp.route("/api/reviews/<string:company_name>", methods=["GET"])
def get_reviews(company_name: str):
    conn = get_db_connection()
    try:
        rows = conn.execute(
            "SELECT id, reviewer_name, rating, review_text, created_at "
            "FROM company_reviews WHERE company_name=? ORDER BY created_at DESC",
            (company_name,),
        ).fetchall()
        reviews = [dict(r) for r in rows]
        avg = round(sum(r["rating"] for r in reviews) / len(reviews), 1) if reviews else 0.0
        return jsonify({
            "company": company_name,
            "reviews": reviews,
            "rating": avg,
            "reviewCount": len(reviews),
        }), 200
    finally:
        conn.close()


@review_bp.route("/api/reviews", methods=["POST"])
@require_auth
@require_role("job_seeker")
def submit_review():
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "Request body must be JSON"}), 400

    company_name, company_error = sanitize_text(data.get("company_name"), field="company_name", max_length=160)
    review_text, review_error = sanitize_text(data.get("review_text"), field="review_text", max_length=2000)
    rating = data.get("rating")

    if company_error:
        return jsonify({"error": company_error}), 400
    if review_error:
        return jsonify({"error": review_error}), 400
    if not isinstance(rating, int) or not (1 <= rating <= 5):
        return jsonify({"error": "rating must be an integer between 1 and 5"}), 400

    conn = get_db_connection()
    try:
        user = conn.execute("SELECT name FROM users WHERE id=?", (request.user_id,)).fetchone()
        reviewer_name = user["name"] if user else "Anonymous"
        conn.execute(
            "INSERT INTO company_reviews (company_name, reviewer_name, rating, review_text) VALUES (?, ?, ?, ?)",
            (company_name, reviewer_name, rating, review_text),
        )
        conn.commit()
        return jsonify({"message": "Review submitted successfully"}), 201
    except Exception as exc:
        log.error("Failed to submit review: %s", exc)
        return jsonify({"error": "Failed to submit review"}), 500
    finally:
        conn.close()
