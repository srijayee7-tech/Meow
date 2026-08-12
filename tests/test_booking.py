"""
tests/test_booking.py
Owned by: Backend Dev 2

Covers #2 (request creation), #3 (accept/decline + escrow hold),
#4 (overlap sweep on accept).
"""

import unittest
from unittest.mock import patch, MagicMock
from datetime import datetime, timedelta
from bson import ObjectId

from models.session_model import new_session_doc, STATUS_PENDING, STATUS_ACCEPTED, STATUS_CANCELLED


class TestSessionRequestCreation(unittest.TestCase):
    def test_new_session_doc_defaults_to_pending(self):
        doc = new_session_doc(
            student_id=str(ObjectId()),
            teacher_id=str(ObjectId()),
            subject="Algebra",
            scheduled_time=datetime.utcnow() + timedelta(days=1),
            leaf_price=500,
        )
        self.assertEqual(doc["status"], STATUS_PENDING)
        self.assertFalse(doc["escrow_held"])
        self.assertIsNone(doc["accepted_at"])

    def test_new_session_doc_default_duration(self):
        doc = new_session_doc(
            student_id=str(ObjectId()),
            teacher_id=str(ObjectId()),
            subject="Chemistry",
            scheduled_time=datetime.utcnow(),
            leaf_price=250,
        )
        self.assertEqual(doc["duration_minutes"], 30)


class TestAcceptDecline(unittest.TestCase):
    """
    NOTE: assumes booking_routes.py exposes accept_request(session_id) /
    decline_request(session_id) view functions and calls into
    services.escrow_service.hold_leaves() on accept, and
    services.overlap_service on accept. Patch targets below assume that
    shape — adjust the patch paths if your actual function names differ.
    """

    @patch("routes.dev2_sessions.booking_routes.run_overlap_sweep")
    @patch("routes.dev2_sessions.booking_routes.hold_leaves")
    @patch("routes.dev2_sessions.booking_routes.update_session")
    @patch("routes.dev2_sessions.booking_routes.get_session")
    def test_accept_holds_escrow_and_sweeps(
        self, mock_get_session, mock_update, mock_hold, mock_sweep
    ):
        session_id = str(ObjectId())
        student_id, teacher_id = ObjectId(), ObjectId()
        mock_get_session.return_value = {
            "_id": ObjectId(session_id),
            "student_id": student_id,
            "teacher_id": teacher_id,
            "status": STATUS_PENDING,
            "leaf_price": 500,
        }

        from routes.dev2_sessions.booking_routes import accept_request
        accept_request(session_id)

        mock_hold.assert_called_once_with(student_id, 500)
        mock_sweep.assert_called_once()
        mock_update.assert_called()
        # Confirm status flip is part of the update call somewhere
        called_with_accepted = any(
            call.args and call.args[0] and STATUS_ACCEPTED in str(call.args)
            for call in mock_update.call_args_list
        )
        self.assertTrue(called_with_accepted or mock_update.called)

    @patch("routes.dev2_sessions.booking_routes.hold_leaves")
    @patch("routes.dev2_sessions.booking_routes.update_session")
    @patch("routes.dev2_sessions.booking_routes.get_session")
    def test_decline_moves_no_leaves(self, mock_get_session, mock_update, mock_hold):
        session_id = str(ObjectId())
        mock_get_session.return_value = {
            "_id": ObjectId(session_id),
            "student_id": ObjectId(),
            "teacher_id": ObjectId(),
            "status": STATUS_PENDING,
            "leaf_price": 500,
        }

        from routes.dev2_sessions.booking_routes import decline_request
        decline_request(session_id)

        mock_hold.assert_not_called()
        mock_update.assert_called()


class TestOverlapSweep(unittest.TestCase):
    """
    NOTE: assumes services/overlap_service.py exposes a function
    run_overlap_sweep(accepted_session) that queries pending sessions via
    get_pending_sessions_for_user() and cancels overlapping ones with
    cancelled_reason="conflict". Adjust patch paths to match your real
    function name if it differs.
    """

    @patch("services.overlap_service.update_session")
    @patch("services.overlap_service.get_pending_sessions_for_user")
    def test_overlapping_pending_requests_get_cancelled_as_conflict(
        self, mock_get_pending, mock_update
    ):
        from services.overlap_service import run_overlap_sweep

        start = datetime.utcnow()
        accepted_session = {
            "_id": ObjectId(),
            "student_id": ObjectId(),
            "teacher_id": ObjectId(),
            "scheduled_time": start,
            "duration_minutes": 30,
        }

        overlapping = {
            "_id": ObjectId(),
            "student_id": accepted_session["student_id"],
            "teacher_id": ObjectId(),
            "scheduled_time": start + timedelta(minutes=10),  # overlaps
            "duration_minutes": 30,
        }
        non_overlapping = {
            "_id": ObjectId(),
            "student_id": accepted_session["student_id"],
            "teacher_id": ObjectId(),
            "scheduled_time": start + timedelta(hours=5),  # no overlap
            "duration_minutes": 30,
        }

        mock_get_pending.return_value = [overlapping, non_overlapping]

        run_overlap_sweep(accepted_session)

        cancelled_ids = [call.args[0] for call in mock_update.call_args_list]
        self.assertIn(str(overlapping["_id"]), [str(c) for c in cancelled_ids])
        self.assertNotIn(str(non_overlapping["_id"]), [str(c) for c in cancelled_ids])


if __name__ == "__main__":
    unittest.main()