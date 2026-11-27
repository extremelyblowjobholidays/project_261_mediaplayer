"""Тесты AudioPlayer.

Основные тесты подменяют pygame и не требуют звукового устройства.
Проверка на настоящем MP3 запускается, только если задан путь:
RETROPLAYER_SAMPLE_MP3=путь/к/файлу.mp3 python -m pytest tests/test_player.py
"""

import os
import time
from types import SimpleNamespace

import pytest

from retroplayer import player as player_module
from retroplayer.errors import PlayerError
from retroplayer.playback import PlaybackState
from retroplayer.player import DEFAULT_VOLUME, AudioPlayer


class FakeError(Exception):
    """Подмена pygame.error."""


class FakeMusic:
    """Подмена pygame.mixer.music: записывает вызовы и отдаёт ответы."""

    def __init__(self):
        self.calls = []
        self.busy = False
        self.pos = -1
        self.fail = None  # имя метода, который должен выбросить pygame.error

    def _call(self, name, *args):
        self.calls.append((name, *args))
        if name == self.fail:
            raise FakeError(f"{name} failed")

    def load(self, path):
        self._call("load", path)

    def set_volume(self, value):
        self._call("set_volume", value)

    def play(self, start=0.0):
        self._call("play", start)
        self.busy, self.pos = True, 0

    def pause(self):
        self._call("pause")

    def unpause(self):
        self._call("unpause")
        self.busy = True

    def stop(self):
        self._call("stop")
        self.busy = False

    def unload(self):
        self._call("unload")

    def get_busy(self):
        return self.busy

    def get_pos(self):
        return self.pos


class FakeMixer:
    """Подмена pygame.mixer."""

    def __init__(self):
        self.music = FakeMusic()
        self.inited = False
        self.init_count = 0

    def get_init(self):
        return self.inited

    def init(self):
        self.inited = True
        self.init_count += 1

    def quit(self):
        self.music.calls.append(("quit",))
        self.inited = False


@pytest.fixture
def mixer(monkeypatch):
    fake = FakeMixer()
    fake_pygame = SimpleNamespace(mixer=fake, error=FakeError)
    monkeypatch.setattr(player_module, "pygame", fake_pygame)
    return fake


@pytest.fixture
def song(tmp_path):
    path = tmp_path / "song.mp3"
    path.write_bytes(b"ID3")
    return path


@pytest.fixture
def player(mixer, song):
    audio = AudioPlayer()
    audio.load(song, 90.0)
    mixer.music.calls.clear()
    return audio


def test_init_starts_empty_and_inits_mixer_once(mixer):
    first = AudioPlayer()
    AudioPlayer()
    assert mixer.init_count == 1
    assert first.snapshot().state is PlaybackState.EMPTY
    assert first.snapshot().volume == DEFAULT_VOLUME


def test_load_applies_volume_after_load(mixer, song):
    audio = AudioPlayer()
    audio.load(song, 90.0)
    assert mixer.music.calls == [
        ("load", str(song)), ("set_volume", DEFAULT_VOLUME)
    ]
    snap = audio.snapshot()
    assert (snap.state, snap.position, snap.duration) == (
        PlaybackState.READY, 0.0, 90.0
    )


def test_bad_input_keeps_mixer_and_state(player, mixer, tmp_path):
    with pytest.raises(PlayerError):
        player.load(tmp_path / "нет.mp3", 90.0)
    with pytest.raises(PlayerError):
        player.load(tmp_path / "song.mp3", 0)
    assert mixer.music.calls == []
    assert player.snapshot().state is PlaybackState.READY
    assert player.snapshot().duration == 90.0


def test_broken_file_gives_player_error_and_empty(player, mixer, song):
    mixer.music.fail = "load"
    with pytest.raises(PlayerError) as info:
        player.load(song, 90.0)
    assert isinstance(info.value.__cause__, FakeError)
    assert player.snapshot().state is PlaybackState.EMPTY
    assert player.snapshot().duration == 0.0


