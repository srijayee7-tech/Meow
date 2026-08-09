# Centralized fault-based resolution logic. Called from cancel_routes.py,
# resolution_routes.py (timeout/mutual end), and mid-session bail paths.
# Rule:
#   - Student bails/cancels without teacher's agreement -> teacher gets full payment
#   - Teacher bails/cancels without student's agreement -> student gets full refund
#   - Both agree to end -> teacher gets full payment
