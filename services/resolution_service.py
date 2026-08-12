"""
services/resolution_service.py
Owned by: Backend Dev 2

The ONE centralized fault-based resolution function (handoff doc section 11).
Every exit path — cancel-before-start (5b), mid-session bail, and idle
timeout — calls this instead of duplicating payout logic per-route.

This file decides WHO gets paid. escrow_service.py handles HOW the Leaves
actually move. Keeping that split means a future rule change (e.g. partial
refunds) only touches this file, not the money-movement primitives.
"""

from datetime import datetime

from models.session_model import (
    update_session,
    STATUS_CANCELLED,
    STATUS_COMPLETED,
    CANCEL_REASON_STUDENT,
    CANCEL_REASON_TEACHER,
    CANCEL_REASON_BAIL,
)
from services.escrow_service import release_leaves, refund_leaves


# ---------------------------------------------------------------------------
# Fault constants — the only three inputs this function's decision depends on.
# ---------------------------------------------------------------------------
FAULT_STUDENT = "student"      # student bailed/cancelled without agreement
FAULT_TEACHER = "teacher"      # teacher bailed/cancelled without agreement
FAULT_MUTUAL = "mutual"        # both agreed to end (includes idle timeout default)


def resolve_session(session, fault, cancelled_before_start=False):
    """
    session: full session doc (needs _id, student_id, teacher_id, leaf_price,
             escrow_held)
    fault: one of FAULT_STUDENT / FAULT_TEACHER / FAULT_MUTUAL
    cancelled_before_start: True when called from the 5b cancel-accepted-
        session path, so the resulting status/reason reflects "cancelled"
        rather than "completed" — same money logic, different record-keeping.

    Rule (section 11), all three fault types reduce to two outcomes:
      - student fault  -> teacher gets full payment
      - teacher fault  -> student gets full refund
      - mutual         -> teacher gets full payment (session was delivered)
    """
    session_id = session["_id"]
    leaf_price = session["leaf_price"]

    if not session.get("escrow_held"):
        # Nothing was ever held (e.g. declined before accept) — this
        # function shouldn't be reached in that case, but guard anyway
        # rather than silently no-op on a money decision.
        raise ValueError(
            f"resolve_session called on session {session_id} with no escrow held"
        )

    if fault == FAULT_STUDENT:
        release_leaves(session_id, session["teacher_id"], leaf_price)
        cancelled_by = "student"
        cancelled_reason = CANCEL_REASON_STUDENT if cancelled_before_start else CANCEL_REASON_BAIL

    elif fault == FAULT_TEACHER:
        refund_leaves(session_id, session["student_id"], leaf_price)
        cancelled_by = "teacher"
        cancelled_reason = CANCEL_REASON_TEACHER if cancelled_before_start else CANCEL_REASON_BAIL

    elif fault == FAULT_MUTUAL:
        release_leaves(session_id, session["teacher_id"], leaf_price)
        cancelled_by = None
        cancelled_reason = None  # this path completes rather than cancels

    else:
        raise ValueError(f"Unknown fault type: {fault}")

    now = datetime.utcnow()

    if fault == FAULT_MUTUAL and not cancelled_before_start:
        # Both confirmed end, or idle timeout defaulted to mutual —
        # this is a real completed session, not a cancellation.
        update_session(session_id, {
            "status": STATUS_COMPLETED,
            "completed_at": now,
        })
    else:
        update_session(session_id, {
            "status": STATUS_CANCELLED,
            "cancelled_at": now,
            "cancelled_by": cancelled_by,
            "cancelled_reason": cancelled_reason,
        })

    return {
        "session_id": session_id,
        "fault": fault,
        "paid_to": "teacher" if fault in (FAULT_STUDENT, FAULT_MUTUAL) else "student",
    }