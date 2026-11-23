# tags.py
from dataclasses import dataclass


@dataclass
class Track:
    """Один трек."""
    path: str
    title: str
    artist: str
    duration: float