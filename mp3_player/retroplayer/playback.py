"""Чистая логика воспроизведения: состояния, снимок и проверки ввода.

Модуль не импортирует pygame, поэтому его импорт не трогает микшер,
а тесты не требуют звукового устройства.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from enum import Enum
from pathlib import Path

from retroplayer.errors import PlayerError

MP3_SUFFIX = ".mp3"


class PlaybackState(Enum):
    """Состояние звукового модуля.

    EMPTY — звук не загружен, READY — трек подготовлен, PLAYING — звук идёт,
    PAUSED — ручной Stop с сохранённой позицией, ENDED — естественный конец.
    """

    EMPTY = "empty"
    READY = "ready"
    PLAYING = "playing"
    PAUSED = "paused"
    ENDED = "ended"


@dataclass(frozen=True)
class PlaybackSnapshot:
    """Неизменяемый снимок состояния плеера для интерфейса.

    Attributes:
        state: Текущее состояние воспроизведения.
        position: Позиция в секундах.
        duration: Длительность трека в секундах (0.0, если трека нет).
        volume: Громкость, доля от 0 до 1.
    """

    state: PlaybackState
    position: float
    duration: float
    volume: float


def validate_volume(value: float) -> float:
    """Проверяет уровень громкости.

    Args:
        value: Громкость, конечное число от 0 до 1 включительно.

    Returns:
        Проверенная громкость как float.

    Raises:
        ValueError: Значение не число, NaN, бесконечность или вне [0, 1].
    """
    try:
        volume = float(value)
    except (TypeError, ValueError) as error:
        raise ValueError(
            f"Громкость должна быть числом, получено {value!r}"
        ) from error
    if not math.isfinite(volume) or not 0.0 <= volume <= 1.0:
        raise ValueError(
            f"Громкость должна быть от 0 до 1, получено {value!r}"
        )
    return volume


def validate_seek(seconds: float, duration: float) -> float:
    """Проверяет позицию перемотки относительно длительности трека.

    Args:
        seconds: Целевая позиция в секундах.
        duration: Длительность трека в секундах.

    Returns:
        Проверенная позиция как float.

    Raises:
        ValueError: Длительность не конечна или не больше нуля, либо позиция
            вне промежутка [0, duration).
    """
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError(
            f"Длительность должна быть больше нуля, получено {duration!r}"
        )
    if not math.isfinite(seconds) or not 0.0 <= seconds < duration:
        raise ValueError(
            f"Позиция должна быть в [0, {duration}), получено {seconds!r}"
        )
    return float(seconds)


def calc_position(offset: float, elapsed_ms: int, duration: float) -> float:
    """Считает текущую позицию по смещению старта и счётчику микшера.

    get_pos() микшера считает миллисекунды от последнего play() и не знает,
    с какой секунды трек был запущен, поэтому смещение прибавляется отдельно.

    Args:
        offset: Секунда, с которой был запущен звук.
        elapsed_ms: Показание get_pos() в миллисекундах; -1 — нет данных.
        duration: Длительность трека в секундах.

    Returns:
        offset + elapsed_ms / 1000, ограниченное длительностью;
        для elapsed_ms == -1 — само смещение.

    Raises:
        ValueError: Отрицательные или неконечные смещение, счётчик
            (кроме -1) или длительность.
    """
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError(
            f"Длительность должна быть больше нуля, получено {duration!r}"
        )
    if not math.isfinite(offset) or offset < 0:
        raise ValueError(
            f"Смещение должно быть >= 0, получено {offset!r}"
        )
    if elapsed_ms == -1:
        return min(float(offset), duration)
    if not math.isfinite(elapsed_ms) or elapsed_ms < 0:
        raise ValueError(
            f"Счётчик должен быть >= 0 или -1, получено {elapsed_ms!r}"
        )
    return min(offset + elapsed_ms / 1000, duration)


def check_mp3_path(path: str | Path) -> Path:
    """Проверяет, что путь указывает на существующий MP3-файл.

    Args:
        path: Путь к файлу.

    Returns:
        Путь как Path.

    Raises:
        PlayerError: Файла нет, это каталог или расширение не .mp3
            (регистр не учитывается).
    """
    mp3_path = Path(path)
    if not mp3_path.is_file():
        raise PlayerError(f"Файл не найден или это каталог: {mp3_path}")
    if mp3_path.suffix.lower() != MP3_SUFFIX:
        raise PlayerError(f"Поддерживаются только MP3: {mp3_path.name}")
    return mp3_path
