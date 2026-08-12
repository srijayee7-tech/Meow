"""
routes/dev1_users/profile_routes.py
Owned by: Backend Dev 1

Profile Setup (first-time onboarding form) and My Profile (view/edit).
My Profile also supplies the data my_profile.html needs to render the
Knowledge Tree and Golden Leaf badge.
"""

from flask import Blueprint, request, jsonify

from models.user_model import get_user, update_user
from utils.auth_helpers import login_required, get_current_user_id

profile_bp = Blueprint('profile', __name__)


# ---------------------------------------------------------------------------
# Profile Setup — first-time onboarding
# ---------------------------------------------------------------------------
@profile_bp.route('/setup', methods=['POST'])
@login_required
def setup_profile():
    """
    Called right after first login to collect onboarding info that
    new_user_doc() didn't have at account-creation time.
    """
    user_id = get_current_user_id()
    data = request.get_json()

    university = data.get('university', '')
    preferred_language = data.get('preferred_language', '')
    description = data.get('description', '')
    preferred_time_slots = data.get('preferred_time_slots', [])

    if not university or not preferred_language:
        return jsonify({"error": "university and preferred_language are required"}), 400

    update_user(user_id, {
        "university": university,
        "preferred_language": preferred_language,
        "description": description,
        "preferred_time_slots": preferred_time_slots,
    })

    return jsonify({"message": "Profile setup complete"}), 200


# ---------------------------------------------------------------------------
# My Profile — view
# ---------------------------------------------------------------------------
@profile_bp.route('/me', methods=['GET'])
@login_required
def my_profile():
    """
    Powers my_profile.html — includes everything needed for the
    Knowledge Tree (lifetime_leaves_earned) and Golden Leaf badge
    (golden_leaf_count), both fields Dev 2's code writes to.
    """
    user_id = get_current_user_id()
    user = get_user(user_id)

    if not user:
        return jsonify({"error": "User not found"}), 404

    return jsonify({
        "user_id": str(user["_id"]),
        "username": user.get("username"),
        "university": user.get("university"),
        "preferred_language": user.get("preferred_language"),
        "level": user.get("level"),
        "description": user.get("description"),
        "leaf_balance": user.get("leaf_balance"),
        "lifetime_leaves_earned": user.get("lifetime_leaves_earned"),
        "golden_leaf_count": user.get("golden_leaf_count"),
        "sessions_completed": user.get("sessions_completed"),
        "average_rating": user.get("average_rating"),
        "preferred_time_slots": user.get("preferred_time_slots", []),
    }), 200


# ---------------------------------------------------------------------------
# My Profile — edit
# ---------------------------------------------------------------------------
@profile_bp.route('/me', methods=['PATCH'])
@login_required
def update_my_profile():
    """
    Partial update — only touches fields the client actually sends.
    Deliberately does NOT allow editing leaf_balance, level, ratings,
    or golden_leaf_count here — those are system-managed by Dev 2's
    escrow/rating logic and ranking_service, not user-editable.
    """
    user_id = get_current_user_id()
    data = request.get_json()

    editable_fields = {
        "university", "preferred_language", "description", "preferred_time_slots"
    }
    update_fields = {k: v for k, v in data.items() if k in editable_fields}

    if not update_fields:
        return jsonify({"error": "No editable fields provided"}), 400

    update_user(user_id, update_fields)

    return jsonify({"message": "Profile updated"}), 200