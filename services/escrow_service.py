"""
services/escrow_service.py
Owned by: Backend Dev 2

Low-level Leaf movement between a user's leaf_balance and escrow.
This file does NOT decide who gets paid — that's resolution_service.py.
It only knows how to move Leaves and record that a session's escrow
state changed. Keeping "movement" and "who wins" separate means the
resolution function can be swapped/extended without touching money logic.

Field names (leaf_balance, lifetime_leaves_earned) live on the user
document, which Dev 1 owns — confirmed per the handoff doc's key
handoff point. Adjust the collection/import below to match Dev 1's
actual user_model.py once confirmed.
"""

from bson import ObjectId
from extensions import mongo  # match your extensions.py client var name

from models.session_model import update_session

users_collection = mongo.users  # adjust if Dev 1's collection is named differently


class InsufficientLeavesError(Exception):
    """Raised when a student doesn't have enough Leaves to hold escrow."""
    pass


def hold_leaves(session_id, student_id, leaf_price):
    """
    Move Leaves from student's leaf_balance into escrow on accept (section 3).
    Uses a conditional update ($gte check in the filter) so this is atomic —
    no separate "read balance, check, then write" race window between two
    requests hitting this at once.
    """
    result = users_collection.update_one(
        {"_id": ObjectId(student_id), "leaf_balance": {"$gte": leaf_price}},
        {"$inc": {"leaf_balance": -leaf_price}},
    )

    if result.modified_count == 0:
        raise InsufficientLeavesError(
            f"Student {student_id} has insufficient Leaves for {leaf_price}"
        )

    update_session(session_id, {"escrow_held": True})


def release_leaves(session_id, teacher_id, leaf_price):
    """
    Move escrowed Leaves to the teacher on successful completion or a
    fault ruling in the teacher's favor (section 11).
    Also bumps lifetime_leaves_earned — used for level-band placement
    in pricing_service.py.
    """
    users_collection.update_one(
        {"_id": ObjectId(teacher_id)},
        {
            "$inc": {
                "leaf_balance": leaf_price,
                "lifetime_leaves_earned": leaf_price,
            }
        },
    )
    update_session(session_id, {"escrow_released": True})


def refund_leaves(session_id, student_id, leaf_price):
    """
    Return escrowed Leaves to the student — teacher-fault cancellations,
    declines before escrow was ever held don't call this (nothing to
    refund), only cases where escrow_held was True.
    """
    users_collection.update_one(
        {"_id": ObjectId(student_id)},
        {"$inc": {"leaf_balance": leaf_price}},
    )
    update_session(session_id, {"escrow_released": True})