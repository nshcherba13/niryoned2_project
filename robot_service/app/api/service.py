from __future__ import annotations

import math
from datetime import time
from typing import Dict, Any, Optional

import pyniryo
from pyniryo import NiryoRobot, PoseObject
from threading import Lock, Event
from ultralytics import YOLO
import numpy as np

import cv2
import os

from app.db import SessionLocal
from app.repository import get_observation_pose, get_robot_by_id
from app.api import service_sort
from app.repository import upsert_observation_pose, get_all_bin_poses, upsert_bin_pose, get_observation_pose
from app.api.robot_runtime import get_robot, get_lock, set_robot, clear_robot, get_robot_ip

from app.repository import log_event
from app.api.bin_mapping import get_target_bin, BIN_OTHER

from app.models import RobotLogLevel

_lock = get_lock()

_model_lock = Lock()
_model: Optional[YOLO] = None

_h_lock = Lock()
_H: Optional[np.ndarray] = None
_H_path: Optional[str] = None

WORKSPACE_DIR = os.getenv(
    "WORKSPACE_IMAGE_DIR",
    "instance/robot"  # fallback
)


def connect_robot(ip: str) -> Dict[str, Any]:
    """
    Fast connect only. No calibration here.
    """
    with _lock:
        current_ip = get_robot_ip()
        if current_ip == ip:
            return {"ok": True, "message": "Already connected", "ip": current_ip}
        try:
            robot = NiryoRobot(ip)
            set_robot(robot, ip)
            return {"ok": True, "message": "Connected", "ip": ip}
        except Exception as e:
            clear_robot()
            return {"ok": False, "error": str(e)}


def robot_status() -> Dict[str, Any]:
    try:
        get_robot()
        connected = True
    except RuntimeError:
        connected = False

    return {
        "ok": True,
        "connected": connected,
        "ip": get_robot_ip() if connected else None
    }


def pickup_all_trash():
    while True:
        number = pick_trash()
        if number is not None and number > 0:
            continue
        else:
            break


def disconnect_robot() -> Dict[str, Any]:
    """
    Safely disconnects from robot and clears global state.
    """
    with _lock:
        try:
            robot = get_robot()
        except RuntimeError:
            return {"ok": True, "message": "Robot already disconnected"}

        clear_robot()

    try:
        robot.close_connection()
        return {"ok": True, "message": "Robot disconnected"}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def get_current_pose() -> Dict[str, float]:
    robot = get_robot()
    with _lock:
        pose = robot.get_pose()

    return {
        "x": pose.x,
        "y": pose.y,
        "z": pose.z,
        "roll": pose.roll,
        "pitch": pose.pitch,
        "yaw": pose.yaw,
    }


def get_Picture(robot):
    img_compressed = robot.get_img_compressed()
    img = pyniryo.vision.uncompress_image(img_compressed)
    return img


def return_X_Y_Coordinates(results):
    if results is None or len(results.boxes) == 0:
        return None, None

    box = results.boxes[0]
    x1, y1, x2, y2 = box.xyxy[0].tolist()

    cx = (x1 + x2) / 2
    cy = (y1 + y2) / 2

    img_h, img_w = results.orig_shape

    x_rel = cx / img_w
    y_rel = cy / img_h

    return x_rel, y_rel


def detect_Object(img):
    # TODO: change path if needed
    model = YOLO("runs/weights/otto7-detect.pt")  # Pfad muss hier eventuell angepasst werden
    results = model(img)[0]
    # path = save_picture(results)
    img_with_plot = results.plot()
    boxes = results.boxes

    return results


def pick_trash():
    robot = get_robot()
    obs_pose = pyniryo.PoseObject(0.2286, -0.007, 0.2643, -2.9311, 1.2934, -2.9501)
    robot.move_pose(obs_pose)
    img = get_Picture()
    results = detect_Object(img)
    x, y = return_X_Y_Coordinates(results)
    roll = 0.0
    pitch = math.pi / 2
    yaw = 0.0
    # roll = -2.927
    # pitch = 1.291
    # yaw = -3.003
    obs_pose = pyniryo.PoseObject(x=x, y=y, z=0.3474, roll=roll, pitch=pitch, yaw=yaw)
    robot.move_pose(obs_pose)
    return number_of_objects(results)


