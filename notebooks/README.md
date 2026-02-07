# Notebooks (Standalone Scripts)

This folder contains experiment notebooks and helper files that were used during development and testing **outside of the web interface and API**.

## Contents

### YOLO Model (BBox Detection)
- `runs/weights`  
  Stores our trained **YOLO detection model** (with bounding boxes).  
  It is used to detect waste objects in the camera image and return class + bbox coordinates.

### Homography Calibration
- `get_pose_homography.ipynb`  
    Notebook that runs the full pick-and-place sorting pipeline, but there you should provide **a segmentation model**, all the calculations performed there depend on segmentations:
1) capture camera image  
2) make homograpy
3) detect object with YOLO (bbox)  
4) convert image coordinates → workspace coordinates using `H.npy`  
5) compute pick pose and execute robot motion (pick & place)

### Standalone Sorting Pipeline
- `with_homographic.ipynb`  
  Notebook that runs the full pick-and-place sorting pipeline **independently**:
1) capture camera image 
2) make homohrapy
3) detect object with YOLO (bbox)  
4) convert image coordinates → workspace coordinates using `H.npy`  
5) compute pick pose and execute robot motion (pick & place)
