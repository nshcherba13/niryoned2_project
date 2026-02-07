from __future__ import annotations

from typing import Optional

from sqlalchemy.orm import Session
from sqlalchemy import select

from .db import SessionLocal
from .models import Robot, RobotPose, RobotPoseType,RobotLog, RobotLogLevel

def get_robot_by_id(db: Session, robot_id: int) -> Robot:
    stmt = select(Robot).where(Robot.id == robot_id)
    robot = db.execute(stmt).scalar_one_or_none()
    if not robot:
        raise RuntimeError(f"Robot id={robot_id} not found")
    return robot

def get_observation_pose(db: Session, robot_id: int) -> RobotPose:
    stmt = (
        select(RobotPose)
        .where(RobotPose.robot_id == robot_id)
        .where(RobotPose.type == RobotPoseType.OBSERVATION)
        .limit(1)
    )
    return db.execute(stmt).scalar_one_or_none()

def get_bin_pose(db: Session, robot_id: int, bin_key: str) -> RobotPose | None:
    stmt = (
        select(RobotPose)
        .where(RobotPose.robot_id == robot_id)
        .where(RobotPose.type == RobotPoseType.BIN)
        .where(RobotPose.name == bin_key)
        .limit(1)
    )
    return db.execute(stmt).scalar_one_or_none()

def get_all_bin_poses(db: Session, robot_id: int) -> list[RobotPose]:
    stmt = (
        select(RobotPose)
        .where(RobotPose.robot_id == robot_id)
        .where(RobotPose.type == RobotPoseType.BIN)
    )
    return list(db.execute(stmt).scalars().all())


def upsert_observation_pose(
    db: Session,
    robot_id: int,
    *,
    name: str,
    x: float, y: float, z: float,
    roll: float, pitch: float, yaw: float,
) -> RobotPose:
    pose = get_observation_pose(db, robot_id)

    if pose is None:
        pose = RobotPose(
            robot_id=robot_id,
            name=name,
            type=RobotPoseType.OBSERVATION,
            x=x, y=y, z=z,
            roll=roll, pitch=pitch, yaw=yaw,
        )
        db.add(pose)
    else:
        pose.name = name
        pose.x = x
        pose.y = y
        pose.z = z
        pose.roll = roll
        pose.pitch = pitch
        pose.yaw = yaw

    db.commit()
    db.refresh(pose)
    return pose

def log_event(
    *,
    robot_id: int,
    level: RobotLogLevel,
    event_type: str,
    message: str,
    task_id: Optional[str] = None,
    detected_class: Optional[str] = None,
    confidence: Optional[float] = None,
    bin_name: Optional[str] = None,
):
    db = SessionLocal()
    try:
        row = RobotLog(
            robot_id=robot_id,
            level=level,
            event_type=event_type,
            message=message,
            task_id=task_id,
            detected_class=detected_class,
            confidence=confidence,
            bin_name=bin_name,
        )
        db.add(row)
        db.commit()
    except Exception:
        db.rollback()
    finally:
        db.close()

def upsert_bin_pose(
    db: Session,
    robot_id: int,
    *,
    bin_key: str,
    x: float, y: float, z: float,
    roll: float, pitch: float, yaw: float,
) -> RobotPose:
    pose = get_bin_pose(db, robot_id, bin_key)

    if pose is None:
        pose = RobotPose(
            robot_id=robot_id,
            name=bin_key,
            type=RobotPoseType.BIN,
            x=x, y=y, z=z,
            roll=roll, pitch=pitch, yaw=yaw,
        )
        db.add(pose)
    else:
        pose.x = x; pose.y = y; pose.z = z
        pose.roll = roll; pose.pitch = pitch; pose.yaw = yaw

    db.commit()
    db.refresh(pose)
    return pose