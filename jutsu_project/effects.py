"""
effects.py
Visual jutsu effects drawn directly onto OpenCV frames.

  draw_rasengan(frame, center, strength)  → frame
  draw_rasengan_sparks(frame, center, strength) → frame
  draw_chidori(frame, center)             → frame
  draw_chidori_sparks(frame, center)      → frame
"""
import cv2
import numpy as np
import random
import math
import time


# ─── helpers ────────────────────────────────────────────────────────────────

def _overlay_circle(frame, center, radius, color, alpha):
    """Draw a semi-transparent filled circle."""
    overlay = frame.copy()
    cv2.circle(overlay, center, radius, color, -1)
    cv2.addWeighted(overlay, alpha, frame, 1 - alpha, 0, frame)


def _random_point_on_circle(cx, cy, r, jitter=0.15):
    angle = random.uniform(0, 2 * math.pi)
    rad   = r * random.uniform(1 - jitter, 1 + jitter)
    return (int(cx + math.cos(angle) * rad),
            int(cy + math.sin(angle) * rad))


# ─── RASENGAN ────────────────────────────────────────────────────────────────

# Persistent rotation state
_rasengan_angle = 0.0
_rasengan_last_t = time.time()


def draw_rasengan(frame, center: tuple, strength: float) -> np.ndarray:
    """
    Blue spinning chakra sphere.
    strength: 0.0 (just started) → 1.0 (fully charged)
    """
    global _rasengan_angle, _rasengan_last_t

    now = time.time()
    dt = now - _rasengan_last_t
    _rasengan_last_t = now
    _rasengan_angle += dt * (3.0 + strength * 4.0)  # spins faster when charged

    cx, cy = center
    base_r = int(40 + strength * 55)   # 40 → 95 px

    # Sky Blue palette (OpenCV BGR format)
    # RGB(135,206,235) = sky blue → BGR(235,206,135)
    SKY_PALE  = (255, 235, 190)   # very pale sky
    SKY_LIGHT = (255, 215, 160)   # light sky blue
    SKY_MID   = (235, 206, 135)   # classic sky blue
    SKY_VIVID = (220, 180,  60)   # vivid sky
    SKY_DEEP  = (200, 150,  20)   # deep sky blue
    SKY_CORE  = (180, 120,   0)   # deep core

    # ── Glow layers (outer → inner) — SKY BLUE ───────────────────
    for r, col, alpha in [
        (base_r + 30, SKY_PALE,  0.08 * strength),
        (base_r + 18, SKY_LIGHT, 0.15 * strength),
        (base_r + 8,  SKY_MID,   0.28),
        (base_r,      SKY_VIVID, 0.42),
        (base_r - 10, SKY_DEEP,  0.58),
        (base_r - 22, SKY_CORE,  0.72),
    ]:
        if r > 0:
            _overlay_circle(frame, (cx, cy), r, col, alpha)

    # ── Spinning rings — bright sky blue ─────────────────────────
    num_rings = 3
    for ring in range(num_rings):
        ring_angle = _rasengan_angle + ring * (2 * math.pi / num_rings)
        ring_r = base_r - 5
        pts = []
        for seg in range(24):
            a = ring_angle + seg * (2 * math.pi / 24)
            rx = math.cos(a) * ring_r
            ry = math.sin(a) * ring_r * 0.4 * (ring + 1)
            pts.append((int(cx + rx), int(cy + ry)))
        for i in range(len(pts)):
            cv2.line(frame, pts[i], pts[(i + 1) % len(pts)],
                     SKY_LIGHT, 1, cv2.LINE_AA)

    # ── Bright white core ─────────────────────────────────────────
    core_r = max(4, int((base_r - 25) * strength))
    _overlay_circle(frame, (cx, cy), core_r, (255, 255, 255), 0.85 * strength)
    cv2.circle(frame, (cx, cy), core_r, SKY_PALE, 1, cv2.LINE_AA)

    # ── Outer ring outline — sky blue ─────────────────────────────
    cv2.circle(frame, (cx, cy), base_r, SKY_MID, 2, cv2.LINE_AA)

    return frame


