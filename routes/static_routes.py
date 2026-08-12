"""
routes/static_routes.py
Owned by: Backend Dev 1

Serves Terms of Service / Rulebook content for terms_of_service.html.
No database dependency — content lives here as a constant.
"""

from flask import Blueprint, jsonify

static_bp = Blueprint('static_pages', __name__)

TERMS_OF_SERVICE = {
    "title": "Terms of Service",
    "last_updated": "2026-08-11",
    "sections": [
        {
            "heading": "Leaves Currency",
            "body": "Leaves are a non-monetary in-app currency used to book "
                     "tutoring sessions. Leaves have no cash value and cannot "
                     "be exchanged for real currency."
        },
        {
            "heading": "Session Conduct",
            "body": "Both students and teachers are expected to attend booked "
                     "sessions on time. Repeated no-shows or cancellations may "
                     "affect your account standing."
        },
        {
            "heading": "Escrow and Payouts",
            "body": "Leaves are held in escrow when a session is accepted and "
                     "released to the teacher on completion, subject to the "
                     "fault-based resolution rules for cancellations."
        },
        {
            "heading": "Reporting",
            "body": "Users may report inappropriate behavior, no-shows, or "
                     "poor session quality. Reports are reviewed as part of "
                     "ongoing platform moderation."
        },
    ]
}


@static_bp.route('/terms', methods=['GET'])
def terms_of_service():
    return jsonify(TERMS_OF_SERVICE), 200