from functools import wraps
from flask import request, session, g, jsonify

# Set to True to fall back to the X-Test-User-Id header when there's no
# real session — lets you keep testing Dev 2 routes via curl/Postman
# without going through the real Google OAuth flow every time.
# Set to False once you want auth fully enforced.
ALLOW_TEST_HEADER_FALLBACK = True

DEFAULT_TEST_USER_ID = "000000000000000000000001"


def login_required(f):
    """
    Reads the real logged-in user's id from the Flask session (set by
    auth_routes.py's /callback route). Falls back to the X-Test-User-Id
    header if no session exists and ALLOW_TEST_HEADER_FALLBACK is True,
    so existing Postman/curl tests for Dev 2 routes keep working.
    """
    @wraps(f)
    def decorated(*args, **kwargs):
        user_id = session.get("user_id")

        if not user_id and ALLOW_TEST_HEADER_FALLBACK:
            user_id = request.headers.get("X-Test-User-Id", DEFAULT_TEST_USER_ID)

        if not user_id:
            return jsonify({"error": "Authentication required"}), 401

        g.user_id = user_id
        return f(*args, **kwargs)
    return decorated


def get_current_user_id():
    return getattr(g, "user_id", None)