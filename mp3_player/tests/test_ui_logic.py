"""Проверки раскладки, плейлиста и управления звуком."""

from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from PyQt6.QtCore import QPoint
from PyQt6.QtWidgets import QFileDialog

from retroplayer.errors import PlayerError
from retroplayer.gui import MainWindow
from retroplayer.playback import PlaybackState
from retroplayer.playlist import Playlist
from retroplayer.utils import format_time


def track(path, title, duration):
    """Создаёт метаданные для проверки виджетов."""
    return SimpleNamespace(
        path=path, title=title, artist="Артист", duration=duration
    )


@pytest.fixture
def window(app):
    """Предоставляет окно и закрывает его после теста."""
    player_window = MainWindow()
    yield player_window
    player_window.close()


@pytest.fixture
def playback(window, tmp_path):
    """Соединяет окно и настоящий плейлист с имитацией звука."""
    playlist = Playlist()
    playlist.tracks = [
        track("first.mp3", "Первый", 60.0),
        track("second.mp3", "Второй", 120.0),
    ]
    playlist.set_current(0)
    snapshot = SimpleNamespace(
        state=PlaybackState.PLAYING, duration=60.0, position=12.5, volume=0.4
    )
    player = Mock(snapshot=Mock(return_value=snapshot))
    window.connect_player(tmp_path, player, playlist)
    return player, playlist, snapshot


def test_track_information_stays_above_controls(window, app):
    """Проверяет вертикальную раскладку при минимальном размере окна."""
    window.resize(window.minimumSize())
    window.show()
    app.processEvents()

    widgets = (
        window.title, window.artist,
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


def test_stop_play_keeps_position(window, playback, monkeypatch):
    """Выделение другой строки не сбрасывает паузу и позицию трека."""
    player, playlist, snapshot = playback
    player.pause.side_effect = lambda: setattr(
        snapshot, "state", PlaybackState.PAUSED
    )
    player.play.side_effect = lambda: setattr(
        snapshot, "state", PlaybackState.PLAYING
    )
    monkeypatch.setattr(playlist, "add_files", Mock(return_value=0))
    monkeypatch.setattr(playlist, "next", Mock(wraps=playlist.next))
    assert window.progress.value() == 12500
    assert window.volume.value() == 40

    window.toggle.click()
    player.pause.assert_called_once_with()
    assert not player.play.called
    selected_row = window.tracks.topLevelItem(1)
    window.tracks.setCurrentItem(selected_row)
    current = playlist.current()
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


def test_play_error_keeps_loaded_track_selected(window, playback):
    """Показывает загруженный файл после ошибки запуска звука."""
    player, playlist, snapshot = playback
    second = playlist.tracks[1]

    def load_second(path, duration):
        snapshot.state = PlaybackState.READY
        snapshot.duration = duration
        snapshot.position = 0.0

    player.load.side_effect = load_second
    player.play.side_effect = PlayerError("Ошибка запуска")

    window.next.click()

    player.load.assert_called_once_with(second.path, 120.0)
    assert playlist.index == 1
    assert window.title.text() == "Второй"
    assert window.duration.text() == "02:00"
    assert window.tracks.currentItem() is window.tracks.topLevelItem(1)
    assert window.statusBar().currentMessage() == "Ошибка запуска"


def test_window_uses_only_text_metadata(window, tmp_path):
    """Показывает теги трека без обращения к его обложке."""
    class TrackWithPicture(SimpleNamespace):
        @property
        def picture(self):
            """Фиксирует попытку обратиться к данным обложки из окна."""
            raise AssertionError("Окно запросило обложку.")

    song = TrackWithPicture(
        title="Название", artist="Исполнитель", duration=125,
    )
    playlist = Mock(tracks=[song], index=0)
    playlist.current.return_value = song
    snapshot = SimpleNamespace(
        state=PlaybackState.EMPTY, duration=0, position=0, volume=0.8,
    )
    player = Mock(snapshot=Mock(return_value=snapshot))

    window.connect_player(tmp_path, player, playlist)

    assert window.title.text() == "Название"
    assert window.artist.text() == "Исполнитель"
    assert window.duration.text() == "02:05"
