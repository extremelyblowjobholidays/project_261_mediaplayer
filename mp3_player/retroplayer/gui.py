"""Главное окно плеера на PyQt6."""

from collections.abc import Callable, Sequence
from math import nextafter

from PyQt6.QtCore import QSize, QSignalBlocker, QTimer, Qt
from PyQt6.QtGui import QCloseEvent
from PyQt6.QtWidgets import (
    QFileDialog, QFrame, QGridLayout, QHBoxLayout, QHeaderView, QLabel,
    QMainWindow, QPushButton, QSizePolicy, QSlider, QStyle, QToolButton,
    QTreeWidget, QTreeWidgetItem, QWidget,
)

from retroplayer.artwork import TrackArtwork
from retroplayer.errors import PlaylistError, RetroPlayerError
from retroplayer.style import (
    ART_MIN, CONTROL_SIZE, GAP, MARGIN, MIN_WINDOW_SIZE, VOLUME_WIDTH,
    WINDOW_SIZE, build_qss, load_font,
)
from retroplayer.tags import Track
from retroplayer.utils import format_time

Icon = QStyle.StandardPixmap
HORIZONTAL = Qt.Orientation.Horizontal
UI_ERRORS = (RetroPlayerError, OSError, ValueError)
MS_PER_SECOND = 1000
MAX_SLIDER_VALUE = 2**31 - 1
NO_TRACK = "Трек не выбран"


