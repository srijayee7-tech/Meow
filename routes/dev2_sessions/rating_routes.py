"""
routes/dev2_sessions/rating_routes.py
Owned by: Backend Dev 2

#12 — Rating submission. Releases escrow to teacher (guarded so it never
double-releases if resolution_service already released it via timeout),
updates teacher's average rating, and runs the Golden Leaf streak check.

NOTE: writes to the `users` collection directly for leaf_balance /
lifetime_leaves_earned / golden_leaf_count / average_rating — confirm these
field names with Dev 1 before relying on this as final.
"""

from flask import Blueprint, request, jsonify

from extensions import mongo
from models.session_model import get_session, STATUS_COMPLETED
from models.rating_model import new_rating_doc, insert_rating, get_last_n_ratings, get_average_rating
from services.escrow_service import release_leaves
from utils.auth_helpers import login_required, get_current_user_id

rating_bp = Blueprint("rating_bp", __name__)
users_collection = mongo.users

GOLDEN_LEAF_STREAK = 5


@rating_bp.route("/<session_id>/rate", methods=["POST"])
@login_required
def submit_rating(session_id):
    user_id = get_current_user_id()
    session = get_session(session_id)

    if not session:
        return jsonify({"error": "Session not found"}), 404
    if session["status"] != STATUS_COMPLETED:
        return jsonify({"error": "Can only rate a completed session"}), 400
    if str(session["student_id"]) != str(user_id):
        return jsonify({"error": "Only the student can rate this session"}), 403

    stars = request.json.get("stars")
    comment = request.json.get("comment")
    if stars is None:
        return jsonify({"error": "stars is required"}), 400

    teacher_id = session["teacher_id"]

    try:
        doc = new_rating_doc(session_id, user_id, teacher_id, stars, comment)
    except ValueError as e:
        return jsonify({"error": str(e)}), 400

    insert_rating(doc)

    if not session.get("escrow_released"):
        release_leaves(session_id, teacher_id, session["leaf_price"])

    new_avg = get_average_rating(teacher_id)
    users_collection.update_one(
        {"_id": teacher_id},
        {"$set": {"average_rating": new_avg}},
    )

    last_ratings = get_last_n_ratings(teacher_id, GOLDEN_LEAF_STREAK)
    if len(last_ratings) == GOLDEN_LEAF_STREAK and all(r["rating_value"] == 5 for r in last_ratings):
        users_collection.update_one(
            {"_id": teacher_id},
            {"$inc": {"golden_leaf_count": 1}},
        )

    return jsonify({"message": "Rating submitted", "average_rating": new_avg}), 200