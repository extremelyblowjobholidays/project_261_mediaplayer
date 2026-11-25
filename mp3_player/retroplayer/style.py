"""Палитра и размеры окна."""

from pathlib import Path
from string import Template

from PyQt6.QtGui import QFontDatabase


WINDOW_SIZE = (704, 454)
MIN_WINDOW_SIZE = (620, 430)
MARGIN, GAP, ART_MIN = 16, 8, 220
VOLUME_WIDTH = 164
CONTROL_SIZE = (42, 34)
COLORS = {
    "base": "#f5f5f6", "panel": "#fafafb", "line": "#d5d7db",
    "ink": "#222529", "accent": "#525963", "selected": "#e0e3e7",
    "muted": "#515760",
}


def load_font() -> str | None:
    """Регистрирует Manrope для интерфейса Qt.

    Returns:
        Имя семейства или None для системного шрифта.
    """
    if "Manrope" in QFontDatabase.families():
        return "Manrope"
    font_path = Path(__file__).with_name("fonts") / "Manrope.ttf"
    font_id = QFontDatabase.addApplicationFont(str(font_path))
    families = QFontDatabase.applicationFontFamilies(font_id)
    return families[0] if families else None


def build_qss(colors=None, *, family: str | None = None) -> str:
    """Собирает стили окна.

    Args:
        colors: Полная палитра или None для стандартной палитры.
        family: Загруженный шрифт или None для системного.

    Returns:
        Строка QSS.

    Raises:
        ValueError: В палитре отсутствует обязательный цвет.
    """
    palette = COLORS if colors is None else colors
    missing = COLORS.keys() - palette.keys()
    if missing:
        raise ValueError(f"Не хватает цветов: {', '.join(sorted(missing))}")
    font_rule = f'QWidget {{ font-family: "{family}"; }}' if family else ""
    template = Path(__file__).with_suffix(".qss").read_text(encoding="utf-8")
    return Template(template).substitute(palette, font_rule=font_rule)
