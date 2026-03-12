"""
Naruto Jutsu Tracker — main.py
================================
Right hand (open palm)          → RASENGAN  (charge up + blue spiral)
Left  hand (fist + fast move)   → CHIDORI   (electric lightning burst)
Both hands together             → COMBINED  (Rasengan-Chidori fusion!)

Controls
--------
  ESC  – quit
  R    – reset all state
  python main.py [camera_index]   (default: 0)
"""

import os
import sys
import time
import wave
import struct
import threading

import cv2
import numpy as np

from hand_tracker  import HandTracker
from gesture_logic import (
    get_palm_center,
    is_open_palm,
    is_fist,
    MotionTracker,
    smooth_point,
)
from effects import (
    draw_rasengan,
    draw_rasengan_sparks,
    draw_chidori,
    draw_chidori_sparks,
    draw_rasendori,
    draw_rasendori_sparks,
)

# ──────────────────────────────────────────────
#  TUNING CONSTANTS  (edit freely)
# ──────────────────────────────────────────────
SMOOTH_ALPHA          = 0.75   # hand position smoothing (0=sluggish, 1=raw)
RASENGAN_CHARGE_TIME  = 1.4    # seconds to reach full strength
RASENGAN_SOUND_DELAY  = 0.3    # seconds hold before sound plays
CHIDORI_SPEED_THRESH  = 120    # px/s minimum speed to trigger chidori (was 200, easier now)
CHIDORI_COOLDOWN      = 0.6    # seconds between chidori triggers
CHIDORI_VISIBLE_DUR   = 0.55   # seconds chidori stays visible (was 0.30, longer now)
COMBINED_THRESHOLD    = 0.6    # rasengan charge needed for combined jutsu

# ──────────────────────────────────────────────
#  BASE PATHS
# ──────────────────────────────────────────────
BASE_DIR     = os.path.dirname(os.path.abspath(__file__))
SOUNDS_DIR   = os.path.join(BASE_DIR, "assets", "sounds")
RASENGAN_WAV = os.path.join(SOUNDS_DIR, "rasengan_loop.wav")
CHIDORI_WAV  = os.path.join(SOUNDS_DIR, "chidori_loop.wav")


# ──────────────────────────────────────────────
#  MINIMAL AUDIO PLAYER (no pygame needed)
# ──────────────────────────────────────────────
try:
    import pygame
    pygame.mixer.init(frequency=44100, size=-16, channels=1, buffer=512)
    _USE_PYGAME = True
except Exception:
    _USE_PYGAME = False

class _SoundPlayer:
    """Thin wrapper: tries pygame, falls back to silent stub."""
    def __init__(self, path):
        self._sound = None
        self._playing = False
        if _USE_PYGAME and os.path.exists(path):
            try:
                self._sound = pygame.mixer.Sound(path)
                self._sound.set_volume(0.8)
            except Exception:
                pass

    def play_loop(self):
        if self._sound and not self._playing:
            self._sound.play(-1)
            self._playing = True

    def stop(self):
        if self._sound and self._playing:
            self._sound.stop()
            self._playing = False

    @property
    def playing(self):
        return self._playing


rasengan_sfx = _SoundPlayer(RASENGAN_WAV)
chidori_sfx  = _SoundPlayer(CHIDORI_WAV)


# ──────────────────────────────────────────────
#  CAMERA INIT
# ──────────────────────────────────────────────
cam_index = int(sys.argv[1]) if len(sys.argv) > 1 else 0
cap = cv2.VideoCapture(cam_index)
if not cap.isOpened():
    print(f"[ERROR] Cannot open camera {cam_index}. Try: python main.py 1")
    raise SystemExit(1)

cap.set(cv2.CAP_PROP_FRAME_WIDTH,  1280)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

tracker      = HandTracker(max_hands=2, detection_conf=0.7, tracking_conf=0.6)

# ──────────────────────────────────────────────
#  MOTION TRACKERS
# ──────────────────────────────────────────────
right_motion = MotionTracker()
left_motion  = MotionTracker()

# ──────────────────────────────────────────────
#  STATE
# ──────────────────────────────────────────────
right_smooth   = None
left_smooth    = None

rasengan_start   = None   # time when open palm first held
chidori_last_t   = 0.0    # last time chidori triggered
rasendori_start  = None   # time when combined jutsu started


# ──────────────────────────────────────────────
#  UI HELPERS
# ──────────────────────────────────────────────
FONT       = cv2.FONT_HERSHEY_SIMPLEX
FONT_BOLD  = cv2.FONT_HERSHEY_DUPLEX

