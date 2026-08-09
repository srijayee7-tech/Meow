import os
from dotenv import load_dotenv

load_dotenv()

MONGO_URI = os.getenv("MONGO_URI")
SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-change-me")
GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID")
GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET")

# --- Leaf currency constants ---
STARTING_LEAF_BALANCE = 500

PRICE_BANDS = {
    "beginner": {"min": 250, "max": 400},
    "moderate": {"min": 500, "max": 750},
    "pro": {"min": 850, "max": 1200},
}

SESSION_DEFAULT_DURATION_MINUTES = 30
GOLDEN_LEAF_STREAK_REQUIRED = 5
