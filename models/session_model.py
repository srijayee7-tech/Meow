"""
models/session_model.py
Owned by: Backend Dev 2

Schema + data-access helpers for the `sessions` collection.
No ORM — MongoDB documents are plain dicts, validated at the route layer
(see utils/validators.py, shared).
"""

from datetime import datetime
from bson import ObjectId
from extensions import mongo  # adjust to match your extensions.py client var name

sessions_collection = mongo.sessions


# ---------------------------------------------------------------------------
# Status / reason constants — import these everywhere, never hardcode strings.
# ---------------------------------------------------------------------------
STATUS_PENDING = "pending"
STATUS_ACCEPTED = "accepted"
STATUS_ACTIVE = "active"
STATUS_COMPLETED = "completed"
STATUS_CANCELLED = "cancelled"

CANCEL_REASON_CONFLICT = "conflict"        # auto-cancelled by overlap sweep
CANCEL_REASON_WITHDRAWN = "withdrawn"      # pending request cancelled pre-accept
CANCEL_REASON_STUDENT = "student-initiated"
CANCEL_REASON_TEACHER = "teacher-initiated"
CANCEL_REASON_BAIL = "bail"                # mid-session bail

DEFAULT_DURATION_MINUTES = 30


def new_session_doc(student_id, teacher_id, subject, scheduled_time, leaf_price,
                     duration_minutes=DEFAULT_DURATION_MINUTES):
    """
    Build a new session document (status: pending).
    Pure builder — does NOT insert. Caller (booking_routes.py) calls
    insert_session() so DB writes stay in the route layer.
    """
    now = datetime.utcnow()
    return {
        "student_id": ObjectId(student_id),
        "teacher_id": ObjectId(teacher_id),
        "subject": subject,
        "scheduled_time": scheduled_time,        # datetime — start of slot
        "duration_minutes": duration_minutes,
        "leaf_price": leaf_price,
        "status": STATUS_PENDING,

        "created_at": now,
        "accepted_at": None,
        "started_at": None,
        "completed_at": None,
        "cancelled_at": None,

        "cancelled_by": None,          # "student" | "teacher" | None
        "cancelled_reason": None,      # one of CANCEL_REASON_*

        # start_timestamp is the server-side source of truth, recomputed
        # each request since Vercel hosting is stateless (section 7).
        "start_timestamp": None,
        "effective_end_time": None,    # bumped forward on extension accept
        "student_confirmed_end": False,
        "teacher_confirmed_end": False,

        "escrow_held": False,
        "escrow_released": False,
    }


def insert_session(doc):
    result = sessions_collection.insert_one(doc)
    return result.inserted_id


def get_session(session_id):
    return sessions_collection.find_one({"_id": ObjectId(session_id)})


def update_session(session_id, update_fields):
    sessions_collection.update_one(
        {"_id": ObjectId(session_id)},
        {"$set": update_fields}
    )


def get_pending_sessions_for_user(user_id, role_field):
    """
    role_field: "student_id" or "teacher_id".
    Used by overlap_service to find the *other* pending requests to sweep
    when one request gets accepted.
    """
    return list(sessions_collection.find({
        role_field: ObjectId(user_id),
        "status": STATUS_PENDING
    }))


def get_sessions_by_status(user_id, statuses, role=None):
    """
    Powers "My Sessions" (section 6): Requests / Upcoming / History.
    role=None matches either side — used for History, where a user might
    show up as either student or teacher.
    """
    query = {"status": {"$in": statuses}}
    if role == "student":
        query["student_id"] = ObjectId(user_id)
    elif role == "teacher":
        query["teacher_id"] = ObjectId(user_id)
    else:
        query["$or"] = [
            {"student_id": ObjectId(user_id)},
            {"teacher_id": ObjectId(user_id)},
        ]
    return list(sessions_collection.find(query).sort("scheduled_time", -1))