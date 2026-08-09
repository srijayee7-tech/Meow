"""
users collection — shared schema, agree on field names as a team before building.

{
    "_id": ObjectId,
    "google_id": str,
    "username": str,
    "university": str,
    "preferred_language": str,
    "level": "beginner" | "moderate" | "pro",
    "description": str,
    "leaf_balance": int,              # current spendable, starts at 500
    "lifetime_leaves_earned": int,    # only increases, drives Knowledge Tree stage
    "golden_leaf_count": int,         # 5 consecutive 5-star sessions
    "sessions_completed": int,
    "average_rating": float,
    "preferred_time_slots": list,
    "last_active": datetime,          # online/offline status
    "favorites": list                 # list of user_ids
}
"""
