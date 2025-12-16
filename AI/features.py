
from typing import Iterable, List

import math
import numpy as np
from mediapipe.framework.formats import landmark_pb2


def _to_array(landmarks: Iterable[landmark_pb2.NormalizedLandmark]) -> np.ndarray:
    coords = np.array([(lm.x, lm.y, lm.z) for lm in landmarks], dtype=np.float32)
    return coords


def normalize_coords(coords: np.ndarray) -> np.ndarray:
    """Translate so wrist (index 0) is origin and scale by max abs coordinate."""
    origin = coords[0]
    coords = coords - origin
    scale = np.max(np.abs(coords))
    if scale > 0:
        coords = coords / scale
    return coords


def _euclidean(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.linalg.norm(a - b))


def _angle_between(a: np.ndarray, b: np.ndarray) -> float:
    """Return angle in radians between vectors a and b."""
    da = a / (np.linalg.norm(a) + 1e-9)
    db = b / (np.linalg.norm(b) + 1e-9)
    cosv = float(np.dot(da, db))
    cosv = max(-1.0, min(1.0, cosv))
    return math.acos(cosv)


FINGERTIP_IDS = [4, 8, 12, 16, 20]
FINGER_MCP = [2, 5, 9, 13, 17]  # approximate mcp for thumb,index,middle,ring,pinky
FINGER_PIP = [3, 6, 10, 14, 18]


def extract_features(landmarks: Iterable[landmark_pb2.NormalizedLandmark]) -> List[float]:
    """
    Features = [63 normalized coords (x0,y0,z0,...,x20,y20,z20),
                5 fingertip-to-wrist distance ratios,
                5 finger angles at PIP/MCP approximations (radians)].
    """
    coords = _to_array(landmarks)  # shape (21,3)
    norm = normalize_coords(coords)

    flat_coords = norm.flatten().tolist()

    wrist = norm[0]

    # compute hand span (max pairwise distance on xy plane as scale proxy)
    xy = norm[:, :2]
    dists = np.linalg.norm(xy[:, None, :] - xy[None, :, :], axis=-1)
    hand_span = float(np.max(dists)) if dists.size else 1.0
    if hand_span <= 1e-6:
        hand_span = 1.0

    # fingertip-to-wrist ratios
    tip_ratios = []
    for tid in FINGERTIP_IDS:
        tip = norm[tid]
        dist = _euclidean(tip[:2], wrist[:2])
        tip_ratios.append(dist / hand_span)

    # simple finger angles: angle between vector (pip->mcp) and (pip->tip)
    angles = []
    for mcp_id, pip_id, tip_id in zip(FINGER_MCP, FINGER_PIP, FINGERTIP_IDS):
        v1 = norm[mcp_id] - norm[pip_id]
        v2 = norm[tip_id] - norm[pip_id]
        ang = _angle_between(v1[:3], v2[:3])
        angles.append(ang)

    return flat_coords + tip_ratios + angles


def feature_names() -> List[str]:
    names = []
    for i in range(21):
        names.extend([f"x{i}", f"y{i}", f"z{i}"])
    for tid in FINGERTIP_IDS:
        names.append(f"tip_dist_ratio_{tid}")
    for idx, tid in enumerate(FINGERTIP_IDS):
        names.append(f"finger_angle_{idx}_{tid}")
    return names
