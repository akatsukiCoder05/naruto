"""Generate placeholder WAV sound effects for Rasengan and Chidori."""
import wave
import struct
import math
import os

SAMPLE_RATE = 44100

def write_wav(filename, samples, rate=SAMPLE_RATE):
    os.makedirs(os.path.dirname(filename), exist_ok=True)
    with wave.open(filename, 'w') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(rate)
        packed = struct.pack(f'<{len(samples)}h', *samples)
        wf.writeframes(packed)

def clamp16(v):
    return max(-32767, min(32767, int(v)))

def generate_rasengan(duration=2.0):
    """Deep spinning wind/chakra hum — layered low rumble + swirl."""
    n = int(SAMPLE_RATE * duration)
    samples = []
    for i in range(n):
        t = i / SAMPLE_RATE
        # Spinning swirl: two slightly detuned low tones
        swirl = math.sin(2 * math.pi * 80 * t) * 0.4
        swirl += math.sin(2 * math.pi * 83 * t) * 0.3
        # High airy whistle
        whistle = math.sin(2 * math.pi * 400 * t + math.sin(2 * math.pi * 3 * t) * 2) * 0.15
        # Noise layer (chakra particles)
        import random
        noise = (random.random() * 2 - 1) * 0.1
        # Envelope: fade in quickly, sustain
        env = min(1.0, t / 0.3)
        val = (swirl + whistle + noise) * env * 28000
        samples.append(clamp16(val))
    return samples

def generate_chidori(duration=1.2):
    """Sharp electric crack + sustained lightning buzz."""
    n = int(SAMPLE_RATE * duration)
    samples = []
    import random
    for i in range(n):
        t = i / SAMPLE_RATE
        # Initial crack (0–0.05s)
        crack = 0
        if t < 0.05:
            crack = (random.random() * 2 - 1) * math.exp(-t * 80) * 0.9
        # Electric buzz: sawtooth-like high freq
        buzz_freq = 280 + math.sin(2 * math.pi * 8 * t) * 40
        phase = (t * buzz_freq) % 1.0
        buzz = (phase * 2 - 1) * 0.3  # sawtooth
        # Noise crackle
        noise = (random.random() * 2 - 1) * 0.25
        # Envelope: sharp attack, fast decay
        env = math.exp(-t * 2.5)
        val = (crack + (buzz + noise) * env) * 28000
        samples.append(clamp16(val))
    return samples

if __name__ == "__main__":
    base = os.path.join(os.path.dirname(__file__), "assets", "sounds")
    print("Generating rasengan_loop.wav ...")
    write_wav(os.path.join(base, "rasengan_loop.wav"), generate_rasengan(2.0))
    print("Generating chidori_loop.wav ...")
    write_wav(os.path.join(base, "chidori_loop.wav"), generate_chidori(1.2))
    print("Done!")
