# Hand Auto-Focus (No Pre-trained Models)

This app finds and tracks a hand using handcrafted features only (no neural nets or pre-trained feature extractors) and shows a zoomed "focused" view around it.

- Detection: color-based skin segmentation (HSV + YCrCb) + contour analysis
- Tracking: CAMShift with HS histogram backprojection
- Focus: dynamically crops and resizes a region around the tracked hand

## Controls
- q: quit
- m: toggle skin mask preview

## Install
Use a Python 3.9+ environment.

```powershell
# From the project folder
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Run
```powershell
python app.py
```
Requirements:
- A trained model at `AI/models/gesture_classifier.joblib` (generated via `train_classifier.py`).
- Press `q` to exit. Overlay shows the predicted arrow (`UP/DOWN/LEFT/RIGHT`).

### MediaPipe hand detector (experimental)
```powershell
pip install -r requirements.txt  # adds mediapipe
python handdetection.py
```
Notes:
- Press `q` to quit the camera window.
- Draws landmarks, connections, bounding boxes, and FPS using MediaPipe Hands.

### Collect Mediapipe landmark dataset
```powershell
pip install -r requirements.txt
python collect_landmarks.py
```
Controls:
- Keys `1-5` set the current label (`up`, `down`, `left`, `right`, `pause`).
- Press `c` to capture the current hand landmarks under the active label.
- Press `q` to exit.

Each capture appends one row to `datasets/hand_landmarks.csv` with 63 normalized landmark values (relative to the wrist origin) plus the label column. Use the CSV directly with scikit-learn, PyTorch, etc., to train an arrow-direction + pause classifier.

### Train an arrow-direction classifier
```powershell
pip install -r requirements.txt
python train_classifier.py --dataset ..\datasets\hand_landmarks.csv
```
Outputs:
- `AI/models/gesture_classifier.joblib`: Random Forest model + label encoder + feature names.
- `AI/models/gesture_metrics.json`: validation accuracy, classification report, and confusion matrix.

Adjust `--test-size` or `--estimators` to tweak split ratios and tree count. Re-run whenever you collect additional samples (including the new `pause` label) to keep the model up to date.

Notes:
- This performs a digital crop/zoom. It does not control the physical camera lens focus.
- Works best with a plain background and steady lighting. Avoid very strong color casts.
- If tracking degrades, the app automatically re-detects a hand.

## How it works
1. Convert frame to HSV and YCrCb; threshold both to get a robust skin mask.
2. Morphological open/close + blur to clean noise.
3. Pick the largest contour (area > threshold) as the hand candidate.
4. Initialize a 2D HS histogram over that region to seed CAMShift.
5. Each frame, backproject histogram onto HSV image and run CAMShift to update the window.
6. Crop a padded region around the window and display it as the focused view.

## Limitations and tips
- Very dark or very bright lighting can break color heuristics. Try moving to neutral lighting.
- Large background skin-colored objects may distract detection. Keep the background simple.
- Wear a long sleeve to reduce false positives from forearm skin if needed.
- If your camera exposes/metering aggressively, consider locking exposure in your camera driver for best stability.