def draw_rasengan_sparks(frame, center: tuple, strength: float) -> np.ndarray:
    """Orbiting energy sparks around the rasengan."""
    global _rasengan_angle
    cx, cy = center
    base_r = int(40 + strength * 55)
    n_sparks = int(6 + strength * 10)

    for i in range(n_sparks):
        # Orbit at varying radii
        orbit_r = base_r + random.randint(5, 30)
        a = _rasengan_angle * (1 + i * 0.3) + i * (2 * math.pi / n_sparks)
        sx = int(cx + math.cos(a) * orbit_r)
        sy = int(cy + math.sin(a) * orbit_r * 0.7)
        # Tail
        ta = a - 0.3
        tx = int(cx + math.cos(ta) * orbit_r)
        ty = int(cy + math.sin(ta) * orbit_r * 0.7)
        color = random.choice([(255, 255, 255), (255, 235, 190), (235, 206, 135), (220, 180, 60)])
        cv2.line(frame, (tx, ty), (sx, sy), color, 1, cv2.LINE_AA)
        cv2.circle(frame, (sx, sy), random.randint(1, 3), color, -1, cv2.LINE_AA)

    return frame


# ─── CHIDORI ─────────────────────────────────────────────────────────────────
# Color palette — PURPLE / VIOLET theme
_C_CORE    = (255, 255, 255)        # white hot core
_C_INNER   = (255, 180, 255)        # light purple
_C_MID     = (220,  80, 255)        # vivid purple
_C_OUTER   = (160,  40, 200)        # deep purple
_C_GLOW    = (100,   0, 160)        # dark purple glow
_C_BOLT    = [(255,255,255),(240,180,255),(210,100,255),(180,60,240),(255,220,255)]

_chidori_bolts: list = []


def _make_bolt(cx, cy, length):
    """Jagged lightning bolt radiating outward from center."""
    angle = random.uniform(0, 2 * math.pi)
    pts   = [(cx, cy)]
    x, y  = float(cx), float(cy)
    for _ in range(random.randint(5, 10)):
        step   = random.uniform(12, 30)
        angle += random.uniform(-0.9, 0.9)
        x += math.cos(angle) * step
        y += math.sin(angle) * step
        pts.append((int(x), int(y)))
        if math.hypot(x - cx, y - cy) > length:
            break
    return pts


def draw_chidori(frame, center: tuple) -> np.ndarray:
    """
    Large purple electric chakra burst — bigger, more bolts, vivid purple.
    """
    global _chidori_bolts
    cx, cy = center

    # More bolts, longer reach (was 40–90, now 80–160)
    _chidori_bolts = [_make_bolt(cx, cy, random.randint(80, 160)) for _ in range(28)]

    # ── Outer glow layers (large radius) ─────────────────────────
    for r, col, alpha in [
        (140, _C_GLOW,  0.10),
        (110, _C_OUTER, 0.18),
        ( 80, _C_MID,   0.22),
        ( 50, _C_INNER, 0.30),
        ( 28, _C_CORE,  0.50),
        ( 14, _C_CORE,  0.80),
    ]:
        _overlay_circle(frame, (cx, cy), r, col, alpha)

    # ── Lightning bolts — thick + thin layered ────────────────────
    for bolt in _chidori_bolts:
        color = random.choice(_C_BOLT)
        thick = random.choice([1, 1, 2, 2, 3])
        for i in range(len(bolt) - 1):
            cv2.line(frame, bolt[i], bolt[i + 1], color, thick, cv2.LINE_AA)
        # Bright tip dot
        if bolt:
            cv2.circle(frame, bolt[-1], random.randint(2, 4), _C_INNER, -1, cv2.LINE_AA)

    # ── Pulsing ring outlines ─────────────────────────────────────
    t = time.time()
    pulse = int(abs(math.sin(t * 15)) * 15)
    cv2.circle(frame, (cx, cy), 60 + pulse, _C_MID,   2, cv2.LINE_AA)
    cv2.circle(frame, (cx, cy), 90 + pulse, _C_OUTER, 1, cv2.LINE_AA)

    # ── Bright white core ─────────────────────────────────────────
    cv2.circle(frame, (cx, cy), 16, _C_CORE,  -1, cv2.LINE_AA)
    cv2.circle(frame, (cx, cy), 22, _C_INNER,  2, cv2.LINE_AA)
    cv2.circle(frame, (cx, cy), 30, _C_MID,    1, cv2.LINE_AA)

    return frame


