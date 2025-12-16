from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Optional, Tuple

import cv2
import joblib
import mediapipe as mp
import numpy as np
from mediapipe.framework.formats import landmark_pb2

# Allow running this file directly (so `python AI/predict.py` works)
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
  sys.path.insert(0, str(ROOT))

from AI.features import extract_features

MODELS_DIR = Path(__file__).resolve().parent / "models"
DEFAULT_MODEL_PATH = MODELS_DIR / "gesture_classifier.joblib"


@dataclass
class GesturePrediction:
  label: str
  confidence: float
  vector: Tuple[int, int]
  landmarks: Optional[landmark_pb2.NormalizedLandmarkList]
  is_pause: bool = False


_CLASSIFIER = None
_LABEL_ENCODER = None
_HANDS = None
_MODEL_PATH: Optional[Path] = None


def normalize_landmarks(landmarks: Iterable[landmark_pb2.NormalizedLandmark]) -> np.ndarray:
  coords = np.array([(lm.x, lm.y, lm.z) for lm in landmarks], dtype=np.float32)
  origin = coords[0]
  coords -= origin
  scale = np.max(np.abs(coords))
  if scale > 0:
    coords /= scale
  return coords.flatten()


def load_classifier(model_path: Path = DEFAULT_MODEL_PATH):
  if not model_path.exists():
    raise FileNotFoundError(
      f"Model not found at {model_path}. Train one with train_classifier.py first."
    )
  artifact = joblib.load(model_path)
  for key in ("model", "label_encoder"):
    if key not in artifact:
      raise ValueError(f"Model artifact missing '{key}'. Re-train to regenerate file.")
  return artifact["model"], artifact["label_encoder"]


def _ensure_pipeline(model_path: Path = DEFAULT_MODEL_PATH) -> None:
  global _CLASSIFIER, _LABEL_ENCODER, _HANDS, _MODEL_PATH
  if _CLASSIFIER is None or _LABEL_ENCODER is None or model_path != _MODEL_PATH:
    _CLASSIFIER, _LABEL_ENCODER = load_classifier(model_path)
    _MODEL_PATH = model_path
  if _HANDS is None:
    _HANDS = mp.solutions.hands.Hands(
      model_complexity=1,
      max_num_hands=1,
      min_detection_confidence=0.7,
      min_tracking_confidence=0.6,
    )


def close_pipeline() -> None:
  """Release global MediaPipe resources (call when shutting down)."""

  global _HANDS
  if _HANDS is not None:
    _HANDS.close()
    _HANDS = None


def _vector_from_label(label: str) -> Tuple[int, int]:
  mapping = {
    "RIGHT": (1, 0),
    "LEFT": (-1, 0),
    "UP": (0, -1),
    "DOWN": (0, 1),
    "PAUSE": (0, 0),
  }
  return mapping.get(label.upper(), (0, 0))


def predict_gesture(
  frame: np.ndarray,
  *,
  model_path: Path = DEFAULT_MODEL_PATH,
) -> GesturePrediction:
  """Return the current gesture label for the provided BGR frame."""

  _ensure_pipeline(model_path)
  assert _CLASSIFIER is not None and _LABEL_ENCODER is not None and _HANDS is not None

  rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
  rgb.flags.writeable = False
  results = _HANDS.process(rgb)

  if not results.multi_hand_landmarks:
    return GesturePrediction(label="none", confidence=0.0, vector=(0, 0), landmarks=None)

  hand_landmarks = results.multi_hand_landmarks[0]
  feat = extract_features(hand_landmarks.landmark)
  features = np.array(feat, dtype=np.float32).reshape(1, -1)

  try:
    if hasattr(_CLASSIFIER, "predict_proba"):
      probs = _CLASSIFIER.predict_proba(features)[0]
      best_idx = int(np.argmax(probs))
      label = _LABEL_ENCODER.inverse_transform([best_idx])[0]
      confidence = float(probs[best_idx])
    else:
      best_idx = int(_CLASSIFIER.predict(features)[0])
      label = _LABEL_ENCODER.inverse_transform([best_idx])[0]
      confidence = 0.0
  except Exception:
    label = "unknown"
    confidence = 0.0

  return GesturePrediction(
    label=label,
    confidence=confidence,
    vector=_vector_from_label(label),
    landmarks=hand_landmarks,
    is_pause=label.lower() == "pause",
  )


def main() -> None:
  cap = cv2.VideoCapture(0)
  if not cap.isOpened():
    raise RuntimeError("Unable to access default camera")

  mp_drawing = mp.solutions.drawing_utils
  mp_styles = mp.solutions.drawing_styles

  while True:
    ret, frame = cap.read()
    if not ret:
      break

    frame = cv2.flip(frame, 1)
    prediction = predict_gesture(frame)

    if prediction.landmarks is not None:
      mp_drawing.draw_landmarks(
        frame,
        prediction.landmarks,
        mp.solutions.hands.HAND_CONNECTIONS,
        mp_styles.get_default_hand_landmarks_style(),
        mp_styles.get_default_hand_connections_style(),
      )
      annotation = f"{prediction.label.upper()} ({prediction.confidence*100:.1f}%)"
    else:
      annotation = "No hand"

    cv2.putText(
      frame,
      annotation,
      (10, 40),
      cv2.FONT_HERSHEY_SIMPLEX,
      1.0,
      (0, 255, 0) if prediction.landmarks else (0, 0, 255),
      2,
    )

    cv2.imshow("PacVision Gestures", frame)
    if cv2.waitKey(1) & 0xFF == ord("q"):
      break

  cap.release()
  cv2.destroyAllWindows()
  close_pipeline()


if __name__ == "__main__":
  main()