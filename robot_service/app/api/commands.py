import time
from typing import Literal

import cv2
import numpy as np
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, IPvAnyAddress

from app.api.queue import enqueue, get_task

from app.api import service
from app.api import camera_stream
from starlette.responses import StreamingResponse
from app.api import stop_control


router = APIRouter(prefix="/robot", tags=["robot"])

class ConnectRequest(BaseModel):
    ip: IPvAnyAddress

class PoseIn(BaseModel):
    x: float = Field(..., ge=-1.0, le=1.0)
    y: float = Field(..., ge=-1.0, le=1.0)
    z: float = Field(..., ge=-1.0, le=1.0)
    roll: float = Field(..., ge=-3.2, le=3.2)
    pitch: float = Field(..., ge=-3.2, le=3.2)
    yaw: float = Field(..., ge=-3.2, le=3.2)

class SnapshotRequest(BaseModel):
    robot_id: int = Field(..., ge=1)

class SortRequest(BaseModel):
    robot_id: int = Field(..., ge=1)
    min_conf: float = Field(0.25, ge=0.0, le=1.0)

class SortLoopRequest(SortRequest):
    max_iters: int = Field(50, ge=1, le=500)

class ObservationPoseRequest(BaseModel):
    robot_id: int = Field(..., ge=1)
    x: float
    y: float
    z: float
    roll: float
    pitch: float
    yaw: float

BinKey = Literal["plastic_bin", "metal_bin", "paper_bin", "other_bin"]

class BinPoseSaveRequest(BaseModel):
    robot_id: int = Field(1, ge=1)
    x: float
    y: float
    z: float
    roll: float
    pitch: float
    yaw: float

class TaskResponse(BaseModel):
    task_id: str

class StopSortRequest(BaseModel):
    robot_id: int = Field(..., ge=1)


@router.post("/connect", response_model=TaskResponse)
def connect(body: ConnectRequest):
    task_id = enqueue("connect", {"ip": str(body.ip)})
    return {"task_id": task_id}

@router.get("/status")
def status():
    return service.robot_status()

@router.get("/pose", response_model=TaskResponse)
def get_pose():
    task_id = enqueue("get_pose", {})
    return {"task_id": task_id}

@router.post("/disconnect", response_model=TaskResponse)
def disconnect():
    task_id = enqueue("disconnect", {})
    return {"task_id": task_id}


@router.post("/calibrate", response_model=TaskResponse)
def calibrate():
    task_id = enqueue("calibrate", {})
    return {"task_id": task_id}

@router.post("/pose/move", response_model=TaskResponse)
def move_robot_to_pose(pose: PoseIn):
    task_id = enqueue("move_pose", pose.model_dump())
    return {"task_id": task_id}

@router.post("/camera/snapshot", response_model=TaskResponse)
def camera_snapshot(body: SnapshotRequest):
    task_id = enqueue("camera_snapshot", {"robot_id": body.robot_id})
    return {"task_id": task_id}

@router.post("/sort/one", response_model=TaskResponse)
def sort_one(body: SortRequest):
    task_id = enqueue("sort_one", body.model_dump())
    return {"task_id": task_id}

@router.post("/sort/loop", response_model=TaskResponse)
def sort_loop(body: SortLoopRequest):
    stop_control.clear_sort_stop()
    task_id = enqueue("sort_loop", body.model_dump())
    return {"task_id": task_id}

@router.post("/sort/stop")
def sort_stop(body: StopSortRequest):
    return stop_control.request_sort_stop()

# ---------- Task status endpoint ----------
@router.get("/tasks/{task_id}")
def task_status(task_id: str):
    """
    Returns status of a task :
    - PENDING / RUNNING / DONE / ERROR
    - result (if DONE)
    - error  (if ERROR)
    """
    task = get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    return task

@router.post("/pose/observation/save")
def save_observation(body: ObservationPoseRequest):
    pose = body.model_dump()
    robot_id = pose.pop("robot_id")
    return service.save_observation_pose(robot_id, pose)

@router.get("/pose/observation")
def get_observation(robot_id: int = 1):
    return service.api_get_observation_pose(robot_id)

@router.get("/pose/bins")
def get_bins(robot_id: int = 1):
    return service.get_bin_poses(robot_id)

@router.post("/pose/bins/{bin_key}")
def save_bin(bin_key: BinKey, body: BinPoseSaveRequest):
    pose = body.model_dump()
    robot_id = pose.pop("robot_id")
    return service.save_bin_pose(robot_id, bin_key, pose)


@router.post("/camera/stream/start")
def camera_stream_start():
    camera_stream.start_stream(fps=10.0, undistort=True)
    return {"ok": True, "running": True}


@router.post("/camera/stream/stop")
def camera_stream_stop():
    camera_stream.stop_stream()
    return {"ok": True, "running": False}


@router.get("/camera/stream/status")
def camera_stream_status():
    return {"ok": True, "running": camera_stream.is_running()}


def _mjpeg_gen():
    boundary = b"--frame\r\n"
    last = None

    while True:
        frame = camera_stream.get_latest_jpeg()

        if frame is None:
            time.sleep(0.05)
            continue
        else:
            last = frame

        yield boundary
        yield b"Content-Type: image/jpeg\r\n\r\n"
        yield last + b"\r\n"


@router.get("/camera/stream.mjpeg")
def camera_stream_mjpeg():
    if not camera_stream.is_running():
        camera_stream.start_stream(fps=10.0, undistort=True)
    return StreamingResponse(_mjpeg_gen(), media_type="multipart/x-mixed-replace; boundary=frame")