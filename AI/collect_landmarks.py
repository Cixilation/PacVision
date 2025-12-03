"""Interactive Mediapipe data collector for arrow gesture labels."""

import csv
import time
from pathlib import Path
from typing import Iterable, List

import cv2
import mediapipe as mp
import numpy as np
from mediapipe.framework.formats import landmark_pb2

LABEL_KEYS = {
    ord("1"): "up",
    ord("2"): "down",
    ord("3"): "left",
    ord("4"): "right",
}

OUTPUT_DIR = Path(__file__).resolve().parents[1] / "datasets"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_CSV = OUTPUT_DIR / "hand_landmarks.csv"


def flatten_landmarks(landmarks: Iterable[landmark_pb2.NormalizedLandmark]) -> List[float]:
    coords = np.array([(lm.x, lm.y, lm.z) for lm in landmarks], dtype=np.float32)
    origin = coords[0]
    coords -= origin
    scale = np.max(np.abs(coords))
    if scale > 0:
        coords /= scale
    return coords.flatten().round(6).tolist()


def write_header(writer: csv.writer) -> None:
    header = ["label"]
    for i in range(21):
        header.extend([f"x{i}", f"y{i}", f"z{i}"])
    writer.writerow(header)


def save_sample(label: str, features: List[float]) -> None:
    file_exists = OUTPUT_CSV.exists()
    with OUTPUT_CSV.open("a", newline="") as f:
        writer = csv.writer(f)
        if not file_exists:
            write_header(writer)
        writer.writerow([label, *features])


def main() -> None:
    mp_hands = mp.solutions.hands
    mp_drawing = mp.solutions.drawing_utils
    current_label = "up"
    sample_count = 0

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        raise RuntimeError("Unable to access default camera")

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

            info = f"Label[{current_label}] Samples[{sample_count}] (1-4 to switch, c=save, q=quit)"
            cv2.putText(
                frame,
                info,
                (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (255, 255, 255),
                2,
            )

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
                features = flatten_landmarks(hand_landmarks.landmark)
                save_sample(current_label, features)
                sample_count += 1
                time.sleep(0.1)

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
