"""Проверки окна без звукового устройства."""

from unittest.mock import Mock

import pytest
from PyQt6.QtWidgets import QFileDialog

from retroplayer.errors import PlayerError, PlaylistError
from retroplayer.gui import MainWindow
from retroplayer.playback import PlaybackSnapshot, PlaybackState
from retroplayer.playlist import Playlist
from retroplayer.tags import Track
from retroplayer.utils import format_time, slider_milliseconds, validate_track


@pytest.fixture
def window(app, tmp_path):
    """Подменяет только звук и закрывает окно после теста."""
    player = Mock()
    player.snapshot.return_value = PlaybackSnapshot(
        PlaybackState.EMPTY, 0, 0, 0.4
    )
    ui = MainWindow(tmp_path, player, Playlist())
    yield ui
    ui.close()


def test_add_and_start(window, tmp_path, monkeypatch):
    """Выбранный MP3 появляется в списке и запускается по кнопке."""
    assert not window.start_button.isEnabled()
    path = tmp_path / "song.mp3"
    path.touch()
    track = Track(str(path), "Песня", "Группа", 125, picture=None)

    dialog = Mock(return_value=([str(path)], ""))
    reader = Mock(return_value=track)
    monkeypatch.setattr(QFileDialog, "getOpenFileNames", dialog)
    monkeypatch.setattr("retroplayer.playlist.read_track", reader)

    window.add_button.click()
    assert window.tracks.item(0).text() == "Песня"
    assert window.tracks.currentRow() == -1
    assert window.info.text() == "Песня — Группа"
    assert window.time.text() == "00:00 / 02:05"

    window.tracks.setCurrentRow(0)
    window.start_button.click()
    window.player.load.assert_called_once_with(str(path), 125)
    window.player.play.assert_called_once_with()


def test_pause_and_resume(window):
    """Продолжение сохраняет позицию без повторной загрузки трека."""
    player = window.player
    window.playlist.tracks = [Track("a.mp3", "А", "Б", 60, picture=None)]
    window.playlist.set_current(0)
    player.snapshot.return_value = PlaybackSnapshot(
        PlaybackState.PLAYING, 12, 60, 0.4
    )
    window._refresh()
    window.progress.setValue(31500)
    player.seek.assert_called_once_with(31.5)

    player.snapshot.return_value = PlaybackSnapshot(
        PlaybackState.PAUSED, 31.5, 60, 0.4
    )
    window.stop_button.click()
    player.pause.assert_called_once_with()
    window.resume_button.click()
    player.play.assert_called_once_with()
    player.load.assert_not_called()
    assert window.progress.value() == 31500


def test_volume(window):
    """Проверяет перевод процентов и показ ошибки звука."""
    window.volume.setValue(75)
    window.player.set_volume.assert_called_once_with(0.75)
    window.player.set_volume.side_effect = PlayerError("Ошибка звука")
    window.volume.setValue(50)
    assert window.status.text() == "Ошибка звука"


def test_track():
    """Длительность должна быть числом."""
    validate_track(Track("a.mp3", "А", "Б", 60, picture=None))
    with pytest.raises(PlaylistError):
        validate_track(Track("a.mp3", "А", "Б", "ошибка", picture=None))


def test_time():
    """Проверяет перевод секунд и отказ при отрицательном времени."""
    assert format_time(125.8) == "02:05"
    assert slider_milliseconds(1.25) == 1250
    with pytest.raises(ValueError):
        format_time(-1)
    with pytest.raises(ValueError):
        slider_milliseconds(-1)
