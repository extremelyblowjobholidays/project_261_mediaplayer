"""Проверки встроенной обложки без звукового устройства."""

import os

import pytest
from PyQt6.QtCore import QBuffer, QIODevice
from PyQt6.QtGui import QColor, QImage
from PyQt6.QtWidgets import QApplication

from retroplayer.artwork import TrackArtwork


@pytest.fixture(scope="module")
def app():
    """Подготавливает Qt без открытия системного окна."""
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    return QApplication.instance() or QApplication([])


@pytest.fixture
def cover_bytes() -> bytes:
    """Собирает JPEG в памяти, как байты обложки из MP3."""
    image = QImage(60, 30, QImage.Format.Format_RGB32)
    image.fill(QColor("#285787"))
    buffer = QBuffer()
    assert buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    assert image.save(buffer, "JPEG")
    return bytes(buffer.data())


def test_embedded_cover_keeps_aspect_ratio(app, cover_bytes):
    """Показывает обложку и сохраняет пропорции после resize."""
    widget = TrackArtwork()
    try:
        widget.resize(240, 240)
        widget.show()
        widget.set_cover(cover_bytes)
        assert widget.pixmap().width() == 240
        assert widget.pixmap().height() == 120
        widget.resize(320, 240)
        app.processEvents()
        assert widget.pixmap().width() == 320
        assert widget.pixmap().height() == 160
    finally:
        widget.close()


@pytest.mark.parametrize("invalid_cover", [None, b"", b"not an image"])
def test_missing_or_invalid_cover_clears_previous(
    app, cover_bytes, invalid_cover
):
    """Пустые и повреждённые данные убирают предыдущую картинку."""
    widget = TrackArtwork()
    widget.set_cover(cover_bytes)
    assert not widget.pixmap().isNull()
    widget.set_cover(invalid_cover)
    assert widget.pixmap().isNull()
