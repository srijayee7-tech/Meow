"""
routes/dev2_sessions/resolution_routes.py
Owned by: Backend Dev 2

Handles #5b (cancel an ACCEPTED/upcoming session before it starts) and
#10 (idle/unresponsive timeout). Both call the single centralized
resolution_service.resolve_session() function — no duplicated payout logic.
"""

from flask import Blueprint, request, jsonify
from datetime import datetime, timedelta

from models.session_model import (
    get_session, update_session,
    STATUS_ACCEPTED, STATUS_ACTIVE,
)
from services.resolution_service import resolve_session
from utils.auth_helpers import login_required, get_current_user_id

resolution_bp = Blueprint("resolution_bp", __name__)

# How long past effective_end_time before we consider a session idle/unresponsive.
IDLE_TIMEOUT_MINUTES = 15


@resolution_bp.route("/<session_id>/cancel", methods=["POST"])
@login_required
def cancel_accepted_session(session_id):
    """#5b — cancel an accepted session before it starts. Fault-based payout."""
    user_id = get_current_user_id()
    session = get_session(session_id)

    if not session:
        return jsonify({"error": "Session not found"}), 404

    if session["status"] != STATUS_ACCEPTED:
        return jsonify({"error": "Only accepted, not-yet-started sessions can be cancelled here"}), 400

    is_student = str(session["student_id"]) == str(user_id)
    is_teacher = str(session["teacher_id"]) == str(user_id)

    if not (is_student or is_teacher):
        return jsonify({"error": "Not authorized to cancel this session"}), 403

    at_fault = "student" if is_student else "teacher"

    result = resolve_session(
        session=session,
        fault=at_fault,
        cancelled_before_start=True,
    )

    return jsonify({"message": "Session cancelled", "resolution": result}), 200


@resolution_bp.route("/<session_id>/bail", methods=["POST"])
@login_required
def bail_mid_session(session_id):
    """Mid-session bail — one party leaves without the other's agreement."""
    user_id = get_current_user_id()
    session = get_session(session_id)

    if not session:
        return jsonify({"error": "Session not found"}), 404

    if session["status"] != STATUS_ACTIVE:
        return jsonify({"error": "Session is not currently active"}), 400

    is_student = str(session["student_id"]) == str(user_id)
    is_teacher = str(session["teacher_id"]) == str(user_id)

    if not (is_student or is_teacher):
        return jsonify({"error": "Not authorized"}), 403

    at_fault = "student" if is_student else "teacher"

    result = resolve_session(
        session=session,
        fault=at_fault,
        cancelled_before_start=False,
    )

    return jsonify({"message": "Session ended", "resolution": result}), 200


@resolution_bp.route("/<session_id>/check-timeout", methods=["POST"])
def check_idle_timeout(session_id):
    """
    #10 — idle/unresponsive timeout.
    Intended to be polled (by the client on the active session page, or a
    scheduled job) rather than run as a persistent server-side timer, since
    Vercel hosting is stateless. If effective_end_time + grace window has
    passed with no mutual-end confirmation, auto-resolve as mutual end.
    """
    session = get_session(session_id)

    if not session:
        return jsonify({"error": "Session not found"}), 404

    if session["status"] != STATUS_ACTIVE:
        return jsonify({"message": "No action needed — session is not active"}), 200

    if session.get("student_confirmed_end") and session.get("teacher_confirmed_end"):
        return jsonify({"message": "Already mutually confirmed, nothing to time out"}), 200

    effective_end = session.get("effective_end_time")
    if not effective_end:
        return jsonify({"error": "Session has no effective_end_time set"}), 400

    grace_deadline = effective_end + timedelta(minutes=IDLE_TIMEOUT_MINUTES)

    if datetime.utcnow() < grace_deadline:
        return jsonify({"message": "Not past the idle timeout window yet"}), 200

    result = resolve_session(
        session=session,
        fault="mutual",  # mutual/no-fault — simplest default per handoff #10
        cancelled_before_start=False,
    )

    return jsonify({"message": "Session auto-resolved on idle timeout", "resolution": result}), 200