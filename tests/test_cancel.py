"""
tests/test_cancel.py
Owned by: Backend Dev 2

Covers #5a (cancel pending, no escrow) and #5b (cancel accepted session,
routed through the centralized resolution function).
"""

import unittest
from unittest.mock import patch
from bson import ObjectId

from models.session_model import STATUS_PENDING, STATUS_ACCEPTED, CANCEL_REASON_WITHDRAWN


class TestCancelPendingRequest(unittest.TestCase):
    @patch("routes.dev2_sessions.cancel_routes.update_session")
    @patch("routes.dev2_sessions.cancel_routes.get_session")
    @patch("routes.dev2_sessions.cancel_routes.get_current_user_id")
    def test_student_can_withdraw_own_pending_request(
        self, mock_user_id, mock_get_session, mock_update
    ):
        student_id = ObjectId()
        session_id = str(ObjectId())
        mock_user_id.return_value = student_id
        mock_get_session.return_value = {
            "_id": ObjectId(session_id),
            "student_id": student_id,
            "teacher_id": ObjectId(),
            "status": STATUS_PENDING,
        }

        from routes.dev2_sessions.cancel_routes import cancel_pending_request
        with_app_context_stub(lambda: cancel_pending_request(session_id))

        args, kwargs = mock_update.call_args
        update_fields = args[1] if len(args) > 1 else kwargs.get("update_fields")
        self.assertEqual(update_fields["cancelled_reason"], CANCEL_REASON_WITHDRAWN)
        self.assertEqual(update_fields["cancelled_by"], "student")

    @patch("routes.dev2_sessions.cancel_routes.update_session")
    @patch("routes.dev2_sessions.cancel_routes.get_session")
    @patch("routes.dev2_sessions.cancel_routes.get_current_user_id")
    def test_cannot_withdraw_already_accepted_session(
        self, mock_user_id, mock_get_session, mock_update
    ):
        student_id = ObjectId()
        session_id = str(ObjectId())
        mock_user_id.return_value = student_id
        mock_get_session.return_value = {
            "_id": ObjectId(session_id),
            "student_id": student_id,
            "teacher_id": ObjectId(),
            "status": STATUS_ACCEPTED,  # already accepted — wrong endpoint
        }

        from routes.dev2_sessions.cancel_routes import cancel_pending_request
        response, status_code = with_app_context_stub(
            lambda: cancel_pending_request(session_id)
        )

        self.assertEqual(status_code, 400)
        mock_update.assert_not_called()

    @patch("routes.dev2_sessions.cancel_routes.get_session")
    @patch("routes.dev2_sessions.cancel_routes.get_current_user_id")
    def test_unauthorized_user_cannot_cancel(self, mock_user_id, mock_get_session):
        mock_user_id.return_value = ObjectId()  # some other random user
        session_id = str(ObjectId())
        mock_get_session.return_value = {
            "_id": ObjectId(session_id),
            "student_id": ObjectId(),
            "teacher_id": ObjectId(),
            "status": STATUS_PENDING,
        }

        from routes.dev2_sessions.cancel_routes import cancel_pending_request
        response, status_code = with_app_context_stub(
            lambda: cancel_pending_request(session_id)
        )

        self.assertEqual(status_code, 403)


class TestCancelAcceptedSession(unittest.TestCase):
    """
    #5b — must go through resolution_service.resolve_session(), NOT a
    separate payout path. This is the key regression test: if someone
    later "simplifies" resolution_routes.py by hand-rolling escrow calls
    instead of calling resolve_session(), this test should fail.
    """

    @patch("routes.dev2_sessions.resolution_routes.resolve_session")
    @patch("routes.dev2_sessions.resolution_routes.get_session")
    @patch("routes.dev2_sessions.resolution_routes.get_current_user_id")
    def test_student_cancel_accepted_session_calls_centralized_resolution(
        self, mock_user_id, mock_get_session, mock_resolve
    ):
        student_id = ObjectId()
        session_id = str(ObjectId())
        mock_user_id.return_value = student_id
        mock_get_session.return_value = {
            "_id": ObjectId(session_id),
            "student_id": student_id,
            "teacher_id": ObjectId(),
            "status": STATUS_ACCEPTED,
        }
        mock_resolve.return_value = {"at_fault": "student", "payout": "teacher_full"}

        from routes.dev2_sessions.resolution_routes import cancel_accepted_session
        with_app_context_stub(lambda: cancel_accepted_session(session_id))

        mock_resolve.assert_called_once_with(
            session_id=session_id,
            at_fault="student",
            reason="cancelled_before_start",
            before_start=True,
        )

    @patch("routes.dev2_sessions.resolution_routes.resolve_session")
    @patch("routes.dev2_sessions.resolution_routes.get_session")
    @patch("routes.dev2_sessions.resolution_routes.get_current_user_id")
    def test_teacher_cancel_marks_teacher_at_fault(
        self, mock_user_id, mock_get_session, mock_resolve
    ):
        teacher_id = ObjectId()
        session_id = str(ObjectId())
        mock_user_id.return_value = teacher_id
        mock_get_session.return_value = {
            "_id": ObjectId(session_id),
            "student_id": ObjectId(),
            "teacher_id": teacher_id,
            "status": STATUS_ACCEPTED,
        }
        mock_resolve.return_value = {"at_fault": "teacher", "payout": "student_full"}

        from routes.dev2_sessions.resolution_routes import cancel_accepted_session
        with_app_context_stub(lambda: cancel_accepted_session(session_id))

        _, kwargs = mock_resolve.call_args
        self.assertEqual(kwargs["at_fault"], "teacher")


def with_app_context_stub(fn):
    """
    Minimal helper so these route functions (which call jsonify()) can run
    outside a real Flask test client. If your team already has a `client`
    fixture / conftest.py, prefer that over this and delete this helper —
    it's here only so these tests are runnable standalone.
    """
    from flask import Flask
    app = Flask(__name__)
    with app.test_request_context():
        return fn()


if __name__ == "__main__":
    unittest.main()