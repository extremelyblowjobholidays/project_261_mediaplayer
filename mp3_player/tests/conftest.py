"""Путь к модулям плеера при запуске тестов из корня проекта."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
