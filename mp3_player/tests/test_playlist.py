"""Тесты плейлиста и чтения треков."""
from retroplayer.playlist import Playlist
from retroplayer.tags import Track
from retroplayer.errors import PlaylistError
from pathlib import Path
import pytest
import json
import base64


# test for add_file()
def test_add_files(monkeypatch, tmp_path):
    first_file = tmp_path / "first.mp3"
    second_file = tmp_path / "second.mp3"

    first_file.write_bytes(b"fake mp3")
    second_file.write_bytes(b"fake mp3")

    def fake_read_track(path):
        return Track(
            path=str(path),
            title=Path(path).stem,
            artist="Artist",
            duration=100,
            picture=None,
        )

    monkeypatch.setattr("retroplayer.playlist.read_track", fake_read_track)

    playlist = Playlist()
    added = playlist.add_files([first_file, second_file])

    assert added == 2
    assert len(playlist.tracks) == 2
    assert playlist.index == 0
    assert playlist.tracks[0].title == "first"
    assert playlist.tracks[1].title == "second"


def test_add_files_skips_duplicates(monkeypatch, tmp_path):
    track_file = tmp_path / "song.mp3"
    track_file.write_bytes(b"fake mp3")

    def fake_read_track(path):
        return Track(
            path=str(path),
            title="Song",
            artist="Artist",
            duration=100,
            picture=None,
        )

    monkeypatch.setattr("retroplayer.playlist.read_track", fake_read_track)

    playlist = Playlist()
    added = playlist.add_files([track_file, track_file])

    assert added == 1
    assert len(playlist.tracks) == 1


def test_add_files_skips_non_mp3(monkeypatch, tmp_path):
    text_file = tmp_path / "notes.txt"
    text_file.write_text("not music")

    playlist = Playlist()
    added = playlist.add_files([text_file])

    assert added == 0
    assert playlist.tracks == []


def test_add_files_skips_missing_files():
    playlist = Playlist()
    added = playlist.add_files(["missing.mp3"])

    assert added == 0
    assert playlist.tracks == []

# tests for add_folder()
def test_add_folder(monkeypatch, tmp_path):
    music_folder = tmp_path / "music"
    subfolder = music_folder / "albums"

    subfolder.mkdir(parents=True)

    first_file = music_folder / "first.mp3"
    second_file = subfolder / "second.mp3"

    first_file.write_bytes(b"fake mp3")
    second_file.write_bytes(b"fake mp3")

    def fake_read_track(path):
        return Track(
            path=str(path),
            title=Path(path).stem,
            artist="Artist",
            duration=100,
            picture=None,
        )

    monkeypatch.setattr("retroplayer.playlist.read_track", fake_read_track)

    playlist = Playlist()
    added = playlist.add_folder(music_folder)

    assert added == 2
    assert len(playlist.tracks) == 2


def test_add_folder_empty(monkeypatch, tmp_path):
    empty_folder = tmp_path / "empty"
    empty_folder.mkdir()

    playlist = Playlist()
    added = playlist.add_folder(empty_folder)

    assert added == 0
    assert playlist.tracks == []


# test for remove()
def create_playlist():
    playlist = Playlist()
    playlist.tracks = [
        Track("a.mp3", "A", "Artist", 100, None),
        Track("b.mp3", "B", "Artist", 100, None),
        Track("c.mp3", "C", "Artist", 100, None),
    ]
    playlist.index = 1
    return playlist


def test_remove_track():
    playlist = create_playlist()

    playlist.remove(0)

    assert len(playlist.tracks) == 2
    assert playlist.tracks[0].title == "B"
    assert playlist.index == 0


def test_remove_current_track():
    playlist = create_playlist()

    playlist.remove(1)

    assert len(playlist.tracks) == 2
    assert playlist.tracks[playlist.index].title == "C"
    assert playlist.index == 1


