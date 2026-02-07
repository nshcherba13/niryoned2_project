from flask import Blueprint

robot_logs_bp = Blueprint(
    "robot_logs",
    __name__,
    url_prefix="/robot-logs"
)

from . import routes
from .models import RobotLog