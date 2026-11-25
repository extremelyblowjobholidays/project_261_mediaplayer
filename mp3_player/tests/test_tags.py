"""Тесты чтения метаданных MP3 и подстановки названия."""
import pytest

from retroplayer.tags import title_from_filename, read_track
from retroplayer.errors import PlaylistError


def test_title_from_filename():
    """Проверяет получение названия из имени файла."""
    assert title_from_filename("my_song.mp3") == "my song"
    assert title_from_filename("The_Best_Day.mp3") == "The Best Day"


def test_title_from_filename_unknown():
    """Проверяет обработку имени из одних подчёркиваний."""
    assert title_from_filename("____.mp3") == "Unknown"


def test_read_track_missing_file():
    """Проверяет ошибку при отсутствии файла."""
    with pytest.raises(PlaylistError):
        read_track("missing_file.mp3")


def test_read_track_invalid_file(tmp_path):
    """Проверяет обработку некорректного MP3-файла."""
    file_path = tmp_path / "broken.mp3"
    file_path.write_text("Это не настоящий MP3-файл", encoding="utf-8")

    track = read_track(str(file_path))

    assert track.title == "broken"
    assert track.artist == "Unknown"
    assert track.duration == 0.0