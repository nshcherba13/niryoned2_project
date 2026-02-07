# app/api/worker.py
from __future__ import annotations

import threading
import time
from typing import Callable, Dict, Any

from app.api.queue import pop_task_id, mark_done, get_task, set_running, set_done, set_error
from app.api import service
from app.repository import log_event



class RobotWorker:
    def __init__(self) -> None:
        self._thread: threading.Thread | None = None
        self._stop = threading.Event()

        self._handlers: Dict[str, Callable[[dict], Any]] = {
            "connect": self._connect,
            "calibrate": self._calibrate,
            "get_pose": self._get_pose,
            "move_pose": self._move_pose,
            "disconnect": self._disconnect,
            "camera_snapshot": self._camera_snapshot,
            "sort_one": self._sort_one,
            "sort_loop": self._sort_loop,
        }

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=2)

    def _run(self) -> None:
        while not self._stop.is_set():
            try:
                task_id = pop_task_id(timeout=0.5)
            except Exception:
                continue

            task = get_task(task_id)
            if not task:
                mark_done()
                continue

            set_running(task_id)

            try:
                log_event(
                    robot_id=1,
                    level="INFO",
                    event_type="TASK_START",
                    message=f"{task.name}",
                    task_id=task_id,
                )
            except Exception:
                pass

            try:
                handler = self._handlers.get(task.name)
                if not handler:
                    raise RuntimeError(f"Unknown command: {task.name}")

                result = handler(task.payload)
                set_done(task_id, result=result)

                msg = f"{task.name} done"
                if isinstance(result, dict) and "ok" in result:
                    msg += f" ok={result['ok']}"


                try:
                    log_event(
                        robot_id=1,
                        level="INFO",
                        event_type="TASK_DONE",
                        message=msg,
                        task_id=task_id,
                    )
                except Exception:
                    pass

            except Exception as e:
                set_error(task_id, str(e))

                log_event(
                    robot_id=1,
                    level="ERROR",
                    event_type=task.name,
                    message=f"{task.name} error: {e}",
                    task_id=task_id,
                )

            finally:
                mark_done()
                time.sleep(0.03)  # optional

    # ---- handlers ----

    def _connect(self, payload: dict):
        ip = payload["ip"]
        log_event(robot_id=1, level="ACTION", event_type="CONNECT", message=f"Connect ip={ip}")
        return service.connect_robot(payload["ip"])

    def _calibrate(self, payload: dict):
        log_event(robot_id=1, level="ACTION", event_type="CALIBRATE", message="Starting calibration")
        r = service.calibrate_robot()
        if isinstance(r, dict) and r.get("ok") is False:
            log_event(robot_id=1, level="ERROR", event_type="CALIBRATE", message=f"Calibration error: {r.get('error')}")
        else:
            log_event(robot_id=1, level="INFO", event_type="CALIBRATE", message="Calibration done")
        return r

    def _get_pose(self, payload: dict):
        log_event(robot_id=1, level="ACTION", event_type="GET_POSE", message="Starting get_pose ")
        r = service.get_current_pose()
        log_event(robot_id=1, level="INFO", event_type="GET_POSE", message="Get_pose done")
        return r

    def _move_pose(self, payload: dict):
        log_event(
            robot_id=1,
            level="ACTION",
            event_type="MOVE_POSE",
            message=f"move_pose start x={payload.get('x')} y={payload.get('y')} z={payload.get('z')}"
        )
        r = service.move_to_pose(payload)
        if not r.get("ok"):
            err = r.get("error", "move_pose failed") if isinstance(r, dict) else "Move_pose failed (non-dict response)"
            log_event(robot_id=1, level="ERROR", event_type="MOVE_POSE", message=f"Move_pose error: {err}")
            raise RuntimeError(err)
        log_event(robot_id=1, level="INFO", event_type="MOVE_POSE", message="Move_pose done ok=True")
        return r

    def _disconnect(self, payload: dict):
        log_event(robot_id=1, level="ACTION", event_type="DISCONNECT", message="Starting disconnect")
        r = service.disconnect_robot()
        if isinstance(r, dict) and r.get("ok") is False:
            log_event(robot_id=1, level="ERROR", event_type="DISCONNECT", message=f"Disconnection error: {r.get('error')}")
        else:
            log_event(robot_id=1, level="INFO", event_type="DISCONNECT", message="Disconnection done")
        return r

    def _camera_snapshot(self, payload: dict):
        robot_id = int(payload["robot_id"])
        log_event(robot_id=robot_id, level="ACTION", event_type="CAMERA_SNAPSHOT", message="Starting camera_snapshot start")

        r = service.take_workspace_photo(robot_id=robot_id)

        if isinstance(r, dict) and r.get("ok") is False:
            log_event(robot_id=robot_id, level="ERROR", event_type="CAMERA_SNAPSHOT",
                      message=f"Camera_snapshot error: {r.get('error')}")
        else:
            log_event(robot_id=robot_id, level="INFO", event_type="CAMERA_SNAPSHOT", message="Camera_snapshot done")

        return r

    def _sort_one(self, payload: dict):
        return service.sort_one(
            robot_id=int(payload["robot_id"]),
            min_conf=float(payload.get("min_conf", 0.25)),
        )

    def _sort_loop(self, payload: dict):
        return service.sort_loop(
            robot_id=int(payload["robot_id"]),
            max_iters=int(payload.get("max_iters", 50)),
            min_conf=float(payload.get("min_conf", 0.25)),
        )


robot_worker = RobotWorker()