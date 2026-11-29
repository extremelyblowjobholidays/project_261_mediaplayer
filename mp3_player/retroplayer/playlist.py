# playlist.py
import json
import base64
import random
from pathlib import Path

from retroplayer.errors import PlaylistError
from retroplayer.tags import Track, read_track


class Playlist:
    """Плейлист локальных MP3 с выбором трека и хранением в JSON."""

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

            if track.duration == 0.0:
                continue
            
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
        """сохраняет плейлист в JSON-файл

        Args:
            json_path: путь к файлу для сохранения плейлиста
        """
        data = {
            "tracks": [
                {
                    "path": track.path,
                    "title": track.title,
                    "artist": track.artist,
                    "picture": (base64.b64encode(track.picture).decode("ascii") if track.picture is not None else None),
                    "duration": track.duration,
                }
                for track in self.tracks
            ],
            "current": (
                self.current().path
                if self.current() is not None
                else None
            ),
            "shuffle": self.shuffle,
            "repeat": self.repeat,
        }

        with open(json_path, "w", encoding="utf-8") as file:
            json.dump(data, file, ensure_ascii=False, indent=4)

            
    def load(self, json_path):
        """загружает плейлист из JSON-файла

        Args:
            json_path: путь к JSON-файлу с сохранённым плейлистом

        Raises:
            PlaylistError: если JSON повреждён или имеет неправильную структуру
        """
        json_file = Path(json_path)

        if not json_file.is_file():
            return

        try:
            with open(json_file, "r", encoding="utf-8") as file:
                data = json.load(file)
        except (json.JSONDecodeError, UnicodeDecodeError) as error:
            raise PlaylistError("Не удалось прочитать файл плейлиста") from error

        if not isinstance(data, dict):
            raise PlaylistError("Некорректный формат плейлиста")

        try:
            loaded_tracks = []

            for track_data in data["tracks"]:
                if not isinstance(track_data, dict):
                    raise ValueError("Некорректная запись трека")

                track_path = Path(track_data["path"])

                if not track_path.is_file():
                    continue

                picture_data = track_data.get("picture")

                picture = (
                    base64.b64decode(picture_data, validate=True)
                    if picture_data is not None
                    else None
                )

                loaded_tracks.append(
                    Track(
                        path=track_data["path"],
                        title=track_data["title"],
                        artist=track_data["artist"],
                        duration=track_data["duration"],
                        picture=picture,
                    )
                )

            current_path = data["current"]
            shuffle = data["shuffle"]
            repeat = data["repeat"]

            if not isinstance(shuffle, bool):
                raise ValueError("Некорректное значение shuffle")

            if repeat not in ("off", "one", "all"):
                raise ValueError("Некорректное значение repeat")

        except (KeyError, TypeError, ValueError) as error:
            raise PlaylistError("Некорректные данные плейлиста") from error

        self.tracks = loaded_tracks
        self.shuffle = shuffle
        self.repeat = repeat

        self.index = -1

        if loaded_tracks:
            for index, track in enumerate(loaded_tracks):
                if track.path == current_path:
                    self.index = index
                    break

            if self.index == -1:
                self.index = 0