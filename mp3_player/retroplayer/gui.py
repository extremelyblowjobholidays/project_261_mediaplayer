"""Главное окно плеера на PyQt6."""

from collections.abc import Sequence

from PyQt6.QtCore import QSize, Qt
from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMainWindow,
    QPushButton,
    QSizePolicy,
    QSlider,
    QStyle,
    QToolButton,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from retroplayer.artwork import TrackArtwork
from retroplayer.style import (
    ART_MIN,
    CONTROL_SIZE,
    GAP,
    MARGIN,
    MIN_WINDOW_SIZE,
    VOLUME_WIDTH,
    WINDOW_SIZE,
    build_qss,
    load_font,
)
from retroplayer.tags import Track
from retroplayer.utils import format_time

Icon = QStyle.StandardPixmap
HORIZONTAL = Qt.Orientation.Horizontal


class MainWindow(QMainWindow):
    """Показывает обложку, управление воспроизведением и плейлист.

    Attributes:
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
        """Создаёт окно с пустым плейлистом и выключенными кнопками."""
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

    def _player_layout(self) -> QVBoxLayout:
        """Собирает обложку и панель управления.

        Returns:
            Вертикальная раскладка левой части окна.
        """
        layout = QVBoxLayout()
        layout.setContentsMargins(MARGIN, MARGIN, MARGIN, MARGIN)
        layout.setSpacing(GAP)

        self.art = TrackArtwork()
        self.art.setSizePolicy(
            QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed
        )
        self.art.setFixedSize(ART_MIN, ART_MIN)
        layout.addWidget(self.art, 0, Qt.AlignmentFlag.AlignHCenter)

        self.title = QLabel("Трек не выбран", objectName="title")
        self.artist = QLabel(objectName="artist")
        for label in (self.title, self.artist):
            label.setTextFormat(Qt.TextFormat.PlainText)
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            label.setSizePolicy(
                QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed
            )
            layout.addWidget(label)

        seek = QHBoxLayout()
        self.elapsed = QLabel("00:00", objectName="trackTime")
        self.duration = QLabel("00:00", objectName="trackTime")
        self.progress = QSlider(
            HORIZONTAL, maximum=0, accessibleName="Перемотка",
            tracking=False, enabled=False,
        )
        seek.addWidget(self.elapsed)
        seek.addWidget(self.progress, 1)
        seek.addWidget(self.duration)
        layout.addLayout(seek)

        transport = QHBoxLayout()
        transport.addStretch()
        self.prev = self._button("Предыдущий трек", Icon.SP_MediaSkipBackward)
        self.toggle = self._button("Воспроизвести", Icon.SP_MediaPlay)
        self.next = self._button("Следующий трек", Icon.SP_MediaSkipForward)
        for button in (self.prev, self.toggle, self.next):
            transport.addWidget(button)
        transport.addStretch()
        layout.addLayout(transport)

        volume_row = QHBoxLayout()
        volume_row.addStretch()
        speaker = QLabel()
        speaker.setPixmap(
            self.style().standardIcon(Icon.SP_MediaVolume).pixmap(20, 20)
        )
        self.volume = QSlider(
            HORIZONTAL, maximum=100, accessibleName="Громкость", enabled=False
        )
        self.volume.setFixedWidth(VOLUME_WIDTH)
        volume_row.addWidget(speaker)
        volume_row.addWidget(self.volume)
        volume_row.addStretch()
        layout.addLayout(volume_row)
        layout.addStretch(1)
        return layout

    def _playlist_panel(self) -> QFrame:
        """Собирает пустой список треков с кнопкой добавления файлов.

        Returns:
            Панель плейлиста для правой части окна.
        """
        panel = QFrame(objectName="playlistPanel")
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(MARGIN, MARGIN, MARGIN, MARGIN)
        layout.setSpacing(GAP)

        header = QHBoxLayout()
        self.add_button = QPushButton("Добавить MP3", enabled=False)
        header.addWidget(QLabel("Плейлист", objectName="heading"), 1)
        header.addWidget(self.add_button)
        layout.addLayout(header)

        self.tracks = QTreeWidget(
            headerHidden=True, rootIsDecorated=False, accessibleName="Плейлист"
        )
        self.tracks.setHeaderLabels(["Название", "Длительность"])
        columns = self.tracks.header()
        columns.setStretchLastSection(False)
        columns.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        columns.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        layout.addWidget(self.tracks, 1)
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
