"""Показ обложки, встроенной в аудиофайл."""

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPixmap, QResizeEvent
from PyQt6.QtWidgets import QLabel, QSizePolicy


class TrackArtwork(QLabel):
    """Показывает статичную обложку текущего трека."""

    def __init__(self) -> None:
        """Создаёт пустую область для изображения."""
        super().__init__(
            alignment=Qt.AlignmentFlag.AlignCenter,
            accessibleName="Обложка трека",
        )
        self._original = QPixmap()
        ignored = QSizePolicy.Policy.Ignored
        self.setSizePolicy(ignored, ignored)

    def set_cover(self, data: bytes | None) -> None:
        """Заменяет обложку байтами из тегов MP3.

        Args:
            data: Встроенное изображение или None. Если его невозможно
                декодировать, область остаётся пустой.
        """
        self._original = QPixmap()
        if isinstance(data, bytes) and data:
            self._original.loadFromData(data)
        self._draw_cover()

    def resizeEvent(self, event: QResizeEvent) -> None:
        """Подгоняет исходное изображение под размеры области.

        Args:
            event: Событие изменения размера Qt.
        """
        super().resizeEvent(event)
        self._draw_cover()

    def _draw_cover(self) -> None:
        """Рисует обложку, сохраняя пропорции."""
        if self._original.isNull():
            self.clear()
            return
        image = self._original.scaled(
            self.contentsRect().size(),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        self.setPixmap(image)