def draw_chidori_sparks(frame, center: tuple) -> np.ndarray:
    """Large purple sparks flying far outward."""
    cx, cy = center
    for _ in range(35):
        angle = random.uniform(0, 2 * math.pi)
        dist  = random.uniform(40, 140)
        ex = int(cx + math.cos(angle) * dist)
        ey = int(cy + math.sin(angle) * dist)
        sx = int(cx + math.cos(angle) * dist * 0.4)
        sy = int(cy + math.sin(angle) * dist * 0.4)
        col = random.choice(_C_BOLT)
        w   = random.choice([1, 1, 2])
        cv2.line(frame, (sx, sy), (ex, ey), col, w, cv2.LINE_AA)
        cv2.circle(frame, (ex, ey), random.randint(2, 4), col, -1, cv2.LINE_AA)
    return frame


# ─── RASENDORI ───────────────────────────────────────────────────────────────
# Combined Jutsu — Big violet sparking ball
# Violet palette (BGR)
_R_PALE   = (255, 200, 255)   # pale violet
_R_LIGHT  = (255, 130, 240)   # light violet
_R_MID    = (230,  60, 210)   # vivid violet
_R_DEEP   = (180,  20, 160)   # deep violet
_R_CORE   = (100,   0, 120)   # dark violet core
_R_WHITE  = (255, 255, 255)   # hot white center
_R_BOLTS  = [(255,255,255),(255,200,255),(240,130,240),(210,60,210),(255,180,255),(200,80,255)]

_rasendori_angle  = 0.0
_rasendori_last_t = time.time()
_rasendori_bolts: list = []


def _make_rasendori_bolt(cx, cy, length):
    """Thicker, more dramatic bolt for Rasendori."""
    angle = random.uniform(0, 2 * math.pi)
    pts   = [(cx, cy)]
    x, y  = float(cx), float(cy)
    for _ in range(random.randint(6, 12)):
        step   = random.uniform(15, 35)
        angle += random.uniform(-1.0, 1.0)
        x += math.cos(angle) * step
        y += math.sin(angle) * step
        pts.append((int(x), int(y)))
        if math.hypot(x - cx, y - cy) > length:
            break
    return pts


