"""Проверки раскладки, плейлиста и управления звуком."""

from enum import Enum, auto
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from PyQt6.QtCore import QPoint
from PyQt6.QtWidgets import QFileDialog

from retroplayer.errors import PlayerError
from retroplayer.gui import MainWindow
from retroplayer.utils import format_time


def track(path, title, duration):
    """Создаёт метаданные для проверки виджетов."""
    return SimpleNamespace(
        path=path, title=title, artist="Артист",
        duration=duration, picture=None,
    )


@pytest.fixture
def window(app):
    """Предоставляет окно и закрывает его после теста."""
    player_window = MainWindow()
    try:
        yield player_window
    finally:
        player_window.close()


def test_cover_stays_above_controls(window, app):
    """Проверяет вертикальную раскладку при минимальном размере окна."""
    window.resize(window.minimumSize())
    window.show()
    app.processEvents()

    widgets = (
        window.art, window.title, window.artist,
        window.progress, window.toggle, window.volume,
    )
    for upper, lower in zip(widgets, widgets[1:]):
        upper_bottom = upper.mapTo(window, QPoint(0, upper.height()))
        lower_top = lower.mapTo(window, QPoint(0, 0))
        assert upper_bottom.y() <= lower_top.y()


def test_playlist_rows(window):
    """Проверяет порядок, длительность и выделение текущей строки."""
    tracks = [
        track("first.mp3", "Первый", 125.8),
        track("second.mp3", "Второй", 0.0),
    ]
    window.set_playlist_tracks(tracks, 1)

    assert window.tracks.topLevelItemCount() == 2
    first = window.tracks.topLevelItem(0)
    second = window.tracks.topLevelItem(1)
    assert (first.text(0), first.text(1)) == ("Первый", "02:05")
    assert (second.text(0), second.text(1)) == ("Второй", "00:00")
    assert window.tracks.currentItem() is second
    assert second.isSelected()


@pytest.mark.parametrize("current_index", [-1, 1])
def test_playlist_without_current_track(window, current_index):
    """Снимает выделение для отсутствующего или неверного индекса."""
    tracks = [track("first.mp3", "Первый", 60.0)]
    window.set_playlist_tracks(tracks, 0)
    assert window.tracks.selectedItems()

    window.set_playlist_tracks(tracks, current_index)
    assert window.tracks.topLevelItemCount() == 1
    assert not window.tracks.selectedItems()


def test_empty_playlist(window):
    """Удаляет старые строки при получении пустого списка."""
    window.set_playlist_tracks([track("old.mp3", "Старый", 60.0)], 0)
    window.set_playlist_tracks([], -1)
    assert window.tracks.topLevelItemCount() == 0
    assert window.tracks.currentItem() is None


def test_invalid_duration_keeps_previous_rows(window):
    """Сохраняет старый список, если новый содержит неверное время."""
    window.set_playlist_tracks([track("old.mp3", "Старый", 60.0)], 0)
    with pytest.raises(ValueError):
        window.set_playlist_tracks([track("new.mp3", "Новый", -1.0)], 0)
    assert window.tracks.topLevelItemCount() == 1
    assert window.tracks.currentItem().text(0) == "Старый"


@pytest.mark.parametrize(
    ("seconds", "expected"), [(0, "00:00"), (59.9, "00:59"), (125.8, "02:05")]
)
def test_format_time(seconds, expected):
    """Выводит целые минуты и секунды с ведущими нулями."""
    assert format_time(seconds) == expected


@pytest.mark.parametrize("seconds", [-1, float("inf"), float("nan")])
def test_format_time_rejects_invalid_values(seconds):
    """Отклоняет отрицательные и неконечные числа."""
    with pytest.raises(ValueError):
        format_time(seconds)


def test_stop_play_keeps_position(window, tmp_path, monkeypatch):
    """Выделение другой строки не сбрасывает паузу и позицию трека."""
    class State(Enum):
        READY = auto()
        PLAYING = auto()
        PAUSED = auto()
        ENDED = auto()

    current = track("first.mp3", "Первый", 60.0)
    other = track("second.mp3", "Второй", 60.0)
    playlist = Mock(tracks=[current, other], index=0)
    playlist.current.return_value = current
    playlist.add_files.return_value = 0
    snapshot = SimpleNamespace(
        state=State.PLAYING, duration=60.0, position=12.5, volume=0.4
    )
    player = Mock()
    player.snapshot.return_value = snapshot
    player.pause.side_effect = lambda: setattr(snapshot, "state", State.PAUSED)
    player.play.side_effect = lambda: setattr(snapshot, "state", State.PLAYING)

    window.connect_player(tmp_path, player, playlist, State)
    assert window.progress.value() == 12500
    assert window.volume.value() == 40

    window.toggle.click()
    player.pause.assert_called_once_with()
    assert not player.play.called
    selected_row = window.tracks.topLevelItem(1)
    window.tracks.setCurrentItem(selected_row)
    monkeypatch.setattr(
        QFileDialog, "getOpenFileNames", lambda *args: ([current.path], "")
    )
    window.add_button.click()
    playlist.add_files.assert_called_once_with([current.path])
    assert window.tracks.currentItem() is selected_row
    window.toggle.click()
    player.play.assert_called_once_with()

    assert window.progress.value() == 12500
    assert playlist.index == 0
    assert window.title.text() == "Первый"
    player.load.assert_not_called()
    player.seek.assert_not_called()
    player.set_volume.assert_not_called()
    playlist.next.assert_not_called()


def test_play_error_keeps_loaded_track_selected(window, tmp_path):
    """Показывает загруженный файл, даже если запуск звука завершился ошибкой."""
    class State(Enum):
        EMPTY = auto()
        READY = auto()
        PLAYING = auto()
        PAUSED = auto()
        ENDED = auto()

    first = track("first.mp3", "Первый", 60.0)
    second = track("second.mp3", "Второй", 120.0)
    playlist = Mock(tracks=[first, second], index=0)
    playlist.current.side_effect = lambda: playlist.tracks[playlist.index]
    playlist.set_current.side_effect = lambda row: setattr(playlist, "index", row)

    def next_track():
        playlist.index = 1
        return second

    playlist.next.side_effect = next_track
    snapshot = SimpleNamespace(
        state=State.PLAYING, duration=60.0, position=12.5, volume=0.4
    )
    player = Mock(snapshot=Mock(return_value=snapshot))

    def load_second(path, duration):
        snapshot.state = State.READY
        snapshot.duration = duration
        snapshot.position = 0.0

    player.load.side_effect = load_second
    player.play.side_effect = PlayerError("Ошибка запуска")
    window.connect_player(tmp_path, player, playlist, State)

    window.next.click()

    player.load.assert_called_once_with(second.path, 120.0)
    assert playlist.index == 1
    assert window.title.text() == "Второй"
    assert window.duration.text() == "02:00"
    assert window.tracks.currentItem() is window.tracks.topLevelItem(1)
    assert window.statusBar().currentMessage() == "Ошибка запуска"
