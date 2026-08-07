"""
routes/auth_routes.py — All /api/auth/* endpoints.
"""
from __future__ import annotations

from flask import Blueprint, jsonify, request
from flask_limiter import Limiter

from input_sanitizer import sanitize_text
from auth import (
    login_user,
    login_with_google,
    register_user,
    request_password_reset,
    require_auth,
    reset_password_with_token,
    set_user_role,
    verify_email_link,
)

auth_bp = Blueprint("auth", __name__)

# limiter is injected at registration time via init_app pattern;
# individual limits are declared per-route using the decorator that
# app.py passes in through `auth_bp.limiter`.
_limiter: Limiter | None = None


def init_limiter(limiter: Limiter) -> None:
    global _limiter
    _limiter = limiter


def _set_auth_cookie(response, token: str, is_production: bool, max_age: int):
    response.set_cookie(
        "auth_token",
        token,
        httponly=True,
        samesite="Lax",
        secure=is_production,
        max_age=max_age,
        path="/",
    )
    return response


# These module-level values are set by the factory in app.py after import.
IS_PRODUCTION: bool = False
COOKIE_MAX_AGE: int = 60 * 60 * 24 * 7


@auth_bp.route("/api/auth/register", methods=["POST"])
def auth_register():
    if _limiter:
        _limiter.limit("10 per hour")(lambda: None)()
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "Missing request body"}), 400

    name, name_error = sanitize_text(data.get("name"), field="name", max_length=120)
    email, email_error = sanitize_text(data.get("email"), field="email", max_length=254)
    password = data.get("password", "")
    role     = data.get("role", "")
    email = email.lower() if email else ""

    if name_error or email_error or not password or not role:
        return jsonify({"error": "Missing name, email, password, or role"}), 400

    result = register_user(name, email, password, role)
    if result["success"]:
        resp: dict = {"message": result["message"]}
        if result.get("requires_verification"):
            resp["requires_verification"] = True
            resp["email"] = result["email"]
        else:
            resp["token"] = result["token"]
            resp["user"] = result["user"]
        return jsonify(resp), 201
    code = 409 if "already registered" in result.get("error", "") else 400
    return jsonify({"error": result["error"]}), code


@auth_bp.route("/api/auth/verify-email-link", methods=["GET"])
def auth_verify_email_link():
    token = request.args.get("token")
    if not token:
        return jsonify({"error": "Missing token"}), 400

    result = verify_email_link(token)
    if result["success"]:
        resp = jsonify({
            "message": result["message"],
            "token": result["token"],
            "user": result["user"],
        })
        _set_auth_cookie(resp, result["token"], IS_PRODUCTION, COOKIE_MAX_AGE)
        return resp, 200
    return jsonify({"error": result.get("error")}), 400


@auth_bp.route("/api/auth/login", methods=["POST"])
def auth_login():
    data = request.get_json(silent=True)
    if not data or not data.get("email") or not data.get("password"):
        return jsonify({"error": "Missing email or password"}), 400
    email, email_error = sanitize_text(data["email"], field="email", max_length=254)
    if email_error:
        return jsonify({"error": email_error}), 400
    result = login_user(email.lower(), data["password"])
    if result["success"]:
        resp = jsonify({
            "message": "Login successful",
            "token":   result["token"],
            "user":    result["user"],
        })
        _set_auth_cookie(resp, result["token"], IS_PRODUCTION, COOKIE_MAX_AGE)
        return resp, 200
    code = 403 if result.get("unverified") else 401
    return jsonify({"error": result["error"]}), code


@auth_bp.route("/api/auth/google", methods=["POST"])
def auth_google():
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "Request body must be JSON"}), 400
    if not data.get("token"):
        return jsonify({"error": "Missing Google ID token"}), 400
    try:
        user = login_with_google(data["token"])
        resp = jsonify({
            "message": "Google login successful",
            "token":   user.get("token"),
            "user":    user,
        })
        _set_auth_cookie(resp, user["token"], IS_PRODUCTION, COOKIE_MAX_AGE)
        return resp, 200
    except Exception as exc:
        return jsonify({"error": "Google sign-in failed", "details": str(exc)}), 401


@auth_bp.route("/api/auth/forgot-password", methods=["POST"])
def auth_forgot_password():
    data = request.get_json(silent=True)
    if not data or not data.get("email"):
        return jsonify({"error": "Missing email"}), 400
    email, email_error = sanitize_text(data["email"], field="email", max_length=254)
    if email_error:
        return jsonify({"error": email_error}), 400
    result = request_password_reset(email.lower())
    if result["success"]:
        return jsonify({"message": result["message"]}), 200
    return jsonify({"error": result.get("error")}), 400


@auth_bp.route("/api/auth/reset-password", methods=["POST"])
def auth_reset_password():
    data = request.get_json(silent=True)
    if not data or not data.get("reset_token") or not data.get("new_password"):
        return jsonify({"error": "Missing reset_token or new_password"}), 400
    result = reset_password_with_token(data["reset_token"], data["new_password"])
    if result["success"]:
        return jsonify({"message": result["message"]}), 200
    return jsonify({"error": result["error"]}), 400


@auth_bp.route("/api/auth/set-role", methods=["POST"])
@require_auth
def auth_set_role():
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "Request body must be JSON"}), 400
    if not data.get("role"):
        return jsonify({"error": "Missing role"}), 400
    result = set_user_role(request.user_id, data["role"])
    if result["success"]:
        resp = jsonify({
            "success": True,
            "token":   result["token"],
            "role":    result["role"],
        })
        _set_auth_cookie(resp, result["token"], IS_PRODUCTION, COOKIE_MAX_AGE)
        return resp, 200
    code = 409 if "already set" in result.get("error", "") else 400
    return jsonify({"error": result["error"]}), code


@auth_bp.route("/api/auth/logout", methods=["POST"])
def auth_logout():
    resp = jsonify({"message": "Logged out successfully"})
    resp.set_cookie("auth_token", "", max_age=0, path="/", httponly=True, samesite="Lax")
    return resp, 200
