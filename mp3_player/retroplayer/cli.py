"""Аргументы запуска из командной строки."""
import argparse
from dataclasses import dataclass
from pathlib import Path

from retroplayer.paths import resolve_dir, resolve_playlist_file


@dataclass(frozen=True)
class Config:
    """настройки запуска"""
    music_dir: Path
    data_dir: Path
    playlist_file: Path


def parse_args(argv=None):
    """разбирает аргументы командной строки

    Args:
        argv: список аргументов или None, тогда берутся из командной строки

    Returns:
        разобранные аргументы
    """
    parser = argparse.ArgumentParser(description="локальный mp3 плеер")
    parser.add_argument("--music-dir", default="music", help="папка с музыкой")
    parser.add_argument("--data-dir", default="data", help="папка для данных")
    parser.add_argument("--playlist", default=None, help="json файл плейлиста")

    return parser.parse_args(argv)


def make_config(args):
    """создаёт настройки из аргументов и готовит папки

    Args:
        args: результат parse_args

    Returns:
        готовый объект Config

    Raises:
        ConfigError: если какой-то путь не подошёл
    """
    music_dir = resolve_dir(args.music_dir)
    data_dir = resolve_dir(args.data_dir)
    playlist_file = resolve_playlist_file(args.playlist, data_dir)
    return Config(music_dir, data_dir, playlist_file)