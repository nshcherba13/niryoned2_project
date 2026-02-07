from app.extensions import db, login_manager
from flask import url_for
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50))
    birthday = db.Column(db.Date)
    last_login = db.Column(db.DateTime)
    email = db.Column(db.String(120), unique=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    password_hash = db.Column(db.String(256), nullable=False)

    avatar = db.Column(db.String(200), default=None)


    def set_password(self, password: str):
        self.password_hash = generate_password_hash(password, method="pbkdf2:sha256")

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    @property
    def avatar_url(self):
        if self.avatar:
            return url_for("auth.avatar_file", filename=self.avatar)
        return url_for("static", filename="img/placeholder.png")

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))