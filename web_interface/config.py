import os

class Config:
    BASE_DIR = os.path.abspath(os.path.dirname(__file__))
    AVATAR_UPLOAD_FOLDER = os.path.join(
        BASE_DIR, "instance", "uploads", "avatars"
    )
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024
    ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif"}

    SECRET_KEY = os.getenv("SECRET_KEY", "dev_secret")
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL")

    MAIL_SERVER = os.getenv("MAIL_SERVER", "smtp.gmail.com")
    MAIL_PORT = int(os.getenv("MAIL_PORT", 587))
    MAIL_USE_TLS = True
    MAIL_USE_SSL = False

    MAIL_USERNAME = os.getenv("MAIL_USERNAME")
    MAIL_PASSWORD = os.getenv("MAIL_PASSWORD")
    MAIL_DEFAULT_SENDER = (
        "RoboCops Admin",
        os.getenv("MAIL_USERNAME")
    )

    ROBOT_SERVICE_URL = os.getenv("ROBOT_SERVICE_URL", "http://127.0.0.1:8000")
    ROBOT_SERVICE_TIMEOUT = int(os.getenv("ROBOT_SERVICE_TIMEOUT", "15"))