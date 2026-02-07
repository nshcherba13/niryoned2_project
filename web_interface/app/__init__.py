import os
from dotenv import load_dotenv
load_dotenv()

from flask import Flask
from .extensions import db, login_manager, migrate, csrf, mail
from .blueprints.auth.routes import auth_bp
from config import Config
from .blueprints.robot import robot_bp
from .blueprints.robot_logs import robot_logs_bp
from .blueprints.admin import admin_bp



def create_app(config_class=Config):
    app = Flask(
        __name__,
        static_folder=os.path.join(os.path.dirname(__file__), '..', 'static'),
        template_folder='templates'
    )

    app.config.from_object(config_class)

    db.init_app(app)
    login_manager.init_app(app)
    migrate.init_app(app, db)
    csrf.init_app(app)
    mail.init_app(app)

    app.register_blueprint(auth_bp)
    app.register_blueprint(robot_bp)
    app.register_blueprint(robot_logs_bp)
    app.register_blueprint(admin_bp)

    return app