def draw_rasendori(frame, center: tuple, strength: float = 1.0) -> np.ndarray:
    """
    RASENDORI — Massive violet spinning ball with lightning.
    Much bigger than Rasengan or Chidori individually.
    strength: 0.0 → 1.0 (for build-up animation)
    """
    global _rasendori_angle, _rasendori_last_t, _rasendori_bolts

    now = time.time()
    dt  = now - _rasendori_last_t
    _rasendori_last_t = now
    _rasendori_angle += dt * 6.0   # fast spin

    cx, cy = center
    base_r = int(80 + strength * 80)   # 80 → 160 px — much bigger than rasengan

    # ── Massive outer glow ────────────────────────────────────────
    for r, col, alpha in [
        (base_r + 70, _R_CORE,  0.08 * strength),
        (base_r + 50, _R_DEEP,  0.14),
        (base_r + 35, _R_MID,   0.20),
        (base_r + 20, _R_LIGHT, 0.28),
        (base_r + 8,  _R_PALE,  0.35),
        (base_r,      _R_MID,   0.45),
        (base_r - 15, _R_LIGHT, 0.55),
        (base_r - 30, _R_PALE,  0.65),
        (base_r - 50, _R_WHITE, 0.80),
    ]:
        if r > 0:
            _overlay_circle(frame, (cx, cy), r, col, alpha)

    # ── Spinning rings (5 rings — denser than rasengan) ───────────
    for ring in range(5):
        ring_angle = _rasendori_angle + ring * (2 * math.pi / 5)
        ring_r     = base_r - ring * 8
        tilt       = 0.3 + ring * 0.15
        pts = []
        for seg in range(32):
            a  = ring_angle + seg * (2 * math.pi / 32)
            rx = math.cos(a) * ring_r
            ry = math.sin(a) * ring_r * tilt
            pts.append((int(cx + rx), int(cy + ry)))
        col = _R_BOLTS[ring % len(_R_BOLTS)]
        for i in range(len(pts)):
            cv2.line(frame, pts[i], pts[(i+1) % len(pts)], col, 1, cv2.LINE_AA)

    # ── Lightning bolts (40 bolts — massive storm) ────────────────
    _rasendori_bolts = [
        _make_rasendori_bolt(cx, cy, random.randint(100, 200))
        for _ in range(40)
    ]
    for bolt in _rasendori_bolts:
        col   = random.choice(_R_BOLTS)
        thick = random.choice([1, 2, 2, 3])
        for i in range(len(bolt) - 1):
            cv2.line(frame, bolt[i], bolt[i+1], col, thick, cv2.LINE_AA)
        if bolt:
            cv2.circle(frame, bolt[-1], random.randint(2, 5), _R_LIGHT, -1, cv2.LINE_AA)

    # ── Pulsing shockwave rings ───────────────────────────────────
    t     = time.time()
    pulse = int(abs(math.sin(t * 12)) * 25)
    for ring_r, col, w in [
        (base_r + 10 + pulse,      _R_MID,   2),
        (base_r + 30 + pulse,      _R_DEEP,  1),
        (base_r + 55 + pulse // 2, _R_CORE,  1),
    ]:
        cv2.circle(frame, (cx, cy), ring_r, col, w, cv2.LINE_AA)

    # ── Blazing white + violet core ───────────────────────────────
    cv2.circle(frame, (cx, cy), 22, _R_WHITE,  -1, cv2.LINE_AA)
    cv2.circle(frame, (cx, cy), 30, _R_PALE,    2, cv2.LINE_AA)
    cv2.circle(frame, (cx, cy), 40, _R_LIGHT,   2, cv2.LINE_AA)
    cv2.circle(frame, (cx, cy), 52, _R_MID,     1, cv2.LINE_AA)

    return frame


def draw_rasendori_sparks(frame, center: tuple, strength: float = 1.0) -> np.ndarray:
    """Massive violet spark storm flying very far out."""
    cx, cy = center
    base_r = int(80 + strength * 80)

    for _ in range(55):   # many more sparks than chidori
        angle = random.uniform(0, 2 * math.pi)
        dist  = random.uniform(base_r + 20, base_r + 180)
        ex = int(cx + math.cos(angle) * dist)
        ey = int(cy + math.sin(angle) * dist)
        sx = int(cx + math.cos(angle) * (base_r - 10))
        sy = int(cy + math.sin(angle) * (base_r - 10))
        col = random.choice(_R_BOLTS)
        w   = random.choice([1, 1, 2, 2, 3])
        cv2.line(frame, (sx, sy), (ex, ey), col, w, cv2.LINE_AA)
        cv2.circle(frame, (ex, ey), random.randint(2, 5), col, -1, cv2.LINE_AA)

    return frame

