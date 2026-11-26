"""Тесты настройки путей и проверки каталогов."""
import pytest

from retroplayer.errors import ConfigError
from retroplayer.paths import resolve_dir, resolve_playlist_file


def test_resolve_dir_creates_nested(tmp_path):
    target = tmp_path / "a" / "b" / "c"

    result = resolve_dir(target)

    assert target.is_dir()
    assert result == target.resolve()


def test_resolve_dir_existing_dir(tmp_path):
    result = resolve_dir(tmp_path)

    assert result == tmp_path.resolve()


def test_resolve_dir_file_conflict(tmp_path):
    busy = tmp_path / "music"
    busy.write_text("x", encoding="utf-8")

    with pytest.raises(ConfigError):
        resolve_dir(busy)


def test_resolve_dir_not_writable(tmp_path, monkeypatch):
    def broken(*args, **kwargs):
        raise OSError("нет прав")

    monkeypatch.setattr("retroplayer.paths.tempfile.TemporaryFile", broken)

    with pytest.raises(ConfigError):
        resolve_dir(tmp_path)


def test_playlist_default_path(tmp_path):
    result = resolve_playlist_file(None, tmp_path)

    assert result == tmp_path / "playlist.json"


def test_playlist_explicit_path_wins(tmp_path):
    custom = tmp_path / "my.json"

    result = resolve_playlist_file(custom, tmp_path / "data")

    assert result == custom.resolve()


def test_playlist_path_is_dir(tmp_path):
    folder = tmp_path / "lists"
    folder.mkdir()

    with pytest.raises(ConfigError):
        resolve_playlist_file(folder, tmp_path)


def test_playlist_creates_parent_dir(tmp_path):
    custom = tmp_path / "lists" / "main.json"

    resolve_playlist_file(custom, tmp_path)

    assert (tmp_path / "lists").is_dir()