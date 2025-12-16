# PacVision Setup & Run Guide

Everything below assumes Windows + PowerShell and Python 3.9 or newer.

## 1) Create & activate the virtual environment
```powershell
cd d:\Github\PacVision
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt -r AI/requirements.txt
```
If activation is blocked, run PowerShell as Administrator once and allow script execution for the current process only:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

To deactivate later: `deactivate`.

## 2) Collect labeled hand landmarks
Uses your camera + MediaPipe to build `datasets/hand_landmarks.csv`.
```powershell
python AI\collect_landmarks.py
```
- Keys 1-5 pick labels: 1=up, 2=down, 3=left, 4=right, 5=pause.
- `c` captures a sample for the current label; `q` quits.
- CSV is appended; delete `datasets/hand_landmarks.csv` to start fresh.

## 3) Train the gesture classifier
Trains a RandomForest and saves artifacts to `AI/models/`.
```powershell
python AI\train_classifier.py --dataset datasets\hand_landmarks.csv \
  --model-out AI\models\gesture_classifier.joblib \
  --metrics-out AI\models\gesture_metrics.json \
  --test-size 0.2 --estimators 300
```
Flags are optional; defaults match the paths above.

## 4) Preview gesture predictions (camera debug)
Runs the camera loop and overlays the predicted gesture label.
```powershell
python AI\app.py
```
Requires a trained model in `AI/models/gesture_classifier.joblib`.

## 5) Play the PacVision game
Launches the Pac-Man style game that uses the trained gesture model.
```powershell
python game\main.py
```
- Uses the same camera; pause toggle via `P`, UI button, or the pause gesture.
- Collect and train first so the gesture classifier exists before starting the game.

## 6) Optional: update dependencies later
```powershell
pip install --upgrade -r requirements.txt -r AI/requirements.txt
```

## Common paths
- Dataset: `datasets/hand_landmarks.csv`
- Models: `AI/models/gesture_classifier.joblib`, `AI/models/gesture_metrics.json`
- Scripts: `AI/collect_landmarks.py`, `AI/train_classifier.py`, `AI/app.py`, `game/main.py`
