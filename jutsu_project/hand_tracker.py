"""
hand_tracker.py  —  MediaPipe 0.10+ Tasks API
==============================================
Auto-downloads hand_landmarker.task on first run (~9MB).
Returns same interface as before:
  frame, hands  where each hand = {"label": "Left"/"Right", "points": [(x,y),...]}
"""

import os
import sys
import urllib.request
import cv2
import numpy as np
import mediapipe as mp
from mediapipe.tasks.python            import BaseOptions
from mediapipe.tasks.python.vision     import (
    HandLandmarker,
    HandLandmarkerOptions,
    RunningMode,
)

# ── Model file ────────────────────────────────────────────────────────────────
_MODEL_URL  = (
    "https://storage.googleapis.com/mediapipe-models/"
    "hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"
)
_MODEL_NAME = "hand_landmarker.task"
_MODEL_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), _MODEL_NAME)


def _ensure_model():
    if os.path.exists(_MODEL_PATH):
        return
    print(f"[HandTracker] Downloading model (~9 MB) -> {_MODEL_PATH}")
    try:
        urllib.request.urlretrieve(_MODEL_URL, _MODEL_PATH, reporthook=_dl_progress)
        print()  # newline after progress
    except Exception as e:
        if os.path.exists(_MODEL_PATH):
            os.remove(_MODEL_PATH)
        raise RuntimeError(
            f"[HandTracker] Could not download model.\n"
            f"  Manually download from:\n  {_MODEL_URL}\n"
            f"  Save as: {_MODEL_PATH}\n"
            f"  Original error: {e}"
        )


def _dl_progress(count, block, total):
    pct = min(100, int(count * block * 100 / total))
    bar = "X" * (pct // 4) + "." * (25 - pct // 4)
    sys.stdout.write(f"\r  [{bar}] {pct}%")
    sys.stdout.flush()


# ── Connection indices for manual drawing ─────────────────────────────────────
_CONNECTIONS = [
    (0,1),(1,2),(2,3),(3,4),
    (0,5),(5,6),(6,7),(7,8),
    (5,9),(9,10),(10,11),(11,12),
    (9,13),(13,14),(14,15),(15,16),
    (13,17),(17,18),(18,19),(19,20),
    (0,17),
]


class HandTracker:
    def __init__(self, max_hands: int = 2,
                 detection_conf: float = 0.7,
                 tracking_conf: float  = 0.6):
        _ensure_model()
        opts = HandLandmarkerOptions(
            base_options            = BaseOptions(model_asset_path=_MODEL_PATH),
            running_mode            = RunningMode.VIDEO,
            num_hands               = max_hands,
            min_hand_detection_confidence = detection_conf,
            min_hand_presence_confidence  = detection_conf,
            min_tracking_confidence       = tracking_conf,
        )
        self._landmarker = HandLandmarker.create_from_options(opts)
        self._ts_ms      = 0

    def get_hand_landmarks(self, frame):
        """
        Process one BGR frame.
        Returns (annotated_frame, hands_list).
        hands_list entries: {"label": str, "points": [(x,y)x21]}
        """
        h, w = frame.shape[:2]

        rgb    = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_img = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)

        self._ts_ms += 1
        result = self._landmarker.detect_for_video(mp_img, self._ts_ms)

        hands = []
        for lm_list, handedness_list in zip(
            result.hand_landmarks,
            result.handedness,
        ):
            label  = handedness_list[0].category_name
            points = [
                (int(lm.x * w), int(lm.y * h))
                for lm in lm_list
            ]

            # Draw skeleton
            for a, b in _CONNECTIONS:
                cv2.line(frame, points[a], points[b], (180, 180, 180), 1, cv2.LINE_AA)
            for pt in points:
                cv2.circle(frame, pt, 3, (255, 255, 255), -1, cv2.LINE_AA)

            hands.append({"label": label, "points": points})

        return frame, hands

    def close(self):
        self._landmarker.close()
