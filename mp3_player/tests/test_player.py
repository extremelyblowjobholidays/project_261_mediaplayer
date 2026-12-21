"""Проверки AudioPlayer без звукового устройства."""

from unittest.mock import Mock, call

import pygame
import pytest

from retroplayer.errors import PlayerError
from retroplayer.playback import PlaybackState
from retroplayer.player import AudioPlayer


@pytest.fixture
def mixer(monkeypatch):
    fake = Mock()
    fake.get_init.return_value = (44100, -16, 2)
    fake.music.get_busy.return_value = True
    fake.music.get_pos.return_value = 0
    monkeypatch.setattr(pygame, "mixer", fake)
    return fake


@pytest.fixture
def song(tmp_path):
    path = tmp_path / "song.mp3"
    path.write_bytes(b"ID3")
    return path


@pytest.fixture
def player(mixer, song):
    audio = AudioPlayer()
    audio.load(song, 90)
    return audio


def test_load_restores_volume(player, mixer, song):
    player.set_volume(0.3)
    mixer.music.reset_mock()
    player.load(song, 120)
    assert mixer.music.mock_calls == [call.load(str(song)), call.set_volume(0.3)]
    assert player.snapshot().state is PlaybackState.READY


def test_missing_file(player, mixer, tmp_path):
    mixer.music.reset_mock()
    with pytest.raises(PlayerError):
        player.load(tmp_path / "missing.mp3", 90)
    assert mixer.music.mock_calls == []
    assert player.snapshot().state is PlaybackState.READY


def test_broken_file(player, mixer, song):
    mixer.music.load.side_effect = pygame.error("Ошибка чтения MP3")
    with pytest.raises(PlayerError):
        player.load(song, 90)
    assert player.snapshot().state is PlaybackState.EMPTY


def test_pause_and_resume(player, mixer):
    player.play()
    mixer.music.get_pos.return_value = 5000
    player.pause()
    mixer.music.pause.assert_called_once_with()
    mixer.music.get_busy.return_value = False
    assert player.snapshot().state is PlaybackState.PAUSED
    assert player.snapshot().position == 5
    player.play()
    mixer.music.unpause.assert_called_once_with()


def test_seek_on_pause(player, mixer):
    player.play()
    player.pause()
    mixer.music.play.reset_mock()
    player.seek(40)
    mixer.music.play.assert_not_called()
    player.play()
    mixer.music.play.assert_called_once_with(start=40)


def test_natural_end(player, mixer):
    player.play()
    assert player.snapshot().state is PlaybackState.PLAYING
    mixer.music.get_busy.return_value = False
    end = player.snapshot()
    assert end.state is PlaybackState.ENDED
    assert player.snapshot() == end
    assert player.snapshot().position == 90


def test_close_twice(player, mixer):
    player.close()
    mixer.get_init.return_value = None
    player.close()
    mixer.quit.assert_called_once_with()
    assert player.snapshot().state is PlaybackState.EMPTY
