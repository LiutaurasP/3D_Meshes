"""Short sound effects for the tutorials: a sonar ping, a chime when a card is done, and so on.

The sounds are made here in code (a few bell tones, filtered noise and an underwater-sounding echo),
written once as small WAV files into the app's cache, and played by the operating system's own
player: afplay on a Mac, winsound on Windows, paplay or aplay on Linux. No extra packages and
nothing to download. Sounds can be switched off on the tutorial card or in Settings.
"""

import shutil
import subprocess
import sys
import wave

import numpy as np

RATE = 44_100
VERSION = 7  # change when a sound changes, so the files in the cache are made again
VOLUME = 0.55  # how loud the sounds play (afplay), the files themselves peak at -3 dB
QUIETER = {"done": 0.6, "whoosh": 0.45}  # sounds that play often are softer (also in the file, for Windows and Linux)
MUTED = False  # tests switch the sounds off here

_rng = np.random.default_rng(7)  # the same noise every time: the same sounds every time


# Building blocks


def _time(seconds):
    return np.arange(int(seconds * RATE)) / RATE


def _bell(frequency, seconds=1.6, brightness=1.0, attack=0.004):
    """A soft glassy bell: a few partials, the higher ones dying away faster."""
    t = _time(seconds)
    partials = [(1.0, 1.0, 1.0), (2.0, 0.42, 1.9), (2.76, 0.22 * brightness, 2.8), (5.4, 0.08 * brightness, 4.5)]
    tone = np.zeros_like(t)
    for ratio, level, speed in partials:
        tone += level * np.sin(2 * np.pi * frequency * ratio * t) * np.exp(-speed * 3.2 * t / seconds)
    return tone * np.minimum(t / attack, 1.0)  # a few ms: no click


def _place(parts, seconds):
    """Mix (start in seconds, sound, level) into one track."""
    track = np.zeros(int(seconds * RATE))
    for start, sound, level in parts:
        i = int(start * RATE)
        end = min(len(track), i + len(sound))
        track[i:end] += level * sound[:end - i]
    return track


def _lowpass(signal, cutoff):
    from scipy.signal import butter, sosfilt

    return sosfilt(butter(2, cutoff, "lowpass", fs=RATE, output="sos"), signal)


def _water(dry, wet=0.32, seconds=1.4, darkness=2600):
    """A soft, dark echo, like sound in water: the sound with a decaying, muffled noise tail."""
    from scipy.signal import fftconvolve

    t = _time(seconds)
    tail = _lowpass(_rng.standard_normal(len(t)), darkness) * np.exp(-4.2 * t / seconds)
    tail /= np.sqrt(np.sum(tail ** 2))
    echo = fftconvolve(dry, tail)[:len(dry) + len(t)]
    out = np.zeros(len(echo))
    out[:len(dry)] += dry
    return out + wet * echo


