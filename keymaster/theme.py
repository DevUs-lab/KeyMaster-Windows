from __future__ import annotations

from dataclasses import dataclass

from .paths import ASSETS_DIR


@dataclass(frozen=True)
class Palette:
    bg: str = "#f3f5f7"
    surface: str = "#ffffff"
    surface_alt: str = "#f8f9fb"
    surface_sunken: str = "#e9edf1"
    border: str = "#dde3e9"
    border_strong: str = "#c8d1da"
    text: str = "#20252b"
    text_soft: str = "#4b5561"
    muted: str = "#7a8592"
    faint: str = "#a5aeb8"
    accent: str = "#2d86b8"
    accent_hover: str = "#24739f"
    accent_soft: str = "#e4f2fa"
    accent_strong: str = "#1b5d82"
    green: str = "#2f9e69"
    green_hover: str = "#27875a"
    green_soft: str = "#e2f5eb"
    red: str = "#cf4c4c"
    red_soft: str = "#fdecec"
    error_bg: str = "#f7c1c1"
    error_fg: str = "#8f1a1a"
    error_line: str = "#d62828"
    amber: str = "#d19024"
    amber_soft: str = "#fdf3dc"
    neutral: str = "#fce2d2"
    dark: str = "#252b31"
    dark_alt: str = "#2e353c"
    dark_surface: str = "#373f47"
    dark_border: str = "#454f59"
    dark_text: str = "#f0f3f6"
    dark_muted: str = "#a7b1bc"
    white: str = "#ffffff"
    black: str = "#111417"
    sheet: str = "#ffffff"
    sheet_border: str = "#d6dbe1"


PALETTE = Palette()

FONT_UI = "Segoe UI"
FONT_MONO = "Cascadia Mono"


def ui_font(size: float = 10.0, weight: int | None = None) -> tuple[str, int]:
    from PySide6.QtGui import QFont

    return (FONT_UI, int(size * 10) if False else weight or QFont.Weight.Normal)


