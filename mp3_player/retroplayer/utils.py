"""Проверка треков и преобразование времени для интерфейса."""

from math import isfinite

from retroplayer.errors import PlaylistError
from retroplayer.tags import Track

# Верхняя граница целочисленной шкалы Qt, выраженная в секундах.
MAX_SLIDER_SECONDS = (2**31 - 1) / 1000


def format_time(seconds: float) -> str:
    """Форматирует длительность или позицию трека.

    Args:
        seconds: Неотрицательное время в секундах.

    Returns:
        Строка вида «мм:сс» с отбрасыванием долей секунды.

    Raises:
        ValueError: Время отрицательное или неконечное.
    """
    if not isfinite(seconds) or seconds < 0:
        raise ValueError("Некорректное время.")
    minutes, remaining_seconds = divmod(int(seconds), 60)
    return f"{minutes:02d}:{remaining_seconds:02d}"


def slider_milliseconds(seconds: float) -> int:
    """Переводит время в целое значение для шкалы перемотки.

    Args:
        seconds: Неотрицательное время в секундах.

    Returns:
        Миллисекунды, округлённые до целого и ограниченные шкалой Qt.

    Raises:
        ValueError: Время отрицательное или неконечное.
    """
    if not isfinite(seconds) or seconds < 0:
        raise ValueError("Некорректное время.")
    return round(min(seconds, MAX_SLIDER_SECONDS) * 1000)


def validate_track(track: Track) -> None:
    """Проверяет данные трека перед выводом в окне.

    Args:
        track: Запись из плейлиста.

    Raises:
        PlaylistError: Некорректные теги или длительность.
    """
    if not isinstance(track.title, str) or not isinstance(track.artist, str):
        raise PlaylistError("Некорректные теги трека.")
    seconds = track.duration
    if not isinstance(seconds, (int, float)):
        raise PlaylistError("Длительность должна быть числом.")
    if not isfinite(seconds) or seconds < 0:
        raise PlaylistError("Некорректная длительность трека.")
