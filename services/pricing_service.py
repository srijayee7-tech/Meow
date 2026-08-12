"""
services/pricing_service.py
Owned by: Backend Dev 2

Suggested price formula (handoff doc section 14).

    suggested_price = band_minimum + (average_rating - 3) * multiplier

...clamped within the teacher's level band. No ratings yet -> band default.
"""

# ---------------------------------------------------------------------------
# Level bands — (minimum, maximum, default-when-unrated)
# Single source of truth: ranking_service.py (Dev 1) decides WHICH band a
# teacher is in based on rating/session count; this file only prices WITHIN
# a band it's told about. Don't duplicate the level-assignment logic here.
# ---------------------------------------------------------------------------
PRICE_BANDS = {
    "beginner": {"min": 250, "max": 400, "default": 250},
    "moderate": {"min": 500, "max": 750, "default": 500},
    "pro": {"min": 850, "max": 1200, "default": 850},
}

# How many Leaves one full rating-point above 3 stars adds to the price.
# Tunable in one place — change this and every band's spread adjusts
# proportionally rather than needing per-band tuning.
RATING_MULTIPLIER = 50


def get_suggested_price(level, average_rating=None):
    """
    level: "beginner" | "moderate" | "pro" — as assigned by ranking_service.py
    average_rating: teacher's current average (1-5), or None if unrated yet

    Returns an int, always within [band.min, band.max] for the given level.
    """
    if level not in PRICE_BANDS:
        raise ValueError(f"Unknown level: {level}")

    band = PRICE_BANDS[level]

    if average_rating is None:
        return band["default"]

    raw_price = band["min"] + (average_rating - 3) * RATING_MULTIPLIER
    return max(band["min"], min(band["max"], round(raw_price)))