from flask import Blueprint

cancel_bp = Blueprint('cancel', __name__)

# TODO: Cancel pending request (free, no penalty)
# TODO: Cancel accepted/upcoming session (fault-based, via resolution_service)
