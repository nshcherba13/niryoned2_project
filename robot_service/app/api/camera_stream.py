# app/api/camera_stream.py
from __future__ import annotations

import time
import threading
from typing import Optional, Tuple

import cv2
import pyniryo

from app.api.robot_runtime import get_robot, get_lock

_lock = get_lock()

_frame_lock = threading.Lock()
_latest_jpeg: Optional[bytes] = None

_thread: Optional[threading.Thread] = None
_stop = threading.Event()
_running = False

_intr_lock = threading.Lock()
_intr_cache: Optional[Tuple] = None  # (mtx, dist)


def _encode_jpeg(img, quality: int = 80) -> Optional[bytes]:
    ok, buf = cv2.imencode(".jpg", img, [int(cv2.IMWRITE_JPEG_QUALITY), quality])
    if not ok:
        return None
    return buf.tobytes()


def _get_intrinsics_cached():
    global _intr_cache
    with _intr_lock:
        if _intr_cache is not None:
            return _intr_cache

        with _lock:
            robot = get_robot()
            mtx, dist = robot.get_camera_intrinsics()

        _intr_cache = (mtx, dist)
        return _intr_cache


def clear_intrinsics_cache():
    global _intr_cache
    with _intr_lock:
        _intr_cache = None


def _loop(fps: float = 10.0, undistort: bool = True):
    global _latest_jpeg, _running
    _running = True
    _stop.clear()

    delay = 1.0 / max(1.0, fps)

    while not _stop.is_set():
        try:
            # Берём кадр под тем же lock, что и движение/команды
            with _lock:
                robot = get_robot()
                img_compressed = robot.get_img_compressed()

            img_raw = pyniryo.vision.uncompress_image(img_compressed)

            img = img_raw
            if undistort:
                mtx, dist = _get_intrinsics_cached()
                img = pyniryo.vision.undistort_image(img_raw, mtx, dist)

            jpg = _encode_jpeg(img)
            if jpg:
                with _frame_lock:
                    _latest_jpeg = jpg

        except Exception:
            pass

        time.sleep(delay)

    _running = False


def start_stream(fps: float = 10.0, undistort: bool = True) -> None:
    global _thread
    if _thread and _thread.is_alive():
        return

    _thread = threading.Thread(target=_loop, kwargs={"fps": fps, "undistort": undistort}, daemon=True)
    _thread.start()


def stop_stream() -> None:
    _stop.set()


def is_running() -> bool:
    return _running


def get_latest_jpeg() -> Optional[bytes]:
    with _frame_lock:
        return _latest_jpeg