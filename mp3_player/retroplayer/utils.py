"""Форматирование времени для интерфейса плеера."""

from math import isfinite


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
