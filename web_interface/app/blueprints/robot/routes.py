import os

import cv2
import numpy as np
from flask import render_template, jsonify, request, url_for
from flask import current_app, send_from_directory, abort
from flask_login import login_required
from . import robot_bp
from .service import (
    save_homography_result
)
from app.extensions import csrf
from .service_http import robot_service_post, robot_service_get, wait_task
from app.blueprints.robot_logs.service import get_bin_stats


@robot_bp.route("/status")
@login_required
def status():
    r = robot_service_get("/robot/status", timeout=5)
    if not r.ok:
        return jsonify({"ok": False, "connected": False, "error": r.text}), 502

    data = r.json() or {}
    if data.get("ok") is False:
        return jsonify({
            "ok": False,
            "connected": False,
            "error": data.get("error", "status failed")
        }), 400

    return jsonify({
        "ok": True,
        "connected": bool(data.get("connected")),
        "ip": data.get("ip"),
    })

@robot_bp.route("/controls")
@login_required
def controls():
    return render_template(
        "robot_controls.html",
        active="robot",
    )

# ---------- SETTINGS ----------

@robot_bp.route("/set-ip", methods=["POST"])
@login_required
def change_ip():
    ip = (request.get_json(silent=True) or {}).get("ip")
    if not ip:
        return jsonify({"ok": False, "error": "Missing ip"}), 400

    r = robot_service_post("/robot/connect", {"ip": ip}, timeout=15)
    if not r.ok:
        return jsonify({"ok": False, "error": r.text}), 502

    data = r.json()
    task_id = data.get("task_id")
    if not task_id:
        return jsonify({"ok": False, "error": "No task_id returned"}), 500

    try:
        task = wait_task(task_id, timeout_s=20)
    except TimeoutError as e:
        return jsonify({"ok": False, "error": str(e)}), 504

    if task.get("status") == "error":
        return jsonify({"ok": False, "error": task.get("error")}), 400

    result = task.get("result") or {}
    if not result.get("ok"):
        return jsonify({"ok": False, "error": result.get("error", "Connect failed")}), 400

    return jsonify(result)

@robot_bp.route("/calibrate", methods=["POST"])
@login_required
def calibrate():
    r = robot_service_post("/robot/calibrate", {})
    if not r.ok:
        return jsonify({"ok": False, "error": r.text}), 502

    task_id = (r.json() or {}).get("task_id")
    if not task_id:
        return jsonify({"ok": False, "error": "robot_service did not return task_id"}), 502

    task = wait_task(task_id, timeout_s=40)
    if task.get("status") == "error":
        return jsonify({"ok": False, "error": task.get("error")}), 400

    return jsonify(task.get("result") or {"ok": True})


# ---------- POSITIONS ----------

@robot_bp.route("/pose/current")
@login_required
def current_pose():
    r = robot_service_get("/robot/pose")
    if not r.ok:
        return jsonify({"ok": False, "error": r.text}), 502

    task_id = (r.json() or {}).get("task_id")
    if not task_id:
        return jsonify({"ok": False, "error": "No task_id from robot_service"}), 502

    try:
        task = wait_task(task_id, timeout_s=20)
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 504

    if task.get("status") == "error":
        return jsonify({"ok": False, "error": task.get("error")}), 400

    result = task.get("result") or {}
    if isinstance(result, dict) and "x" in result:
        return jsonify({"ok": True, "pose": result})

    if isinstance(result, dict) and result.get("ok") and isinstance(result.get("pose"), dict):
        return jsonify({"ok": True, "pose": result["pose"]})

    return jsonify({"ok": False, "error": "Unexpected pose format", "raw": result}), 502


@robot_bp.route("/pose/move", methods=["POST"])
@login_required
def move():
    pose = request.get_json(silent=True) or {}
    r = robot_service_post("/robot/pose/move", pose)
    if not r.ok:
        return jsonify({"ok": False, "error": r.text}), 502

    task_id = r.json().get("task_id")
    task = wait_task(task_id, timeout_s=20)

    if task.get("status") == "error":
        return jsonify({"ok": False, "error": task.get("error")}), 400

    return jsonify(task.get("result") or {"ok": True})


@robot_bp.route("/pose/observation", methods=["POST"])
@login_required
def set_observation():
    data = request.get_json(silent=True) or {}
    required = ["x", "y", "z", "roll", "pitch", "yaw"]
    missing = [k for k in required if data.get(k) in (None, "")]
    if missing:
        return jsonify({"ok": False, "error": f"Missing fields: {missing}"}), 400

    pose = {
        "robot_id": 1,
        "x": float(data["x"]),
        "y": float(data["y"]),
        "z": float(data["z"]),
        "roll": float(data["roll"]),
        "pitch": float(data["pitch"]),
        "yaw": float(data["yaw"]),
    }

    r = robot_service_post("/robot/pose/observation/save", pose, timeout=10)
    if not r.ok:
        return jsonify({"ok": False, "error": r.text}), 502

    result = r.json()
    if isinstance(result, dict) and result.get("ok") is False:
        return jsonify(result), 400

    return jsonify(result)


@robot_bp.route("/pose/bins/<bin_key>", methods=["POST"])
@login_required
def save_bin_pose(bin_key: str):
    data = request.get_json(silent=True) or {}

    required = ["x", "y", "z", "roll", "pitch", "yaw"]
    missing = [k for k in required if data.get(k) in (None, "")]
    if missing:
        return jsonify({"ok": False, "error": f"Missing fields: {missing}"}), 400

    payload = {
        "robot_id": 1,
        "x": float(data["x"]),
        "y": float(data["y"]),
        "z": float(data["z"]),
        "roll": float(data["roll"]),
        "pitch": float(data["pitch"]),
        "yaw": float(data["yaw"]),
    }

    r = robot_service_post(f"/robot/pose/bins/{bin_key}", payload, timeout=10)
    if not r.ok:
        return jsonify({"ok": False, "error": r.text}), 502

    result = r.json()
    if isinstance(result, dict) and result.get("ok") is False:
        return jsonify(result), 400

    return jsonify(result)

