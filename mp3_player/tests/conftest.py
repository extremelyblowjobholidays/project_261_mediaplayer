"""Общие настройки тестов интерфейса."""

import os

import pytest
from PyQt6.QtWidgets import QApplication


@pytest.fixture(scope="session")
def app() -> QApplication:
    """Возвращает приложение Qt для тестов с выводом вне экрана."""
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    return QApplication.instance() or QApplication([])
