"""
services/ranking_service.py
Owned by: Backend Dev 1

Rating/session-count scoring formula, and the level-band assignment that
pricing_service.py (Dev 2) depends on but deliberately doesn't duplicate.

Score is used for two things:
  1. Sorting teachers in discovery_routes.py search results
  2. Determining which price band (beginner/moderate/pro) a teacher sits in
"""

import math

from models.user_model import update_user, LEVEL_BEGINNER, LEVEL_MODERATE, LEVEL_PRO

# ---------------------------------------------------------------------------
# Score thresholds for level bands — tunable in one place.
# A brand-new teacher (0 sessions) always scores 0 regardless of rating,
# since log(1 + 0) = 0, so they correctly start at beginner.
# ---------------------------------------------------------------------------
MODERATE_THRESHOLD = 5.0
PRO_THRESHOLD = 12.0


def ranking_score(average_rating: float, sessions_completed: int) -> float:
    """score = average_rating * log(1 + sessions_completed)"""
    if average_rating is None:
        average_rating = 0
    return average_rating * math.log(1 + sessions_completed)


def assign_level(average_rating, sessions_completed):
    """
    Maps a score to a level band. Pure function — caller decides whether
    to persist it.
    """
    score = ranking_score(average_rating, sessions_completed)

    if score >= PRO_THRESHOLD:
        return LEVEL_PRO
    elif score >= MODERATE_THRESHOLD:
        return LEVEL_MODERATE
    else:
        return LEVEL_BEGINNER


def update_user_level(user_id, average_rating, sessions_completed):
    """
    Recomputes and persists the user's level. Call this any time
    average_rating or sessions_completed changes — i.e. after
    rating_routes.py (Dev 2) updates a teacher's average_rating, or
    after a session is marked completed.

    This is the one place level gets written — pricing_service.py only
    ever reads it, never assigns it, per the handoff doc's single-source
    -of-truth split.
    """
    new_level = assign_level(average_rating, sessions_completed)
    update_user(user_id, {"level": new_level})
    return new_level