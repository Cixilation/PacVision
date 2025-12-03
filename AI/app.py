"""Real-time Mediapipe inference that loads the trained gesture classifier."""

from pathlib import Path
from typing import Iterable

import cv2
import joblib
import mediapipe as mp
import numpy as np
from mediapipe.framework.formats import landmark_pb2

MODELS_DIR = Path(__file__).resolve().parent / "models"
DEFAULT_MODEL_PATH = MODELS_DIR / "gesture_classifier.joblib"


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


# def main() -> None:
def main() -> None:
  classifier, label_encoder = load_classifier()

  cap = cv2.VideoCapture(0)
  if not cap.isOpened():
    raise RuntimeError("Unable to access default camera")

  mp_hands = mp.solutions.hands
  mp_drawing = mp.solutions.drawing_utils
  mp_styles = mp.solutions.drawing_styles

  with mp_hands.Hands(
    model_complexity=1,
    max_num_hands=1,
    min_detection_confidence=0.7,
    min_tracking_confidence=0.6,
  ) as hands:
    while True:
      ret, frame = cap.read()
      if not ret:
        break

      frame = cv2.flip(frame, 1)
      rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
      rgb.flags.writeable = False
      results = hands.process(rgb)

      if results.multi_hand_landmarks:
        hand_landmarks = results.multi_hand_landmarks[0]
        mp_drawing.draw_landmarks(
          frame,
          hand_landmarks,
          mp_hands.HAND_CONNECTIONS,
          mp_styles.get_default_hand_landmarks_style(),
          mp_styles.get_default_hand_connections_style(),
        )

        features = normalize_landmarks(hand_landmarks.landmark).reshape(1, -1)
        try:
          if hasattr(classifier, "predict_proba"):
            probs = classifier.predict_proba(features)[0]
            best_idx = int(np.argmax(probs))
            label = label_encoder.inverse_transform([best_idx])[0]
            confidence = float(probs[best_idx])
          else:
            best_idx = int(classifier.predict(features)[0])
            label = label_encoder.inverse_transform([best_idx])[0]
            confidence = 0.0
        except Exception:
          label = "Unknown"
          confidence = 0.0

        # annotation = f"{label.upper()} ({confidence*100:.1f}%)"
        if label.upper() == "RIGHT":
          annotation = (1, 0)
        elif label.upper() == "LEFT":
          annotation = (-1, 0)
        elif label.upper() == "UP":
            annotation = (0, -1)
        elif label.upper() == "DOWN":
            annotation = (0, 1)

        cv2.putText(
          frame,
          str(annotation),
          (10, 40),
          cv2.FONT_HERSHEY_SIMPLEX,
          1.0,
          (0, 255, 0),
          2,
        )
      else:
        cv2.putText(
          frame,
          "No hand",
          (10, 40),
          cv2.FONT_HERSHEY_SIMPLEX,
          1.0,
          (0, 0, 255),
          2,
        )

      cv2.imshow("PacVision Gestures", frame)
      if cv2.waitKey(1) & 0xFF == ord("q"):
        break

  cap.release()
  cv2.destroyAllWindows()


if __name__ == "__main__":
  main()