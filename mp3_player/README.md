# mp3_player

Командный проект на Python и PyQt6. Плеер открывает локальные MP3, показывает название, исполнителя и длительность, переключает треки и управляет громкостью и перемоткой.

Одна кнопка Stop/Play останавливает трек на текущей позиции и продолжает с неё. GIF справа воспроизводится вместе с треком и замирает на текущем кадре при остановке. Когда трек доигрывает, начинается следующий, а после последнего снова играет первый.

Текущее состояние проекта — каркас с файлами для реализации и тестов.

## Распределение работы

| Участник | Модули | Тесты |
| --- | --- | --- |
| А | `retroplayer/player.py`, `retroplayer/playback.py` | `tests/test_player.py`, `tests/test_playback.py` |
| Б | `retroplayer/errors.py`, `retroplayer/paths.py`, `retroplayer/tags.py`, `retroplayer/playlist.py`, `retroplayer/cli.py` | `tests/test_playlist.py`, `tests/test_tags.py`, `tests/test_paths.py`, `tests/test_cli.py` |
| В | `main.py`, `retroplayer/gui.py`, `retroplayer/style.py`, `retroplayer/artwork.py`, `retroplayer/utils.py` | `tests/test_artwork.py`, `tests/test_ui_logic.py` |

В `assets/` лежат GIF и статичная PNG для области текущего трека. Зависимости перечислены в `requirements.txt`.

## Команды из корня репозитория

Установка зависимостей

```bash
python -m pip install -r requirements.txt
```

Запуск приложения после реализации точки входа

```bash
python main.py
python main.py --music-dir music --data-dir data --playlist lists/main.json
python main.py --animation assets/chrome-loop.gif --cover assets/chrome-loop.png
```

Запуск тестов после их добавления

```bash
pytest
```
