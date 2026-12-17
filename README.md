# mp3_player

Локальный MP3-плеер на Python и PyQt6. Плеер показывает название, исполнителя, текущую позицию и длительность трека. Плейлист сохраняется при закрытии окна и загружается при следующем запуске.

## Установка и первый запуск

Понадобится Python 3.12. Откройте терминал в корне проекта, где находится папка `mp3_player`. Последняя команда каждого блока запускает плеер. При повторном запуске достаточно выполнить только её из той же папки.

### Windows PowerShell

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r mp3_player/requirements.txt
.\.venv\Scripts\python.exe mp3_player/main.py
```

### macOS и Linux

```bash
python3 -m venv .venv
./.venv/bin/python -m pip install -r mp3_player/requirements.txt
./.venv/bin/python mp3_player/main.py
```

## Управление

1. Нажмите «Добавить MP3» и выберите файлы на компьютере.
2. Выделите песню в списке и нажмите «Старт». Трек начнётся с начала.
3. «Стоп» сохраняет позицию. «Продолжить» возобновляет текущий трек.
4. Верхний ползунок перематывает запись, нижний регулирует громкость.

При запуске из корня проекта плейлист по умолчанию хранится в `data/playlist.json`. Для новой папки выбора музыки и другого файла плейлиста добавьте к команде запуска аргументы `--music-dir music --data-dir data --playlist data/favorites.json`. Относительные пути отсчитываются от папки запуска.

## Проверка

Из корня проекта в PowerShell выполните `.\.venv\Scripts\python.exe -m pytest`. На macOS и Linux выполните `./.venv/bin/python -m pytest`.

[Распределение работы и запуск из подпапки mp3_player](mp3_player/README.md)
