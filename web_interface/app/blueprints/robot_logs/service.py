from __future__ import annotations

from datetime import datetime, timedelta

from app.extensions import db
from sqlalchemy import func

from .models import RobotLog

def get_robot_logs(level: str | None = None, date_str: str | None = None, limit: int = 300):
    q = RobotLog.query

    if level:
        q = q.filter(RobotLog.level == level)

    if date_str:
        day = datetime.strptime(date_str, "%Y-%m-%d")
        day_end = day + timedelta(days=1)
        q = q.filter(RobotLog.created_at >= day, RobotLog.created_at < day_end)

    return q.order_by(RobotLog.created_at.desc()).limit(limit).all()

BIN_KEYS = ["plastic_bin", "metal_bin", "paper_bin", "other_bin"]

def get_bin_stats(robot_id: int = 1):
    rows = (
        db.session.query(RobotLog.bin_name, func.count(RobotLog.id))
        .filter(RobotLog.robot_id == robot_id)
        .filter(RobotLog.event_type == "SORT_PLACED")
        .filter(RobotLog.bin_name.isnot(None))
        .group_by(RobotLog.bin_name)
        .all()
    )

    counts = {k: 0 for k in BIN_KEYS}
    for bin_name, cnt in rows:
        if bin_name in counts:
            counts[bin_name] = int(cnt)
        else:
            counts[bin_name] = int(cnt)

    return counts