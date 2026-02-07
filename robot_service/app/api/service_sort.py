from __future__ import annotations

import os
import math
from dataclasses import dataclass
from threading import Event
from typing import Dict, Any, Optional, Tuple

import numpy as np
import pyniryo
from pyniryo import PoseObject
from pyniryo.vision import uncompress_image


from app.api.robot_runtime import get_robot, get_lock

from app.api.stop_control import should_stop_sort

from app.repository import log_event

from app.models import RobotLogLevel

_lock = get_lock()


# ======================= Homography helpers =======================

def load_homography(h_path: str) -> np.ndarray:
    if not os.path.exists(h_path):
        raise FileNotFoundError(f"Homography not found: {h_path}")
    H = np.load(h_path)
    if H.shape != (3, 3):
        raise ValueError("H must be 3x3")
    return H


def img_to_workspace_rel(cx: float, cy: float, H: np.ndarray) -> Tuple[float, float]:
    """image pixel -> workspace normalized rel coords (0..1) using H"""
    p = np.array([cx, cy, 1.0], dtype=np.float32)
    dst = H @ p
    x_rel = float(dst[0] / dst[2])
    y_rel = float(dst[1] / dst[2])

    if x_rel > 1.0:
        x_rel -= 1.0

    x_rel = max(0.0, min(1.0, x_rel))
    y_rel = max(0.0, min(1.0, y_rel))
    return x_rel, y_rel


def yaw_from_bbox(w: float, h: float) -> float:

    return math.pi / 2


def copy_pose(p: PoseObject) -> PoseObject:
    return PoseObject(p.x, p.y, p.z, p.roll, p.pitch, p.yaw)


# ======================= Detection helpers =======================

@dataclass(frozen=True)
class Detection:
    cx: float
    cy: float
    w: float
    h: float
    cls_name: str
    conf: float


def _select_best_box_yolo(res) -> Optional[int]:
    if res is None or res.boxes is None or len(res.boxes) == 0:
        return None
    return int(res.boxes.conf.argmax())


def _bbox_center_wh(res, i: int) -> Tuple[float, float, float, float]:
    x1, y1, x2, y2 = res.boxes.xyxy[i].tolist()
    cx = (x1 + x2) / 2.0
    cy = (y1 + y2) / 2.0
    w = abs(x2 - x1)
    h = abs(y2 - y1)
    return cx, cy, w, h


def _class_name_for_box(res, model, i: int) -> str:
    cls_id = int(res.boxes.cls[i].item())
    return model.names[cls_id]


def detect_best_object(model, img) -> Optional[Detection]:
    """
    YOLO detect on provided image
    Returns best Detection or None.
    """
    res = model(img)[0]
    best_i = _select_best_box_yolo(res)
    if best_i is None:
        return None

    cx, cy, w, h = _bbox_center_wh(res, best_i)
    cls_name = _class_name_for_box(res, model, best_i)
    conf = float(res.boxes.conf[best_i].item())

    return Detection(cx=cx, cy=cy, w=w, h=h, cls_name=cls_name, conf=conf)


# ======================= Pick & Place core  =======================

def pick_place_detected(
    *,
    H: np.ndarray,
    workspace_name: str,
    observation_pose: PoseObject,
    bin_pose: PoseObject,
    det: Detection,
    z_lift: float = 0.275,
    height_offset: float = 0.0,
    grip_roll: float = -1.5708,
    grip_pitch: float = 1.5708,
    open_before_pick: bool = True,
    x_rel_offset: float = 0.0,
    y_rel_offset: float = 0.0,
) -> Dict[str, Any]:

    robot = get_robot()

    # 1) convert to workspace rel
    x_rel, y_rel = img_to_workspace_rel(det.cx, det.cy, H)
    yaw_rel = yaw_from_bbox(det.w, det.h)

    x_rel = max(0.0, min(1.0, x_rel + x_rel_offset))
    y_rel = max(0.0, min(1.0, y_rel + y_rel_offset))

    # 2) compute target pose from rel
    with _lock:
        target_pose = robot.get_target_pose_from_rel(
            workspace_name,
            height_offset=height_offset,
            x_rel=x_rel,
            y_rel=y_rel,
            yaw_rel=yaw_rel,
        )

    target_pose.roll = grip_roll
    target_pose.pitch = grip_pitch

    above = copy_pose(target_pose)
    above.z = z_lift

    # 3) execute motion
    with _lock:
        robot.clear_collision_detected()

        robot.move_pose(observation_pose)
        robot.wait(0.4)

        if open_before_pick:
            robot.open_gripper()
            robot.wait(0.15)

        robot.move_pose(above)
        robot.wait(0.15)

        robot.move_pose(target_pose)
        robot.wait(0.15)

        robot.close_gripper(max_torque_percentage=100, hold_torque_percentage=100)
        robot.wait(0.2)

        robot.move_pose(above)
        robot.wait(0.15)

        robot.move_pose(bin_pose)
        robot.wait(0.2)

        robot.open_gripper()
        robot.wait(0.2)

    return {
        "ok": True,
        "message": "Picked and placed",
        "class": det.cls_name,
        "confidence": det.conf,
        "x_rel": x_rel,
        "y_rel": y_rel,
        "yaw_rel": yaw_rel,
        "yaw_deg": float(yaw_rel * 180.0 / math.pi),
        "bbox_wh": [det.w, det.h],
        "bbox_center": [det.cx, det.cy],
    }