class MainWindow(QMainWindow):
    """Показывает обложку, управление воспроизведением и плейлист.

    Attributes:
        player: Модуль воспроизведения, подключаемый при запуске.
        playlist: Плейлист с треками и индексом текущей записи.
        art: Обложка выбранного трека.
        title: Название трека.
        artist: Имя исполнителя.
        elapsed: Текущая позиция воспроизведения.
        duration: Полная длительность трека.
        progress: Ползунок перемотки.
        prev: Кнопка выбора предыдущего трека.
        toggle: Общая кнопка Stop/Play.
        next: Кнопка выбора следующего трека.
        volume: Ползунок громкости в процентах.
        add_button: Кнопка добавления MP3.
        tracks: Список треков с названиями и длительностью.
    """

    def __init__(self) -> None:
        """Создаёт окно, готовое к подключению плеера."""
        super().__init__()
        self.setWindowTitle("mp3_player")
        self.resize(*WINDOW_SIZE)
        self.setMinimumSize(*MIN_WINDOW_SIZE)
        self.setStyleSheet(build_qss(family=load_font()))

        root = QWidget()
        self.setCentralWidget(root)
        layout = QHBoxLayout(root)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addLayout(self._player_layout(), 58)
        layout.addWidget(self._playlist_panel(), 42)
        self._timer = QTimer(self, interval=100)
        self._timer.timeout.connect(self._run)

    def connect_player(self, music_dir, player, playlist, states) -> None:
        """Подключает модули команды к виджетам.

        Args:
            music_dir: Папка, с которой открывается выбор MP3.
            player: Проигрыватель участника А.
            playlist: Загруженный плейлист участника Б.
            states: Перечисление состояний воспроизведения.
        """
        self.player, self.playlist = player, playlist
        self._states = states
        self._last_state = None
        self._loaded_index = None
        self._shown_track = None
        self._music_dir = music_dir
        playlist.repeat = "all"
        playlist.shuffle = False
        self._show_playlist()
        self.add_button.clicked.connect(lambda: self._run(self._add_files))
        self.toggle.clicked.connect(lambda: self._run(self._toggle))
        self.prev.clicked.connect(
            lambda: self._run(self._advance, playlist.prev)
        )
        self.next.clicked.connect(
            lambda: self._run(self._advance, playlist.next)
        )
        self.tracks.itemActivated.connect(
            lambda row, _: self._run(
                self._start, self.tracks.indexOfTopLevelItem(row)
            )
        )
        self.progress.valueChanged.connect(
            lambda ms: self._run(self._seek, ms)
        )
        self.volume.valueChanged.connect(
            lambda value: self._run(player.set_volume, value / 100)
        )
        for control in (self.add_button, self.volume):
            control.setEnabled(True)
        self._refresh()
        self._timer.start()

    def set_playlist_tracks(
        self, tracks: Sequence[Track], current_index: int
    ) -> None:
        """Отображает треки и выделяет текущую строку.

        Args:
            tracks: Треки в порядке плейлиста.
            current_index: Индекс текущего трека. При -1 или выходе за
                границы списка выделение снимается.

        Raises:
            ValueError: Длительность трека отрицательная или неконечная.
        """
        rows = []
        for track in tracks:
            row = QTreeWidgetItem([track.title, format_time(track.duration)])
            row.setToolTip(0, track.title)
            row.setTextAlignment(
                1, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
            )
            rows.append(row)

        self.tracks.clear()
        self.tracks.addTopLevelItems(rows)
        if 0 <= current_index < len(rows):
            self.tracks.setCurrentItem(rows[current_index])

    def _player_layout(self) -> QGridLayout:
        """Собирает обложку и панель управления.

        Returns:
            Раскладка левой части окна.
        """
        layout = QGridLayout()
        layout.setContentsMargins(MARGIN, MARGIN, MARGIN, MARGIN)
        layout.setSpacing(GAP)
        layout.setColumnStretch(1, 1)
        layout.setRowMinimumHeight(0, ART_MIN)
        layout.setRowStretch(6, 1)

        center = Qt.AlignmentFlag.AlignHCenter
        self.art = TrackArtwork()
        self.art.setFixedSize(ART_MIN, ART_MIN)
        layout.addWidget(self.art, 0, 0, 1, 3, center)

        self.title = QLabel(NO_TRACK, objectName="title")
        self.artist = QLabel(objectName="artist")
        for label in (self.title, self.artist):
            label.setTextFormat(Qt.TextFormat.PlainText)
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            label.setSizePolicy(
                QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed
            )
        layout.addWidget(self.title, 1, 0, 1, 3)
        layout.addWidget(self.artist, 2, 0, 1, 3)

        self.elapsed = QLabel("00:00", objectName="trackTime")
        self.duration = QLabel("00:00", objectName="trackTime")
        self.progress = QSlider(
            HORIZONTAL, maximum=0, accessibleName="Перемотка",
            tracking=False, enabled=False,
        )
        layout.addWidget(self.elapsed, 3, 0)
        layout.addWidget(self.progress, 3, 1)
        layout.addWidget(self.duration, 3, 2)

        transport = QHBoxLayout()
        self.prev = self._button("Предыдущий трек", Icon.SP_MediaSkipBackward)
        self.toggle = self._button("Воспроизвести", Icon.SP_MediaPlay)
        self.next = self._button("Следующий трек", Icon.SP_MediaSkipForward)
        for button in (self.prev, self.toggle, self.next):
            transport.addWidget(button)
        layout.addLayout(transport, 4, 0, 1, 3, center)

        volume_row = QHBoxLayout()
        speaker = QLabel()
        speaker.setFixedSize(20, 20)
        speaker.setPixmap(
            self.style().standardIcon(Icon.SP_MediaVolume).pixmap(20, 20)
        )
        self.volume = QSlider(
            HORIZONTAL, maximum=100, accessibleName="Громкость", enabled=False
        )
        self.volume.setFixedWidth(VOLUME_WIDTH)
        volume_row.addWidget(speaker)
        volume_row.addWidget(self.volume)
        layout.addLayout(volume_row, 5, 0, 1, 3, center)
        return layout

    def _playlist_panel(self) -> QFrame:
        """Собирает пустой список треков с кнопкой добавления файлов.

        Returns:
            Панель плейлиста для правой части окна.
        """
        panel = QFrame(objectName="playlistPanel")
        layout = QGridLayout(panel)
        layout.setContentsMargins(MARGIN, MARGIN, MARGIN, MARGIN)
        layout.setSpacing(GAP)
        layout.setColumnStretch(0, 1)
        layout.setRowStretch(1, 1)

        self.add_button = QPushButton("Добавить MP3", enabled=False)
        layout.addWidget(QLabel("Плейлист", objectName="heading"), 0, 0)
        layout.addWidget(self.add_button, 0, 1)

        self.tracks = QTreeWidget(
            headerHidden=True, rootIsDecorated=False, accessibleName="Плейлист"
        )
        self.tracks.setHeaderLabels(["Название", "Длительность"])
        columns = self.tracks.header()
        columns.setStretchLastSection(False)
        columns.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        columns.setSectionResizeMode(
            1, QHeaderView.ResizeMode.ResizeToContents
        )
        layout.addWidget(self.tracks, 1, 0, 1, 2)
        return panel

    def _button(self, label: str, symbol: Icon) -> QToolButton:
        """Создаёт кнопку управления со стандартным значком Qt.

        Args:
            label: Подсказка и доступное имя кнопки.
            symbol: Значок кнопки.

        Returns:
            Настроенная кнопка управления.
        """
        button = QToolButton(
            icon=self.style().standardIcon(symbol),
            iconSize=QSize(22, 22),
            focusPolicy=Qt.FocusPolicy.StrongFocus,
            toolTip=label,
            accessibleName=label,
            enabled=False,
        )
        button.setFixedSize(*CONTROL_SIZE)
        return button

    def _run(self, action: Callable | None = None, *args) -> None:
        """Выполняет действие и обновляет интерфейс.

        Args:
            action: Обработчик кнопки или None при обновлении по таймеру.
            *args: Аргументы обработчика.
        """
        try:
            if action is not None:
                action(*args)
            self._refresh()
        except UI_ERRORS as error:
            self.statusBar().showMessage(str(error), 6000)

    def _add_files(self) -> None:
        """Добавляет MP3, выбранные пользователем."""
        paths, _ = QFileDialog.getOpenFileNames(
            self, "Добавить MP3", str(self._music_dir), "MP3 (*.mp3 *.MP3)"
        )
        if not paths:
            return
        old_count = len(self.playlist.tracks)
        try:
            added = self.playlist.add_files(paths)
        finally:
            if len(self.playlist.tracks) != old_count:
                self._show_playlist()
        self.statusBar().showMessage(f"Добавлено треков: {added}", 3000)

    def _show_playlist(self) -> None:
        """Обновляет строки и кнопки перехода при изменении списка."""
        tracks = self.playlist.tracks
        self.set_playlist_tracks(tracks, self.playlist.index)
        self.prev.setEnabled(bool(tracks))
        self.next.setEnabled(bool(tracks))

    def _start(self, index: int) -> None:
        """Выбирает загруженный трек и запускает его.

        Args:
            index: Позиция трека в плейлисте.

        Raises:
            PlaylistError: Индекс за пределами списка.
        """
        if not 0 <= index < len(self.playlist.tracks):
            raise PlaylistError("Трек отсутствует в плейлисте.")
        track = self.playlist.tracks[index]
        self.player.load(track.path, track.duration)
        self._loaded_index = index
        self.playlist.set_current(index)
        self.tracks.setCurrentItem(self.tracks.topLevelItem(index))
        self.player.play()
        self._last_state = self._states.PLAYING

    def _toggle(self) -> None:
        """Приостанавливает, продолжает или запускает выбранный трек."""
        state = self.player.snapshot().state
        if state is self._states.PLAYING:
            self.player.pause()
        elif state in (self._states.PAUSED, self._states.READY):
            self.player.play()
            self._last_state = self._states.PLAYING
        elif self.playlist.tracks:
            row = self.tracks.currentIndex().row()
            if row < 0:
                row = max(self.playlist.index, 0)
            self._start(row)

    def _advance(
        self, select_track: Callable[[], Track | None], attempts: int = 1
    ) -> None:
        """Запускает трек, выбранный плейлистом.

        Args:
            select_track: Метод плейлиста, выбирающий соседний трек.
            attempts: Сколько кандидатов проверить при ошибках загрузки.
        """
        previous = self.playlist.index
        for _ in range(attempts):
            try:
                if select_track() is None:
                    break
                self._start(self.playlist.index)
            except UI_ERRORS as error:
                self.statusBar().showMessage(str(error), 6000)
            else:
                return
        if self.player.snapshot().state is self._states.EMPTY:
            self._loaded_index = None
        if self._loaded_index is not None:
            previous = self._loaded_index
        self.playlist.index = previous
        self.tracks.setCurrentItem(self.tracks.topLevelItem(previous))

    def _seek(self, position_ms: int) -> None:
        """Перематывает трек по значению ползунка в миллисекундах.

        Args:
            position_ms: Позиция, выбранная пользователем.
        """
        duration = self.player.snapshot().duration
        if duration > 0:
            seconds = position_ms / MS_PER_SECOND
            self.player.seek(min(seconds, nextafter(duration, 0)))

    def _refresh(self) -> None:
        """Синхронизирует виджеты и обрабатывает окончание трека."""
        snapshot = self.player.snapshot()
        states = self._states
        if (
            snapshot.state is states.ENDED
            and self._last_state is states.PLAYING
        ):
            self._last_state = states.ENDED
            self._advance(
                lambda: self.playlist.next(auto=True),
                len(self.playlist.tracks),
            )
            snapshot = self.player.snapshot()
        self._last_state = snapshot.state
        track = self.playlist.current()
        duration = snapshot.duration or (track.duration if track else 0)
        self._show_playback_controls(snapshot.state, snapshot.duration)
        self._show_time(snapshot.position, duration)
        self._show_track(track)
        if not self.volume.isSliderDown():
            with QSignalBlocker(self.volume):
                self.volume.setValue(round(snapshot.volume * 100))

    def _show_playback_controls(self, state, duration: float) -> None:
        """Настраивает кнопку Stop/Play и доступность перемотки.

        Args:
            state: Текущее состояние звукового модуля.
            duration: Длительность, известная звуковому модулю.
        """
        states = self._states
        loaded = state in (states.READY, states.PAUSED, states.PLAYING)
        self.toggle.setEnabled(bool(self.playlist.tracks) or loaded)
        self.progress.setEnabled(loaded and duration > 0)
        if state is states.PLAYING:
            label, symbol = "Стоп без сброса", Icon.SP_MediaStop
        else:
            label, symbol = "Играть или продолжить", Icon.SP_MediaPlay
        if self.toggle.toolTip() != label:
            self.toggle.setIcon(self.style().standardIcon(symbol))
            self.toggle.setToolTip(label)
            self.toggle.setAccessibleName(label)

    def _show_time(self, position: float, duration: float) -> None:
        """Показывает время трека и обновляет ползунок перемотки.

        Args:
            position: Позиция воспроизведения в секундах.
            duration: Длительность трека в секундах.
        """
        self.duration.setText(format_time(duration))
        dragging = self.progress.isSliderDown()
        if dragging:
            position = self.progress.sliderPosition() / MS_PER_SECOND
        self.elapsed.setText(format_time(position))
        if dragging:
            return
        limit = min(duration, MAX_SLIDER_VALUE / MS_PER_SECOND)
        with QSignalBlocker(self.progress):
            self.progress.setRange(0, round(limit * MS_PER_SECOND))
            self.progress.setValue(round(min(position, limit) * MS_PER_SECOND))

    def _show_track(self, track: Track | None) -> None:
        """Показывает метаданные и обложку при смене текущего трека.

        Args:
            track: Текущий трек или None для пустого плейлиста.
        """
        if track is self._shown_track:
            return
        self._shown_track = track
        for label, text in (
            (self.title, track.title if track else NO_TRACK),
            (self.artist, track.artist if track else ""),
        ):
            label.setText(text)
            label.setToolTip(text)
        self.art.set_cover(getattr(track, "picture", None))

    def closeEvent(self, event: QCloseEvent) -> None:
        """Останавливает таймер перед закрытием окна.

        Args:
            event: Событие закрытия Qt.
        """
        self._timer.stop()
        super().closeEvent(event)