def number_of_objects(results):
    if results is None:
        return 0
    if not hasattr(results, "boxes") or results.boxes is None:
        return 0
    return len(results.boxes)


def save_picture(results, filename=None, out_dir="outputs"):
    os.makedirs(out_dir, exist_ok=True)
    if filename is None:
        filename = f"predicted_{int(time.time())}.jpg"
    path = os.path.join(out_dir, filename)
    img_rgb = results.plot()
    img_bgr = cv2.cvtColor(img_rgb, cv2.COLOR_RGB2BGR)
    cv2.imwrite(path, img_bgr)

    return path


def calibrate_robot() -> Dict[str, Any]:
    """
    Runs robot calibration.
    """
    with _lock:
        robot = get_robot()
        try:
            robot.calibrate_auto()
            robot.update_tool()
            return {"ok": True, "message": "Calibration completed"}
        except Exception as e:
            return {"ok": False, "error": str(e)}


def move_to_pose(pose: Dict[str, Any]) -> Dict[str, Any]:
    """
    Moves robot to given pose.
    Expects keys: x, y, z, roll, pitch, yaw
    """
    required = {"x", "y", "z", "roll", "pitch", "yaw"}
    if not required.issubset(pose):
        return {
            "ok": False,
            "error": f"Missing pose fields: {required - pose.keys()}"
        }

    try:
        target = PoseObject(
            x=float(pose["x"]),
            y=float(pose["y"]),
            z=float(pose["z"]),
            roll=float(pose["roll"]),
            pitch=float(pose["pitch"]),
            yaw=float(pose["yaw"]),
        )
    except Exception as e:
        return {"ok": False, "error": f"Invalid pose values: {e}"}

    with _lock:
        robot = get_robot()
        try:
            robot.clear_collision_detected()
            robot.move_pose(target)
            return {"ok": True, "message": "Robot moved to target pose"}
        except Exception as e:
            return {"ok": False, "error": str(e)}


def take_workspace_photo(robot_id: int) -> Dict[str, Any]:
    """
    here we go to obs pose, take photo and save it
    """
    db = SessionLocal()
    try:
        robot_row = get_robot_by_id(db, robot_id)
        obs = get_observation_pose(db, robot_id)
    finally:
        db.close()

    robot = get_robot()

    obs_pose = PoseObject(
        x=obs.x, y=obs.y, z=obs.z,
        roll=obs.roll, pitch=obs.pitch, yaw=obs.yaw
    )

    with _lock:
        robot.move_pose(obs_pose)
        robot.wait(3)

        img_compressed = robot.get_img_compressed()
        img = pyniryo.vision.uncompress_image(img_compressed)

    os.makedirs(WORKSPACE_DIR, exist_ok=True)

    filename = f"workspace_latest_robot_{robot_id}.jpg"
    path = os.path.join(WORKSPACE_DIR, filename)
    cv2.imwrite(path, img)

    return {"ok": True, "image_path": path, "robot_id": robot_id, "ip": robot_row.ip_address}


def get_yolo_model() -> YOLO:
    """
    Lazy-load YOLO once per process.
    """
    global _model
    if _model is not None:
        return _model

    with _model_lock:
        if _model is not None:
            return _model
        weights = os.getenv("YOLO_WEIGHTS", "models/yolo.pt")  # TODO: change path to model
        _model = YOLO(weights)
        return _model


def get_homography() -> np.ndarray:
    """
    Lazy-load homography once per process (and reload if path changed).
    """
    global _H, _H_path
    h_path = os.getenv("HOMOGRAPHY_PATH", "../web_interface/instance/robot/H.npy")  # поправь путь

    with _h_lock:
        if _H is not None and _H_path == h_path:
            return _H

        if not os.path.exists(h_path):
            raise FileNotFoundError(f"Homography not found: {h_path}")

        H = np.load(h_path)
        if H.shape != (3, 3):
            raise ValueError("H must be 3x3")

        _H = H
        _H_path = h_path
        return _H


def reload_homography() -> None:
    """
    Optional: call after you saved new H.npy from Flask homography/save.
    """
    global _H, _H_path
    with _h_lock:
        _H = None
        _H_path = None


def _pose_to_poseobject(p) -> PoseObject:
    return PoseObject(x=p.x, y=p.y, z=p.z, roll=p.roll, pitch=p.pitch, yaw=p.yaw)


