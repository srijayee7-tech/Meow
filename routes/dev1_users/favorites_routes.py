"""
routes/dev1_users/favorites_routes.py
Owned by: Backend Dev 1

Add / remove / list favorited teachers — reads and writes the `favorites`
array field on the current user's doc.
"""

from flask import Blueprint, jsonify

from models.user_model import add_favorite, remove_favorite, get_favorites, get_user
from utils.auth_helpers import login_required, get_current_user_id

favorites_bp = Blueprint('favorites', __name__)


@favorites_bp.route('/<teacher_id>', methods=['POST'])
@login_required
def add_to_favorites(teacher_id):
    user_id = get_current_user_id()

    teacher = get_user(teacher_id)
    if not teacher:
        return jsonify({"error": "Teacher not found"}), 404

    if str(teacher_id) == str(user_id):
        return jsonify({"error": "Cannot favorite yourself"}), 400

    add_favorite(user_id, teacher_id)

    return jsonify({"message": "Added to favorites", "teacher_id": teacher_id}), 200


@favorites_bp.route('/<teacher_id>', methods=['DELETE'])
@login_required
def remove_from_favorites(teacher_id):
    user_id = get_current_user_id()

    remove_favorite(user_id, teacher_id)

    return jsonify({"message": "Removed from favorites", "teacher_id": teacher_id}), 200


@favorites_bp.route('/', methods=['GET'])
@login_required
def list_favorites():
    user_id = get_current_user_id()

    favorites = get_favorites(user_id)

    out = [{
        "user_id": str(f["_id"]),
        "username": f.get("username"),
        "level": f.get("level"),
        "average_rating": f.get("average_rating"),
        "description": f.get("description"),
    } for f in favorites]

    return jsonify({"favorites": out}), 200