# mp3_player

Командный проект локального MP3-плеера на Python и PyQt6. Слева в окне расположены обложка, название трека, исполнитель, время и управление воспроизведением. Справа находится плейлист с кнопкой «Добавить MP3».

Обложка берётся из тегов текущего MP3. Если обложки нет или изображение повреждено, область обложки остаётся пустой.

## Сценарии работы плеера

- Добавить локальные MP3 и выбрать трек в плейлисте.
- Приостановить воспроизведение и продолжить с той же позиции одной кнопкой Stop/Play.
- Выбрать предыдущий или следующий трек, перемотать текущий и отрегулировать громкость.
- Автоматически перейти к следующему треку при окончании текущего. После последнего трека воспроизведение продолжается с первого.

## Распределение работы

| Участник | Зона ответственности | Файлы внутри `mp3_player/` |
| --- | --- | --- |
| А | Воспроизведение, пауза, перемотка, громкость и состояние трека | `retroplayer/player.py`, `retroplayer/playback.py`, `tests/test_player.py`, `tests/test_playback.py` |
| Б | Плейлист, чтение метаданных и обложек MP3, аргументы запуска, пути и исключения | `retroplayer/playlist.py`, `retroplayer/tags.py`, `retroplayer/cli.py`, `retroplayer/paths.py`, `retroplayer/errors.py`, `tests/test_playlist.py`, `tests/test_tags.py`, `tests/test_cli.py`, `tests/test_paths.py` |
| В | Окно, элементы управления, оформление, показ обложки и сборка приложения | `main.py`, `retroplayer/gui.py`, `retroplayer/style.py`, `retroplayer/artwork.py`, `retroplayer/utils.py`, `retroplayer/fonts/`, `tests/test_artwork.py`, `tests/test_ui_logic.py` |

Интерфейс можно проверить отдельно от звукового модуля. Для запуска плеера нужны реализации звука, плейлиста, метаданных и настроек. Обложка приходит в `Track.picture` в виде байтов изображения или `None`. Автопереход срабатывает, когда звуковой модуль сообщает `PlaybackState.ENDED`.

Шрифт Manrope распространяется по лицензии SIL Open Font License. [Лицензия](retroplayer/fonts/OFL.txt) · [Источник шрифта](https://github.com/google/fonts/tree/main/ofl/manrope)

## Установка

Команды рассчитаны на Python 3.12. Выполняйте их из корня клонированного репозитория.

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

## Локальная проверка интерфейса

Запустите тесты интерфейса из каталога `mp3_player/` через Python из виртуального окружения.

```bash
python -m pytest tests/test_artwork.py tests/test_ui_logic.py
```

## Запуск после объединения работ команды

Из корня клона запустите все тесты командой `python -m pytest` через Python из виртуального окружения. Из каталога `mp3_player/` работают следующие команды.

```bash
python -m pytest
python main.py
```

При запуске можно указать свои пути к папке музыки, папке данных и файлу плейлиста.

```bash
python main.py --music-dir music --data-dir data --playlist lists/main.json
```