def sort_one(robot_id: int, *, min_conf: float = 0.2) -> dict:
    model = get_yolo_model()
    H = get_homography()

    db = SessionLocal()
    try:
        obs = get_observation_pose(db, robot_id)
        if not obs:
            return {"ok": False, "error": "Observation pose not set"}

        rows = get_all_bin_poses(db, robot_id)
        bin_pose_by_key = {p.name: PoseObject(p.x, p.y, p.z, p.roll, p.pitch, p.yaw) for p in rows}

        if BIN_OTHER not in bin_pose_by_key:
            return {"ok": False, "error": f"Bin pose '{BIN_OTHER}' not set"}

        obs_pose = PoseObject(obs.x, obs.y, obs.z, obs.roll, obs.pitch, obs.yaw)
    finally:
        db.close()

    workspace_name = os.getenv("WORKSPACE_NAME", "midi")

    r = service_sort.pick_and_place_one(
        model=model,
        H=H,
        workspace_name=workspace_name,
        observation_pose=obs_pose,
        bin_pose_by_key=bin_pose_by_key,
        cls_to_bin_key=get_target_bin,
        default_bin_key=BIN_OTHER,
        min_conf=min_conf,
    )

    return r




def sort_loop(robot_id: int, *, max_iters: int = 50, min_conf: float = 0.25) -> dict:
    model = get_yolo_model()
    H = get_homography()

    db = SessionLocal()
    try:
        obs = get_observation_pose(db, robot_id)
        if not obs:
            return {"ok": False, "error": "Observation pose not set"}

        rows = get_all_bin_poses(db, robot_id)
        bin_pose_by_key = {p.name: PoseObject(p.x, p.y, p.z, p.roll, p.pitch, p.yaw) for p in rows}

        if BIN_OTHER not in bin_pose_by_key:
            return {"ok": False, "error": f"Bin pose '{BIN_OTHER}' not set"}

        obs_pose = PoseObject(obs.x, obs.y, obs.z, obs.roll, obs.pitch, obs.yaw)
    finally:
        db.close()

    workspace_name = os.getenv("WORKSPACE_NAME", "midi")

    return service_sort.pick_and_place_loop(
        model=model,
        H=H,
        workspace_name=workspace_name,
        observation_pose=obs_pose,
        bin_pose_by_key=bin_pose_by_key,
        cls_to_bin_key=get_target_bin,
        default_bin_key=BIN_OTHER,
        max_iters=max_iters,
        min_conf=min_conf,
    )

def _pose_brief(p: dict) -> str:
    return (
        f"x={p.get('x')} y={p.get('y')} z={p.get('z')} "
        f"roll={p.get('roll')} pitch={p.get('pitch')} yaw={p.get('yaw')}"
    )

def save_observation_pose(robot_id: int, pose: Dict[str, Any]) -> Dict[str, Any]:

    required = {"x", "y", "z", "roll", "pitch", "yaw"}
    if not required.issubset(pose):
        return {"ok": False, "error": f"Missing pose fields: {required - pose.keys()}"}

    log_event(
        robot_id=robot_id,
        level="ACTION",
        event_type="SAVE_OBSERVATION_POSE",
        message=f"Starting {_pose_brief(pose)}",
    )

    db = SessionLocal()
    try:
        robot_row = get_robot_by_id(db, robot_id)
        if robot_row is None:
            return {"ok": False, "error": f"Robot {robot_id} not found"}

        p = upsert_observation_pose(
            db,
            robot_id,
            name="Observation",
            x=float(pose["x"]),
            y=float(pose["y"]),
            z=float(pose["z"]),
            roll=float(pose["roll"]),
            pitch=float(pose["pitch"]),
            yaw=float(pose["yaw"]),
        )

        result = {
            "ok": True,
            "message": "Observation pose saved",
            "robot_id": robot_id,
            "pose": {
                "id": p.id,
                "name": p.name,
                "type": str(p.type),
                "x": p.x, "y": p.y, "z": p.z,
                "roll": p.roll, "pitch": p.pitch, "yaw": p.yaw,
            },
        }

        log_event(
            robot_id=robot_id,
            level="INFO",
            event_type="SAVE_OBSERVATION_POSE",
            message="Done saving observation pose",
        )

        return result
    except Exception as e:
        log_event(
            robot_id=robot_id,
            level="ERROR",
            event_type="SAVE_OBSERVATION_POSE",
            message=f"Error: {e}",
        )
        return {"ok": False, "error": str(e)}
    finally:
        db.close()


