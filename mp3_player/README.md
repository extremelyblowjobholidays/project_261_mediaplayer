# mp3_player

Локальный MP3-плеер на Python и PyQt6. Под кнопкой «Добавить MP3» находится список треков. Ниже показаны название, исполнитель и длительность текущего трека, три кнопки воспроизведения и два ползунка. Плейлист хранится в локальном JSON-файле.

## Сценарии работы плеера

- Нажмите «Добавить MP3» и выберите файлы на компьютере.
- Выделите строку и нажмите «Старт», чтобы запустить выбранный трек с начала.
- Нажмите «Стоп», чтобы приостановить звук, и «Продолжить», чтобы вернуться к сохранённой позиции.
- Используйте верхний ползунок для перемотки и нижний для громкости.

## Распределение работы

| Участник | Зона ответственности | Файлы внутри `mp3_player/` |
| --- | --- | --- |
| А | Воспроизведение, пауза, перемотка, громкость и состояние трека | `retroplayer/player.py`, `retroplayer/playback.py`, `tests/test_player.py`, `tests/test_playback.py` |
| Б | Плейлист, чтение метаданных MP3, аргументы запуска, пути и исключения | `retroplayer/playlist.py`, `retroplayer/tags.py`, `retroplayer/cli.py`, `retroplayer/paths.py`, `retroplayer/errors.py`, `tests/test_playlist.py`, `tests/test_tags.py`, `tests/test_cli.py`, `tests/test_paths.py` |
| В | Окно, элементы управления и сборка приложения | `main.py`, `retroplayer/gui.py`, `retroplayer/utils.py`, `tests/test_ui_logic.py`, `tests/conftest.py` |

## Установка

Команды рассчитаны на Python 3.12. Выполняйте их из корня проекта.

### Windows PowerShell

```powershell
cd mp3_player
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

В следующих разделах запускайте `python` через `.\.venv\Scripts\python.exe`. Этот способ работает без активации окружения.

### macOS и Linux

```bash
cd mp3_player
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

## Запуск

Запустите плеер из каталога `mp3_player/` через Python из виртуального окружения.

```bash
python main.py
```

При запуске можно указать свои пути к папке музыки, папке данных и файлу плейлиста. Относительные пути отсчитываются от текущего каталога.

```bash
python main.py --music-dir music --data-dir data --playlist lists/main.json
```

## Тесты

Запустите все тесты из каталога `mp3_player/` через Python из виртуального окружения.

```bash
python -m pytest
```

При активированном окружении та же команда работает из корня проекта.

Чтобы проверить только часть В из `mp3_player/`, выполните `python -m pytest tests/test_ui_logic.py`.