def test_remove_last_track():
    playlist = create_playlist()
    playlist.index = 2

    playlist.remove(2)

    assert len(playlist.tracks) == 2
    assert playlist.index == 1


def test_remove_from_empty_playlist():
    playlist = Playlist()

    with pytest.raises(PlaylistError):
        playlist.remove(0)


def test_remove_invalid_index():
    playlist = create_playlist()

    with pytest.raises(PlaylistError):
        playlist.remove(10)


# test for set_current() and current()
def test_set_current():
    playlist = create_playlist()

    playlist.set_current(2)

    assert playlist.index == 2
    assert playlist.current().title == "C"


def test_set_current_invalid_index():
    playlist = create_playlist()

    with pytest.raises(PlaylistError):
        playlist.set_current(5)


def test_set_current_negative_index():
    playlist = create_playlist()

    with pytest.raises(PlaylistError):
        playlist.set_current(-1)


def test_current_empty_playlist():
    playlist = Playlist()

    assert playlist.current() is None


def test_current_without_selected_track():
    playlist = create_playlist()
    playlist.index = -1

    assert playlist.current() is None

# test for next()
def test_next_track():
    playlist = create_playlist()

    track = playlist.next()

    assert track.title == "C"
    assert playlist.index == 2


def test_next_at_end_without_repeat():
    playlist = create_playlist()
    playlist.index = 2

    track = playlist.next()

    assert track is None
    assert playlist.index == 2


def test_next_with_repeat_all():
    playlist = create_playlist()
    playlist.index = 2
    playlist.repeat = "all"

    track = playlist.next()

    assert track.title == "A"
    assert playlist.index == 0


def test_next_with_repeat_one_auto():
    playlist = create_playlist()
    playlist.index = 1
    playlist.repeat = "one"

    track = playlist.next(auto=True)

    assert track.title == "B"
    assert playlist.index == 1


def test_next_with_repeat_one_manual():
    playlist = create_playlist()
    playlist.index = 1
    playlist.repeat = "one"

    track = playlist.next()

    assert track.title == "C"
    assert playlist.index == 2


def test_next_empty_playlist():
    playlist = Playlist()

    assert playlist.next() is None


def test_next_shuffle(monkeypatch):
    playlist = create_playlist()
    playlist.index = 1

    monkeypatch.setattr("retroplayer.playlist.random.choice", lambda items: 2)

    track = playlist.next()

    assert track.title == "C"
    assert playlist.index == 2


def test_next_shuffle_single_track():
    playlist = Playlist()
    playlist.tracks = [Track("a.mp3", "A", "Artist", 100, None)]
    playlist.index = 0
    playlist.shuffle = True

    assert playlist.next() is None


# test for prev()
def test_prev_track():
    playlist = create_playlist()
    playlist.index = 2

    track = playlist.prev()

    assert track.title == "B"
    assert playlist.index == 1


def test_prev_at_start_without_repeat():
    playlist = create_playlist()
    playlist.index = 0

    track = playlist.prev()

    assert track is None
    assert playlist.index == 0


def test_prev_with_repeat_all():
    playlist = create_playlist()
    playlist.index = 0
    playlist.repeat = "all"

    track = playlist.prev()

    assert track.title == "C"
    assert playlist.index == 2


def test_prev_shuffle(monkeypatch):
    playlist = create_playlist()
    playlist.index = 1

    monkeypatch.setattr("retroplayer.playlist.random.choice", lambda items: 0)

    track = playlist.prev()

    assert track.title == "A"
    assert playlist.index == 0


def test_prev_shuffle_single_track():
    playlist = Playlist()
    playlist.tracks = [Track("a.mp3", "A", "Artist", 100, None)]
    playlist.index = 0
    playlist.shuffle = True

    assert playlist.prev() is None


def test_prev_empty_playlist():
    playlist = Playlist()

    assert playlist.prev() is None


