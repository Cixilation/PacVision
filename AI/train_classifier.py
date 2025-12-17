"""Train arrow-direction classifier from MediaPipe landmark CSV."""

import argparse
import json
from pathlib import Path
from typing import List, Tuple

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    precision_recall_fscore_support,
)
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATASET = PROJECT_ROOT / "datasets" / "hand_landmarks.csv"
MODELS_DIR = Path(__file__).resolve().parent / "models"
MODELS_DIR.mkdir(exist_ok=True)
DEFAULT_MODEL_PATH = MODELS_DIR / "gesture_classifier.joblib"
DEFAULT_METRICS_PATH = MODELS_DIR / "gesture_metrics.json"


def load_dataset(path: Path) -> Tuple[np.ndarray, np.ndarray, List[str]]:
    if not path.exists():
        raise FileNotFoundError(f"Dataset not found: {path}")

    df = pd.read_csv(path)
    if df.empty:
        raise ValueError("Dataset is empty; record samples with collect_landmarks.py first")
    if "label" not in df.columns:
        raise ValueError("Dataset must contain a 'label' column")

    feature_cols = [c for c in df.columns if c != "label"]
    X = df[feature_cols].to_numpy(dtype=np.float32)
    y = df["label"].to_numpy()
    return X, y, feature_cols


def train_model(
    X: np.ndarray,
    y: np.ndarray,
    *,
    test_size: float,
    n_estimators: int,
) -> Tuple[RandomForestClassifier, LabelEncoder, dict]:
    encoder = LabelEncoder()
    y_encoded = encoder.fit_transform(y)

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y_encoded,
        test_size=test_size,
        stratify=y_encoded,
        random_state=42,
    )

    clf = RandomForestClassifier(
        n_estimators=n_estimators,
        random_state=42,
        class_weight="balanced",
        n_jobs=-1,
    )
    clf.fit(X_train, y_train)

    y_pred = clf.predict(X_test)
    accuracy = accuracy_score(y_test, y_pred)
    precision_macro, recall_macro, f1_macro, _ = precision_recall_fscore_support(
        y_test, y_pred, average="macro", zero_division=0
    )
    precision_weighted, recall_weighted, f1_weighted, _ = precision_recall_fscore_support(
        y_test, y_pred, average="weighted", zero_division=0
    )
    report = classification_report(y_test, y_pred, target_names=encoder.classes_, zero_division=0)
    matrix = confusion_matrix(y_test, y_pred).tolist()

    metrics = {
        "accuracy": accuracy,
        "precision_macro": precision_macro,
        "recall_macro": recall_macro,
        "f1_macro": f1_macro,
        "precision_weighted": precision_weighted,
        "recall_weighted": recall_weighted,
        "f1_weighted": f1_weighted,
        "classification_report": report,
        "confusion_matrix": matrix,
        "labels": encoder.classes_.tolist(),
    }
    return clf, encoder, metrics


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--dataset",
        type=Path,
        default=DEFAULT_DATASET,
        help=f"Path to landmark CSV (default: {DEFAULT_DATASET})",
    )
    parser.add_argument(
        "--model-out",
        type=Path,
        default=DEFAULT_MODEL_PATH,
        help=f"Path to save trained model (default: {DEFAULT_MODEL_PATH})",
    )
    parser.add_argument(
        "--metrics-out",
        type=Path,
        default=DEFAULT_METRICS_PATH,
        help=f"Path to save metrics JSON (default: {DEFAULT_METRICS_PATH})",
    )
    parser.add_argument(
        "--test-size",
        type=float,
        default=0.2,
        help="Fraction of samples used for validation (default: 0.2). Use 0.2 for an 80/20 split.",
    )
    parser.add_argument(
        "--estimators",
        type=int,
        default=300,
        help="Number of trees for the random forest (default: 300)",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    X, y, feature_names = load_dataset(args.dataset)
    clf, encoder, metrics = train_model(
        X,
        y,
        test_size=args.test_size,
        n_estimators=args.estimators,
    )

    artifact = {
        "model": clf,
        "label_encoder": encoder,
        "feature_names": feature_names,
    }
    joblib.dump(artifact, args.model_out)
    args.metrics_out.write_text(json.dumps(metrics, indent=2))

    print(f"Saved model to {args.model_out}")
    print(f"Saved metrics to {args.metrics_out}")
    print(f"Validation accuracy: {metrics['accuracy']:.3f}")
    print(f"Precision (macro/weighted): {metrics['precision_macro']:.3f} / {metrics['precision_weighted']:.3f}")
    print(f"Recall (macro/weighted):    {metrics['recall_macro']:.3f} / {metrics['recall_weighted']:.3f}")
    print(f"F1 (macro/weighted):        {metrics['f1_macro']:.3f} / {metrics['f1_weighted']:.3f}")


if __name__ == "__main__":
    main()
