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

Обложку можно проверить отдельно от звукового модуля. Для запуска всего окна нужны реализации А и Б и согласованный API плейлиста. Автопереход зависит от состояния окончания трека в звуковом модуле. Для обложки окно ожидает `read_cover(path)`, которая возвращает байты изображения или `None`.

Шрифт Manrope распространяется по лицензии SIL Open Font License. [Лицензия](retroplayer/fonts/OFL.txt) · [Источник шрифта](https://github.com/google/fonts/tree/main/ofl/manrope)

## Установка

Команды рассчитаны на Python 3.12. В корне клонированного репозитория перейдите в каталог `mp3_player/` и создайте виртуальное окружение.

```bash
cd mp3_player
python3 -m venv .venv
```

В macOS и Linux активируйте окружение командой `source .venv/bin/activate`. В Windows PowerShell используйте `.\.venv\Scripts\Activate.ps1`. Затем установите зависимости.

```bash
python -m pip install -r requirements.txt
```

## Локальная проверка обложки

Запустите тесты обложки из каталога `mp3_player/` в активированном окружении.

```bash
python -m pytest tests/test_artwork.py
```

## Запуск после объединения работ команды

В каталоге `mp3_player/` запустите общие тесты и приложение.

```bash
pytest
python main.py
```

При запуске можно указать свои пути к папке музыки, папке данных и файлу плейлиста.

```bash
python main.py --music-dir music --data-dir data --playlist lists/main.json
```
