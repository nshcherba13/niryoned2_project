
from app.extensions import db
from datetime import datetime
from .enums import RobotPoseType


class Robot(db.Model):
    __tablename__ = "robots"

    id = db.Column(db.Integer, primary_key=True)

    name = db.Column(db.String(100), nullable=False)
    ip_address = db.Column(db.String(50), nullable=False)

    is_active = db.Column(db.Boolean, default=True)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    poses = db.relationship(
        "RobotPose",
        backref="robot",
        lazy=True,
        cascade="all, delete-orphan"
    )


class RobotPose(db.Model):
    __tablename__ = "robot_poses"

    id = db.Column(db.Integer, primary_key=True)

    robot_id = db.Column(
        db.Integer,
        db.ForeignKey("robots.id"),
        nullable=False
    )

    name = db.Column(db.String(50), nullable=False)

    type = db.Column(
        db.Enum(RobotPoseType, name="robot_pose_type"),
        nullable=False
    )

    x = db.Column(db.Float, nullable=False)
    y = db.Column(db.Float, nullable=False)
    z = db.Column(db.Float, nullable=False)

    roll = db.Column(db.Float, nullable=False)
    pitch = db.Column(db.Float, nullable=False)
    yaw = db.Column(db.Float, nullable=False)