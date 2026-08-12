"""
services/overlap_service.py
Owned by: Backend Dev 2

Implements the overlap sweep (handoff doc section 4): the moment a request
is accepted, auto-cancel every *other pending* request — for both the
student and the teacher — whose time slot overlaps the newly accepted one.

Called from booking_routes.py, right after a session flips to "accepted".
"""

from datetime import datetime, timedelta

from models.session_model import (
    get_pending_sessions_for_user,
    update_session,
    STATUS_CANCELLED,
    CANCEL_REASON_CONFLICT,
)


def _times_overlap(start_a, end_a, start_b, end_b):
    """
    Standard interval overlap check. Strict inequalities on purpose:
    a session ending at 3:00 and one starting at 3:00 are back-to-back,
    not overlapping — don't want to falsely flag adjacent slots as conflicts.
    """
    return start_a < end_b and start_b < end_a


def sweep_overlapping_requests(accepted_session):
    """
    accepted_session: the full session doc that was just accepted
    (already has status="accepted" set by the caller before this runs).

    Checks the student's other pending requests AND the teacher's other
    pending requests separately, since they're independent people with
    independent schedules — a conflict on one side doesn't imply one on
    the other.
    """
    accepted_start = accepted_session["scheduled_time"]
    accepted_end = accepted_start + timedelta(
        minutes=accepted_session["duration_minutes"]
    )
    accepted_id = accepted_session["_id"]

    cancelled_ids = []

    for role_field, user_id in (
        ("student_id", accepted_session["student_id"]),
        ("teacher_id", accepted_session["teacher_id"]),
    ):
        pending = get_pending_sessions_for_user(user_id, role_field)

        for other in pending:
            if other["_id"] == accepted_id:
                continue  # don't sweep the session that just got accepted

            other_start = other["scheduled_time"]
            other_end = other_start + timedelta(
                minutes=other["duration_minutes"]
            )

            if _times_overlap(accepted_start, accepted_end, other_start, other_end):
                update_session(other["_id"], {
                    "status": STATUS_CANCELLED,
                    "cancelled_reason": CANCEL_REASON_CONFLICT,
                    "cancelled_at": datetime.utcnow(),
                    # cancelled_by left as None — this isn't either party's
                    # doing, it's an automatic consequence of the accept
                })
                cancelled_ids.append(other["_id"])

    return cancelled_ids