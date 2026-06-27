"""Global QSS theme generator.

Produces a stylesheet string consumed by the QApplication.
"""
from . import colors as c
from . import spacing as s


def generate_stylesheet(palette: dict[str, str] | None = None) -> str:
    """Build the complete application stylesheet.

    Args:
        palette: Optional color palette dict. If provided, uses these colors
        instead of the static colors module (for dynamic theme switching).
    """
    # Use provided palette or fall back to static colors module
    if palette:
        def _get(key: str, fallback: str = "") -> str:
            return palette.get(key, fallback)
    else:
        def _get(key: str, fallback: str = "") -> str:
            return getattr(c, key, fallback)

    return f"""
/* ── Global Reset ── */
QMainWindow, QWidget {{
    background-color: {_get("BG_PRIMARY")};
    color: {_get("TEXT_PRIMARY")};
    border: none;
    font-size: 13px;
}}

QToolTip {{
    background-color: {_get("BG_TERTIARY")};
    color: {_get("TEXT_PRIMARY")};
    border: 1px solid {_get("BORDER_DEFAULT")};
    border-radius: {s.RADIUS_MD}px;
    padding: 6px 10px;
    font-size: 12px;
}}

/* ── Scrollbars ── */
QScrollBar:vertical {{
    background: {_get("SCROLLBAR_TRACK")};
    width: 8px;
    border-radius: 4px;
}}
QScrollBar::handle:vertical {{
    background: {_get("SCROLLBAR_THUMB")};
    min-height: 32px;
    border-radius: 4px;
}}
QScrollBar::handle:vertical:hover {{
    background: {_get("SCROLLBAR_THUMB_HOVER")};
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0px;
}}
QScrollBar:horizontal {{
    background: {_get("SCROLLBAR_TRACK")};
    height: 8px;
    border-radius: 4px;
}}
QScrollBar::handle:horizontal {{
    background: {_get("SCROLLBAR_THUMB")};
    min-width: 32px;
    border-radius: 4px;
}}
QScrollBar::handle:horizontal:hover {{
    background: {_get("SCROLLBAR_THUMB_HOVER")};
}}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
    width: 0px;
}}

/* ── Splitters ── */
QSplitter::handle {{
    background: {_get("BORDER_SUBTLE")};
    width: 1px;
}}
QSplitter::handle:hover {{
    background: {_get("BORDER_DEFAULT")};
}}

/* ── Menus ── */
QMenu {{
    background-color: {_get("BG_TERTIARY")};
    border: 1px solid {_get("BORDER_SUBTLE")};
    border-radius: {s.RADIUS_MD}px;
    padding: 6px;
}}
QMenu::item {{
    padding: 8px 16px;
    border-radius: {s.RADIUS_SM}px;
    color: {_get("TEXT_SECONDARY")};
}}
QMenu::item:selected {{
    background-color: {_get("BG_QUATERNARY")};
    color: {_get("TEXT_PRIMARY")};
}}
QMenu::separator {{
    height: 1px;
    background: {_get("BORDER_SUBTLE")};
    margin: 6px 12px;
}}

/* ── ComboBoxes ── */
QComboBox {{
    background-color: {_get("BG_TERTIARY")};
    color: {_get("TEXT_PRIMARY")};
    border: 1px solid {_get("BORDER_DEFAULT")};
    border-radius: {s.RADIUS_SM}px;
    padding: 6px 10px;
    min-width: 120px;
}}
QComboBox::drop-down {{
    border: none;
    width: 24px;
}}
QComboBox::down-arrow {{
    image: none;
    border-left: 4px solid transparent;
    border-right: 4px solid transparent;
    border-top: 5px solid {_get("TEXT_SECONDARY")};
    width: 0px;
    height: 0px;
}}
QComboBox QAbstractItemView {{
    background-color: {_get("BG_TERTIARY")};
    color: {_get("TEXT_PRIMARY")};
    border: 1px solid {_get("BORDER_DEFAULT")};
    border-radius: {s.RADIUS_SM}px;
    selection-background-color: {_get("BG_QUATERNARY")};
    selection-color: {_get("TEXT_PRIMARY")};
    padding: 4px;
    outline: none;
}}
QComboBox QAbstractItemView::item {{
    padding: 6px 10px;
    border-radius: 4px;
}}
QComboBox QAbstractItemView::item:hover {{
    background-color: {_get("BG_QUATERNARY")};
}}
"""
