import math

def ranking_score(average_rating: float, sessions_completed: int) -> float:
    """score = average_rating * log(1 + sessions_completed)"""
    return average_rating * math.log(1 + sessions_completed)
