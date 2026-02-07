import enum
from sqlalchemy import Column, Integer, String, Float, ForeignKey, Enum, DateTime, Text
from sqlalchemy.orm import relationship
from datetime import datetime

from .db import Base

class RobotPoseType(str, enum.Enum):
    OBSERVATION = "observation"
    BIN = "bin"
    HOME = "home"
    CUSTOM = "custom"

class Robot(Base):
    __tablename__ = "robots"

    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    ip_address = Column(String(50), nullable=False)

    poses = relationship("RobotPose", back_populates="robot")

class RobotPose(Base):
    __tablename__ = "robot_poses"

    id = Column(Integer, primary_key=True)
    robot_id = Column(Integer, ForeignKey("robots.id"), nullable=False)

    name = Column(String(50), nullable=False)
    type = Column(Enum(RobotPoseType, name="robot_pose_type"), nullable=False)

    x = Column(Float, nullable=False)
    y = Column(Float, nullable=False)
    z = Column(Float, nullable=False)
    roll = Column(Float, nullable=False)
    pitch = Column(Float, nullable=False)
    yaw = Column(Float, nullable=False)

    robot = relationship("Robot", back_populates="poses")

class RobotLogLevel(str, enum.Enum):
    INFO = "INFO"
    ACTION = "ACTION"
    WARNING = "WARNING"
    ERROR = "ERROR"
    DEBUG = "DEBUG"

class RobotLog(Base):
    __tablename__ = "robot_logs"

    id = Column(Integer, primary_key=True)
    robot_id = Column(Integer, ForeignKey("robots.id"), nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)

    level = Column(Enum(RobotLogLevel, name="robot_log_level"), nullable=False)
    event_type = Column(String(50), nullable=False)
    message = Column(Text, nullable=False)

    task_id = Column(String(64), nullable=True, index=True)

    detected_class = Column(String(80), nullable=True)
    confidence = Column(Float, nullable=True)
    bin_name = Column(String(30), nullable=True, index=True)