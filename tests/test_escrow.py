"""
tests/test_escrow.py
Owned by: Backend Dev 2

Covers hold/release/refund correctness (#3, #11, #12) and the Golden Leaf
consecutive-streak logic (#12).

NOTE: assumes escrow_service.py exposes hold_leaves(student_id, amount),
release_leaves(teacher_id, amount), refund_leaves(student_id, amount),
each doing a $inc on leaf_balance (and an escrow ledger field if you added
one). Adjust field names in the assertions if yours differ.
"""

import unittest
from unittest.mock import patch, MagicMock
from bson import ObjectId


class TestEscrowMovement(unittest.TestCase):
    @patch("services.escrow_service.users_collection")
    def test_hold_leaves_decrements_student_balance(self, mock_users):
        from services.escrow_service import hold_leaves

        student_id = ObjectId()
        hold_leaves(student_id, 500)

        mock_users.update_one.assert_called_once()
        args, kwargs = mock_users.update_one.call_args
        filter_arg, update_arg = args[0], args[1]
        self.assertEqual(filter_arg["_id"], student_id)
        self.assertEqual(update_arg["$inc"]["leaf_balance"], -500)

    @patch("services.escrow_service.users_collection")
    def test_release_leaves_increments_teacher_balance(self, mock_users):
        from services.escrow_service import release_leaves

        teacher_id = ObjectId()
        release_leaves(teacher_id, 500)

        args, kwargs = mock_users.update_one.call_args
        update_arg = args[1]
        self.assertEqual(update_arg["$inc"]["leaf_balance"], 500)

    @patch("services.escrow_service.users_collection")
    def test_refund_leaves_returns_to_student_balance(self, mock_users):
        from services.escrow_service import refund_leaves

        student_id = ObjectId()
        refund_leaves(student_id, 500)

        args, kwargs = mock_users.update_one.call_args
        update_arg = args[1]
        self.assertEqual(update_arg["$inc"]["leaf_balance"], 500)


