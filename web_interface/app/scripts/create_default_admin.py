from app import create_app
from app.extensions import db
from app.blueprints.auth.models import User


def create_default_admin():
    app = create_app()
    with app.app_context():
        db.create_all()

        existing = User.query.filter_by(email="admin@admin.com").first()
        if existing:
            print("Admin user already exists.")
            return

        admin = User(
            name="Admin",
            email="admin@admin.com",
        )
        admin.set_password("password")
        db.session.add(admin)
        db.session.commit()

        print("Default admin user created: admin@admin.com / password")


if __name__ == "__main__":
    create_default_admin()