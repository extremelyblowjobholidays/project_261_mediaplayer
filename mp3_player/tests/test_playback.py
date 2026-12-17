"""Тесты чистых функций playback.py. Звуковое устройство не нужно."""

import math

import pytest

from retroplayer.errors import PlayerError
from retroplayer.playback import (
    calc_position,
    check_mp3_path,
    validate_seek,
    validate_volume,
)


@pytest.mark.parametrize("value", [0, 1, 0.5])
def test_volume_accepts_range(value):
    assert validate_volume(value) == value


@pytest.mark.parametrize(
    "value", [-0.1, 1.01, math.nan, math.inf, "громко", None]
)
def test_volume_rejects_bad_values(value):
    with pytest.raises(ValueError):
        validate_volume(value)


def test_seek_accepts_inside_track():
    assert validate_seek(25, 90) == 25.0
    assert validate_seek(0, 90) == 0.0


@pytest.mark.parametrize("seconds", [90, 95, -1, math.nan, math.inf])
def test_seek_rejects_outside_track(seconds):
    with pytest.raises(ValueError):
        validate_seek(seconds, 90)


@pytest.mark.parametrize("duration", [0, -5, math.inf, math.nan])
def test_seek_rejects_bad_duration(duration):
    with pytest.raises(ValueError):
        validate_seek(0, duration)


def test_position_adds_offset():
    assert calc_position(10, 2500, 90) == 12.5


def test_position_limited_by_duration():
    assert calc_position(80, 20_000, 90) == 90


def test_position_without_counter_returns_offset():
    assert calc_position(10, -1, 90) == 10


@pytest.mark.parametrize(
    ("offset", "elapsed_ms", "duration"),
    [
        (-1, 0, 90), (math.inf, 0, 90), (math.nan, 0, 90),
        (0, -5, 90), (0, 0, 0),
    ],
)
def test_position_rejects_bad_values(offset, elapsed_ms, duration):
    with pytest.raises(ValueError):
        calc_position(offset, elapsed_ms, duration)


def test_mp3_path_ignores_suffix_case(tmp_path):
    song = tmp_path / "Песня.MP3"
    song.write_bytes(b"ID3")
    assert check_mp3_path(str(song)) == song


def test_mp3_path_rejects_directory_missing_and_other_format(tmp_path):
    wav = tmp_path / "song.wav"
    wav.write_bytes(b"RIFF")
    for bad in (tmp_path, tmp_path / "нет.mp3", wav):
        with pytest.raises(PlayerError):
            check_mp3_path(bad)