def test_volume_kept_between_files(player, mixer, song):
    player.set_volume(0.3)
    player.load(song, 120.0)
    assert mixer.music.calls[-1] == ("set_volume", 0.3)
    assert player.snapshot().volume == 0.3


def test_bad_volume_keeps_old_level(player, mixer):
    with pytest.raises(ValueError):
        player.set_volume(1.5)
    mixer.music.fail = "set_volume"
    with pytest.raises(PlayerError):
        player.set_volume(0.2)
    assert player.snapshot().volume == DEFAULT_VOLUME


def test_play_from_ready_starts_at_zero(player, mixer):
    player.play()
    assert mixer.music.calls == [("play", 0.0)]
    assert player.snapshot().state is PlaybackState.PLAYING


def test_stop_keeps_position_and_resume_uses_unpause(player, mixer):
    player.play()
    mixer.music.pos = 5000
    player.pause()
    # современный pygame на паузе тоже может отдавать get_busy() == False
    mixer.music.busy = False
    for _ in range(3):
        snap = player.snapshot()
        assert (snap.state, snap.position) == (PlaybackState.PAUSED, 5.0)
    player.play()
    assert mixer.music.calls[-1] == ("unpause",)
    assert player.snapshot().state is PlaybackState.PLAYING


def test_pause_error_gives_player_error(player, mixer):
    player.play()
    mixer.music.fail = "pause"
    with pytest.raises(PlayerError) as info:
        player.pause()
    assert isinstance(info.value.__cause__, FakeError)
    assert player.snapshot().state is PlaybackState.PLAYING


def test_seek_while_playing_restarts_from_target(player, mixer):
    player.play()
    player.seek(30)
    assert mixer.music.calls[-1] == ("play", 30.0)
    mixer.music.pos = 2000
    assert player.snapshot().position == 32.0


def test_seek_on_pause_waits_for_play(player, mixer):
    player.play()
    player.pause()
    mixer.music.calls.clear()
    player.seek(40)
    assert mixer.music.calls == []
    assert player.snapshot().position == 40.0
    player.play()
    assert mixer.music.calls == [("play", 40.0)]


def test_seek_in_ready_is_used_by_play(player, mixer):
    player.seek(40)
    player.play()
    assert mixer.music.calls == [("play", 40.0)]


def test_seek_rejects_end_and_empty(player, mixer):
    with pytest.raises(ValueError):
        player.seek(90)
    assert mixer.music.calls == []
    empty = AudioPlayer()
    with pytest.raises(PlayerError):
        empty.seek(10)
    with pytest.raises(PlayerError):
        empty.play()


def test_counter_minus_one_keeps_last_position(player, mixer):
    player.play()
    mixer.music.pos = 3000
    assert player.snapshot().position == 3.0
    mixer.music.pos = -1
    assert player.snapshot().position == 3.0


def test_natural_end_gives_ended_once_and_play_restarts(player, mixer):
    player.play()
    mixer.music.busy = False
    for _ in range(2):
        snap = player.snapshot()
        assert (snap.state, snap.position) == (PlaybackState.ENDED, 90.0)
    player.play()
    assert mixer.music.calls[-1] == ("play", 0.0)


def test_play_error_keeps_ready(player, mixer):
    mixer.music.fail = "play"
    with pytest.raises(PlayerError):
        player.play()
    assert player.snapshot().state is PlaybackState.READY


def test_close_is_safe_to_repeat(player, mixer):
    player.play()
    player.close()
    player.close()
    assert mixer.music.calls[-3:] == [("stop",), ("unload",), ("quit",)]
    assert mixer.music.calls.count(("quit",)) == 1
    assert player.snapshot().state is PlaybackState.EMPTY


def test_close_after_mixer_quit_is_safe(player, mixer):
    mixer.quit()  # например, окно закрыло pygame раньше плеера
    player.close()
    assert mixer.music.calls == [("quit",)]
    assert player.snapshot().state is PlaybackState.EMPTY


SAMPLE = os.environ.get("RETROPLAYER_SAMPLE_MP3")


@pytest.mark.skipif(
    not SAMPLE, reason="задай RETROPLAYER_SAMPLE_MP3 для проверки на MP3"
)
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
