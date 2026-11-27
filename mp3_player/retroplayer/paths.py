"""Подготовка путей к файлам и папкам приложения."""
from pathlib import Path
from retroplayer.errors import ConfigError
import tempfile

def resolve_dir(path):
    """проверяет папку и создаёт её если её нет

    Args:
        path: путь к папке, относительный считается от места запуска

    Returns:
        полный путь к папке

    Raises:
        ConfigError: если на этом месте лежит файл или в папку нельзя писать
    """
    directory = Path(path)
    if directory.exists() and not directory.is_dir():
        raise ConfigError(f"Путь занят файлом: {path}")
    
    try:
        directory.mkdir(parents=True, exist_ok=True)
    except OSError as error:
        raise ConfigError(f"Не удалось создать папку: {path}") from error
    
    try:
        with tempfile.TemporaryFile(dir=directory):
            pass
    except OSError as error:
        raise ConfigError(f"Нет доступа на запись: {path}") from error
    
    return directory.resolve()


def resolve_playlist_file(path, data_dir):
    """выбирает файл плейлиста: свой путь важнее стандартного

    Args:
        path: путь из --playlist или None если флаг не задан
        data_dir: папка данных для стандартного пути

    Returns:
        полный путь к json файлу плейлиста

    Raises:
        ConfigError: если по этому пути лежит папка или каталог не создать
    """
    if path is None:
        return data_dir / "playlist.json"
    file_path = Path(path).resolve()

    if file_path.is_dir():
        raise ConfigError(f"Это папка, а не файл: {path}")

    resolve_dir(file_path.parent)

    return file_path