def put_shadow(frame, text, pos, scale, color, thickness=2):
    """Text with drop-shadow for readability."""
    x, y = pos
    cv2.putText(frame, text, (x+2, y+2), FONT, scale, (0,0,0), thickness+1, cv2.LINE_AA)
    cv2.putText(frame, text, pos,         FONT, scale, color,   thickness,   cv2.LINE_AA)

def draw_hud(frame, rasengan_strength, chidori_active, combined, rasendori_strength=0.0):
    h, w = frame.shape[:2]

    # ── charge bar (Rasengan) — hide during combined ───────────────
    if rasengan_strength > 0 and not combined:
        bar_w = int(220 * rasengan_strength)
        cv2.rectangle(frame, (20, h-75), (240, h-58), (30,30,30), -1)
        col = (int(255*(1-rasengan_strength)), int(100+155*rasengan_strength), 255)
        cv2.rectangle(frame, (20, h-75), (20+bar_w, h-58), col, -1)
        cv2.rectangle(frame, (20, h-75), (240, h-58), (80,80,80), 1)
        put_shadow(frame, f"Rasengan {int(rasengan_strength*100)}%",
                   (20, h-45), 0.55, (200, 220, 255))

    # ── hint text ─────────────────────────────────────────────────
    if not combined:
        put_shadow(frame, "Right open palm = Rasengan (Sky Blue)",
                   (20, h-90), 0.55, (235, 206, 135), 1)
        put_shadow(frame, "Left open palm  = Chidori  (Purple)",
                   (20, h-68), 0.55, (220, 80, 255), 1)
        put_shadow(frame, "Both open palms = RASENDORI! | ESC = quit",
                   (20, h-46), 0.50, (200, 100, 255), 1)

    # ── RASENDORI active — full screen treatment ───────────────────
    if combined:
        t = time.time()

        # Flashing violet border around screen
        flash_alpha = abs(math.sin(t * 10)) * 0.25
        border = frame.copy()
        cv2.rectangle(border, (0, 0), (w, h), (230, 60, 210), 30)
        cv2.addWeighted(border, flash_alpha, frame, 1 - flash_alpha, 0, frame)

        # Build-up charge bar for rasendori
        if rasendori_strength < 1.0:
            bar_w = int((w - 40) * rasendori_strength)
            cv2.rectangle(frame, (20, h-22), (w-20, h-8), (40,0,60), -1)
            cv2.rectangle(frame, (20, h-22), (20+bar_w, h-8), (230,60,210), -1)
            put_shadow(frame, "RASENDORI CHARGING...",
                       (20, h-28), 0.6, (255, 180, 255), 1)

        # Big title flash
        flash = abs(math.sin(t * 7)) > 0.4
        if flash:
            text  = "RASENDORI !!"
            scale = 1.8
            (tw, th), _ = cv2.getTextSize(text, FONT_BOLD, scale, 3)
            tx = (w - tw) // 2
            ty = int(h * 0.18)
            # Dark violet backing
            overlay = frame.copy()
            cv2.rectangle(overlay, (tx-25, ty-th-20), (tx+tw+25, ty+20),
                          (40, 0, 60), -1)
            cv2.addWeighted(overlay, 0.75, frame, 0.25, 0, frame)
            # Outer glow text
            cv2.putText(frame, text, (tx+3, ty+3), FONT_BOLD, scale,
                        (0, 0, 0), 7, cv2.LINE_AA)
            cv2.putText(frame, text, (tx, ty), FONT_BOLD, scale,
                        (255, 150, 255), 4, cv2.LINE_AA)
            cv2.putText(frame, text, (tx, ty), FONT_BOLD, scale,
                        (255, 255, 255), 1, cv2.LINE_AA)


import math  # needed for HUD


# ──────────────────────────────────────────────
#  MAIN LOOP
# ──────────────────────────────────────────────
def process_right_hand(frame, points, current_time):
    """Handle Rasengan logic for right hand. Returns updated state dict."""
    global rasengan_start

    raw    = get_palm_center(points)
    right_smooth_new = smooth_point(right_smooth, raw, SMOOTH_ALPHA)
    center = right_smooth_new

    right_motion.get_speed(center)   # update internal tracker

    # label
    put_shadow(frame, "Right", (center[0]-30, center[1]-22), 0.55, (80, 255, 80))
    cv2.circle(frame, center, 5, (80, 255, 80), -1)

    strength = 0.0
    if is_open_palm(points):
        if rasengan_start is None:
            rasengan_start = current_time
        hold = current_time - rasengan_start
        strength = min(hold / RASENGAN_CHARGE_TIME, 1.0)

        frame = draw_rasengan(frame, center, strength)
        frame = draw_rasengan_sparks(frame, center, strength)

        put_shadow(frame, "RASENGAN", (30, 50), 1.0, (100, 200, 255), 2)
        put_shadow(frame, f"Charge: {hold:.1f}s", (30, 82), 0.65, (200, 230, 255))

        if hold > RASENGAN_SOUND_DELAY:
            rasengan_sfx.play_loop()
    else:
        rasengan_start = None
        rasengan_sfx.stop()

    return right_smooth_new, strength


