from flask import render_template, request
from flask_login import login_required
from . import robot_logs_bp
from .service import get_robot_logs
from .constants import LOG_LEVEL_STYLES, LogLevel

@robot_logs_bp.route("/")
@login_required
def logs():
    level = request.args.get("level") or None
    date_str = request.args.get("date") or None

    logs = get_robot_logs(level=level, date_str=date_str)

    return render_template(
        "robot_logs.html",
        logs=logs,
        selected_level=level or "",
        selected_date=date_str or "",
        log_levels=[lvl.value for lvl in LogLevel],
        log_level_styles={k.value: v for k, v in LOG_LEVEL_STYLES.items()},
        active="logs"
    )