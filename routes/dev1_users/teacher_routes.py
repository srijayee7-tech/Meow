"""
routes/dev1_users/teacher_routes.py
Owned by: Backend Dev 1

Single teacher's public profile page endpoint. Powers teacher_profile.html —
Knowledge Tree, rating, level, description, and enough info for the
"request session" flow to kick off (booking_routes.py takes it from here
once the student picks a time slot).
"""

from flask import Blueprint, jsonify
from bson import ObjectId

from models.user_model import get_user

teacher_bp = Blueprint('teacher', __name__)


@teacher_bp.route('/<teacher_id>', methods=['GET'])
def get_teacher_profile(teacher_id):
    """
    Public route — no login_required, since a logged-out visitor should
    still be able to view a teacher's profile before signing up.
    """
    try:
        teacher = get_user(teacher_id)
    except Exception:
        return jsonify({"error": "Invalid teacher_id"}), 400

    if not teacher:
        return jsonify({"error": "Teacher not found"}), 404

    return jsonify({
        "user_id": str(teacher["_id"]),
        "username": teacher.get("username"),
        "university": teacher.get("university"),
        "level": teacher.get("level"),
        "description": teacher.get("description"),
        "average_rating": teacher.get("average_rating"),
        "sessions_completed": teacher.get("sessions_completed"),
        "golden_leaf_count": teacher.get("golden_leaf_count"),
        "lifetime_leaves_earned": teacher.get("lifetime_leaves_earned"),
        "preferred_time_slots": teacher.get("preferred_time_slots", []),
        "preferred_language": teacher.get("preferred_language"),
    }), 200