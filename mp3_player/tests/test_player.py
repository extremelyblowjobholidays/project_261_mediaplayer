"""Тесты AudioPlayer. Для последнего теста задайте RETROPLAYER_SAMPLE_MP3."""

import os
import time
from unittest.mock import Mock, call

import pytest
from pygame import error as PygameError

from retroplayer import player as player_module
from retroplayer.errors import PlayerError
from retroplayer.playback import PlaybackState
from retroplayer.player import AudioPlayer, DEFAULT_VOLUME


@pytest.fixture
def mixer(monkeypatch):
    """Подменяет микшер, чтобы тесты работали без аудиоустройства."""
    fake = Mock()
    fake.get_init.return_value = None
    fake.music.get_busy.return_value = True
    fake.music.get_pos.return_value = 0
    monkeypatch.setattr(player_module.pygame, "mixer", fake)
    return fake


@pytest.fixture
def song(tmp_path):
    path = tmp_path / "song.mp3"
    path.write_bytes(b"ID3")
    return path


@pytest.fixture
def player(mixer, song):
    audio = AudioPlayer()
    mixer.get_init.return_value = (44100, -16, 2)
    audio.load(song, 90.0)
    mixer.music.reset_mock()
    return audio


def test_init_once(mixer, song):
    first = AudioPlayer()
    mixer.get_init.return_value = (44100, -16, 2)
    AudioPlayer()
    mixer.init.assert_called_once_with()
    assert first.snapshot().state is PlaybackState.EMPTY
    assert first.snapshot().volume == DEFAULT_VOLUME
    first.load(song, 90.0)
    mixer.music.set_volume.assert_called_once_with(DEFAULT_VOLUME)


def test_load_restores_volume(player, mixer, song):
    player.set_volume(0.3)
    player.play()
    player.seek(10)
    mixer.music.reset_mock()
    player.load(song, 120.0)
    assert mixer.music.mock_calls == [call.load(str(song)), call.set_volume(0.3)]
    snap = player.snapshot()
    assert snap.state is PlaybackState.READY
    assert snap.position == 0.0
    assert snap.duration == 120.0
    assert snap.volume == 0.3


def test_bad_input_keeps_track(player, mixer, song, tmp_path):
    with pytest.raises(PlayerError):
        player.load(tmp_path / "нет.mp3", 90.0)
    with pytest.raises(PlayerError):
        player.load(song, 0)
    assert mixer.music.mock_calls == []
    assert player.snapshot().state is PlaybackState.READY
    assert player.snapshot().duration == 90.0


def test_broken_file(player, mixer, song):
    mixer.music.load.side_effect = PygameError("load")
    with pytest.raises(PlayerError) as info:
        player.load(song, 90.0)
    assert info.value.__cause__ is mixer.music.load.side_effect
    assert player.snapshot().state is PlaybackState.EMPTY
    assert player.snapshot().duration == 0.0


def test_bad_volume_keeps_old_level(player, mixer):
    with pytest.raises(ValueError):
        player.set_volume(1.5)
    mixer.music.set_volume.assert_not_called()
    mixer.music.set_volume.side_effect = PygameError("volume")
    with pytest.raises(PlayerError):
        player.set_volume(0.2)
    assert player.snapshot().volume == DEFAULT_VOLUME


def test_pause_and_resume(player, mixer):
    player.play()
    mixer.music.play.assert_called_once_with(start=0.0)
    assert player.snapshot().state is PlaybackState.PLAYING
    mixer.music.get_pos.return_value = 5000
    player.pause()
    mixer.music.pause.assert_called_once_with()
    mixer.music.get_busy.return_value = False
    for _ in range(2):
        snap = player.snapshot()
        assert snap.state is PlaybackState.PAUSED
        assert snap.position == 5.0
    mixer.music.get_busy.return_value = True
    mixer.music.reset_mock()
    player.play()
    assert mixer.music.mock_calls == [call.unpause()]
    assert player.snapshot().state is PlaybackState.PLAYING


def test_play_and_pause_errors(player, mixer):
    mixer.music.play.side_effect = PygameError("play")
    with pytest.raises(PlayerError):
        player.play()
    assert player.snapshot().state is PlaybackState.READY

    mixer.music.play.side_effect = None
    player.play()
    mixer.music.pause.side_effect = PygameError("pause")
    with pytest.raises(PlayerError) as info:
        player.pause()
    assert info.value.__cause__ is mixer.music.pause.side_effect
    assert player.snapshot().state is PlaybackState.PLAYING


def test_seek_while_playing(player, mixer):
    player.play()
    player.seek(30)
    mixer.music.play.assert_called_with(start=30.0)
    mixer.music.get_pos.return_value = 2000
    assert player.snapshot().position == 32.0
    mixer.music.get_pos.return_value = -1
    assert player.snapshot().position == 32.0


@pytest.mark.parametrize("paused", [False, True])
def test_seek_waits_for_play(player, mixer, paused):
    if paused:
        player.play()
        player.pause()
    mixer.music.reset_mock()
    player.seek(40)
    assert mixer.music.mock_calls == []
    assert player.snapshot().position == 40.0
    player.play()
    assert mixer.music.mock_calls == [call.play(start=40.0)]


def test_seek_rejects_end_and_empty(player, mixer):
    with pytest.raises(ValueError):
        player.seek(90)
    assert mixer.music.mock_calls == []
    empty = AudioPlayer()
    with pytest.raises(PlayerError):
        empty.seek(10)
    with pytest.raises(PlayerError):
        empty.play()


def test_natural_end(player, mixer):
    player.play()
    mixer.music.get_busy.return_value = False
    for _ in range(2):
        snap = player.snapshot()
        assert snap.state is PlaybackState.ENDED
        assert snap.position == 90.0
    mixer.music.play.reset_mock()
    player.play()
    mixer.music.play.assert_called_once_with(start=0.0)


@pytest.mark.parametrize("already_closed", [False, True])
def test_close(player, mixer, already_closed):
    player.play()
    mixer.reset_mock()
    if already_closed:
        mixer.get_init.return_value = None
        player.close()
        assert mixer.mock_calls == [call.get_init()]
    else:
        player.close()
        assert mixer.mock_calls == [
            call.get_init(), call.music.stop(), call.music.unload(), call.quit()
        ]
    assert player.snapshot().state is PlaybackState.EMPTY

    mixer.get_init.return_value = None
    mixer.reset_mock()
    player.close()
    assert mixer.mock_calls == [call.get_init()]
    assert player.snapshot().state is PlaybackState.EMPTY


SAMPLE = os.environ.get("RETROPLAYER_SAMPLE_MP3")


@pytest.mark.skipif(not SAMPLE, reason="Нужен путь к MP3")
def test_real_mp3():
    from mutagen.mp3 import MP3

    duration = MP3(SAMPLE).info.length
    audio = AudioPlayer()
    try:
        audio.load(SAMPLE, duration)
        audio.set_volume(0.2)
        audio.play()
        time.sleep(1.0)
        playing = audio.snapshot()
        assert playing.state is PlaybackState.PLAYING
        assert 0.5 < playing.position < 2.0
        audio.pause()
        stopped = audio.snapshot().position
        time.sleep(0.5)
        assert audio.snapshot().position == stopped
        audio.seek(duration / 2)
        audio.play()
        time.sleep(0.5)
        assert audio.snapshot().position >= duration / 2
    finally:
        audio.close()