BIN_KEYS = ("plastic_bin", "metal_bin", "paper_bin", "other_bin")
BIN_KEYS_SET = set(BIN_KEYS)


def get_bin_poses(robot_id: int) -> dict:
    log_event(
        robot_id=robot_id,
        level="ACTION",
        event_type="GET_BIN_POSES",
        message="Starting getting all bins",
    )

    db = SessionLocal()
    try:
        get_robot_by_id(db, robot_id)

        rows = get_all_bin_poses(db, robot_id)

        bins = {k: None for k in BIN_KEYS_SET}
        found = 0

        for p in rows:
            if p.name in bins:
                bins[p.name] = {
                    "x": p.x, "y": p.y, "z": p.z,
                    "roll": p.roll, "pitch": p.pitch, "yaw": p.yaw,
                }
                found += 1

        result = {"ok": True, "robot_id": robot_id, "bins": bins}

        log_event(
            robot_id=robot_id,
            level="INFO",
            event_type="GET_BIN_POSES",
            message=f"Done found={found}",
        )

        return result

    except Exception as e:
        log_event(
            robot_id=robot_id,
            level="ERROR",
            event_type="GET_BIN_POSES",
            message=f"Error: {e}",
        )
        return {"ok": False, "error": str(e)}

    finally:
        db.close()

def save_bin_pose(robot_id: int, bin_key: str, pose: dict) -> dict:
    if bin_key not in BIN_KEYS_SET:
        return {"ok": False, "error": f"Unknown bin_key: {bin_key}"}

    required = {"x", "y", "z", "roll", "pitch", "yaw"}

    missing = required - set(pose.keys())
    if missing:
        return {"ok": False, "error": f"Missing fields: {missing}"}


    if not required.issubset(pose):
        return {"ok": False, "error": f"Missing fields: {required - pose.keys()}"}


    log_event(
        robot_id=robot_id,
        level="ACTION",
        event_type="SAVE_BIN_POSE",
        bin_name=bin_key,
        message=f"Starting bin={bin_key} {_pose_brief(pose)}",
    )

    db = SessionLocal()
    try:
        get_robot_by_id(db, robot_id)

        p = upsert_bin_pose(
            db, robot_id,
            bin_key=bin_key,
            x=float(pose["x"]), y=float(pose["y"]), z=float(pose["z"]),
            roll=float(pose["roll"]), pitch=float(pose["pitch"]), yaw=float(pose["yaw"]),
        )

        result = {
            "ok": True,
            "robot_id": robot_id,
            "bin_key": bin_key,
            "pose": {"x": p.x, "y": p.y, "z": p.z, "roll": p.roll, "pitch": p.pitch, "yaw": p.yaw},
        }

        log_event(
            robot_id=robot_id,
            level="INFO",
            event_type="SAVE_BIN_POSE",
            bin_name=bin_key,
            message="Done saving new bin pose",
        )

        return result


    except Exception as e:

        log_event(
            robot_id=robot_id,
            level="ERROR",
            event_type="SAVE_BIN_POSE",
            bin_name=bin_key,
            message=f"Error: {e}",
        )

        return {"ok": False, "error": str(e)}
    finally:
        db.close()

def api_get_observation_pose(robot_id: int) -> dict:
    db = SessionLocal()
    try:
        p = get_observation_pose(db, robot_id)

        log_event(
            robot_id=robot_id,
            level="INFO",
            event_type="GET_OBSERVATION_POSE",
            message="Getting observation pose ok",
        )

        return {
            "ok": True,
            "robot_id": robot_id,
            "pose": {
                "x": p.x, "y": p.y, "z": p.z,
                "roll": p.roll, "pitch": p.pitch, "yaw": p.yaw,
            }
        }

    except Exception as e:
        log_event(
            robot_id=robot_id,
            level="ERROR",
            event_type="GET_OBSERVATION_POSE",
            message=f"Getting observation pose error: {e}",
        )
        return {"ok": False, "error": str(e)}

    finally:
        db.close()