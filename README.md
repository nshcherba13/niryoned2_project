# Applied Robotics – AI-Based Waste Sorting Robot

## Project Overview

This project presents a prototype of an **AI-driven robotic waste sorting system**.
The main idea is to combine **classical robotics (pick & place, kinematics)** with **modern computer vision (YOLO)** and a **user-friendly web interface**, enabling a robot arm to autonomously detect, classify, and sort waste objects into predefined bins.

The robot observes its workspace via a camera, detects waste objects using a trained YOLO model, converts image coordinates into real-world robot coordinates using homography, and finally performs a pick-and-place operation based on the detected object class.


---

## Project Structure

The project is organized into three main modules:

```
applied_robotics/
│
├── notebooks/
├── robot_service/
├── web_interface/
└── README.md
```

### 1. `notebooks/` – Prototyping & Experiments

This module contains Jupyter notebooks used during development and experimentation.

**Purpose:**
- Train and evaluate the YOLO object detection model (bounding boxes / segmentation).
- Compute and validate the homography matrix.
- Test the complete pick-and-place pipeline **independently apart from the API and web interface**.

Each notebook focuses on a specific technical aspect and can be used for debugging, evaluation, or further research.

> See `notebooks/README.md` for details and usage instructions.

---

### 2. `robot_service/` – Robot Control & API

This module implements the **backend service** responsible for:
- Controlling the robot arm (motion, gripper, camera).
- Running the AI-based detection and sorting logic.
- Managing homography, bin poses, and observation poses.
- Providing a REST API for external control.
- Logging robot actions and sorting statistics.

Key features:
- Task-based execution (single sort or continuous sorting loop).
- Thread-safe robot access using locks.
- Separation between blocking robot actions and non-blocking services (e.g. camera stream).

> See `robot_service/README.md` for setup, configuration, and API documentation.

---

### 3. `web_interface/` – User Interface

This module provides a **web-based user interface** that allows users to:
- Connect to the robot.
- View the live camera stream.
- Calibrate the workspace (homography).
- Define observation and bin poses.
- Start and stop sorting tasks.
- Monitor logs and sorting statistics.

The UI abstracts away technical complexity and makes the system accessible for demonstrations and non-expert users.

> See `web_interface/README.md` for usage instructions and UI overview.

---

## Demo
🎥 [Watch demo video (Google Drive)](https://drive.google.com/file/d/1Cg3lhjjBBpWLWh20E7gGtq0uRSCoSLY8/view?usp=sharing)