@robot_bp.route("/pose/bins")
@login_required
def get_bins():
    r = robot_service_get("/robot/pose/bins?robot_id=1", timeout=10)
    if not r.ok:
        return jsonify({"ok": False, "error": r.text}), 502

    data = r.json() or {}
    if data.get("ok") is False:
        return jsonify(data), 400

    return jsonify(data)


@robot_bp.route("/pose/observation", methods=["GET"])
@login_required
def get_observation():

    r = robot_service_get(f"/robot/pose/observation?robot_id=1", timeout=10)

    if not r.ok:
        return jsonify({"ok": False, "error": r.text}), 502

    data = r.json() or {}
    if data.get("ok") is False:
        return jsonify(data), 400

    return jsonify(data)

@robot_bp.route("/instance/robot/<path:filename>")
@login_required
def robot_instance_file(filename: str):
    # web_interface/instance/robot
    base_dir = os.path.join(current_app.instance_path, "robot")
    file_path = os.path.join(base_dir, filename)

    if not os.path.isfile(file_path):
        abort(404)

    return send_from_directory(base_dir, filename)


# ---------- CAMERA ----------

@robot_bp.route("/camera/start", methods=["POST"])
@login_required
def camera_start():
    r = robot_service_post("/robot/camera/stream/start", {}, timeout=5)
    if not r.ok:
        return jsonify({"ok": False, "error": r.text}), 502
    return jsonify(r.json())


@robot_bp.route("/camera/stop", methods=["POST"])
@login_required
def camera_stop():
    r = robot_service_post("/robot/camera/stream/stop", {}, timeout=5)
    if not r.ok:
        return jsonify({"ok": False, "error": r.text}), 502
    return jsonify(r.json())

# ---------- HOMOGRAPHY ----------

@robot_bp.route("/homography/start", methods=["POST"])
@csrf.exempt
@login_required
def homography_start():
    """
        Step 1: get image url from fast api that took photo of a workspace
        """
    robot_id = 1  # stays 1 for now, since we work only with one robot

    r = robot_service_post("/robot/camera/snapshot", {"robot_id": robot_id}, timeout=10)
    if not r.ok:
        return jsonify({"ok": False, "error": r.text}), 502

    data = r.json() or {}
    task_id = data.get("task_id")
    if not task_id:
        return jsonify({"ok": False, "error": "No task_id from robot_service"}), 502

    task = wait_task(task_id, timeout_s=20, poll_s=0.3)

    if task.get("status") != "done":
        return jsonify({"ok": False, "error": task.get("error") or "snapshot failed"}), 400

    result = (task.get("result") or {})
    if not result.get("ok"):
        return jsonify({"ok": False, "error": result.get("error", "snapshot failed")}), 400

    image_path = result.get("image_path")
    if not image_path:
        return jsonify({"ok": False, "error": "No image_path in task result"}), 502

    filename = os.path.basename(image_path)

    image_url = url_for("robot.robot_instance_file", filename=filename)
    return jsonify({"ok": True, "image_url": image_url})

@robot_bp.route("/homography/save", methods=["POST"])
@login_required
@csrf.exempt
def homography_save():
    """
    Step 2: receive 4 clicked points -> compute H -> save to file
    """
    data = request.get_json(silent=True) or {}
    points = data.get("points", [])

    if not isinstance(points, list) or len(points) != 4:
        return jsonify({"ok": False, "error": "Exactly 4 points are required."}), 400

    try:
        # points: [[x,y], [x,y], [x,y], [x,y]]
        img_pts = np.array(points, dtype=np.float32)

        # workspace normalized coordinates (TL, TR, BR, BL)
        ws_pts = np.array([
            [0.0, 0.0],
            [1.0, 0.0],
            [1.0, 1.0],
            [0.0, 1.0],
        ], dtype=np.float32)

        H, _ = cv2.findHomography(img_pts, ws_pts)
        if H is None:
            return jsonify({"ok": False, "error": "Homography could not be computed."}), 400

        save_homography_result(H, img_pts.tolist(), ws_pts.tolist())
        return jsonify({"ok": True})

    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500

@robot_bp.route("/work/start", methods=["POST"])
@login_required
def work_start():
    payload = {
        "robot_id": 1,
        "max_iters": 500,
        "min_conf": 0.25
    }

    r = robot_service_post("/robot/sort/loop", payload, timeout=10)
    if not r.ok:
        return jsonify({"ok": False, "error": r.text}), 502

    data = r.json() or {}
    task_id = data.get("task_id")
    if not task_id:
        return jsonify({"ok": False, "error": "No task_id from robot_service"}), 502

    return jsonify({"ok": True, "task_id": task_id})

@robot_bp.route("/work/stop", methods=["POST"])
@login_required
def work_stop():
    r = robot_service_post("/robot/sort/stop", {"robot_id": 1}, timeout=5)
    if not r.ok:
        return jsonify({"ok": False, "error": r.text}), 502

    data = r.json() or {}
    if data.get("ok") is False:
        return jsonify(data), 400

    return jsonify({"ok": True})

@robot_bp.route("/statistics", methods=["GET"])
@login_required
def bins_stats():
    data = get_bin_stats(robot_id=1)
    return jsonify({"ok": True, "bins": data})