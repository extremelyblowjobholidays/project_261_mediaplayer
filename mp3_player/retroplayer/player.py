"""Адаптер pygame.mixer.music: один аудиопоток и его состояния.

Интерфейс (участник В) обращается к звуку только через AudioPlayer.
"""

from __future__ import annotations

from pathlib import Path

import pygame

from retroplayer.errors import PlayerError
from retroplayer.playback import (
    PlaybackSnapshot,
    PlaybackState,
    calc_position,
    check_mp3_path,
    validate_seek,
    validate_volume,
)

DEFAULT_VOLUME = 0.8


class AudioPlayer:
    """Управляет одним потоком pygame.mixer.music.

    Отличает ручной Stop (PAUSED, позиция сохраняется) от естественного
    конца трека (ENDED, по нему интерфейс делает автопереход).
    """

    def __init__(self) -> None:
        """Один раз инициализирует микшер и начинает в состоянии EMPTY.

        Raises:
            PlayerError: Звуковое устройство недоступно.
        """
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init()
        except pygame.error as error:
            raise PlayerError(
                f"Не удалось открыть звуковое устройство: {error}"
            ) from error
        self._volume = DEFAULT_VOLUME
        self._reset()

    def _reset(self) -> None:
        """Сбрасывает данные трека и переводит плеер в EMPTY."""
        self._state = PlaybackState.EMPTY
        self._duration = 0.0
        self._offset = 0.0  # секунда, с которой был последний play(start=...)
        self._position = 0.0  # последняя достоверная позиция
        # на паузе была перемотка: продолжать через play, а не unpause
        self._restart = False

    def load(self, path: str | Path, duration: float) -> None:
        """Загружает MP3 и готовит его к воспроизведению.

        Args:
            path: Путь к существующему MP3-файлу.
            duration: Длительность трека в секундах, конечная и больше нуля.

        Raises:
            PlayerError: Неверный путь, недопустимая длительность
                или pygame не смог открыть файл.
        """
        mp3_path = check_mp3_path(path)
        try:  # 0 попадает в [0, duration) только при duration > 0
            validate_seek(0.0, duration)
        except ValueError as error:
            raise PlayerError(
                f"Недопустимая длительность трека: {duration!r}"
            ) from error
        try:
            pygame.mixer.music.load(str(mp3_path))
            pygame.mixer.music.set_volume(self._volume)
        except pygame.error as error:
            self._reset()
            raise PlayerError(
                f"Не удалось загрузить {mp3_path.name}: {error}"
            ) from error
        self._reset()
        self._duration = float(duration)
        self._state = PlaybackState.READY

    def play(self) -> None:
        """Запускает трек или продолжает его после ручного Stop.

        Raises:
            PlayerError: Трек не загружен или pygame не смог начать звук.
        """
        if self._state is PlaybackState.EMPTY:
            raise PlayerError("Трек не загружен")
        if self._state is PlaybackState.PLAYING:
            return
        try:
            if self._state is PlaybackState.PAUSED and not self._restart:
                pygame.mixer.music.unpause()
            else:
                ended = self._state is PlaybackState.ENDED
                start = 0.0 if ended else self._position
                pygame.mixer.music.play(start=start)
                self._offset = self._position = start
        except pygame.error as error:
            raise PlayerError(f"Не удалось воспроизвести: {error}") from error
        self._restart = False
        self._state = PlaybackState.PLAYING

    def pause(self) -> None:
        """Ручной Stop: ставит звук на паузу и сохраняет позицию.

        В любом состоянии, кроме PLAYING, ничего не делает.

        Raises:
            PlayerError: pygame не смог поставить звук на паузу.
        """
        if self.snapshot().state is not PlaybackState.PLAYING:
            return
        try:
            pygame.mixer.music.pause()
        except pygame.error as error:
            raise PlayerError(
                f"Не удалось поставить на паузу: {error}"
            ) from error
        self._state = PlaybackState.PAUSED

    def seek(self, seconds: float) -> None:
        """Перематывает трек.

        Во время звука перезапускает его с новой позиции. В остальных
        состояниях только запоминает цель — её использует следующий play().

        Args:
            seconds: Позиция в секундах из [0, duration).

        Raises:
            PlayerError: Трек не загружен или pygame не смог перемотать.
            ValueError: Позиция вне трека.
        """
        if self._state is PlaybackState.EMPTY:
            raise PlayerError("Трек не загружен")
        target = validate_seek(seconds, self._duration)
        if self._state is PlaybackState.PLAYING:
            try:
                pygame.mixer.music.play(start=target)
            except pygame.error as error:
                raise PlayerError(f"Не удалось перемотать: {error}") from error
            self._offset = target
        elif self._state is PlaybackState.PAUSED:
            self._restart = True
        else:
            # после ENDED трек снова готов, уже с новой секунды
            self._state = PlaybackState.READY
        self._position = target

    def set_volume(self, value: float) -> None:
        """Меняет громкость; уровень сохраняется между треками.

        Args:
            value: Громкость от 0 до 1.

        Raises:
            ValueError: Значение вне диапазона.
            PlayerError: pygame не смог применить громкость.
        """
        volume = validate_volume(value)
        try:
            pygame.mixer.music.set_volume(volume)
        except pygame.error as error:
            raise PlayerError(
                f"Не удалось изменить громкость: {error}"
            ) from error
        self._volume = volume

    def snapshot(self) -> PlaybackSnapshot:
        """Возвращает текущее состояние и фиксирует естественный конец трека.

        Returns:
            Снимок с состоянием, позицией, длительностью и громкостью.
        """
        if self._state is PlaybackState.PLAYING:
            if not pygame.mixer.music.get_busy():
                self._state = PlaybackState.ENDED
                self._position = self._duration
            else:
                elapsed_ms = pygame.mixer.music.get_pos()
                # при -1 оставляем последнюю достоверную позицию
                if elapsed_ms != -1:
                    self._position = calc_position(
                        self._offset, elapsed_ms, self._duration
                    )
        return PlaybackSnapshot(
            self._state, self._position, self._duration, self._volume
        )

    def close(self) -> None:
        """Останавливает звук и освобождает микшер.

        Безопасен при повторном вызове и после pygame.quit().
        """
        if pygame.mixer.get_init():
            pygame.mixer.music.stop()
            pygame.mixer.music.unload()
            pygame.mixer.quit()
        self._reset()
