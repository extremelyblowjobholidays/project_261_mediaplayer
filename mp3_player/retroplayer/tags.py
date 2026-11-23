# tags.py
from dataclasses import dataclass

from pathlib import Path

from mutagen import MutagenError
from mutagen.easyid3 import EasyID3
from mutagen.mp3 import MP3

from retroplayer.errors import PlaylistError


@dataclass
class Track:
    """Один трек."""
    path: str
    title: str
    artist: str
    duration: float


def title_from_filename(path: str) -> str:
    """Получает название трека из имени файла.

    Args:
        path: Путь к аудиофайлу.

    Returns:
        Название трека без расширения.
    """
    title = Path(path).stem
    title = title.replace("_", " ").strip()
    if not title:
        return "Unknown"
    return title


def read_track(path: str) -> Track:
    """Считывает информацию о музыкальном треке.

    Args:
        path: Путь к MP3-файлу.

    Returns:
        Объект Track с информацией о композиции.

    Raises:
        PlaylistError: Если файл не существует.
    """
    file_path = Path(path)

    if not file_path.is_file():
        raise PlaylistError(f"Файл не найден: {path}")

    title = title_from_filename(path)
    artist = "Unknown"
    duration = 0.0

    try:
        audio = MP3(file_path)
        duration = audio.info.length

        try:
            tags = EasyID3(file_path)
            title = tags.get("title", [title])[0]
            artist = tags.get("artist", ["Unknown"])[0]
        except MutagenError:
            pass

    except MutagenError:
        pass

    return Track(
        path=file_path.as_posix(),
        title=title,
        artist=artist,
        duration=duration,
    )