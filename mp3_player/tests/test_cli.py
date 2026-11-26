"""Тесты аргументов запуска и путей."""
import pytest

from retroplayer.cli import Config, make_config, parse_args
from retroplayer.errors import ConfigError


def test_parse_args_defaults():
    args = parse_args([])

    assert args.music_dir == "music"
    assert args.data_dir == "data"
    assert args.playlist is None


def test_parse_args_explicit():
    args = parse_args(
        ["--music-dir", "m", "--data-dir", "d", "--playlist", "p.json"]
    )

    assert args.music_dir == "m"
    assert args.data_dir == "d"
    assert args.playlist == "p.json"


def test_parse_args_unknown_flag():
    with pytest.raises(SystemExit):
        parse_args(["--abc"])


def test_help_has_only_real_flags(capsys):
    with pytest.raises(SystemExit):
        parse_args(["--help"])

    out = capsys.readouterr().out

    assert "--music-dir" in out
    assert "--data-dir" in out
    assert "--playlist" in out
    assert "--cover" not in out


def test_make_config_explicit_paths(tmp_path):
    args = parse_args([
        "--music-dir", str(tmp_path / "m"),
        "--data-dir", str(tmp_path / "d"),
        "--playlist", str(tmp_path / "lists" / "main.json"),
    ])

    config = make_config(args)

    assert isinstance(config, Config)
    assert config.music_dir == (tmp_path / "m").resolve()
    assert config.data_dir == (tmp_path / "d").resolve()
    assert config.playlist_file == (tmp_path / "lists" / "main.json").resolve()
    assert config.music_dir.is_dir()
    assert config.data_dir.is_dir()


def test_make_config_defaults(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    config = make_config(parse_args([]))

    assert config.music_dir == (tmp_path / "music").resolve()
    assert config.data_dir == (tmp_path / "data").resolve()
    assert config.playlist_file == (tmp_path / "data").resolve() / "playlist.json"


def test_make_config_bad_path(tmp_path):
    busy = tmp_path / "music"
    busy.write_text("x", encoding="utf-8")
    args = parse_args(["--music-dir", str(busy), "--data-dir", str(tmp_path / "d")])

    with pytest.raises(ConfigError):
        make_config(args)