import enum
from datetime import datetime
from app.extensions import db

class RobotLogLevel(str, enum.Enum):
    INFO = "INFO"
    ACTION = "ACTION"
    WARNING = "WARNING"
    ERROR = "ERROR"
    DEBUG = "DEBUG"

class RobotLog(db.Model):
    __tablename__ = "robot_logs"

    id = db.Column(db.Integer, primary_key=True)
    robot_id = db.Column(db.Integer, db.ForeignKey("robots.id"), nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False, index=True)

    level = db.Column(db.Enum(RobotLogLevel, name="robot_log_level"), nullable=False)
    event_type = db.Column(db.String(50), nullable=False)
    message = db.Column(db.Text, nullable=False)

    task_id = db.Column(db.String(64), nullable=True, index=True)

    detected_class = db.Column(db.String(80), nullable=True)
    confidence = db.Column(db.Float, nullable=True)
    bin_name = db.Column(db.String(30), nullable=True, index=True)