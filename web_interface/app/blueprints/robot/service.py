import json
import os

import numpy as np
from flask import current_app, url_for
from .service_http import robot_service_post, robot_service_get


def _robot_instance_dir() -> str:
    # instance/robot
    path = os.path.join(current_app.instance_path, "robot")
    os.makedirs(path, exist_ok=True)
    return path



def save_homography_result(H, image_points, workspace_points):
    """
    Save homography matrix + clicked points for debug.
    """
    base = _robot_instance_dir()

    np.save(os.path.join(base, "H.npy"), H)

    meta = {
        "image_points": image_points,
        "workspace_points": workspace_points,
    }
    with open(os.path.join(base, "workspace_points.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
