"""Запускает MP3-плеер из консоли."""

import sys
from contextlib import closing

from PyQt6.QtWidgets import QApplication, QMessageBox

from retroplayer.errors import RetroPlayerError
from retroplayer.gui import MainWindow


def main(argv: list[str] | None = None) -> int:
    """Собирает модули команды и открывает интерфейс.

    Args:
        argv: Аргументы запуска без имени программы.

    Returns:
        Код завершения Qt или 1 при ошибке.
    """
    try:
        from retroplayer.cli import parse_args
        from retroplayer.paths import make_config
        from retroplayer.playback import PlaybackState
        from retroplayer.player import AudioPlayer
        from retroplayer.playlist import Playlist
    except ImportError as error:
        print(f"Сборка плеера неполная: {error}", file=sys.stderr)
        return 1

    app = QApplication(sys.argv[:1])
    try:
        config = make_config(parse_args(argv))
        playlist = Playlist()
        playlist.load(config.playlist_file)
        with closing(AudioPlayer()) as player:
            window = MainWindow()
            window.connect_player(
                config.music_dir, player, playlist, PlaybackState
            )
            window.show()
            result = app.exec()
            playlist.save(config.playlist_file)
        return result
    except (RetroPlayerError, OSError, ValueError) as error:
        QMessageBox.critical(None, "Ошибка плеера", str(error))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
