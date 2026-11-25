"""Проверки строк плейлиста и форматирования времени."""

import pytest
from PyQt6.QtCore import QPoint

from retroplayer.gui import MainWindow
from retroplayer.tags import Track
from retroplayer.utils import format_time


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
        Track("first.mp3", "Первый", "Артист", 125.8),
        Track("second.mp3", "Второй", "Артист", 0.0),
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
    tracks = [Track("first.mp3", "Первый", "Артист", 60.0)]
    window.set_playlist_tracks(tracks, 0)
    assert window.tracks.selectedItems()

    window.set_playlist_tracks(tracks, current_index)
    assert window.tracks.topLevelItemCount() == 1
    assert not window.tracks.selectedItems()


def test_empty_playlist(window):
    """Удаляет старые строки при получении пустого списка."""
    window.set_playlist_tracks(
        [Track("old.mp3", "Старый", "Артист", 60.0)], 0
    )
    window.set_playlist_tracks([], -1)
    assert window.tracks.topLevelItemCount() == 0
    assert window.tracks.currentItem() is None


def test_invalid_duration_keeps_previous_rows(window):
    """Сохраняет старый список, если новый содержит неверное время."""
    window.set_playlist_tracks(
        [Track("old.mp3", "Старый", "Артист", 60.0)], 0
    )
    with pytest.raises(ValueError):
        window.set_playlist_tracks(
            [Track("new.mp3", "Новый", "Артист", -1.0)], 0
        )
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
