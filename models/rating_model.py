"""
models/rating_model.py
Owned by: Backend Dev 2

Schema + data-access helpers for the `ratings` collection.
Also the home for the "last 5 ratings" lookup that rating_routes.py needs
for the Golden Leaf streak check (section 12) — the streak logic itself
lives in the route/service layer, this file just answers the query.
"""

from datetime import datetime
from bson import ObjectId
from extensions import mongo  # match your extensions.py client var name

ratings_collection = mongo.ratings


def new_rating_doc(session_id, rater_id, ratee_id, rating_value, comment=None):
    """
    Build a new rating document. Pure builder — caller inserts.
    rater_id is always the student (only students rate teachers per the
    handoff doc); kept as rater/ratee naming in case that changes later.
    """
    if not 1 <= rating_value <= 5:
        raise ValueError("rating_value must be between 1 and 5")

    return {
        "session_id": ObjectId(session_id),
        "rater_id": ObjectId(rater_id),
        "ratee_id": ObjectId(ratee_id),
        "rating_value": rating_value,
        "comment": comment,
        "created_at": datetime.utcnow(),
    }


def insert_rating(doc):
    result = ratings_collection.insert_one(doc)
    return result.inserted_id


def has_rating_for_session(session_id, rater_id):
    """
    Guards against double-rating the same session. Also useful for the
    24h auto-release fallback — if this is False past the deadline,
    release escrow without a rating.
    """
    return ratings_collection.find_one({
        "session_id": ObjectId(session_id),
        "rater_id": ObjectId(rater_id),
    }) is not None


def get_last_n_ratings(teacher_id, n=5):
    """
    Most recent n ratings for a teacher, newest first.
    rating_routes.py checks: are all n of these 5-star? -> Golden Leaf.
    Returns fewer than n if the teacher doesn't have enough ratings yet —
    caller should treat "fewer than n" as "streak not yet possible".
    """
    cursor = ratings_collection.find(
        {"ratee_id": ObjectId(teacher_id)}
    ).sort("created_at", -1).limit(n)
    return list(cursor)


def get_average_rating(teacher_id):
    """
    Aggregate average across all of a teacher's ratings.
    Used to update the cached average on the user document
    (Dev 1's field — you write to it, they own the schema).
    Returns None if the teacher has no ratings yet.
    """
    pipeline = [
        {"$match": {"ratee_id": ObjectId(teacher_id)}},
        {"$group": {"_id": "$ratee_id", "avg": {"$avg": "$rating_value"}}},
    ]
    result = list(ratings_collection.aggregate(pipeline))
    return result[0]["avg"] if result else None