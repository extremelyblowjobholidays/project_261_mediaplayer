"""Окно локального MP3-плеера и связь с модулями А и Б."""

from math import nextafter
from pathlib import Path

from PyQt6 import uic
from PyQt6.QtCore import QSignalBlocker, QTimer, Qt
from PyQt6.QtGui import QFontDatabase
from PyQt6.QtWidgets import (
    QFileDialog, QHeaderView, QMainWindow, QStyle, QTreeWidgetItem,
)

from retroplayer.errors import PlaylistError, RetroPlayerError
from retroplayer.playback import PlaybackState
from retroplayer.utils import format_time

Icon = QStyle.StandardPixmap
UI_ERRORS = (RetroPlayerError, OSError, ValueError)


class MainWindow(QMainWindow):
    """Показывает метаданные, плейлист и управление звуком.

    Attributes:
        player: Проигрыватель аудио.
        playlist: Плейлист с треками и текущим индексом.
        title: Название текущего трека.
        artist: Исполнитель текущего трека.
        elapsed: Позиция воспроизведения.
        duration: Длительность трека.
        tracks: Список треков в окне.
        progress: Шкала позиции в миллисекундах.
        volume: Шкала громкости от 0 до 100.
        prev: Кнопка предыдущего трека.
        next: Кнопка следующего трека.
        toggle: Кнопка запуска, паузы и продолжения.
        speaker: Значок динамика.
        add_button: Кнопка выбора MP3.
    """

    def __init__(self) -> None:
        """Загружает окно, оформление и стандартные значки Qt."""
        super().__init__()
        folder = Path(__file__).parent
        uic.loadUi(str(folder / "gui.ui"), self)
        QFontDatabase.addApplicationFont(str(folder / "fonts" / "Manrope.ttf"))
        self.setStyleSheet((folder / "style.qss").read_text(encoding="utf-8"))
        stretch = QHeaderView.ResizeMode.Stretch
        self.tracks.header().setSectionResizeMode(0, stretch)
        icon = self.style().standardIcon
        self.prev.setIcon(icon(Icon.SP_MediaSkipBackward))
        self.next.setIcon(icon(Icon.SP_MediaSkipForward))
        self.speaker.setPixmap(icon(Icon.SP_MediaVolume).pixmap(20, 20))
        self._timer = QTimer(self, interval=100)
        self._timer.timeout.connect(self._run)

    def connect_player(self, music_dir, player, playlist) -> None:
        """Подключает звук, плейлист и сигналы виджетов.

        Args:
            music_dir: Начальная папка диалога выбора MP3.
            player: Объект управления воспроизведением.
            playlist: Загруженный плейлист.
        """
        self.player, self.playlist = player, playlist
        self._music_dir = music_dir
        self._was_playing = False
        self._loaded_index = None
        playlist.repeat, playlist.shuffle = "all", False
        self.set_playlist_tracks(playlist.tracks, playlist.index)
        self.add_button.clicked.connect(lambda: self._run(self._add_files))
        self.toggle.clicked.connect(lambda: self._run(self._toggle))
        self.prev.clicked.connect(
            lambda: self._run(self._advance, playlist.prev)
        )
        self.next.clicked.connect(
            lambda: self._run(self._advance, playlist.next)
        )
        index_of = self.tracks.indexOfTopLevelItem
        self.tracks.itemActivated.connect(
            lambda item, _: self._run(self._start, index_of(item))
        )
        self.progress.valueChanged.connect(
            lambda ms: self._run(self._seek, ms)
        )
        self.volume.valueChanged.connect(
            lambda value: self._run(player.set_volume, value / 100)
        )
        self._refresh()
        self._timer.start()

    def set_playlist_tracks(self, tracks, current_index: int) -> None:
        """Отображает строки и выделяет текущий трек.

        Args:
            tracks: Треки в порядке плейлиста.
            current_index: Индекс выбранной строки или -1.

        Raises:
            ValueError: Если длительность отрицательная или неконечная.
        """
        rows = [
            QTreeWidgetItem([track.title, format_time(track.duration)])
            for track in tracks
        ]
        for row in rows:
            row.setTextAlignment(1, Qt.AlignmentFlag.AlignRight)
        self.tracks.clear()
        self.tracks.addTopLevelItems(rows)
        self.tracks.setCurrentItem(self.tracks.topLevelItem(current_index))
        for button in (self.prev, self.toggle, self.next):
            button.setEnabled(bool(rows))

    def _run(self, action=None, *args) -> None:
        """Выполняет команду, обновляет окно и показывает ошибки.

        Args:
            action: Команда пользователя или None при обновлении по таймеру.
            *args: Аргументы команды.
        """
        try:
            if action is not None:
                action(*args)
            self._refresh()
        except UI_ERRORS as error:
            self.statusBar().showMessage(str(error), 6000)

    def _add_files(self) -> None:
        """Добавляет выбранные MP3 и обновляет список при изменении."""
        files, _ = QFileDialog.getOpenFileNames(
            self, "Добавить MP3", str(self._music_dir), "MP3 (*.mp3 *.MP3)"
        )
        if not files:
            return
        playlist = self.playlist
        before = len(playlist.tracks)
        try:
            added = playlist.add_files(files)
        finally:
            if len(playlist.tracks) != before:
                self.set_playlist_tracks(playlist.tracks, playlist.index)
        self.statusBar().showMessage(f"Добавлено треков: {added}", 3000)

    def _start(self, index: int) -> None:
        """Загружает и запускает трек с выбранным индексом.

        Args:
            index: Индекс строки в плейлисте.

        Raises:
            PlaylistError: Если индекс находится за границами списка.
        """
        if not 0 <= index < len(self.playlist.tracks):
            raise PlaylistError("Трек отсутствует в плейлисте.")
        track = self.playlist.tracks[index]
        self.player.load(track.path, track.duration)
        self._loaded_index = index
        self.playlist.set_current(index)
        self.tracks.setCurrentItem(self.tracks.topLevelItem(index))
        self.player.play()
        self._was_playing = True

    def _toggle(self) -> None:
        """Ставит звук на паузу, возобновляет его или загружает трек."""
        state = self.player.snapshot().state
        if state is PlaybackState.PLAYING:
            self.player.pause()
        elif state in (PlaybackState.PAUSED, PlaybackState.READY):
            self.player.play()
            self._was_playing = True
        elif self.playlist.tracks:
            row = self.tracks.currentIndex().row()
            self._start(row if row >= 0 else max(self.playlist.index, 0))

    def _advance(self, select, attempts: int = 1) -> None:
        """Пробует запустить соседний трек и восстанавливает выбор при сбое.

        Args:
            select: Операция плейлиста, которая выбирает следующий индекс.
            attempts: Максимальное число попыток при ошибке запуска.
        """
        playlist = self.playlist
        previous = playlist.index
        for _ in range(attempts):
            try:
                if select() is None:
                    break
                self._start(playlist.index)
                return
            except UI_ERRORS as error:
                self.statusBar().showMessage(str(error), 6000)
        state = self.player.snapshot().state
        if self._loaded_index is not None and state is not PlaybackState.EMPTY:
            previous = self._loaded_index
        playlist.index = previous
        self.tracks.setCurrentItem(self.tracks.topLevelItem(previous))

    def _seek(self, position_ms: int) -> None:
        """Передаёт звуковому модулю позицию в пределах трека.

        Args:
            position_ms: Значение шкалы перемотки в миллисекундах.
        """
        duration = self.player.snapshot().duration
        if duration > 0:
            self.player.seek(min(position_ms / 1000, nextafter(duration, 0)))

    def _refresh(self) -> None:
        """Обновляет окно и переключает трек при завершении воспроизведения."""
        snapshot = self.player.snapshot()
        playlist = self.playlist
        if self._was_playing and snapshot.state is PlaybackState.ENDED:
            attempts = len(playlist.tracks)
            self._advance(lambda: playlist.next(auto=True), attempts)
            snapshot = self.player.snapshot()
        self._was_playing = snapshot.state is PlaybackState.PLAYING
        if self._was_playing:
            caption, symbol = "Стоп без сброса", Icon.SP_MediaStop
        else:
            caption, symbol = "Играть или продолжить", Icon.SP_MediaPlay
        if caption != self.toggle.toolTip():
            self.toggle.setIcon(self.style().standardIcon(symbol))
            self.toggle.setToolTip(caption)
            self.toggle.setAccessibleName(caption)
        self.progress.setEnabled(
            snapshot.duration > 0 and snapshot.state is not PlaybackState.ENDED
        )
        track = playlist.current()
        for label, text in (
            (self.title, track.title if track else "Трек не выбран"),
            (self.artist, track.artist if track else ""),
        ):
            label.setText(text)
            label.setToolTip(text)
        duration = snapshot.duration or (track.duration if track else 0)
        self._show_time(snapshot.position, duration)
        if not self.volume.isSliderDown():
            with QSignalBlocker(self.volume):
                self.volume.setValue(round(snapshot.volume * 100))

    def _show_time(self, position: float, duration: float) -> None:
        """Показывает время и синхронизирует шкалу перемотки.

        Args:
            position: Позиция воспроизведения в секундах.
            duration: Полная длительность в секундах.
        """
        self.duration.setText(format_time(duration))
        slider = self.progress
        if slider.isSliderDown():
            self.elapsed.setText(format_time(slider.sliderPosition() / 1000))
            return
        self.elapsed.setText(format_time(position))
        limit = min(duration, (2**31 - 1) / 1000)
        with QSignalBlocker(slider):
            slider.setMaximum(round(limit * 1000))
            slider.setValue(round(min(position, limit) * 1000))

    def closeEvent(self, event) -> None:
        """Останавливает обновление перед закрытием окна.

        Args:
            event: Событие закрытия Qt.
        """
        self._timer.stop()
        super().closeEvent(event)
