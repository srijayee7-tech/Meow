from flask import Flask
from extensions import init_mongo

def create_app():
    app = Flask(__name__)
    app.config.from_pyfile('config.py')
    init_mongo(app)

    from routes.dev1_users.auth_routes import init_oauth
    init_oauth(app)

    # Register blueprints
    from routes.dev1_users.auth_routes import auth_bp
    from routes.dev1_users.profile_routes import profile_bp
    from routes.dev1_users.discovery_routes import discovery_bp
    from routes.dev1_users.teacher_routes import teacher_bp
    from routes.dev1_users.favorites_routes import favorites_bp
    from routes.dev2_sessions.booking_routes import booking_bp
    from routes.dev2_sessions.cancel_routes import cancel_bp
    from routes.dev2_sessions.session_routes import session_bp
    from routes.dev2_sessions.resolution_routes import resolution_bp
    from routes.dev2_sessions.rating_routes import rating_bp
    from routes.dev2_sessions.report_routes import report_bp
    from routes.chat.chat_routes import chat_bp
    from routes.static_routes import static_bp

    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(profile_bp, url_prefix='/api/profile')
    app.register_blueprint(discovery_bp, url_prefix='/api/discovery')
    app.register_blueprint(teacher_bp, url_prefix='/api/teachers')
    app.register_blueprint(favorites_bp, url_prefix='/api/favorites')
    app.register_blueprint(booking_bp, url_prefix='/api/sessions')
    app.register_blueprint(cancel_bp, url_prefix='/api/sessions')
    app.register_blueprint(session_bp, url_prefix='/api/sessions')
    app.register_blueprint(resolution_bp, url_prefix='/api/sessions')
    app.register_blueprint(rating_bp, url_prefix='/api/ratings')
    app.register_blueprint(report_bp, url_prefix='/api/reports')
    app.register_blueprint(chat_bp, url_prefix='/api/chat')
    app.register_blueprint(static_bp, url_prefix='/api/static')

    return app

app = create_app()

if __name__ == '__main__':
    app.run(debug=True)