def application_stylesheet(p: Palette = PALETTE) -> str:
    check_icon = (ASSETS_DIR / "check-white.png").as_posix()
    return f"""
    * {{
        font-family: "Segoe UI";
        outline: none;
    }}
    QMainWindow, QWidget#AppRoot {{
        background: {p.bg};
        color: {p.text};
    }}
    QWidget {{
        color: {p.text};
        font-size: 13px;
    }}
    QToolTip {{
        background: {p.dark};
        color: {p.dark_text};
        border: 1px solid {p.dark_border};
        border-radius: 6px;
        padding: 6px 9px;
        font-size: 12px;
    }}
    QScrollArea {{
        border: none;
        background: transparent;
    }}
    QScrollArea > QWidget > QWidget {{
        background: transparent;
    }}
    QScrollBar:vertical {{
        border: none;
        background: transparent;
        width: 11px;
        margin: 2px;
    }}
    QScrollBar::handle:vertical {{
        background: {p.border_strong};
        min-height: 34px;
        border-radius: 4px;
    }}
    QScrollBar::handle:vertical:hover {{
        background: {p.muted};
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
        height: 0;
    }}
    QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
        background: transparent;
    }}
    QScrollBar:horizontal {{
        border: none;
        background: transparent;
        height: 11px;
        margin: 2px;
    }}
    QScrollBar::handle:horizontal {{
        background: {p.border_strong};
        min-width: 34px;
        border-radius: 4px;
    }}
    QPushButton {{
        border: 1px solid {p.border_strong};
        border-radius: 8px;
        background: {p.surface};
        color: {p.text};
        padding: 7px 14px;
        font-weight: 500;
    }}
    QPushButton:hover {{
        background: {p.surface_alt};
        border-color: {p.muted};
    }}
    QPushButton:pressed {{
        background: {p.surface_sunken};
    }}
    QPushButton:disabled {{
        color: {p.faint};
        background: {p.surface_alt};
        border-color: {p.border};
    }}
    QPushButton[role="primary"] {{
        background: {p.green};
        color: white;
        border: 1px solid {p.green};
        padding: 9px 20px;
    }}
    QPushButton[role="primary"]:hover {{
        background: {p.green_hover};
        border-color: {p.green_hover};
    }}
    QPushButton[role="primary"]:pressed {{
        background: #216f4b;
    }}
    QPushButton[role="primary"]:disabled {{
        background: {p.border};
        color: {p.faint};
        border-color: {p.border};
    }}
    QPushButton[role="accent"] {{
        background: {p.accent};
        color: white;
        border: 1px solid {p.accent};
    }}
    QPushButton[role="accent"]:hover {{
        background: {p.accent_hover};
    }}
    QPushButton[role="ghost"] {{
        background: transparent;
        border: 1px solid transparent;
        color: {p.text_soft};
    }}
    QPushButton[role="ghost"]:hover {{
        background: {p.surface_sunken};
    }}
    QPushButton[role="danger"] {{
        background: transparent;
        color: {p.red};
        border: 1px solid {p.red};
    }}
    QPushButton[role="danger"]:hover {{
        background: {p.red_soft};
    }}
    QToolButton {{
        border: none;
        background: transparent;
        border-radius: 7px;
        padding: 5px;
    }}
    QToolButton:hover {{
        background: rgba(40, 55, 70, 0.08);
    }}
    QToolButton:pressed {{
        background: rgba(40, 55, 70, 0.15);
    }}
    QToolButton[active="true"] {{
        background: {p.accent_soft};
    }}
    QLineEdit, QTextEdit, QPlainTextEdit, QSpinBox, QDoubleSpinBox, QComboBox {{
        background: {p.surface};
        border: 1px solid {p.border_strong};
        border-radius: 7px;
        padding: 7px 9px;
        selection-background-color: {p.accent};
    }}
    QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus, QSpinBox:focus,
    QDoubleSpinBox:focus, QComboBox:focus {{
        border: 1px solid {p.accent};
    }}
    QComboBox::drop-down {{
        border: none;
        width: 26px;
    }}
    QComboBox QAbstractItemView {{
        border: 1px solid {p.border_strong};
        background: {p.surface};
        selection-background-color: {p.accent_soft};
        selection-color: {p.text};
        padding: 4px;
        outline: 0;
    }}
    QCheckBox, QRadioButton {{
        spacing: 8px;
        color: {p.text};
    }}
    QCheckBox::indicator, QRadioButton::indicator {{
        width: 17px;
        height: 17px;
        border: 1px solid {p.border_strong};
        background: {p.surface};
    }}
    QCheckBox::indicator {{
        border-radius: 4px;
    }}
    QCheckBox::indicator:checked {{
        background: {p.accent};
        border-color: {p.accent};
        image: url("{check_icon}");
    }}
    QRadioButton::indicator {{
        border-radius: 9px;
    }}
    QRadioButton::indicator:checked {{
        background: {p.accent};
        border: 4px solid {p.surface};
        outline: 1px solid {p.accent};
    }}
    QTabWidget::pane {{
        border: none;
        background: transparent;
        top: -1px;
    }}
    QTabBar::tab {{
        background: transparent;
        color: {p.muted};
        padding: 9px 18px;
        border: none;
        border-bottom: 2px solid transparent;
        font-weight: 600;
    }}
    QTabBar::tab:selected {{
        color: {p.accent};
        border-bottom: 2px solid {p.accent};
    }}
    QTabBar::tab:hover {{
        color: {p.text};
    }}
    QGroupBox {{
        border: 1px solid {p.border};
        border-radius: 9px;
        margin-top: 14px;
        padding: 16px 12px 12px 12px;
        font-weight: 600;
    }}
    QGroupBox::title {{
        subcontrol-origin: margin;
        left: 12px;
        padding: 0 6px;
        color: {p.text_soft};
    }}
    QMenu {{
        background: {p.surface};
        border: 1px solid {p.border_strong};
        border-radius: 8px;
        padding: 6px;
    }}
    QMenu::item {{
        padding: 8px 28px 8px 30px;
        border-radius: 5px;
    }}
    QMenu::item:selected {{
        background: {p.accent_soft};
        color: {p.text};
    }}
    QMenu::separator {{
        height: 1px;
        background: {p.border};
        margin: 5px 8px;
    }}
    QDialog {{
        background: {p.bg};
    }}
    QFrame#Card {{
        background: {p.surface};
        border: 1px solid {p.border};
        border-radius: 12px;
    }}
    QFrame#Sidebar {{
        background: {p.surface};
        border-right: 1px solid {p.border};
    }}
    QFrame#TopBar {{
        background: {p.surface};
        border-bottom: 1px solid {p.border};
    }}
    QFrame#Footer {{
        background: {p.surface};
        border-top: 1px solid {p.border};
    }}
    QLabel[muted="true"] {{
        color: {p.muted};
    }}
    QLabel[heading="true"] {{
        font-weight: 700;
    }}
    QSplitter::handle {{
        background: {p.border};
    }}
    QFrame#Banner {{
        background: {p.amber_soft};
        border-bottom: 1px solid #ecd9a8;
    }}
    QLabel#HintChip {{
        background: {p.dark};
        color: {p.dark_text};
        border-radius: 13px;
        padding: 6px 16px;
        font-size: 12px;
        font-weight: 500;
    }}
    QFrame#PauseCard {{
        background: {p.surface};
        border: 1px solid {p.border_strong};
        border-radius: 16px;
    }}
    QLabel[badge="neutral"] {{
        background: {p.surface_sunken};
        color: {p.text_soft};
        border-radius: 9px;
        padding: 2px 9px;
        font-size: 11px;
        font-weight: 600;
    }}
    QLabel[badge="accent"] {{
        background: {p.accent_soft};
        color: {p.accent_strong};
        border-radius: 9px;
        padding: 2px 9px;
        font-size: 11px;
        font-weight: 600;
    }}
    QLabel[badge="green"] {{
        background: {p.green_soft};
        color: {p.green};
        border-radius: 9px;
        padding: 2px 9px;
        font-size: 11px;
        font-weight: 600;
    }}
    QLabel[badge="amber"] {{
        background: {p.amber_soft};
        color: {p.amber};
        border-radius: 9px;
        padding: 2px 9px;
        font-size: 11px;
        font-weight: 600;
    }}
    QFrame#LessonCard {{
        background: {p.surface};
        border: 1px solid {p.border};
        border-radius: 9px;
    }}
    QFrame#LessonCard:hover {{
        border: 1px solid {p.accent};
    }}
    QFrame#LessonCard[selected="true"] {{
        border: 2px solid {p.accent};
    }}
    QFrame#LessonCard[locked="true"] {{
        background: {p.surface_alt};
    }}
    QLabel#LessonPreview {{
        color: {p.text};
        font-family: "Cascadia Mono", "Consolas";
        font-size: 11px;
    }}
    QLabel#LessonTitle {{
        font-weight: 700;
        font-size: 13px;
    }}
    QFrame#LockPanel {{
        background: transparent;
    }}
    QFrame#LockChip {{
        background: {p.neutral};
        border: none;
        border-radius: 15px;
    }}
    QLabel#LockText {{
        color: {p.text};
        font-size: 11px;
        font-weight: 700;
    }}
    QPushButton[row="course"] {{
        text-align: left;
        border: none;
        background: transparent;
        color: {p.text_soft};
        padding: 6px 10px 6px 34px;
        border-radius: 6px;
        font-weight: 400;
    }}
    QPushButton[row="course"]:hover {{
        background: {p.surface_sunken};
        color: {p.text};
    }}
    QPushButton[row="course"]:checked {{
        background: {p.accent_soft};
        color: {p.accent_strong};
        font-weight: 600;
    }}
    QPushButton[row="layout"] {{
        text-align: left;
        border: none;
        background: transparent;
        color: {p.text_soft};
        padding: 6px 8px;
        border-radius: 6px;
        font-weight: 500;
    }}
    QPushButton[row="layout"]:hover {{
        background: {p.surface_sunken};
    }}
    QPushButton[row="custom"] {{
        text-align: left;
        border: none;
        background: transparent;
        color: {p.text_soft};
        padding: 6px 10px 6px 34px;
        border-radius: 6px;
        font-style: italic;
    }}
    QPushButton[row="custom"]:hover {{
        background: {p.surface_sunken};
    }}
    QPushButton[row="custom"]:checked {{
        background: {p.accent_soft};
        color: {p.accent_strong};
        font-weight: 600;
    }}
    QFrame#ProfileChip {{
        background: {p.surface};
        border: 1px solid {p.border};
        border-radius: 10px;
    }}
    QFrame#Sidebar {{
        background: {p.surface};
        border-right: 1px solid {p.border};
    }}
    QFrame#StatBanner {{
        border-radius: 10px;
    }}
    QLabel#PageTitle {{
        font-size: 18px;
        font-weight: 700;
    }}
    QFrame#ErrorRow {{
        background: {p.surface};
        border: 1px solid {p.border};
        border-radius: 8px;
    }}
    """