class TestGoldenLeafStreak(unittest.TestCase):
    """
    Rule: last 5 ratings ALL 5-star -> increment golden_leaf_count.
    Must be a CONSECUTIVE streak of the most recent 5, not "5 five-stars
    total scattered across history."
    """

    @patch("routes.dev2_sessions.rating_routes.users_collection")
    @patch("routes.dev2_sessions.rating_routes.get_last_n_ratings")
    @patch("routes.dev2_sessions.rating_routes.release_leaves")
    @patch("routes.dev2_sessions.rating_routes.insert_rating")
    @patch("routes.dev2_sessions.rating_routes.new_rating_doc")
    @patch("routes.dev2_sessions.rating_routes.update_session")
    @patch("routes.dev2_sessions.rating_routes.get_session")
    @patch("routes.dev2_sessions.rating_routes.get_current_user_id")
    def test_five_consecutive_five_stars_increments_golden_leaf(
        self, mock_user_id, mock_get_session, mock_update_session,
        mock_new_rating_doc, mock_insert_rating, mock_release,
        mock_last_n, mock_users
    ):
        from routes.dev2_sessions.rating_routes import submit_rating

        student_id = ObjectId()
        teacher_id = ObjectId()
        session_id = str(ObjectId())

        mock_user_id.return_value = student_id
        mock_get_session.return_value = {
            "_id": ObjectId(session_id),
            "student_id": student_id,
            "teacher_id": teacher_id,
            "status": "completed",
            "leaf_price": 500,
            "escrow_released": False,
        }
        mock_users.find_one.return_value = {
            "_id": teacher_id, "average_rating": 5, "rating_count": 4,
        }
        # Last 5 ratings, all 5-star -> streak condition met
        mock_last_n.return_value = [{"stars": 5}] * 5

        with patch("flask.request") as mock_request:
            mock_request.json = {"stars": 5, "comment": "Great!"}
            with_app_context_with_json(submit_rating, session_id, {"stars": 5})

        golden_leaf_calls = [
            call for call in mock_users.update_one.call_args_list
            if "$inc" in call.args[1] and "golden_leaf_count" in call.args[1]["$inc"]
        ]
        self.assertEqual(len(golden_leaf_calls), 1)

    @patch("routes.dev2_sessions.rating_routes.users_collection")
    @patch("routes.dev2_sessions.rating_routes.get_last_n_ratings")
    @patch("routes.dev2_sessions.rating_routes.release_leaves")
    @patch("routes.dev2_sessions.rating_routes.insert_rating")
    @patch("routes.dev2_sessions.rating_routes.new_rating_doc")
    @patch("routes.dev2_sessions.rating_routes.update_session")
    @patch("routes.dev2_sessions.rating_routes.get_session")
    @patch("routes.dev2_sessions.rating_routes.get_current_user_id")
    def test_streak_broken_by_non_five_star_does_not_increment(
        self, mock_user_id, mock_get_session, mock_update_session,
        mock_new_rating_doc, mock_insert_rating, mock_release,
        mock_last_n, mock_users
    ):
        from routes.dev2_sessions.rating_routes import submit_rating

        student_id = ObjectId()
        teacher_id = ObjectId()
        session_id = str(ObjectId())

        mock_user_id.return_value = student_id
        mock_get_session.return_value = {
            "_id": ObjectId(session_id),
            "student_id": student_id,
            "teacher_id": teacher_id,
            "status": "completed",
            "leaf_price": 500,
            "escrow_released": False,
        }
        mock_users.find_one.return_value = {
            "_id": teacher_id, "average_rating": 4.6, "rating_count": 4,
        }
        # 4 five-stars + 1 four-star in the most recent 5 -> streak broken
        mock_last_n.return_value = [{"stars": 5}, {"stars": 5}, {"stars": 5}, {"stars": 5}, {"stars": 4}]

        with_app_context_with_json(submit_rating, session_id, {"stars": 5})

        golden_leaf_calls = [
            call for call in mock_users.update_one.call_args_list
            if "$inc" in call.args[1] and "golden_leaf_count" in call.args[1]["$inc"]
        ]
        self.assertEqual(len(golden_leaf_calls), 0)

    @patch("routes.dev2_sessions.rating_routes.users_collection")
    @patch("routes.dev2_sessions.rating_routes.get_last_n_ratings")
    @patch("routes.dev2_sessions.rating_routes.release_leaves")
    @patch("routes.dev2_sessions.rating_routes.insert_rating")
    @patch("routes.dev2_sessions.rating_routes.new_rating_doc")
    @patch("routes.dev2_sessions.rating_routes.update_session")
    @patch("routes.dev2_sessions.rating_routes.get_session")
    @patch("routes.dev2_sessions.rating_routes.get_current_user_id")
    def test_escrow_not_released_twice_if_already_released_by_timeout(
        self, mock_user_id, mock_get_session, mock_update_session,
        mock_new_rating_doc, mock_insert_rating, mock_release,
        mock_last_n, mock_users
    ):
        """Guards the escrow_released flag path — timeout auto-release
        already ran, so rating submission must NOT release again."""
        from routes.dev2_sessions.rating_routes import submit_rating

        student_id = ObjectId()
        teacher_id = ObjectId()
        session_id = str(ObjectId())

        mock_user_id.return_value = student_id
        mock_get_session.return_value = {
            "_id": ObjectId(session_id),
            "student_id": student_id,
            "teacher_id": teacher_id,
            "status": "completed",
            "leaf_price": 500,
            "escrow_released": True,  # already released
        }
        mock_users.find_one.return_value = {
            "_id": teacher_id, "average_rating": 4.8, "rating_count": 10,
        }
        mock_last_n.return_value = [{"stars": 5}] * 3 + [{"stars": 4}] * 2

        with_app_context_with_json(submit_rating, session_id, {"stars": 5})

        mock_release.assert_not_called()


def with_app_context_with_json(view_fn, session_id, json_body):
    """
    Runs a Flask view function inside a real request context with a JSON
    body, so request.json works without hand-mocking flask.request.
    Standalone helper — swap for your team's shared test client fixture
    if one already exists.
    """
    from flask import Flask
    app = Flask(__name__)
    with app.test_request_context(json=json_body):
        return view_fn(session_id)


if __name__ == "__main__":
    unittest.main()