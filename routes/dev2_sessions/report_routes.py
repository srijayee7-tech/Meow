"""
routes/dev2_sessions/report_routes.py
Owned by: Backend Dev 2

#13 — Report submission. Tied to a session, no moderation UI for MVP,
just lands in the reports collection for later querying.
"""

from flask import Blueprint, request, jsonify

from models.session_model import get_session
from models.report_model import new_report_doc, insert_report
from utils.auth_helpers import login_required, get_current_user_id

report_bp = Blueprint("report_bp", __name__)


@report_bp.route("/<session_id>/report", methods=["POST"])
@login_required
def submit_report(session_id):
    user_id = get_current_user_id()
    session = get_session(session_id)

    if not session:
        return jsonify({"error": "Session not found"}), 404

    is_student = str(session["student_id"]) == str(user_id)
    is_teacher = str(session["teacher_id"]) == str(user_id)
    if not (is_student or is_teacher):
        return jsonify({"error": "Not authorized to report this session"}), 403

    reported_id = session["teacher_id"] if is_student else session["student_id"]

    reason = request.json.get("reason")
    details = request.json.get("details", "")
    if not reason:
        return jsonify({"error": "reason is required"}), 400

    doc = new_report_doc(session_id, user_id, reported_id, reason, details)
    insert_report(doc)

    return jsonify({"message": "Report submitted"}), 200