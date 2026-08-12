"""
routes/dev2_sessions/session_routes.py
Owned by: Backend Dev 2

#6 My Sessions, #7 active timer state, #8 extension flow, #9 mutual end
confirmation. Note: mutual end here just flips status -> completed;
it does NOT release escrow — that happens in rating_routes.py (#12),
except when triggered via idle timeout, which goes through
resolution_service directly (see resolution_routes.py) and is guarded
by the escrow_released flag so it's never released twice.
"""

from flask import Blueprint, request, jsonify
from datetime import datetime, timedelta

from models.session_model import (
    get_session, update_session, get_sessions_by_status,
    STATUS_PENDING, STATUS_ACCEPTED, STATUS_ACTIVE,
    STATUS_COMPLETED, STATUS_CANCELLED,
)
from utils.auth_helpers import login_required, get_current_user_id

session_bp = Blueprint("session_bp", __name__)


# ---------------------------------------------------------------------------
# #6 — My Sessions
# ---------------------------------------------------------------------------
@session_bp.route("/my", methods=["GET"])
@login_required
def my_sessions():
    """
    Query params:
      view = "requests" | "upcoming" | "history"
      role = "student" | "teacher" | omitted (either side, used for history)
    """
    user_id = get_current_user_id()
    view = request.args.get("view", "requests")
    role = request.args.get("role")

    if view == "requests":
        statuses = [STATUS_PENDING]
    elif view == "upcoming":
        statuses = [STATUS_ACCEPTED, STATUS_ACTIVE]
    elif view == "history":
        statuses = [STATUS_COMPLETED, STATUS_CANCELLED]
    else:
        return jsonify({"error": "Invalid view — use requests, upcoming, or history"}), 400

    sessions = get_sessions_by_status(user_id, statuses, role=role)

    out = []
    for s in sessions:
        is_student = str(s["student_id"]) == str(user_id)
        out.append({
            "session_id": str(s["_id"]),
            "subject": s["subject"],
            "scheduled_time": s["scheduled_time"].isoformat() if s.get("scheduled_time") else None,
            "status": s["status"],
            "leaf_price": s["leaf_price"],
            "role": "spent" if is_student else "earned",
            "cancelled_reason": s.get("cancelled_reason"),
        })

    return jsonify({"sessions": out}), 200


# ---------------------------------------------------------------------------
# #7 — Active session timer state (server is source of truth)
# ---------------------------------------------------------------------------
@session_bp.route("/<session_id>/timer", methods=["GET"])
@login_required
def timer_state(session_id):
    session = get_session(session_id)
    if not session:
        return jsonify({"error": "Session not found"}), 404

    if session["status"] != STATUS_ACTIVE:
        return jsonify({"error": "Session is not active"}), 400

    start = session.get("start_timestamp")
    end = session.get("effective_end_time")
    if not start or not end:
        return jsonify({"error": "Session missing timer fields"}), 400

    now = datetime.utcnow()
    remaining_seconds = max(0, int((end - now).total_seconds()))

    return jsonify({
        "start_timestamp": start.isoformat(),
        "effective_end_time": end.isoformat(),
        "remaining_seconds": remaining_seconds,
        "is_over": remaining_seconds == 0,
    }), 200


# ---------------------------------------------------------------------------
# #8 — Extension request flow
# ---------------------------------------------------------------------------
@session_bp.route("/<session_id>/extend/request", methods=["POST"])
@login_required
def request_extension(session_id):
    """Student requests more time. Stored as a pending extension on the doc."""
    user_id = get_current_user_id()
    session = get_session(session_id)

    if not session:
        return jsonify({"error": "Session not found"}), 404
    if session["status"] != STATUS_ACTIVE:
        return jsonify({"error": "Can only request extension on an active session"}), 400
    if str(session["student_id"]) != str(user_id):
        return jsonify({"error": "Only the student can request an extension"}), 403

    minutes = request.json.get("extra_minutes", 15)

    update_session(session_id, {
        "pending_extension_minutes": minutes,
        "pending_extension_status": "pending",
    })

    return jsonify({"message": "Extension requested", "extra_minutes": minutes}), 200


@session_bp.route("/<session_id>/extend/respond", methods=["POST"])
@login_required
def respond_extension(session_id):
    """Teacher accepts/declines the pending extension request."""
    user_id = get_current_user_id()
    session = get_session(session_id)

    if not session:
        return jsonify({"error": "Session not found"}), 404
    if str(session["teacher_id"]) != str(user_id):
        return jsonify({"error": "Only the teacher can respond to an extension"}), 403
    if session.get("pending_extension_status") != "pending":
        return jsonify({"error": "No pending extension to respond to"}), 400

    accept = request.json.get("accept", False)

    if accept:
        minutes = session.get("pending_extension_minutes", 0)
        new_end = session["effective_end_time"] + timedelta(minutes=minutes)
        update_session(session_id, {
            "effective_end_time": new_end,
            "pending_extension_status": "accepted",
        })
        return jsonify({"message": "Extension accepted", "new_end_time": new_end.isoformat()}), 200
    else:
        update_session(session_id, {"pending_extension_status": "declined"})
        return jsonify({"message": "Extension declined"}), 200


# ---------------------------------------------------------------------------
# #9 — Mutual end-session confirmation
# ---------------------------------------------------------------------------
@session_bp.route("/<session_id>/confirm-end", methods=["POST"])
@login_required
def confirm_end(session_id):
    user_id = get_current_user_id()
    session = get_session(session_id)

    if not session:
        return jsonify({"error": "Session not found"}), 404
    if session["status"] != STATUS_ACTIVE:
        return jsonify({"error": "Session is not active"}), 400

    is_student = str(session["student_id"]) == str(user_id)
    is_teacher = str(session["teacher_id"]) == str(user_id)
    if not (is_student or is_teacher):
        return jsonify({"error": "Not authorized"}), 403

    field = "student_confirmed_end" if is_student else "teacher_confirmed_end"
    update_session(session_id, {field: True})

    session = get_session(session_id)  # re-fetch to see the other party's flag
    if session["student_confirmed_end"] and session["teacher_confirmed_end"]:
        update_session(session_id, {
            "status": STATUS_COMPLETED,
            "completed_at": datetime.utcnow(),
        })
        return jsonify({"message": "Both parties confirmed — session completed"}), 200

    return jsonify({"message": "Confirmation recorded, waiting on the other party"}), 200