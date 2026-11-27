"""Проверка запуска плеера из корня репозитория."""

import os
import subprocess
import sys
from pathlib import Path


def test_main_help_from_repository_root():
    """Проверяет импорты точки входа и вывод справки без открытия окна."""
    result = subprocess.run(
        [sys.executable, "mp3_player/main.py", "--help"],
        cwd=Path(__file__).resolve().parents[2],
        env={
            **os.environ,
            "QT_QPA_PLATFORM": "offscreen",
            "PYTHONIOENCODING": "utf-8",
        },
        capture_output=True,
        encoding="utf-8",
        check=False,
        timeout=15,
    )

    assert result.returncode == 0, result.stderr
    assert "--music-dir" in result.stdout
    assert "--data-dir" in result.stdout
    assert "--playlist" in result.stdout
