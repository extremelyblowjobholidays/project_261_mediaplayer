# playlist.py
class Playlist:
    """Плейлист (заглушка: тела методов пока пустые)."""

    def __init__(self):
        self.tracks = []
        self.index = -1
        self.shuffle = False
        self.repeat = "off"

    def add_files(self, paths): return 0
    def add_folder(self, folder): return 0
    def remove(self, index): pass
    def set_current(self, index): return None
    def current(self): return None
    def next(self, auto=False): return None
    def prev(self): return None
    def save(self, json_path): pass
    def load(self, json_path): pass