from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_mail import Mail
import os

# Initialize extensions
db = SQLAlchemy()
login_manager = LoginManager()
mail = Mail()

def create_app():
    # Use instance folder for config and DB
    app = Flask(__name__, instance_relative_config=True)

    # Ensure instance folder exists
    os.makedirs(app.instance_path, exist_ok=True)

    # Basic config
    app.config["SECRET_KEY"] = "yoursecretkey"
    app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{os.path.join(app.instance_path, 'attendance.db')}"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    # Flask-Mail config (update with your email credentials)
    app.config['MAIL_SERVER'] = 'smtp.gmail.com'
    app.config['MAIL_PORT'] = 587
    app.config['MAIL_USE_TLS'] = True
    app.config['MAIL_USERNAME'] = 'gsbofficial2025@gmail.com'
    app.config['MAIL_PASSWORD'] = 'ynye gujv mlxr bxpn'  # your app password

    # Initialize extensions
    db.init_app(app)
    login_manager.init_app(app)
    mail.init_app(app)

    # Login view
    login_manager.login_view = "routes.login"

    # Import models
    from app.models import User

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    # Register Blueprints
    from app.routes import routes_bp
    app.register_blueprint(routes_bp)

    # Create tables
    with app.app_context():
        db.create_all()

    return app
