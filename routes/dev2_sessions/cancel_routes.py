"""
routes/dev2_sessions/cancel_routes.py
Owned by: Backend Dev 2

Handles #5a only: cancelling a PENDING request (pre-acceptance).
No escrow involved — nothing was held yet.
Cancelling an ACCEPTED session (#5b) lives in resolution_routes.py,
since that path needs the fault-based resolution function.
"""

from flask import Blueprint, request, jsonify
from bson import ObjectId

from models.session_model import (
    get_session, update_session,
    STATUS_PENDING, STATUS_CANCELLED,
    CANCEL_REASON_WITHDRAWN,
)
from utils.auth_helpers import login_required, get_current_user_id

cancel_bp = Blueprint("cancel_bp", __name__)


@cancel_bp.route("/<session_id>/cancel-request", methods=["POST"])
@login_required
def cancel_pending_request(session_id):
    user_id = get_current_user_id()
    session = get_session(session_id)

    if not session:
        return jsonify({"error": "Session not found"}), 404

    if session["status"] != STATUS_PENDING:
        return jsonify({
            "error": "Only pending requests can be withdrawn this way. "
                     "Accepted sessions must be cancelled via the resolution endpoint."
        }), 400

    is_student = str(session["student_id"]) == str(user_id)
    is_teacher = str(session["teacher_id"]) == str(user_id)

    if not (is_student or is_teacher):
        return jsonify({"error": "Not authorized to cancel this request"}), 403

    update_session(session_id, {
        "status": STATUS_CANCELLED,
        "cancelled_by": "student" if is_student else "teacher",
        "cancelled_reason": CANCEL_REASON_WITHDRAWN,
        "cancelled_at": __import__("datetime").datetime.utcnow(),
    })

    return jsonify({"message": "Request withdrawn", "session_id": str(session_id)}), 200