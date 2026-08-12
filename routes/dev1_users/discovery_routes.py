"""
routes/dev1_users/discovery_routes.py
Owned by: Backend Dev 1

Homepage recommendations, search, and filters for finding teachers.
Sorts results using ranking_service.ranking_score() so higher-rated,
more-experienced teachers surface first.
"""

from flask import Blueprint, request, jsonify

from models.user_model import search_teachers
from services.ranking_service import ranking_score
from utils.auth_helpers import login_required, get_current_user_id

discovery_bp = Blueprint('discovery', __name__)


@discovery_bp.route('/homepage', methods=['GET'])
@login_required
def homepage_recommendations():
    """
    Default recommended teachers — no filters, just the top-ranked
    teachers overall. Excludes the current user so you don't see
    yourself recommended.
    """
    user_id = get_current_user_id()

    teachers = search_teachers(query_filter={"_id": {"$ne": user_id}}, limit=50)
    ranked = _sort_by_score(teachers)[:20]

    return jsonify({"teachers": [_serialize_teacher(t) for t in ranked]}), 200


@discovery_bp.route('/search', methods=['GET'])
@login_required
def search():
    """
    Query params:
      q       = free-text search on username/description (basic contains match)
      level   = "beginner" | "moderate" | "pro"
      language = preferred_language filter
    """
    query = request.args.get('q', '').strip()
    level = request.args.get('level')
    language = request.args.get('language')

    query_filter = {}

    if query:
        query_filter["$or"] = [
            {"username": {"$regex": query, "$options": "i"}},
            {"description": {"$regex": query, "$options": "i"}},
        ]
    if level:
        query_filter["level"] = level
    if language:
        query_filter["preferred_language"] = language

    teachers = search_teachers(query_filter=query_filter, limit=50)
    ranked = _sort_by_score(teachers)

    return jsonify({"teachers": [_serialize_teacher(t) for t in ranked]}), 200


def _sort_by_score(teachers):
    return sorted(
        teachers,
        key=lambda t: ranking_score(t.get("average_rating"), t.get("sessions_completed", 0)),
        reverse=True,
    )


def _serialize_teacher(t):
    return {
        "user_id": str(t["_id"]),
        "username": t.get("username"),
        "level": t.get("level"),
        "average_rating": t.get("average_rating"),
        "sessions_completed": t.get("sessions_completed"),
        "description": t.get("description"),
        "preferred_language": t.get("preferred_language"),
    }