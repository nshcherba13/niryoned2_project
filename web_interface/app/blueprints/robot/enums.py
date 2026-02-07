# app/blueprints/robot/enums.py

from enum import Enum

class RobotPoseType(str, Enum):
    OBSERVATION = "observation"
    BIN = "bin"
    HOME = "home"
    CUSTOM = "custom"