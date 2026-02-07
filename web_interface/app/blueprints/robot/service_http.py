from __future__ import annotations

import time

import requests
from flask import current_app

def _base_url() -> str:
    return current_app.config["ROBOT_SERVICE_URL"].rstrip("/")


def _timeout() -> float:
    return float(current_app.config.get("ROBOT_SERVICE_TIMEOUT", 10))

def robot_service_post(path: str, payload: dict, timeout=None) -> requests.Response:
    return requests.post(f"{_base_url()}{path}", json=payload, timeout=timeout or _timeout())

def robot_service_get(path: str, timeout=None) -> requests.Response:
    return requests.get(f"{_base_url()}{path}", timeout=timeout or _timeout())
def wait_task(task_id: str, timeout_s: float = 20.0, poll_s: float = 0.5) -> dict:

    deadline = time.time() + timeout_s
    last_task = {"id": task_id, "status": "running", "result": None, "error": None}

    while time.time() < deadline:
        resp = robot_service_get(f"/robot/tasks/{task_id}", timeout=20)

        if not resp.ok:
            return {
                "id": task_id,
                "status": "error",
                "result": None,
                "error": f"Robot service HTTP {resp.status_code}: {resp.text}",
            }

        last_task = resp.json()
        status = (last_task.get("status") or "").lower()

        if status in ("done", "error"):
            return last_task

        time.sleep(poll_s)

    return {
        "id": task_id,
        "status": "error",
        "result": None,
        "error": f"Task {task_id} still running after {timeout_s}s",
    }

def fetch_robot_status(timeout: float = 5.0) -> dict:
    try:
        r = robot_service_get("/robot/status", timeout=timeout)
    except Exception as e:
        return {"ok": False, "connected": False, "error": str(e)}

    if not r.ok:
        return {"ok": False, "connected": False, "error": r.text}

    return r.json() or {"ok": False, "connected": False}