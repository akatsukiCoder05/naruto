"""
gesture_logic.py
Gesture detection helpers:
  - get_palm_center : returns (x, y) center of palm
  - is_open_palm    : True when all fingers extended
  - is_fist         : True when all fingers curled
  - MotionTracker   : tracks speed of a point over time
  - smooth_point    : exponential moving average smoothing
"""
import time
import math


# ──────────────────────────────────────────────
# Landmark indices (MediaPipe 21-point hand)
# ──────────────────────────────────────────────
WRIST        = 0
THUMB_TIP    = 4
INDEX_TIP    = 8;  INDEX_MCP  = 5
MIDDLE_TIP   = 12; MIDDLE_MCP = 9
RING_TIP     = 16; RING_MCP   = 13
PINKY_TIP    = 20; PINKY_MCP  = 17


def get_palm_center(points: list) -> tuple:
    """Average of wrist + 4 MCP knuckles = stable palm center."""
    idxs = [WRIST, INDEX_MCP, MIDDLE_MCP, RING_MCP, PINKY_MCP]
    xs = [points[i][0] for i in idxs]
    ys = [points[i][1] for i in idxs]
    return (int(sum(xs) / len(xs)), int(sum(ys) / len(ys)))


def _dist(a, b) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


def is_open_palm(points: list) -> bool:
    """
    Returns True if all 4 fingers are extended (tip above MCP along y-axis).
    Works for both left and right hands facing camera.
    """
    finger_pairs = [
        (INDEX_TIP,  INDEX_MCP),
        (MIDDLE_TIP, MIDDLE_MCP),
        (RING_TIP,   RING_MCP),
        (PINKY_TIP,  PINKY_MCP),
    ]
    extended = sum(1 for tip, mcp in finger_pairs if points[tip][1] < points[mcp][1])
    return extended >= 3   # 3-of-4 tolerance for natural hand angle


def is_fist(points: list) -> bool:
    """
    Robust fist detection.
    Uses 3 independent checks per finger — needs 2/3 to pass per finger,
    needs 3/4 fingers curled overall. Works at angles and partial visibility.
    """
    pip_joints  = [6, 10, 14, 18]   # PIP (middle) joints
    finger_tips = [INDEX_TIP, MIDDLE_TIP, RING_TIP, PINKY_TIP]
    mcp_joints  = [INDEX_MCP, MIDDLE_MCP, RING_MCP, PINKY_MCP]

    palm      = get_palm_center(points)
    wrist     = points[WRIST]
    palm_span = _dist(wrist, points[MIDDLE_MCP])

    curled_count = 0
    for tip_idx, pip_idx, mcp_idx in zip(finger_tips, pip_joints, mcp_joints):
        tip = points[tip_idx]
        pip = points[pip_idx]
        mcp = points[mcp_idx]

        check1 = tip[1] > pip[1]                               # tip below PIP joint
        check2 = _dist(tip, wrist) < _dist(mcp, wrist) * 1.1  # tip no farther than knuckle
        check3 = _dist(tip, palm)  < palm_span * 1.1           # tip near palm

        if (check1 + check2 + check3) >= 2:
            curled_count += 1

    return curled_count >= 3


def smooth_point(prev, curr, alpha: float = 0.75):
    """
    Exponential moving average: new = alpha*curr + (1-alpha)*prev
    Returns curr unchanged on first call (prev is None).
    """
    if prev is None:
        return curr
    x = int(alpha * curr[0] + (1 - alpha) * prev[0])
    y = int(alpha * curr[1] + (1 - alpha) * prev[1])
    return (x, y)


class MotionTracker:
    """Tracks pixel-per-second speed of a moving point."""

    def __init__(self, history: int = 5):
        self._history = history
        self._positions: list = []
        self._times: list = []

    def get_speed(self, point: tuple) -> float:
        """Call once per frame with current point; returns px/s speed."""
        now = time.time()
        self._positions.append(point)
        self._times.append(now)

        # Keep only recent history
        if len(self._positions) > self._history:
            self._positions.pop(0)
            self._times.pop(0)

        if len(self._positions) < 2:
            return 0.0

        dt = self._times[-1] - self._times[0]
        if dt < 1e-6:
            return 0.0

        total_dist = sum(
            _dist(self._positions[i], self._positions[i - 1])
            for i in range(1, len(self._positions))
        )
        return total_dist / dt

    def reset(self):
        self._positions.clear()
        self._times.clear()
