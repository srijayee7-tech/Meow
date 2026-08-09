# OEMOS

Student-to-student anonymous knowledge exchange platform, powered by an in-app closed-loop currency called **Leaf**.

## Tech Stack
- Backend: Flask
- Database: MongoDB (Atlas)
- Frontend: HTML, CSS, JS (Jinja2 templates)
- Deployment: Vercel

## Team
- Frontend: [name]
- Backend Dev 1 (Users, Profiles, Discovery): [name]
- Backend Dev 2 (Sessions, Escrow, Trust): [name]

## Setup
1. `pip install -r requirements.txt --break-system-packages`
2. Copy `.env` and fill in your MongoDB Atlas URI + Google OAuth credentials
3. `python app.py`

## Project Structure
See folder layout — routes are split by owner:
- `routes/dev1_users/` — Backend Dev 1
- `routes/dev2_sessions/` — Backend Dev 2
- `routes/chat/` — Chat feature (manually added, not part of core spec docs)
- `templates/`, `static/` — Frontend
