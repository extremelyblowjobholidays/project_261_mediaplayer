from unittest.mock import patch

import pytest

from retroplayer.errors import PlayerError
from retroplayer.playback import PlaybackState
from retroplayer.player import AudioPlayer


@pytest.fixture
def player(tmp_path):
    song = tmp_path / "song.mp3"
    song.touch()
    with patch("pygame.mixer") as mixer:
        mixer.music.get_busy.return_value = True
        mixer.music.get_pos.return_value = 5000
        audio = AudioPlayer()
        audio.load(song, 90)
        yield audio


def test_load(player):
    assert player.snapshot().state is PlaybackState.READY
    assert player.snapshot().duration == 90


def test_missing_file(player, tmp_path):
    with pytest.raises(PlayerError):
        player.load(tmp_path / "missing.mp3", 90)
    assert player.snapshot().state is PlaybackState.READY


def test_pause_and_resume(player):
    player.play()
    player.pause()
    assert player.snapshot().state is PlaybackState.PAUSED
    assert player.snapshot().position == 5
    player.play()
    assert player.snapshot().state is PlaybackState.PLAYING
