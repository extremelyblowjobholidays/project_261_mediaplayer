# playlist.py
import json
import random
from pathlib import Path

from retroplayer.errors import PlaylistError
from retroplayer.tags import read_track


class Playlist:
    """Плейлист (заглушка: тела методов пока пустые)."""

    def __init__(self):
        self.tracks = []
        self.index = -1
        self.shuffle = False
        self.repeat = "off"

    def add_files(self, paths):
        """добавляет MP3-файлы в плейлист

        Args:
            paths: список путей к музыкальным файлам

        Returns:
            количество добавленных треков
        """
        added = 0

        existing_paths = {
            Path(track.path).resolve()
            for track in self.tracks
        }

        for path in paths:
            file_path = Path(path)

            if not file_path.is_file():
                continue

            if file_path.suffix.lower() != ".mp3":
                continue

            normalized_path = file_path.resolve()

            if normalized_path in existing_paths:
                continue

            track = read_track(file_path)

            self.tracks.append(track)
            existing_paths.add(normalized_path)
            added += 1

        if self.index == -1 and self.tracks:
            self.index = 0

        return added

    
    def add_folder(self, folder):
        """добавляет MP3-файлы из папки и её подпапок

        Args:
            folder: путь к папке с музыкальными файлами

        Returns:
            количество добавленных треков
        """
        folder_path = Path(folder)

        if not folder_path.exists():
            raise PlaylistError(f"Папка не найдена: {folder}")

        if not folder_path.is_dir():
            raise PlaylistError(f"Указанный путь не является папкой: {folder}")

        mp3_files = folder_path.rglob("*")
        return self.add_files(mp3_files)

    
    def remove(self, index):
        """удаляет трек из плейлиста

        Args:
            index: индекс трека, который нужно удалить

        Raises:
            PlaylistError: если индекс выходит за границы плейлиста
        """
        if not isinstance(index, int) or index < 0 or index >= len(self.tracks):
            raise PlaylistError(f"Некорректный индекс трека: {index}")

        del self.tracks[index]

        if not self.tracks:
            self.index = -1
        elif index < self.index:
            self.index -= 1
        elif index == self.index and self.index >= len(self.tracks):
            self.index = len(self.tracks) - 1


    def set_current(self, index):
        """устанавливает текущий трек по индексу

        Args:
            index: индекс трека, который нужно сделать текущим

        Raises:
            PlaylistError: если индекс выходит за границы плейлиста
        """
        if not isinstance(index, int) or index < 0 or index >= len(self.tracks):
            raise PlaylistError(f"Некорректный индекс трека: {index}")

        self.index = index

    
    def current(self):
        """возвращает текущий трек

        Returns:
            текущий объект Track или None, если плейлист пуст
        """
        if self.index == -1 or not self.tracks:
            return None

        return self.tracks[self.index]

    
    def next(self, auto=False):
        """переходит к следующему треку

        Args:
            auto: автоматический переход после окончания трека

        Returns:
            следующий объект Track или None, если переход невозможен
        """
        if not self.tracks:
            return None

        if self.repeat == "one" and auto:
            return self.current()

        if self.shuffle:
            if len(self.tracks) == 1:
                return None

            available_indices = [i for i in range(len(self.tracks)) if i != self.index]

            self.index = random.choice(available_indices)
            return self.current()

        next_index = self.index + 1

        if next_index < len(self.tracks):
            self.index = next_index
        elif self.repeat == "all":
            self.index = 0
        else:
            return None

        return self.current()


    def prev(self):
        """переходит к предыдущему треку

        Returns:
            предыдущий объект Track или None, если переход невозможен
        """
        if not self.tracks:
            return None

        if self.shuffle:
            if len(self.tracks) == 1:
                return None

            available_indices = [i for i in range(len(self.tracks)) if i != self.index]

            self.index = random.choice(available_indices)
            return self.current()

        previous_index = self.index - 1

        if previous_index >= 0:
            self.index = previous_index
        elif self.repeat == "all":
            self.index = len(self.tracks) - 1
        else:
            return None

        return self.current()

    
    def save(self, json_path): 
        pass
    def load(self, json_path): pass