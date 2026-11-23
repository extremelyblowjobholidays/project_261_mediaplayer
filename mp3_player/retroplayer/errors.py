"""Исключения приложения."""


class RetroPlayerError(Exception):
    """Базовое исключение приложения."""


class PlayerError(RetroPlayerError):
    """Ошибка воспроизведения."""


class PlaylistError(RetroPlayerError):
    """Ошибка работы с плейлистом или файлами треков."""


class AnalysisError(RetroPlayerError):
    """Ошибка анализа звука."""


class ConfigError(RetroPlayerError):
    """Ошибка настроек и путей."""