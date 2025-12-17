"""Interactive tool to collect Mediapipe hand landmarks with labels for training."""

import csv
import time
from pathlib import Path
from typing import Iterable, List

import cv2
import mediapipe as mp
import numpy as np
from mediapipe.framework.formats import landmark_pb2

# Allow running this file directly (so `python AI/collect_landmarks.py` works)
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from AI.features import extract_features, feature_names

LABEL_KEYS = {
    ord("1"): "up",
    ord("2"): "down",
    ord("3"): "left",
    ord("4"): "right",
    ord("5"): "pause",
}

OUTPUT_DIR = Path(__file__).resolve().parents[1] / "datasets"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_CSV = OUTPUT_DIR / "hand_landmarks.csv"


# use features.extract_features


def write_header(writer: csv.writer) -> None:
    header = ["label"] + feature_names()
    writer.writerow(header)


def save_sample(label: str, features: List[float]) -> None:
    file_exists = OUTPUT_CSV.exists()
    with OUTPUT_CSV.open("a", newline="") as fh:
        writer = csv.writer(fh)
        if not file_exists:
            write_header(writer)
        writer.writerow([label, *features])


def main() -> None:
    mp_hands = mp.solutions.hands
    mp_drawing = mp.solutions.drawing_utils

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        raise RuntimeError("Unable to access default camera")

    current_label = "up"
    sample_count = 0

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

            overlay = f"Label[{current_label.upper()}] Samples[{sample_count}]"
            overlay += " | Keys 1-5 switch label, C=capture, Q=quit"
            # Dark text for bright backgrounds
            cv2.putText(frame, overlay, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 2)

            if results.multi_hand_landmarks:
                hand_landmarks = results.multi_hand_landmarks[0]
                mp_drawing.draw_landmarks(frame, hand_landmarks, mp_hands.HAND_CONNECTIONS)
            else:
                hand_landmarks = None

            cv2.imshow("Collect hand landmarks", frame)
            key = cv2.waitKey(1) & 0xFF

            if key == ord("q"):
                break
            if key in LABEL_KEYS:
                current_label = LABEL_KEYS[key]
            if key == ord("c") and hand_landmarks is not None:
                features = extract_features(hand_landmarks.landmark)
                save_sample(current_label, features)
                sample_count += 1
                time.sleep(0.1)

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
