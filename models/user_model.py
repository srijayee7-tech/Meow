"""
models/user_model.py
Owned by: Backend Dev 1

Schema + data-access helpers for the `users` collection.
No ORM — MongoDB documents are plain dicts, validated at the route layer
(see utils/validators.py, shared).

Field names here are load-bearing for Dev 2's code — escrow_service.py,
pricing_service.py, and rating_routes.py already read/write these exact
names. Don't rename without updating those files too.
"""

from datetime import datetime
from bson import ObjectId
from extensions import mongo

users_collection = mongo.users

# ---------------------------------------------------------------------------
# Level constants — import these everywhere, never hardcode strings.
# Matches the bands pricing_service.py already expects.
# ---------------------------------------------------------------------------
LEVEL_BEGINNER = "beginner"
LEVEL_MODERATE = "moderate"
LEVEL_PRO = "pro"

STARTING_LEAF_BALANCE = 500


def new_user_doc(google_id, username, university="", preferred_language="",
                  description=""):
    """
    Build a new user document. Pure builder — caller inserts.
    Called on first login from auth_routes.py.
    """
    return {
        "google_id": google_id,
        "username": username,
        "university": university,
        "preferred_language": preferred_language,
        "level": LEVEL_BEGINNER,
        "description": description,

        "leaf_balance": STARTING_LEAF_BALANCE,
        "lifetime_leaves_earned": 0,
        "golden_leaf_count": 0,
        "sessions_completed": 0,
        "average_rating": None,

        "preferred_time_slots": [],
        "last_active": datetime.utcnow(),
        "favorites": [],
    }


def insert_user(doc):
    result = users_collection.insert_one(doc)
    return result.inserted_id


def get_user(user_id):
    return users_collection.find_one({"_id": ObjectId(user_id)})


def get_user_by_google_id(google_id):
    """
    Used by auth_routes.py on every login attempt — if this returns None,
    it's a first-time login and a new user doc needs to be created.
    """
    return users_collection.find_one({"google_id": google_id})


def update_user(user_id, update_fields):
    users_collection.update_one(
        {"_id": ObjectId(user_id)},
        {"$set": update_fields}
    )


def touch_last_active(user_id):
    """
    Bumps last_active to now — call this on login and on any authenticated
    request if you want a real "online/offline" signal for discovery.js.
    """
    users_collection.update_one(
        {"_id": ObjectId(user_id)},
        {"$set": {"last_active": datetime.utcnow()}}
    )


def add_favorite(user_id, favorite_teacher_id):
    """
    $addToSet avoids duplicate favorites without a separate existence check.
    """
    users_collection.update_one(
        {"_id": ObjectId(user_id)},
        {"$addToSet": {"favorites": ObjectId(favorite_teacher_id)}}
    )


def remove_favorite(user_id, favorite_teacher_id):
    users_collection.update_one(
        {"_id": ObjectId(user_id)},
        {"$pull": {"favorites": ObjectId(favorite_teacher_id)}}
    )


def get_favorites(user_id):
    """
    Returns the favorited teachers' full user docs, not just their IDs —
    favorites_routes.py's list endpoint needs the actual profile data to
    render favorites.html.
    """
    user = get_user(user_id)
    if not user or not user.get("favorites"):
        return []
    return list(users_collection.find({"_id": {"$in": user["favorites"]}}))


def search_teachers(query_filter=None, limit=20):
    """
    Base query for discovery_routes.py — filters on whatever fields the
    search/filter UI passes in (e.g. level, preferred_language). Sorting
    by ranking_score happens in discovery_routes.py after fetching, since
    that's a computed value, not a stored field.
    """
    query_filter = query_filter or {}
    return list(users_collection.find(query_filter).limit(limit))