from app import create_app
from app.extensions import db
from app.blueprints.robot.models import Robot


def create_default_robot():
    app = create_app()
    with app.app_context():
        db.create_all()

        default_name = "Robot 1"
        default_ip = "169.254.200.200"

        existing = Robot.query.filter_by(ip_address=default_ip).first()
        if existing:
            print(f"Robot already exists: id={existing.id}, ip={existing.ip_address}")
            return

        robot = Robot(
            name=default_name,
            ip_address=default_ip,
            is_active=True,
        )

        db.session.add(robot)
        db.session.commit()

        print(f"Default robot created: id={robot.id}, name={robot.name}, ip={robot.ip_address}")


if __name__ == "__main__":
    create_default_robot()