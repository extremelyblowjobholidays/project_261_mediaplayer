"""Проверки времени, данных трека и кнопки запуска."""

import os
from pathlib import Path

import pytest
from PyQt6.QtWidgets import QApplication

from retroplayer.errors import PlaylistError
from retroplayer.gui import MainWindow
from retroplayer.playback import PlaybackSnapshot, PlaybackState
from retroplayer.playlist import Playlist
from retroplayer.tags import Track
from retroplayer.utils import format_time, slider_milliseconds, validate_track


os.environ["QT_QPA_PLATFORM"] = "offscreen"
app = QApplication([])


def test_time():
    """Проверяем формат времени и отказ при отрицательных секундах."""
    assert format_time(125.8) == "02:05"
    with pytest.raises(ValueError):
        format_time(-1)


def test_slider():
    """Проверяем перевод секунд в миллисекунды."""
    assert slider_milliseconds(1.25) == 1250
    with pytest.raises(ValueError):
        slider_milliseconds(-1)


def test_track():
    """Числовая длительность допустима, строка вызывает ошибку."""
    good = Track("a.mp3", "А", "Б", 60, picture=None)
    bad = Track("a.mp3", "А", "Б", "ошибка", picture=None)

    validate_track(good)
    with pytest.raises(PlaylistError):
        validate_track(bad)


class FakePlayer:
    """Записывает команды запуска без воспроизведения звука."""

    def __init__(self):
        self.commands = []

    def snapshot(self):
        return PlaybackSnapshot(PlaybackState.EMPTY, 0, 0, 0.4)

    def load(self, path, duration):
        self.commands.append(("load", path, duration))

    def play(self):
        self.commands.append("play")


def test_start():
    """Без выбора показываем ошибку, после выбора запускаем песню."""
    player = FakePlayer()
    playlist = Playlist()
    track = Track("song.mp3", "Песня", "Группа", 125, picture=None)
    playlist.tracks.append(track)
    window = MainWindow(Path("."), player, playlist)
    try:
        window.start_button.click()
        assert window.status.text() == "Выберите трек."
        assert player.commands == []

        window.tracks.setCurrentRow(0)
        window.start_button.click()
        assert player.commands == [("load", "song.mp3", 125), "play"]
    finally:
        window.close()
