from flask import render_template, flash, redirect, url_for, request
from flask_login import login_required, current_user
from app.extensions import db
from . import admin_bp
from app.blueprints.auth.models import User
from datetime import datetime

from app.blueprints.admin.emails import send_email

from flask import current_app
from app.blueprints.admin.emails_async import send_email_async


@admin_bp.route("/")
@login_required
def admin_panel():
    users = User.query.all()

    return render_template(
        "admin_panel.html",
        users=users,
        active="admin"
    )

@admin_bp.route("/delete/<int:user_id>", methods=["POST"])
@login_required
def delete_user(user_id):
    user = User.query.get_or_404(user_id)

    if user.id == current_user.id:
        flash("You cannot delete yourself.", "admin-warning")
        return redirect(url_for("admin.admin_panel"))

    email = user.email

    send_email_async(
        current_app._get_current_object(),
        subject="Your admin account was removed",
        recipients=[email],
        body=(
            "Your administrator account was removed.\n\n"
            "If this was a mistake, please contact our RoboCops support."
        )
    )

    db.session.delete(user)
    db.session.commit()

    return redirect(url_for("admin.admin_panel"))

@admin_bp.route("/add", methods=["POST"])
@login_required
def add_user():
    email = request.form["email"]

    if User.query.filter_by(email=email).first():
        flash("User with this email already exists.", "admin-error")
        return redirect(url_for("admin.admin_panel"))

    user = User(
        name=request.form["name"],
        email=email,
        birthday=request.form.get("birthday") or None,
        created_at=datetime.utcnow()
    )
    user.set_password(request.form["password"])

    db.session.add(user)
    db.session.commit()

    send_email_async(
        current_app._get_current_object(),
        subject="Your admin account was created",
        recipients=[email],
        body=(
            "Your administrator account was created.\n\n"
            "You can now log in using the temporary password.\n"
            "Please change it after login."
        )
    )

    flash("Admin created successfully.", "admin-success")
    return redirect(url_for("admin.admin_panel"))