def _finish(signal, fade=0.05, level=1.0):
    """Peak at -3 dB, fade the very end out, no clicks."""
    signal = signal - np.mean(signal)
    signal *= 0.708 / (np.max(np.abs(signal)) or 1.0) * level
    audible = np.nonzero(np.abs(signal) > 0.001)[0]  # cut the silent end (below -60 dB)
    signal = signal[:max(audible[-1] + 1 if len(audible) else 0, int(0.2 * RATE))]
    n = min(int(fade * RATE), len(signal) // 2)
    signal[-n:] *= np.linspace(1.0, 0.0, n)
    return signal


# The sounds


def ping():
    """Sonar ping: a clear tone that glides down a little, with two echoes coming back."""
    t = _time(0.9)
    glide = 1480.0 - 90.0 * (1 - np.exp(-t / 0.05))
    phase = 2 * np.pi * np.cumsum(glide) / RATE
    tone = np.sin(phase) + 0.18 * np.sin(2 * phase)
    tone *= np.minimum(t / 0.003, 1.0) * np.exp(-t / 0.16)
    echoes = _place([(0.0, tone, 1.0), (0.23, _lowpass(tone, 2200), 0.32), (0.46, _lowpass(tone, 1500), 0.12)], 1.5)
    return _finish(_water(echoes, wet=0.45, seconds=1.6, darkness=2000))


def done():
    """A step is done: a soft, warm underwater "bloop" that slides up, smooth because it plays often."""
    t = _time(0.45)
    glide = 330.0 + 260.0 * (1 - np.exp(-t / 0.045))  # 330 Hz rising to about 590 Hz
    phase = 2 * np.pi * np.cumsum(glide) / RATE
    tone = np.sin(phase) + 0.12 * np.sin(2 * phase)
    envelope = np.minimum(t / 0.015, 1.0) * np.exp(-t / 0.09)  # 15 ms in, gone in about a quarter second
    bloop = _lowpass(tone * envelope, 1800)
    return _finish(_water(bloop, wet=0.2, seconds=0.6, darkness=1600), fade=0.08, level=QUIETER["done"])


ALIGN_SECONDS = 5.2  # how long the tutorial's alignment animation takes (Align B to A, about 26 steps)


def whoosh():
    """Aligning: a quiet, dark drift of water under scan B sliding into place, and a soft low touch as it
    lands. In the background, not in your face: as long as the tutorial's alignment animation."""
    length = ALIGN_SECONDS
    t = _time(length)
    noise = _lowpass(_lowpass(_rng.standard_normal(len(t)), 320), 320)  # dark: no hiss at all
    swell = np.clip(t / 1.2, 0, 1) ** 2 * np.clip((length - 0.3 - t) / 1.6, 0, 1) ** 2
    drift = noise * swell * (1.0 + 0.15 * np.sin(2 * np.pi * 0.4 * t))
    drift *= 0.5 / (np.max(np.abs(drift)) or 1.0)
    tt = _time(0.6)  # the landing: a soft low tone, like scan B settling
    touch = np.sin(2 * np.pi * (180.0 + 40.0 * np.exp(-tt / 0.08)) * tt) * np.minimum(tt / 0.02, 1.0) * np.exp(-tt / 0.15)
    mix = _place([(0.0, drift, 1.0), (length - 0.5, _lowpass(touch, 900), 0.6)], length + 0.4)
    return _finish(_water(mix, wet=0.2, seconds=0.8, darkness=900), fade=0.3, level=QUIETER["whoosh"])


def found():
    """Found it: a short rise that lands on a full, warm chord with a sonar ping on top, like a scan
    completing. Rewarding, but grown-up: no quick run of high bells."""
    hit = 0.38  # the rise lands here
    # The rise: a tone and a band of noise sweeping up, getting louder
    t = _time(hit)
    sweep = 220.0 * 2 ** (1.5 * t / hit)  # up one and a half octaves
    rise = np.sin(2 * np.pi * np.cumsum(sweep) / RATE)
    air = _lowpass(_rng.standard_normal(len(t)), 3000) - _lowpass(_rng.standard_normal(len(t)), 600)
    rise = (0.5 * rise + 0.25 * air) * (t / hit) ** 2.5
    # The landing: D add9 (D3 A3 D4 E4 F#4 A4), soft mallets that ring on as a pad
    chord = np.zeros(int(2.2 * RATE))
    for frequency, level in ((146.8, 0.5), (220.0, 0.45), (293.7, 0.4), (329.6, 0.3), (370.0, 0.3), (440.0, 0.28)):
        note = _bell(frequency, 2.2, brightness=0.35, attack=0.006)
        tt = _time(2.2)
        sustain = 0.35 * np.sin(2 * np.pi * frequency * tt) * np.exp(-tt / 0.9) * np.minimum(tt / 0.05, 1.0)
        chord += level * (note + sustain)
    ping = _bell(880.0, 1.4, brightness=0.3, attack=0.004)
    mix = _place([(0.0, rise, 0.55), (hit, _lowpass(chord, 2600), 1.0), (hit, ping, 0.3)], hit + 2.4)
    return _finish(_water(mix, wet=0.32, seconds=1.6, darkness=2400), fade=0.35)


def complete():
    """The end of a tutorial: a slow, rising chord (C5 E5 G5 C6 E6) that rings out."""
    notes = [(0.0, 523.25), (0.11, 659.25), (0.22, 783.99), (0.33, 1046.5), (0.44, 1318.5)]
    parts = [(start, _bell(f, 2.4, brightness=0.8), 0.5) for start, f in notes]
    parts.append((0.44, _bell(261.63, 2.4, brightness=0.3), 0.35))
    return _finish(_water(_place(parts, 3.2), wet=0.35, seconds=1.8, darkness=3500), fade=0.4)


SOUNDS = {"ping": ping, "done": done, "whoosh": whoosh, "found": found, "complete": complete}


# Files and playing


def folder():
    from scan_store import cache_root

    return cache_root() / "sounds"


def path(name):
    """The sound's WAV file, made the first time it is needed."""
    file = folder() / f"{name}-{VERSION}.wav"
    if not file.exists():
        file.parent.mkdir(parents=True, exist_ok=True)
        samples = (SOUNDS[name]() * 32767).astype("<i2")
        part = file.with_suffix(".part")
        with wave.open(str(part), "wb") as out:
            out.setnchannels(1)
            out.setsampwidth(2)
            out.setframerate(RATE)
            out.writeframes(samples.tobytes())
        part.replace(file)
    return file


def prepare():
    """Make every file now (a tutorial starts), so the first sound plays without a delay."""
    try:
        for name in SOUNDS:
            path(name)
    except OSError:
        pass


def enabled():
    from viewer import prefs

    return not MUTED and prefs.get("tutorial_sounds")


def play(name):
    """Play a sound without waiting for it. Does nothing when sounds are off or can't be played."""
    if not enabled():
        return
    try:
        file = str(path(name))
        if sys.platform == "darwin":
            subprocess.Popen(["afplay", "-v", str(VOLUME), file], stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL)
        elif sys.platform.startswith("win"):
            import winsound

            winsound.PlaySound(file, winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
        else:
            player = shutil.which("paplay") or shutil.which("aplay")
            if player:
                subprocess.Popen([player, file], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:  # a missing player or a full disk: the tutorial goes on without sound
        pass


if __name__ == "__main__":  # python -m viewer.sounds: listen to every sound once
    import time

    for sound in SOUNDS:
        print(sound)
        if sys.platform == "darwin":
            subprocess.run(["afplay", "-v", str(VOLUME), str(path(sound))])
        else:
            play(sound)
            time.sleep(2.5)
        time.sleep(0.4)
