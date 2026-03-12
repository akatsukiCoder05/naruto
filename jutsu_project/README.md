# ⚡ Naruto Jutsu Tracker

Real-time hand gesture jutsu effects using your webcam.

## Gestures

| Hand | Gesture | Jutsu |
|------|---------|-------|
| Right | Open palm (hold) | 🌀 Rasengan — charges up over 1.4s |
| Left | Fist + fast move | ⚡ Chidori — lightning burst |
| Both | Rasengan ≥60% + Chidori | 💥 Combined Jutsu! |

## Setup

```bash
pip install opencv-python mediapipe numpy pygame
python generate_sounds.py   # creates .wav files (only needed once)
python main.py              # start the tracker
python main.py 1            # use camera index 1
```

## Controls

- **ESC** — quit
- **R** — reset all state

## Project Structure

```
jutsu_project/
├── main.py            ← main app (run this)
├── hand_tracker.py    ← MediaPipe wrapper
├── gesture_logic.py   ← palm/fist detection + motion tracking
├── effects.py         ← Rasengan & Chidori visual effects
├── generate_sounds.py ← creates WAV sound files
└── assets/
    └── sounds/
        ├── rasengan_loop.wav
        └── chidori_loop.wav
```

## Tips

- **Rasengan**: Hold your right palm flat toward the camera. Keep it open for 1.4s to fully charge.
- **Chidori**: Make a tight fist with your left hand and flick/move it fast sideways.
- Good lighting = better detection.
- If wrong camera opens: `python main.py 1`
