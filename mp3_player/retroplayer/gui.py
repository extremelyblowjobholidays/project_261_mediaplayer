"""Окно локального MP3-плеера."""

from math import nextafter

from PyQt6.QtCore import QSignalBlocker, Qt, QTimer
from PyQt6.QtWidgets import (
    QFileDialog, QGridLayout, QLabel, QListWidget, QPushButton, QSlider,
    QWidget,
)

from retroplayer.errors import PlaylistError, RetroPlayerError
from retroplayer.playback import PlaybackState
from retroplayer.utils import format_time, slider_milliseconds, validate_track


class MainWindow(QWidget):
    """Показывает плейлист и управляет воспроизведением.

    Attributes:
        player: Звуковой модуль.
        playlist: Список треков с текущим индексом.
        music_dir: Начальная папка выбора файлов.
        tracks: Список названий в окне.
        info: Название и исполнитель текущего трека.
        time: Позиция и длительность.
        progress: Шкала перемотки в миллисекундах.
        volume: Громкость в процентах.
        add_button: Выбор MP3.
        start_button: Запуск с начала.
        stop_button: Остановка с сохранением позиции.
        resume_button: Продолжение трека.
        status: Сообщение о добавлении файлов или ошибке.
        timer: Таймер обновления окна.
    """

    def __init__(self, music_dir, player, playlist) -> None:
        """Создаёт окно и подключает управление.

        Args:
            music_dir: Путь к папке с музыкой.
            player: Объект AudioPlayer.
            playlist: Загруженный объект Playlist.
        """
        super().__init__()
        self.music_dir = music_dir
        self.player = player
        self.playlist = playlist
        self.setWindowTitle("MP3-плеер")
        self.resize(440, 350)

        self._create_widgets()
        self._connect_controls()
        self._show_tracks()
        self._refresh()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self._run)
        self.timer.start(250)

    def _create_widgets(self) -> None:
        """Создаёт элементы и расставляет их по строкам окна."""
        self.add_button = QPushButton("Добавить MP3")
        self.tracks = QListWidget()
        self.info = QLabel()
        self.info.setTextFormat(Qt.TextFormat.PlainText)
        self.info.setWordWrap(True)
        self.time = QLabel()
        self.progress = QSlider(Qt.Orientation.Horizontal)
        self.progress.setTracking(False)
        self.start_button = QPushButton("Старт")
        self.stop_button = QPushButton("Стоп")
        self.resume_button = QPushButton("Продолжить")
        self.volume = QSlider(Qt.Orientation.Horizontal)
        self.volume.setMaximum(100)
        self.volume.setValue(round(self.player.snapshot().volume * 100))
        self.status = QLabel()
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setWordWrap(True)

        grid = QGridLayout(self)
        grid.addWidget(self.add_button, 0, 0, 1, 3)
        grid.addWidget(self.tracks, 1, 0, 1, 3)
        grid.addWidget(self.info, 2, 0, 1, 3)
        grid.addWidget(self.time, 3, 0)
        grid.addWidget(self.progress, 3, 1, 1, 2)
        grid.addWidget(self.start_button, 4, 0)
        grid.addWidget(self.stop_button, 4, 1)
        grid.addWidget(self.resume_button, 4, 2)
        grid.addWidget(QLabel("Громкость"), 5, 0)
        grid.addWidget(self.volume, 5, 1, 1, 2)
        grid.addWidget(self.status, 6, 0, 1, 3)

    def _connect_controls(self) -> None:
        """Связывает кнопки и ползунки с командами плеера."""
        self.add_button.clicked.connect(lambda: self._run(self._add_files))
        self.start_button.clicked.connect(lambda: self._run(self._start))
        self.stop_button.clicked.connect(lambda: self._run(self.player.pause))
        self.resume_button.clicked.connect(lambda: self._run(self.player.play))
        self.progress.valueChanged.connect(lambda: self._run(self._seek))
        self.volume.valueChanged.connect(lambda: self._run(self._set_volume))

    def _show_tracks(self) -> None:
        """Дописывает новые треки и сохраняет выделение при добавлении."""
        first = self.tracks.count()
        for track in self.playlist.tracks[first:]:
            validate_track(track)
            self.tracks.addItem(track.title)
        if self.tracks.currentRow() < 0 and self.tracks.count() > 0:
            self.tracks.setCurrentRow(max(0, self.playlist.index))
        self.start_button.setEnabled(self.tracks.count() > 0)

    def _run(self, action=None) -> None:
        """Выполняет команду и обновляет окно.

        Args:
            action: Метод кнопки или ползунка. По таймеру команда отсутствует.
        """
        try:
            if action is not None:
                self.status.clear()
                action()
            self._refresh()
        except (RetroPlayerError, OSError, ValueError) as error:
            self.status.setText(str(error))

    def _add_files(self) -> None:
        """Добавляет MP3 и показывает даже частично загруженный список."""
        files, _ = QFileDialog.getOpenFileNames(
            self, "Добавить MP3", str(self.music_dir), "MP3 (*.mp3 *.MP3)"
        )
        if files:
            try:
                added = self.playlist.add_files(files)
                self.status.setText(f"Добавлено треков: {added}")
            finally:
                self._show_tracks()

    def _start(self) -> None:
        """Загружает выделенный трек и запускает его с начала."""
        index = self.tracks.currentRow()
        if index < 0:
            raise PlaylistError("Выберите трек.")
        track = self.playlist.tracks[index]
        self.player.load(track.path, track.duration)
        self.playlist.set_current(index)
        self.player.play()

    def _set_volume(self) -> None:
        """Переводит громкость из процентов в число от 0 до 1."""
        percent = self.volume.value()
        self.player.set_volume(percent / 100)

    def _seek(self) -> None:
        """Переводит миллисекунды в секунды для звукового модуля."""
        duration = self.player.snapshot().duration
        if duration <= 0:
            return
        seconds = self.progress.value() / 1000
        if seconds >= duration:
            # Звуковой модуль принимает только позиции строго до конца трека.
            seconds = nextafter(duration, 0)
        self.player.seek(seconds)

    def _refresh(self) -> None:
        """Обновляет подписи, кнопки и позицию по состоянию звука."""
        audio = self.player.snapshot()
        track = self.playlist.current()
        if track is None:
            duration = 0
            self.info.setText("Трек не выбран")
        else:
            duration = track.duration
            self.info.setText(f"{track.title} — {track.artist}")
        elapsed = format_time(audio.position)
        self.time.setText(f"{elapsed} / {format_time(duration)}")
        self.stop_button.setEnabled(audio.state is PlaybackState.PLAYING)
        self.resume_button.setEnabled(audio.state is PlaybackState.PAUSED)
        self.progress.setEnabled(
            audio.duration > 0 and audio.state is not PlaybackState.ENDED
        )
        if not self.progress.isSliderDown():
            # Обновление от таймера не должно вызывать перемотку.
            with QSignalBlocker(self.progress):
                self.progress.setMaximum(slider_milliseconds(duration))
                self.progress.setValue(slider_milliseconds(audio.position))
