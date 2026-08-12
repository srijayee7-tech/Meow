"""
models/report_model.py
Owned by: Backend Dev 2

Schema + insert helper for the `reports` collection.
No moderation UI for MVP (per handoff doc section 13) — so this file stays
deliberately thin: just get reports into a queryable collection.
"""

from datetime import datetime
from bson import ObjectId
from extensions import mongo  # match your extensions.py client var name

reports_collection = mongo.reports


# ---------------------------------------------------------------------------
# Reason categories — keep this list in sync with report_modal.html on the
# frontend (Dev 1/Frontend owns the UI, but the category strings need to
# match exactly or the dropdown value won't mean anything server-side).
# ---------------------------------------------------------------------------
REASON_NO_SHOW = "no_show"
REASON_INAPPROPRIATE_BEHAVIOR = "inappropriate_behavior"
REASON_POOR_QUALITY = "poor_quality"
REASON_HARASSMENT = "harassment"
REASON_OTHER = "other"

VALID_REASONS = {
    REASON_NO_SHOW,
    REASON_INAPPROPRIATE_BEHAVIOR,
    REASON_POOR_QUALITY,
    REASON_HARASSMENT,
    REASON_OTHER,
}


def new_report_doc(session_id, reporter_id, reported_id, reason, details=None):
    """
    Build a new report document. Pure builder — caller inserts.
    Raises if reason isn't one of the known categories, so junk data can't
    slip in before there's a moderation UI to catch it.
    """
    if reason not in VALID_REASONS:
        raise ValueError(f"Unknown report reason: {reason}")

    return {
        "session_id": ObjectId(session_id),
        "reporter_id": ObjectId(reporter_id),
        "reported_id": ObjectId(reported_id),
        "reason": reason,
        "details": details,          # optional free-text, nullable
        "created_at": datetime.utcnow(),
        "status": "open",            # placeholder for future moderation flow
    }


def insert_report(doc):
    result = reports_collection.insert_one(doc)
    return result.inserted_id


def get_reports_for_user(reported_id):
    """
    All reports filed against a given user, newest first.
    No caller in the MVP route set yet — added ahead of time since it's the
    obvious first query a future moderation view will need, and it's a
    one-liner now vs. digging through raw collection access later.
    """
    return list(
        reports_collection.find({"reported_id": ObjectId(reported_id)})
        .sort("created_at", -1)
    )