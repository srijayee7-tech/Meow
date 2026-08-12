"""
routes/dev1_users/auth_routes.py
Owned by: Backend Dev 1

Google OAuth login/signup. On first login, creates a new user doc.
On repeat login, looks up the existing user by google_id and logs them in.
Stores the logged-in user's id in the Flask session — this replaces the
X-Test-User-Id header stub in utils/auth_helpers.py (see note at the
bottom of this file — auth_helpers.py needs a matching update).
"""

from flask import Blueprint, redirect, url_for, session, jsonify, current_app
from authlib.integrations.flask_client import OAuth

from models.user_model import (
    new_user_doc, insert_user, get_user_by_google_id, touch_last_active,
)

auth_bp = Blueprint('auth', __name__)

oauth = OAuth()


def init_oauth(app):
    """
    Call this once from app.py's create_app(), after app.config is loaded,
    so Authlib has GOOGLE_CLIENT_ID / GOOGLE_CLIENT_SECRET available.
    """
    oauth.init_app(app)
    oauth.register(
        name='google',
        client_id=app.config['GOOGLE_CLIENT_ID'],
        client_secret=app.config['GOOGLE_CLIENT_SECRET'],
        server_metadata_url='https://accounts.google.com/.well-known/openid-configuration',
        client_kwargs={'scope': 'openid email profile'},
    )


@auth_bp.route('/login')
def login():
    """Kicks off the Google OAuth redirect flow."""
    redirect_uri = url_for('auth.auth_callback', _external=True)
    return oauth.google.authorize_redirect(redirect_uri)


@auth_bp.route('/callback')
def auth_callback():
    """
    Google redirects back here with a code. Exchange it for the user's
    profile info, then find-or-create their user doc.
    """
    token = oauth.google.authorize_access_token()
    userinfo = token.get('userinfo')

    if not userinfo:
        return jsonify({"error": "Google did not return user info"}), 400

    google_id = userinfo['sub']
    email = userinfo.get('email', '')
    name = userinfo.get('name', email.split('@')[0] if email else 'user')

    user = get_user_by_google_id(google_id)

    if not user:
        doc = new_user_doc(google_id=google_id, username=name)
        user_id = insert_user(doc)
    else:
        user_id = user['_id']
        touch_last_active(user_id)

    session['user_id'] = str(user_id)

    return redirect(url_for('profile.my_profile'))


@auth_bp.route('/logout', methods=['POST'])
def logout():
    session.pop('user_id', None)
    return jsonify({"message": "Logged out"}), 200


@auth_bp.route('/me')
def current_session():
    """Quick check the frontend can call to see if anyone's logged in."""
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({"logged_in": False}), 200
    return jsonify({"logged_in": True, "user_id": user_id}), 200