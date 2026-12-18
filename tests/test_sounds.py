"""The tutorials' sound effects (viewer/sounds.py). Run with:  python -m pytest tests"""

import sys
import wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import pytest

from viewer import sounds


@pytest.mark.parametrize("name", list(sounds.SOUNDS))
def test_each_sound_is_clean_and_short(name):
    samples = sounds.SOUNDS[name]()
    assert np.isfinite(samples).all()
    assert 0.6 * sounds.QUIETER.get(name, 1.0) < np.max(np.abs(samples)) <= 0.71  # -3 dB at most
    assert 0.2 <= len(samples) / sounds.RATE < 7.0
    assert abs(samples[-1]) < 1e-3  # fades out, no click at the end


def test_files_are_written_once_and_small(tmp_path, monkeypatch):
    monkeypatch.setenv("SUBDRON_CACHE", str(tmp_path))
    sounds.prepare()
    files = sorted((tmp_path / "sounds").glob("*.wav"))
    assert len(files) == len(sounds.SOUNDS)
    assert sum(f.stat().st_size for f in files) < 1_500_000
    with wave.open(str(files[0])) as sound:
        assert sound.getframerate() == sounds.RATE and sound.getnchannels() == 1


def test_muted_plays_nothing(monkeypatch):
    called = []
    monkeypatch.setattr(sounds, "MUTED", True)
    monkeypatch.setattr(sounds.subprocess, "Popen", lambda *a, **k: called.append(a))
    sounds.play("ping")
    assert called == []
