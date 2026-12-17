"""Запускает MP3-плеер из консоли."""

from PyQt6.QtWidgets import QApplication, QMessageBox

from retroplayer.cli import make_config, parse_args
from retroplayer.errors import RetroPlayerError
from retroplayer.gui import MainWindow
from retroplayer.player import AudioPlayer
from retroplayer.playlist import Playlist


def main() -> int:
    """Собирает модули команды и открывает интерфейс.

    Returns:
        Код завершения Qt или 1 при ошибке.
    """
    app = QApplication([])
    try:
        config = make_config(parse_args())
        playlist = Playlist()
        playlist.load(config.playlist_file)
        player = AudioPlayer()
        try:
            window = MainWindow(config.music_dir, player, playlist)
            window.show()
            result = app.exec()
            playlist.save(config.playlist_file)
        finally:
            player.close()
        return result
    except (RetroPlayerError, OSError, ValueError) as error:
        QMessageBox.critical(None, "Ошибка плеера", str(error))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
