from __future__ import annotations

from datetime import datetime
import os

import requests
from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app, send_from_directory
from flask_login import login_user, logout_user, current_user, login_required
from app.extensions import db
from werkzeug.utils import secure_filename
from app.blueprints.robot.service_http import fetch_robot_status


from .models import User

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/")
def index():
    return render_template("main.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")

        user = User.query.filter_by(email=email).first()

        if not user or not user.check_password(password):
            flash("Oops! Email or password is incorrect.", "login")
            return redirect(url_for("auth.login"))

        login_user(user)
        user.last_login = datetime.utcnow()
        db.session.commit()
        return redirect(url_for("auth.profile"))

    return render_template("login.html")

def robot_service_post(path: str, payload: dict | None = None, timeout: float = 2.0):
    base = current_app.config["ROBOT_SERVICE_URL"].rstrip("/")
    url = f"{base}{path}"
    return requests.post(url, json=(payload or {}), timeout=timeout)

@auth_bp.route("/logout")
def logout():
    try:
        robot_service_post("/robot/disconnect", {}, timeout=2.0)
    except Exception:
        pass

    logout_user()
    return redirect(url_for("auth.index"))

@auth_bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    status = fetch_robot_status()
    robot_connected = bool(status.get("connected"))
    robot_ip = status.get("ip")

    if request.method == "POST":
        new_name = request.form.get("name")
        if new_name:
            current_user.name = new_name
            db.session.commit()

    return render_template(
        "profile.html",
        user=current_user,
        active="profile",
        robot_connected=robot_connected,
        robot_ip=robot_ip,
        robot_status=status,
    )


@auth_bp.route("/avatars/<filename>")
def avatar_file(filename):
    upload_folder = current_app.config["AVATAR_UPLOAD_FOLDER"]
    return send_from_directory(upload_folder, filename)

@auth_bp.route("/update_profile", methods=["POST"])
@login_required
def update_profile():
    user = current_user

    name = request.form.get("name")
    birthday = request.form.get("birthday")
    email = request.form.get("email")

    password = request.form.get("password")
    password_confirm = request.form.get("password_confirm")

    avatar = request.files.get("avatar")

    if name:
        user.name = name

    if birthday:
        user.birthday = birthday

    if email and email != user.email:
        existing = User.query.filter_by(email=email).first()
        if existing:
            flash("Email already in use", "profile-warning")
            return redirect(url_for("auth.profile"))
        user.email = email

    if password or password_confirm:
        if password != password_confirm:
            flash("Passwords do not match", "profile-warning")
            return redirect(url_for("auth.profile"))
        user.set_password(password)

    if avatar and avatar.filename:
        filename = secure_filename(avatar.filename)
        avatar_path = os.path.join(
            current_app.config["AVATAR_UPLOAD_FOLDER"], filename
        )
        avatar.save(avatar_path)
        user.avatar = filename

    db.session.commit()
    flash("Profile updated successfully!", "profile-success")

    return redirect(url_for("auth.profile"))