# ======================= One-iteration =======================

def pick_and_place_one(
    *,
    model,
    H: np.ndarray,
    workspace_name: str,
    observation_pose: PoseObject,
    bin_pose_by_key: Dict[str, PoseObject],
    cls_to_bin_key,
    default_bin_key: str = "other_bin",
    min_conf: float = 0.25,
    open_before_pick: bool = True,
) -> Dict[str, Any]:
    robot = get_robot()

    # capture ONE frame
    with _lock:
        robot.move_pose(observation_pose)
        robot.wait(0.7)

        if open_before_pick:
            robot.open_gripper()
            robot.wait(0.15)

        img = uncompress_image(robot.get_img_compressed())

    det = detect_best_object(model, img)
    if det is None:
        log_event(robot_id=1, level=RobotLogLevel.INFO,
                  event_type="SORT_NO_OBJECTS", message="No objects found")
        return {"ok": True, "found": False, "message": "No objects found"}

    if det.conf < min_conf:
        log_event(robot_id=1, level=RobotLogLevel.INFO,
                  event_type="SORT_SKIP_LOW_CONF",
                  detected_class=det.cls_name, confidence=det.conf,
                  message="Low confidence, skipping")
        return {
            "ok": True,
            "found": True,
            "message": "Low confidence, skipping",
            "class": det.cls_name,
            "confidence": det.conf,
        }

    bin_key = cls_to_bin_key(det.cls_name)
    bin_pose = bin_pose_by_key.get(bin_key) or bin_pose_by_key.get(default_bin_key)

    if bin_pose is None:
        log_event(robot_id=1, level=RobotLogLevel.ERROR,
                  event_type="SORT_ERROR",
                  bin_name=bin_key,
                  message="Bin poses not configured in DB")
        return {
            "ok": False,
            "message": "Bin poses not configured in DB",
            "bin_key": bin_key,
        }

    try:
        r = pick_place_detected(
            H=H,
            workspace_name=workspace_name,
            observation_pose=observation_pose,
            bin_pose=bin_pose,
            det=det,
            open_before_pick=False,
            x_rel_offset=-0.05
        )

        r["bin_key"] = bin_key

        if r.get("ok") and r.get("message") == "Picked and placed":
            log_event(
                robot_id=1,
                level=RobotLogLevel.ACTION,
                event_type="SORT_PLACED",
                bin_name=bin_key,
                detected_class=r.get("class"),
                confidence=r.get("confidence"),
                message=f"Placed {r.get('class')} into {bin_key}",
            )

        return r

    except Exception as e:
        log_event(robot_id=1, level=RobotLogLevel.ERROR,
                  event_type="SORT_EXCEPTION",
                  detected_class=det.cls_name, confidence=det.conf,
                  bin_name=bin_key,
                  message=str(e))
        return {"ok": False, "error": str(e), "bin_key": bin_key, "class": det.cls_name}


def pick_and_place_loop(
    *,
    model,
    H: np.ndarray,
    workspace_name: str,
    observation_pose: PoseObject,
    bin_pose_by_key: Dict[str, PoseObject],
    cls_to_bin_key,
    default_bin_key: str = "other_bin",
    max_iters: int = 50,
    min_conf: float = 0.25,
) -> Dict[str, Any]:
    results = []

    for _ in range(max_iters):
        if should_stop_sort():
            robot = get_robot()
            robot.move_pose(observation_pose)
            return {"ok": True, "message": "Stopped by user", "results": results}
        r = pick_and_place_one(
            model=model,
            H=H,
            workspace_name=workspace_name,
            observation_pose=observation_pose,
            bin_pose_by_key=bin_pose_by_key,
            cls_to_bin_key=cls_to_bin_key,
            default_bin_key=default_bin_key,
            min_conf=min_conf,
        )
        results.append(r)

        if (r.get("message") in ("No objects found",) and r.get("ok")) or not r.get("ok"):
            break

    return {"ok": True, "message": "Finished", "results": results}