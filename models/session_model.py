"""
sessions collection — owned by Backend Dev 2.

{
    "_id": ObjectId,
    "student_id": ObjectId,
    "teacher_id": ObjectId,
    "subject": str,
    "scheduled_time": datetime,
    "duration_minutes": int,          # default 30
    "leaf_price": int,
    "status": "pending" | "accepted" | "active" | "completed" | "cancelled",
    "cancelled_by": "student" | "teacher" | None,
    "cancelled_reason": "conflict" | "withdrawn" | "bailed" | None,
    "student_confirmed_end": bool,
    "teacher_confirmed_end": bool,
    "created_at": datetime,
    "updated_at": datetime
}
"""
