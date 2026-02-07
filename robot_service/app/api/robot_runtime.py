# app/api/robot_runtime.py
from __future__ import annotations

from threading import Lock
from typing import Optional

from pyniryo import NiryoRobot

_lock = Lock()
_robot: Optional[NiryoRobot] = None
_robot_ip: str | None = None


def get_lock() -> Lock:
    return _lock


def set_robot(robot: NiryoRobot, ip: str) -> None:
    global _robot, _robot_ip
    _robot = robot
    _robot_ip = ip


def clear_robot() -> None:
    global _robot, _robot_ip
    _robot = None
    _robot_ip = None


def get_robot() -> NiryoRobot:
        if _robot is None:
            ip = _robot_ip or "unknown"
            raise RuntimeError(f"Robot not connected (last ip: {ip})")
        return _robot


def get_robot_ip() -> str | None:
    return _robot_ip