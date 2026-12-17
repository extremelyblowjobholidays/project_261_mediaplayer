"""Общие настройки тестов интерфейса."""

import os
import sys
from pathlib import Path

import pytest
from PyQt6.QtWidgets import QApplication


sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


@pytest.fixture(scope="session")
def app() -> QApplication:
    """Возвращает приложение Qt для тестов с выводом вне экрана."""
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    return QApplication.instance() or QApplication([])