# test for save()
def test_save_playlist(tmp_path):
    playlist = create_playlist()
    playlist.index = 1
    playlist.shuffle = True
    playlist.repeat = "all"

    playlist.tracks[0].picture = b"fake image data"

    json_path = tmp_path / "playlist.json"
    playlist.save(json_path)

    with open(json_path, encoding="utf-8") as file:
        data = json.load(file)

    assert len(data["tracks"]) == 3
    assert data["tracks"][0]["title"] == "A"
    assert data["tracks"][0]["artist"] == "Artist"
    assert data["tracks"][0]["duration"] == 100

    assert base64.b64decode(data["tracks"][0]["picture"]) == b"fake image data"
    assert data["tracks"][1]["picture"] is None

    assert data["current"] == "b.mp3"
    assert data["shuffle"] is True
    assert data["repeat"] == "all"


def test_save_empty_playlist(tmp_path):
    playlist = Playlist()
    json_path = tmp_path / "empty.json"

    playlist.save(json_path)

    with open(json_path, encoding="utf-8") as file:
        data = json.load(file)

    assert data["tracks"] == []
    assert data["current"] is None
    assert data["shuffle"] is False
    assert data["repeat"] == "off"


# test for load()
def test_load_playlist(tmp_path):
    first_file = tmp_path / "a.mp3"
    second_file = tmp_path / "b.mp3"

    first_file.write_bytes(b"fake mp3")
    second_file.write_bytes(b"fake mp3")

    json_path = tmp_path / "playlist.json"

    data = {
        "tracks": [
            {
                "path": str(first_file),
                "title": "A",
                "artist": "Artist",
                "duration": 100,
                "picture": base64.b64encode(b"cover").decode("ascii"),
            },
            {
                "path": str(second_file),
                "title": "B",
                "artist": "Artist",
                "duration": 150,
                "picture": None,
            },
        ],
        "current": str(second_file),
        "shuffle": True,
        "repeat": "all",
    }

    json_path.write_text(json.dumps(data), encoding="utf-8")

    playlist = Playlist()
    playlist.load(json_path)

    assert len(playlist.tracks) == 2
    assert playlist.tracks[0].title == "A"
    assert playlist.tracks[0].picture == b"cover"
    assert playlist.tracks[1].picture is None
    assert playlist.index == 1
    assert playlist.current().title == "B"
    assert playlist.shuffle is True
    assert playlist.repeat == "all"


def test_load_skips_missing_tracks(tmp_path):
    existing_file = tmp_path / "a.mp3"
    existing_file.write_bytes(b"fake mp3")

    json_path = tmp_path / "playlist.json"

    data = {
        "tracks": [
            {
                "path": str(existing_file),
                "title": "A",
                "artist": "Artist",
                "duration": 100,
                "picture": None,
            },
            {
                "path": str(tmp_path / "missing.mp3"),
                "title": "B",
                "artist": "Artist",
                "duration": 150,
                "picture": None,
            },
        ],
        "current": str(tmp_path / "missing.mp3"),
        "shuffle": False,
        "repeat": "off",
    }

    json_path.write_text(json.dumps(data), encoding="utf-8")

    playlist = Playlist()
    playlist.load(json_path)

    assert len(playlist.tracks) == 1
    assert playlist.current().title == "A"
    assert playlist.index == 0


def test_load_missing_json_file(tmp_path):
    playlist = create_playlist()
    original_tracks = playlist.tracks.copy()

    playlist.load(tmp_path / "missing.json")

    assert playlist.tracks == original_tracks


def test_load_invalid_json(tmp_path):
    json_path = tmp_path / "broken.json"
    json_path.write_text("{invalid json", encoding="utf-8")

    playlist = Playlist()

    with pytest.raises(PlaylistError):
        playlist.load(json_path)


def test_load_invalid_structure(tmp_path):
    json_path = tmp_path / "invalid.json"
    json_path.write_text(json.dumps({"wrong": "data"}), encoding="utf-8")

    playlist = Playlist()

    with pytest.raises(PlaylistError):
        playlist.load(json_path)