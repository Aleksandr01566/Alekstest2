"""Generate an original whimsical 60-second music-and-effects bed using only Python stdlib."""
from pathlib import Path
import math
import struct
import wave

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output" / "audio" / "rovno_povesit_mix.wav"
RATE = 22050
DURATION = 60.0
TAU = math.tau

# Original four-bar loop in C major with a light pizzicato/pluck character.
CHORDS = [
    [261.63, 329.63, 392.00],  # C
    [349.23, 440.00, 523.25],  # F
    [392.00, 493.88, 587.33],  # G
    [261.63, 329.63, 392.00],  # C
]
MELODY = [523.25, 587.33, 659.25, 783.99, 659.25, 587.33, 523.25, 392.00]


def pluck(freq, age):
    if age < 0:
        return 0.0
    env = math.exp(-7.0 * age)
    return env * (math.sin(TAU * freq * age) + 0.28 * math.sin(TAU * freq * 2.01 * age))


def sfx(t):
    out = 0.0
    # Rubber-band boing when the first attempt goes wrong.
    for start in (10.5, 17.0):
        age = t - start
        if 0 <= age < 0.9:
            freq = 280 * math.exp(-2.2 * age) + 55
            out += 0.34 * math.sin(TAU * freq * age) * math.exp(-3.2 * age)
    # Three soft wood creaks as the wall and room start to tilt.
    for start in (21.0, 27.5, 34.0):
        age = t - start
        if 0 <= age < 1.2:
            wobble = math.sin(TAU * (2.5 + 2.0 * age) * age)
            noise = math.sin(TAU * 73 * age) * math.sin(TAU * 91 * age)
            out += 0.12 * (0.6 * wobble + 0.4 * noise) * math.exp(-1.6 * age)
    # Airy whoosh into the weightless section.
    age = t - 39.0
    if 0 <= age < 3.2:
        env = math.sin(math.pi * age / 3.2) ** 2
        noise = (math.sin(TAU * 113 * t) + math.sin(TAU * 197 * t) + math.sin(TAU * 311 * t)) / 3
        out += 0.12 * env * noise
    # Low, gentle rumble under the rotating room.
    age = t - 40.0
    if 0 <= age < 12.0:
        out += 0.10 * math.sin(TAU * (42 + 4 * math.sin(age)) * t) * (0.65 + 0.35 * math.sin(math.pi * age / 12))
    # Floating sparkle notes.
    for start, freq in ((44.0, 880), (46.2, 1174.66), (48.5, 987.77)):
        age = t - start
        if 0 <= age < 1.5:
            out += 0.16 * pluck(freq, age)
    # Nail ping, picture fall and final comic thud.
    age = t - 52.0
    if 0 <= age < 1.3:
        out += 0.28 * math.sin(TAU * (1400 - 700 * age) * age) * math.exp(-2.4 * age)
    age = t - 55.0
    if 0 <= age < 0.8:
        out += 0.42 * math.sin(TAU * 62 * age) * math.exp(-6 * age)
    age = t - 58.2
    if 0 <= age < 1.8:
        out += 0.16 * pluck(523.25, age) + 0.12 * pluck(783.99, age)
    return out


def main():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    total = int(RATE * DURATION)
    with wave.open(str(OUT), "wb") as wav:
        wav.setnchannels(2)
        wav.setsampwidth(2)
        wav.setframerate(RATE)
        frames = bytearray()
        for i in range(total):
            t = i / RATE
            beat = 0.5
            step = int(t / beat)
            age = t - step * beat
            chord = CHORDS[(int(t / 2.0)) % len(CHORDS)]
            music = 0.0
            for j, freq in enumerate(chord):
                music += 0.055 * pluck(freq, age + (j * 0.012))
            melody_freq = MELODY[step % len(MELODY)]
            music += 0.085 * pluck(melody_freq, age)
            bass_age = t % 1.0
            bass_freq = chord[0] / 2
            music += 0.07 * pluck(bass_freq, bass_age)
            # Gentle fade at the head and tail.
            fade_in = min(1.0, t / 1.0)
            fade_out = min(1.0, (DURATION - t) / 2.0)
            bed = music * fade_in * fade_out
            fx = sfx(t)
            left = max(-0.95, min(0.95, bed + fx * 0.92))
            right = max(-0.95, min(0.95, bed + fx * 1.04))
            frames.extend(struct.pack("<hh", int(left * 32767), int(right * 32767)))
        wav.writeframes(frames)
    if not OUT.exists() or OUT.stat().st_size < 100000:
        raise RuntimeError("Audio mix was not generated")
    print("Generated original 60-second audio:", OUT, OUT.stat().st_size)


if __name__ == "__main__":
    main()
