"""Палитра и размеры окна."""

from pathlib import Path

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
    path = Path(__file__).with_name("fonts") / "Manrope.ttf"
    font_id = QFontDatabase.addApplicationFont(str(path))
    families = QFontDatabase.applicationFontFamilies(font_id)
    return families[0] if families else None


def build_qss(colors=None, *, family: str | None = None):
    """Собирает стили окна.

    Args:
        colors: Полная палитра или None для стандартной палитры.
        family: Загруженный шрифт или None для системного.

    Returns:
        Строка QSS.

    Raises:
        ValueError: В палитре отсутствует обязательный цвет.
    """
    c = COLORS if colors is None else colors
    if missing := COLORS.keys() - c.keys():
        raise ValueError(f"Не хватает цветов: {', '.join(sorted(missing))}")
    font_rule = f'QWidget {{ font-family: "{family}"; }}' if family else ""
    return f"""
    {font_rule}
    QMainWindow {{ background: {c['base']}; }}
    QLabel, QStatusBar {{ color: {c['ink']}; font-size: 13px; }}
    QLabel#title {{ font-size: 20px; font-weight: 600; }}
    QLabel#heading {{ font-size: 17px; font-weight: 600; }}
    QLabel#artist, QLabel#trackTime {{ color: {c['muted']}; font-size: 12px; }}
    QFrame#playlistPanel {{
        background: {c['panel']}; border-left: 1px solid {c['line']};
    }}
    QTreeWidget {{
        color: {c['ink']}; background: transparent;
        border: 0; font-size: 13px; show-decoration-selected: 1;
    }}
    QTreeWidget::item {{
        padding: 6px 6px; border-bottom: 1px solid {c['line']};
    }}
    QTreeWidget::item:selected {{
        background: {c['selected']}; color: {c['ink']};
    }}
    QPushButton {{
        background: {c['base']}; color: {c['ink']};
        border: 1px solid {c['line']}; border-radius: 7px;
        padding: 5px 9px; font-size: 12px;
    }}
    QToolButton {{
        background: transparent; border: 1px solid transparent;
        border-radius: 7px;
    }}
    QPushButton:hover, QToolButton:hover {{ background: {c['selected']}; }}
    QPushButton:focus, QToolButton:focus {{
        border: 1px solid {c['accent']};
    }}
    QSlider {{ background: transparent; border: none; }}
    QSlider::groove:horizontal {{
        height: 4px; border-radius: 2px; background: {c['line']};
    }}
    QSlider::sub-page:horizontal {{
        border-radius: 2px; background: {c['accent']};
    }}
    QSlider::add-page:horizontal {{
        border-radius: 2px; background: {c['line']};
    }}
    QSlider::handle:horizontal {{
        background: {c['panel']}; border: 1px solid {c['accent']};
        border-radius: 7px; width: 13px; margin: -5px 0;
    }}
    QSlider::handle:horizontal:focus {{ background: {c['selected']}; }}
    """
