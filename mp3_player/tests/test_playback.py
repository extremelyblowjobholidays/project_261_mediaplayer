"""Проверки громкости, перемотки, позиции и пути к MP3."""

import math

import pytest

from retroplayer.errors import PlayerError
from retroplayer.playback import (
    calc_position,
    check_mp3_path,
    validate_seek,
    validate_volume,
)


def test_volume_accepts_range():
    assert validate_volume(0) == 0.0
    assert validate_volume(0.5) == 0.5
    assert validate_volume(1) == 1.0


@pytest.mark.parametrize(
    "value", [-0.1, 1.01, math.nan, math.inf, "громко", None]
)
def test_bad_volume(value):
    with pytest.raises(ValueError):
        validate_volume(value)


def test_seek_inside_track():
    assert validate_seek(0, 90) == 0.0
    assert validate_seek(25, 90) == 25.0


@pytest.mark.parametrize("seconds", [-1, 90, 95, math.nan, math.inf])
def test_bad_seek(seconds):
    with pytest.raises(ValueError):
        validate_seek(seconds, 90)


@pytest.mark.parametrize("duration", [0, -5, math.inf, math.nan])
def test_bad_duration(duration):
    with pytest.raises(ValueError):
        validate_seek(0, duration)


def test_position():
    assert calc_position(10, 2500, 90) == 12.5
    assert calc_position(80, 20_000, 90) == 90
    assert calc_position(10, -1, 90) == 10


@pytest.mark.parametrize(
    "offset, elapsed_ms, duration",
    [
        (-1, 0, 90), (math.inf, 0, 90), (math.nan, 0, 90),
        (0, -5, 90), (0, 0, 0),
    ],
)
def test_bad_position(offset, elapsed_ms, duration):
    with pytest.raises(ValueError):
        calc_position(offset, elapsed_ms, duration)


def test_mp3_path(tmp_path):
    song = tmp_path / "Песня.MP3"
    song.write_bytes(b"ID3")
    assert check_mp3_path(str(song)) == song

    wav = tmp_path / "song.wav"
    wav.write_bytes(b"RIFF")
    for path in (tmp_path, tmp_path / "нет.mp3", wav):
        with pytest.raises(PlayerError):
            check_mp3_path(path)
