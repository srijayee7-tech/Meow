"""
routes/dev2_sessions/booking_routes.py
Owned by: Backend Dev 2

Session request creation (#2) and accept/decline (#3).
Accept triggers the overlap sweep immediately, per the handoff doc.

Auth: assumes a shared decorator from utils/auth_helpers.py that attaches
the current user to the request (adjust the import/decorator name to match
whatever you and Dev 1 actually agreed on).
"""

from flask import Blueprint, request, jsonify
from bson import ObjectId

from utils.auth_helpers import login_required, get_current_user_id
from extensions import mongo

from models.session_model import (
    new_session_doc,
    insert_session,
    get_session,
    update_session,
    STATUS_ACCEPTED,
    STATUS_CANCELLED,
)
from services.overlap_service import sweep_overlapping_requests
from services.escrow_service import hold_leaves, InsufficientLeavesError
from services.pricing_service import get_suggested_price

booking_bp = Blueprint("booking", __name__)

users_collection = mongo.users  # adjust if Dev 1's collection name differs


@booking_bp.route("/request", methods=["POST"])
@login_required
def create_request():
    """
    Student sends a booking request. Leaf price is NOT trusted from the
    client — it's re-derived server-side from the teacher's current level
    and average rating via pricing_service, so a student can't tamper with
    the price by editing the request payload.
    """
    data = request.get_json()
    student_id = get_current_user_id()
    teacher_id = data.get("teacher_id")
    subject = data.get("subject")
    scheduled_time = data.get("scheduled_time")  # expects ISO datetime string, parsed by caller/validators
    duration_minutes = data.get("duration_minutes", 30)

    if not all([teacher_id, subject, scheduled_time]):
        return jsonify({"error": "teacher_id, subject, and scheduled_time are required"}), 400

    teacher = users_collection.find_one({"_id": ObjectId(teacher_id)})
    if not teacher:
        return jsonify({"error": "Teacher not found"}), 404

    leaf_price = get_suggested_price(
        level=teacher.get("level", "beginner"),
        average_rating=teacher.get("average_rating"),
    )

    doc = new_session_doc(
        student_id=student_id,
        teacher_id=teacher_id,
        subject=subject,
        scheduled_time=scheduled_time,
        leaf_price=leaf_price,
        duration_minutes=duration_minutes,
    )
    session_id = insert_session(doc)

    return jsonify({"session_id": str(session_id), "leaf_price": leaf_price}), 201


@booking_bp.route("/<session_id>/accept", methods=["POST"])
@login_required
def accept_request(session_id):
    """
    Teacher accepts a pending request. Holds escrow, then immediately
    sweeps overlapping pending requests for both parties (section 4) —
    the sweep MUST run after status flips to accepted, since the sweep
    query only touches other *pending* sessions and needs this one to
    no longer count as pending itself.
    """
    session = get_session(session_id)
    if not session:
        return jsonify({"error": "Session not found"}), 404

    if str(session["teacher_id"]) != str(get_current_user_id()):
        return jsonify({"error": "Not authorized to accept this request"}), 403

    if session["status"] != "pending":
        return jsonify({"error": f"Cannot accept a session with status '{session['status']}'"}), 409

    update_session(session_id, {
        "status": STATUS_ACCEPTED,
        "accepted_at": __import__("datetime").datetime.utcnow(),
    })

    try:
        hold_leaves(session_id, session["student_id"], session["leaf_price"])
    except InsufficientLeavesError:
        # Roll the accept back — the student can no longer afford it
        # (e.g. their balance changed since the request was made).
        update_session(session_id, {"status": "pending", "accepted_at": None})
        return jsonify({"error": "Student has insufficient Leaves; accept rolled back"}), 409

    updated_session = get_session(session_id)  # re-fetch for the accurate accepted status
    auto_cancelled = sweep_overlapping_requests(updated_session)

    return jsonify({
        "session_id": str(session_id),
        "status": "accepted",
        "auto_cancelled": [str(sid) for sid in auto_cancelled],
    }), 200


@booking_bp.route("/<session_id>/decline", methods=["POST"])
@login_required
def decline_request(session_id):
    """
    Teacher declines. No Leaf movement — nothing was ever held for a
    pending request, so this is just a status flip.
    """
    session = get_session(session_id)
    if not session:
        return jsonify({"error": "Session not found"}), 404

    if str(session["teacher_id"]) != str(get_current_user_id()):
        return jsonify({"error": "Not authorized to decline this request"}), 403

    if session["status"] != "pending":
        return jsonify({"error": f"Cannot decline a session with status '{session['status']}'"}), 409

    update_session(session_id, {"status": STATUS_CANCELLED})

    return jsonify({"session_id": str(session_id), "status": "cancelled"}), 200