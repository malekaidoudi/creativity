"""Global QSS theme generator.

Produces a stylesheet string consumed by the QApplication.
"""
from . import colors as c
from . import spacing as s


def generate_stylesheet() -> str:
    """Build the complete application stylesheet."""
    return f"""
/* ── Global Reset ── */
QMainWindow, QWidget {{
    background-color: {c.BG_PRIMARY};
    color: {c.TEXT_PRIMARY};
    border: none;
    font-size: 13px;
}}

QToolTip {{
    background-color: {c.BG_TERTIARY};
    color: {c.TEXT_PRIMARY};
    border: 1px solid {c.BORDER_DEFAULT};
    border-radius: {s.RADIUS_MD}px;
    padding: 6px 10px;
    font-size: 12px;
}}

/* ── Scrollbars ── */
QScrollBar:vertical {{
    background: {c.SCROLLBAR_TRACK};
    width: 8px;
    border-radius: 4px;
}}
QScrollBar::handle:vertical {{
    background: {c.SCROLLBAR_THUMB};
    min-height: 32px;
    border-radius: 4px;
}}
QScrollBar::handle:vertical:hover {{
    background: {c.SCROLLBAR_THUMB_HOVER};
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0px;
}}
QScrollBar:horizontal {{
    background: {c.SCROLLBAR_TRACK};
    height: 8px;
    border-radius: 4px;
}}
QScrollBar::handle:horizontal {{
    background: {c.SCROLLBAR_THUMB};
    min-width: 32px;
    border-radius: 4px;
}}
QScrollBar::handle:horizontal:hover {{
    background: {c.SCROLLBAR_THUMB_HOVER};
}}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
    width: 0px;
}}

/* ── Splitters ── */
QSplitter::handle {{
    background: {c.BORDER_SUBTLE};
    width: 1px;
}}
QSplitter::handle:hover {{
    background: {c.BORDER_DEFAULT};
}}

/* ── Menus ── */
QMenu {{
    background-color: {c.BG_TERTIARY};
    border: 1px solid {c.BORDER_SUBTLE};
    border-radius: {s.RADIUS_MD}px;
    padding: 6px;
}}
QMenu::item {{
    padding: 8px 16px;
    border-radius: {s.RADIUS_SM}px;
    color: {c.TEXT_SECONDARY};
}}
QMenu::item:selected {{
    background-color: {c.BG_QUATERNARY};
    color: {c.TEXT_PRIMARY};
}}
QMenu::separator {{
    height: 1px;
    background: {c.BORDER_SUBTLE};
    margin: 6px 12px;
}}
"""
