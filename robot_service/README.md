# Robot Service (FastAPI) — Setup & Overview

This module provides the **robot control API** (FastAPI + Uvicorn). It is responsible for:
- connecting to the Niryo robot,
- running camera streaming,
- executing pick & place sorting (YOLO-based),
- running long operations via a **worker + task queue**,
- reading/writing robot poses and logs in **PostgreSQL** (shared with the web interface).

---

## 1) Go to the Robot Service folder

From the project root:

```bash
cd robot_service
```

---

## 2) Create and activate a Python 3.9 virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Upgrade pip (recommended):

```bash
pip install --upgrade pip
```

---

## 3) Create the `.env` file

Copy the example environment file and fill in the required values:

```bash
cp env.example .env
```

⚠️ **Important:** `DATABASE_URL` must not be empty, otherwise Uvicorn will fail during startup.

---

## 4) Install requirements

```bash
pip install -r requirements.txt
```

---

## 5) Run the API server

Start the FastAPI application with Uvicorn:

```bash
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Now the API is reachable at:
- `http://127.0.0.1:8000`
- Swagger UI: `http://127.0.0.1:8000/docs`

---

# Module Architecture (high-level)

Below is a practical overview of **how the robot_service is structured** and why.

## Commands (API routes)

- `app/api/commands.py` 
- Defines the **HTTP endpoints** (FastAPI router).
- Endpoints do not contain heavy logic.
- They call the **service layer** to execute actions.

Think of it as: **HTTP → Commands → Service → Submodules**

## Service layer (orchestration)

- `app/api/service.py`
- This is the “**glue**” layer that combines:
  - robot runtime access,
  - DB queries,
  - sorting logic,
  - camera functions,
  - logging,
  - task scheduling.

## Worker + Task Queue (long-running jobs)

- A dedicated **worker** executes long tasks (sorting loops, calibration workflows, etc.).
- HTTP endpoints submit jobs into a **queue** and return a `task_id`.
- A separate endpoint allows the UI to poll task status/results.

Why:
- Robot actions can take time (movement, detection, placing).
- We don’t want to block the HTTP request thread for many seconds/minutes.
- Queues give better stability and control (start/stop, retries, monitoring).

## Robot Runtime (single shared robot connection)

- `app/api/robot_runtime.py`
- Keeps a **single robot connection** in memory (shared across requests/tasks).
- Stores robot IP and exposes helpers like:
  - `get_robot()`
  - `set_robot()` / `clear_robot()`
  - `get_lock()`

### Why we use `Lock()`
Robot hardware calls are **not thread-safe**:
- Move commands, camera capture, gripper actions and calibration must not be executed concurrently.
- The lock guarantees **only one critical robot interaction** at a time.
- This prevents race conditions, collisions, and corrupted robot state when multiple requests arrive at the same time.

## Sorting module (pick & place core)

- `app/api/service_sort.py`
- Contains the core logic:
  - capture frame from robot camera,
  - run YOLO detection,
  - convert pixel center → workspace coordinates using homography,
  - compute target pose,
  - perform pick & place,
  - support offsets, stop checks, etc.

## Camera module (MJPEG stream)

- `app/api/camera_stream.py`
- Runs a background capture loop and exposes:
  - `start_stream()` / `stop_stream()`
  - `get_latest_jpeg()`
- The MJPEG endpoint streams frames to the UI.
- Streaming is usually **NOT queued** (it needs continuous frames), while heavy robot actions are queued.

## Database integration (PostgreSQL)

This service uses **the same PostgreSQL database** as the web interface for:
- robot configuration (robot rows, IP, active status),
- stored poses (observation + bin poses),
- action logs/statistics.

This is why the API must have a valid `DATABASE_URL` in `.env`.

---