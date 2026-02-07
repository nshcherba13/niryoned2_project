from flask import Blueprint

robot_bp = Blueprint(
    "robot",
    __name__,
    url_prefix="/robot"
)

from . import routes
from .models import Robot, RobotPose