def process_left_hand(frame, points, current_time):
    """Handle Chidori logic for left hand — open palm triggers Chidori."""
    global chidori_last_t

    raw   = get_palm_center(points)
    left_smooth_new = smooth_point(left_smooth, raw, SMOOTH_ALPHA)
    center = left_smooth_new

    left_motion.get_speed(center)   # keep tracker updated

    put_shadow(frame, "Left", (center[0]-25, center[1]-22), 0.55, (255, 255, 80))
    cv2.circle(frame, center, 5, (255, 255, 80), -1)

    # Trigger: open palm on left hand = Chidori (keeps firing while held)
    if is_open_palm(points):
        chidori_last_t = current_time   # keep refreshing while palm is open
        chidori_sfx.play_loop()
    else:
        chidori_sfx.stop()

    # Visible while open palm held
    if (current_time - chidori_last_t) < CHIDORI_VISIBLE_DUR:
        frame = draw_chidori(frame, center)
        frame = draw_chidori_sparks(frame, center)
        put_shadow(frame, "CHIDORI", (30, 120), 1.0, (220, 80, 255), 2)

    return left_smooth_new


print("[INFO] Jutsu Tracker started. Show your hands!")
print("[INFO] ESC to quit  |  R to reset state")

rasendori_strength = 0.0   # current build-up (0.0 → 1.0)

try:
    while True:
        ok, frame = cap.read()
        if not ok:
            print("[ERROR] Failed to read frame.")
            break

        frame = cv2.flip(frame, 1)
        frame, hands = tracker.get_hand_landmarks(frame)

        current_time  = time.time()
        right_seen    = False
        left_seen     = False
        cur_strength  = 0.0
        chidori_on    = False
        right_center  = None
        left_center   = None

        for hand in hands:
            label  = hand["label"]
            points = hand["points"]

            if label == "Right":
                right_seen = True
                right_smooth, cur_strength = process_right_hand(frame, points, current_time)
                right_center = right_smooth

            elif label == "Left":
                left_seen = True
                left_smooth = process_left_hand(frame, points, current_time)
                left_center = left_smooth
                chidori_on = (current_time - chidori_last_t) < CHIDORI_VISIBLE_DUR

        # ── RASENDORI — combined jutsu ────────────────────────────
        combined = (right_seen and left_seen
                    and cur_strength >= COMBINED_THRESHOLD
                    and chidori_on)

        if combined:
            # Build-up timer
            if rasendori_start is None:
                rasendori_start = current_time
            rasendori_hold     = current_time - rasendori_start
            rasendori_strength = min(rasendori_hold / 1.2, 1.0)

            # Draw at midpoint between both hands
            if right_center and left_center:
                mid = (
                    (right_center[0] + left_center[0]) // 2,
                    (right_center[1] + left_center[1]) // 2,
                )
            else:
                mid = right_center or left_center

            frame = draw_rasendori(frame, mid, rasendori_strength)
            frame = draw_rasendori_sparks(frame, mid, rasendori_strength)

            # Stop individual sfx, play chidori as rasendori sound
            rasengan_sfx.stop()
            chidori_sfx.play_loop()
        else:
            rasendori_start = None
            rasendori_strength = 0.0

        # ── Reset if hand lost ────────────────────────────────
        if not right_seen:
            right_smooth   = None
            rasengan_start = None
            rasengan_sfx.stop()

        if not left_seen:
            left_smooth = None

        if not combined:
            rasendori_start = None

        # ── Draw HUD ──────────────────────────────────────────
        draw_hud(frame, cur_strength, chidori_on, combined,
                 rasendori_strength if combined else 0.0)

        cv2.imshow("Naruto Jutsu Tracker", frame)

        key = cv2.waitKey(1) & 0xFF
        if key == 27:       # ESC
            break
        elif key == ord('r') or key == ord('R'):
            right_smooth     = None
            left_smooth      = None
            rasengan_start   = None
            chidori_last_t   = 0.0
            rasendori_start  = None
            rasendori_strength = 0.0
            right_motion.reset()
            left_motion.reset()
            rasengan_sfx.stop()
            chidori_sfx.stop()
            print("[INFO] State reset.")

finally:
    rasengan_sfx.stop()
    chidori_sfx.stop()
    cap.release()
    cv2.destroyAllWindows()
    tracker.close()
    if _USE_PYGAME:
        pygame.quit()
    print("[INFO] Jutsu Tracker closed cleanly.")
