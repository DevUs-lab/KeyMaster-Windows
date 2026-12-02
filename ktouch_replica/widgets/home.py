from __future__ import annotations

import textwrap
from typing import Callable

from PySide6.QtCore import QEvent, QSize, Qt, Signal
from PySide6.QtGui import QColor, QFont, QFontMetrics
from PySide6.QtWidgets import (
    QFrame,
    QGraphicsDropShadowEffect,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QToolTip,
    QVBoxLayout,
    QWidget,
)

from ..library import ResourceLibrary, custom_lessons_course
from ..model import Course, Lesson
from ..storage import Profile, ProfileStore, Settings, friendly_date
from ..theme import PALETTE
from ..icons import make_icon
from .common import (
    Badge,
    Button,
    ElidedLabel,
    Heading,
    IconTextButton,
    MutedLabel,
    ToolButton,
    repolish,
)
from .dialogs import LessonEditorDialog, LessonStatsDialog, ProfileDialog


class LessonCard(QFrame):
    clicked = Signal()
    double_clicked = Signal()
    stats_requested = Signal()

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self._lesson: Lesson | None = None
        self._preview_widget: QLabel | None = None

    def set_preview_source(self, lesson: Lesson, widget: QLabel) -> None:
        self._lesson = lesson
        self._preview_widget = widget

    def update_preview(self, card_width: float) -> None:
        if self._lesson is None or self._preview_widget is None:
            return
        fm = QFontMetrics(self._preview_widget.font())
        char_width = max(1, fm.horizontalAdvance("M"))
        available = max(80.0, card_width - 28.0)
        max_chars = max(12, int(available / char_width))
        max_lines = max(3, int(self._preview_widget.height() / max(1, fm.lineSpacing())))
        self._preview_widget.setText(_lesson_preview(self._lesson, max_chars, max_lines))

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseDoubleClickEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self.double_clicked.emit()
            event.accept()
            return
        super().mouseDoubleClickEvent(event)


def _lesson_preview(lesson: Lesson, max_chars: int, max_lines: int) -> str:
    """Build a cleanly wrapped, line-aligned preview for a lesson card."""
    lines: list[str] = []
    truncated = False
    for raw in lesson.lines:
        compact = " ".join(raw.split())
        if not compact:
            continue
        wrapped = textwrap.wrap(
            compact,
            width=max_chars,
            break_long_words=True,
            break_on_hyphens=False,
        ) or [compact]
        for piece in wrapped:
            if len(lines) >= max_lines:
                truncated = True
                break
            lines.append(piece)
        if truncated:
            break
    if not lines:
        return "This lesson contains no text yet."
    if truncated:
        last = lines[-1]
        if len(last) >= max_chars:
            last = last[: max(1, max_chars - 1)]
        lines[-1] = last.rstrip() + "\u2026"
    return "\n".join(lines)


class HomePage(QWidget):
    start_requested = Signal(object, object)  # Course, Lesson
    manage_profiles_requested = Signal()
    menu_requested = Signal()

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.library: ResourceLibrary | None = None
        self.profile_store: ProfileStore | None = None
        self.settings: Settings | None = None
        self.profile: Profile | None = None
        self.course: Course | None = None
        self.lesson: Lesson | None = None
        self._expanded_layouts: set[str] = set()
        self._show_description = False
        self._cards: list[LessonCard] = []
        self._columns = 0
        self._grid_width = 0.0
        self.setObjectName("HomePage")

        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ---------------------------------------------------------- sidebar
        self.sidebar = QFrame()
        self.sidebar.setObjectName("Sidebar")
        self.sidebar.setFixedWidth(310)
        sidebar_layout = QVBoxLayout(self.sidebar)
        sidebar_layout.setContentsMargins(0, 0, 0, 0)
        sidebar_layout.setSpacing(0)

        profile_bar = QWidget()
        profile_bar.setObjectName("TopBar")
        profile_layout = QHBoxLayout(profile_bar)
        profile_layout.setContentsMargins(14, 11, 10, 11)
        profile_layout.setSpacing(10)

        avatar = QLabel()
        avatar.setFixedSize(36, 36)
        avatar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        avatar.setPixmap(make_icon("user", 18, PALETTE.white).pixmap(18, 18))
        avatar.setStyleSheet(f"background: {PALETTE.accent}; border-radius: 18px;")
        self.profile_name = QLabel("")
        name_font = self.profile_name.font()
        name_font.setPointSizeF(12.5)
        name_font.setWeight(QFont.Weight.DemiBold)
        self.profile_name.setFont(name_font)
        self.profile_skill = MutedLabel("")
        self.profile_skill.setStyleSheet("font-size: 11px;")
        profile_text = QVBoxLayout()
        profile_text.setSpacing(0)
        profile_text.addWidget(self.profile_name)
        profile_text.addWidget(self.profile_skill)
        self.manage_button = ToolButton("users", tooltip="Manage profiles")
        self.manage_button.clicked.connect(self.manage_profiles_requested)
        profile_layout.addWidget(avatar)
        profile_layout.addLayout(profile_text, 1)
        profile_layout.addWidget(self.manage_button)
        sidebar_layout.addWidget(profile_bar)

        self.sidebar_scroll = QScrollArea()
        self.sidebar_scroll.setWidgetResizable(True)
        self.sidebar_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.sidebar_contents = QWidget()
        self.sidebar_scroll.setWidget(self.sidebar_contents)
        self.sidebar_layout = QVBoxLayout(self.sidebar_contents)
        self.sidebar_layout.setContentsMargins(8, 6, 8, 16)
        self.sidebar_layout.setSpacing(2)
        sidebar_layout.addWidget(self.sidebar_scroll, 1)

        root.addWidget(self.sidebar)

        # ------------------------------------------------------- main column
        main = QWidget()
        main_layout = QVBoxLayout(main)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        header = QWidget()
        header.setObjectName("TopBar")
        header_layout = QVBoxLayout(header)
        header_layout.setContentsMargins(18, 10, 14, 10)
        header_layout.setSpacing(6)

        title_row = QHBoxLayout()
        title_row.setSpacing(6)
        self.course_title = ElidedLabel("")
        self.course_title.setObjectName("PageTitle")
        self.info_button = ToolButton("info", tooltip="Show course description", button_size=30, size=16)
        self.info_button.setCheckable(True)
        self.info_button.toggled.connect(self._toggle_description)
        self.layout_badge = Badge("")
        self.layout_badge.setProperty("badge", "neutral")
        self.add_lesson_button = IconTextButton("Add New Lesson", "plus", role="accent")
        self.add_lesson_button.setIcon(make_icon("plus", 15, PALETTE.white))
        self.add_lesson_button.clicked.connect(self._add_custom_lesson)
        self.add_lesson_button.hide()
        menu = ToolButton("menu", tooltip="Open menu")
        menu.clicked.connect(self.menu_requested)
        title_row.addWidget(self.course_title, 1)
        title_row.addWidget(self.info_button, 0)
        title_row.addSpacing(4)
        title_row.addWidget(self.add_lesson_button, 0)
        title_row.addStretch(1)
        title_row.addWidget(self.layout_badge, 0)
        title_row.addSpacing(4)
        title_row.addWidget(menu, 0)
        header_layout.addLayout(title_row)

        self.description_panel = QFrame()
        self.description_panel.setObjectName("DescriptionPanel")
        desc_layout = QHBoxLayout(self.description_panel)
        desc_layout.setContentsMargins(0, 2, 0, 2)
        self.description_label = MutedLabel("")
        self.description_label.setWordWrap(True)
        self.description_label.setStyleSheet(f"color: {PALETTE.text_soft}; font-size: 12px;")
        desc_layout.addWidget(self.description_label)
        self.description_panel.hide()
        header_layout.addWidget(self.description_panel)

        self.mismatch_panel = QFrame()
        self.mismatch_panel.setObjectName("Banner")
        mismatch_layout = QHBoxLayout(self.mismatch_panel)
        mismatch_layout.setContentsMargins(12, 7, 12, 7)
        mismatch_icon = QLabel()
        mismatch_icon.setPixmap(make_icon("warning", 15, PALETTE.amber).pixmap(15, 15))
        self.mismatch_label = QLabel("")
        self.mismatch_label.setWordWrap(True)
        self.mismatch_label.setStyleSheet(f"color: {PALETTE.amber}; font-size: 11.5px;")
        mismatch_layout.addWidget(mismatch_icon)
        mismatch_layout.addWidget(self.mismatch_label, 1)
        self.mismatch_panel.hide()
        header_layout.addWidget(self.mismatch_panel)

        main_layout.addWidget(header)

        # lesson grid ------------------------------------------------------
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.grid_host = QWidget()
        self.grid = QGridLayout(self.grid_host)
        self.grid.setContentsMargins(16, 14, 16, 16)
        self.grid.setHorizontalSpacing(14)
        self.grid.setVerticalSpacing(14)
        self.scroll.setWidget(self.grid_host)
        self.scroll.viewport().installEventFilter(self)
        main_layout.addWidget(self.scroll, 1)

        # footer -----------------------------------------------------------
        footer = QFrame()
        footer.setObjectName("Footer")
        footer_layout = QHBoxLayout(footer)
        footer_layout.setContentsMargins(18, 9, 18, 9)
        footer_layout.setSpacing(10)
        self.selection_label = QLabel("Select a lesson")
        self.selection_label.setStyleSheet(f"color: {PALETTE.text_soft}; font-size: 12px;")
        self.selection_detail = MutedLabel("")
        self.selection_detail.setStyleSheet("font-size: 11px;")
        selection_box = QVBoxLayout()
        selection_box.setSpacing(0)
        selection_box.addWidget(self.selection_label)
        selection_box.addWidget(self.selection_detail)
        self.start_button = Button("Start Training", role="primary", icon_name="play")
        self.start_button.setMinimumWidth(190)
        self.start_button.setMinimumHeight(38)
        self.start_button.clicked.connect(self._start_selected)
        footer_layout.addLayout(selection_box, 1)
        footer_layout.addWidget(self.start_button)
        main_layout.addWidget(footer)

        root.addWidget(main, 1)
        self._profile_dialog: ProfileDialog | None = None

    # ------------------------------------------------------------------
    def bind(self, library: ResourceLibrary, profile_store: ProfileStore, settings: Settings) -> None:
        self.library = library
        self.profile_store = profile_store
        self.settings = settings
        self.refresh()

    def refresh(self, *, keep_course: bool = True) -> None:
        if not self.library or not self.profile_store:
            return
        self.profile = self.profile_store.current()
        if self.profile is None:
            self.profile_name.setText("No profile")
            self.profile_skill.setText("Create a profile to get started")
            self._clear_grid()
            self.start_button.setEnabled(False)
            return
        self.profile_name.setText(self.profile.name)
        self.profile_skill.setText("Advanced" if self.profile.advanced else "Beginner")
        self.manage_button.setEnabled(True)

        previous = self.course
        previous_id = previous.id if previous else self.profile.last_used_course_id
        previous_layout = previous.keyboard_layout if previous else ""

        if keep_course and previous is not None:
            if previous.id == "custom_lessons":
                course = self._custom_course(previous.keyboard_layout)
            else:
                course = self.library.course_by_id(previous.id)
            if course is not None:
                self._select_course(course, restore_lesson=self.lesson.id if self.lesson else None)
                return
        if previous_id == "custom_lessons" and previous_layout:
            self._select_course(self._custom_course(previous_layout))
            return
        course = self.library.course_by_id(previous_id)
        if course is None:
            preferred = str(self.settings.get("keyboard_layout", "us")) if self.settings else "us"
            matching = self.library.courses_for_layout(preferred)
            course = matching[0] if matching else (self.library.courses[0] if self.library.courses else None)
        if course is not None:
            self._select_course(course)
        else:
            self.course = None
            self.lesson = None
            self._rebuild_sidebar()
            self._render_course()

    # ------------------------------------------------------------------
    def _custom_course(self, layout_name: str) -> Course:
        assert self.profile is not None and self.library is not None
        layout = self.library.layout_by_name(layout_name)
        lessons = self.profile.custom_lessons_for(layout_name)
        return custom_lessons_course(lessons, layout_name, layout)

    def _select_course(self, course: Course, *, restore_lesson: str | None = None) -> None:
        assert self.profile_store is not None and self.profile is not None
        self.course = course
        self._expanded_layouts.add(course.keyboard_layout)
        if course.id == "custom_lessons":
            candidate = None
            for lesson in course.lessons:
                if lesson.id == restore_lesson:
                    candidate = lesson
                    break
            if candidate is None:
                last_id = self.profile.last_selected_lesson_id(course.id)
                for lesson in course.lessons:
                    if lesson.id == last_id:
                        candidate = lesson
                        break
            if candidate is None and course.lessons:
                candidate = course.lessons[-1]
            self.lesson = candidate
        else:
            candidate = course.lesson_by_id(restore_lesson) if restore_lesson else course.lesson_by_id(
                self.profile.last_selected_lesson_id(course.id)
            )
            if candidate is None:
                candidate = course.lesson_by_id(self.profile.last_unlocked_lesson_id(course.id))
            if candidate is None and course.lessons:
                candidate = course.lessons[0]
            self.lesson = candidate
        self.profile_store.save_last_course(self.profile, course)
        if self.lesson is not None:
            self.profile_store.save_last_selected(self.profile, course.id, self.lesson.id)
        self._show_description = False
        self.info_button.blockSignals(True)
        self.info_button.setChecked(False)
        self.info_button.blockSignals(False)
        self.description_panel.hide()
        self._rebuild_sidebar()
        self._render_course()

    # ------------------------------------------------------------------
    def _section_header(self, text: str) -> QLabel:
        label = QLabel(text.upper())
        label.setStyleSheet(
            f"background: {PALETTE.surface_alt}; color: {PALETTE.muted}; "
            "font-size: 10px; font-weight: 700; letter-spacing: 1px; padding: 7px 10px;"
        )
        return label

    def _layout_title(self, name: str) -> str:
        assert self.library is not None
        layout = self.library.layout_by_name(name)
        if layout is not None and layout.name == name:
            return layout.title
        fallback = {
            "gr": "Greek",
            "pl": "Polish",
            "us": "English (USA)",
            "gb": "English (United Kingdom)",
            "de": "German",
            "fr": "French",
            "es": "Spanish",
        }
        return fallback.get(name, name)

    def _layout_display(self, name: str) -> str:
        title = self._layout_title(name)
        return f"{title}  ({name})" if title != name else name

    def _rebuild_sidebar(self) -> None:
        self._clear_layout(self.sidebar_layout)
        if not self.library or not self.profile:
            return

        preferred = str(self.settings.get("keyboard_layout", "us")) if self.settings else "us"
        if self.library.layout_by_name(preferred) is None:
            preferred = self.library.layouts[0].name if self.library.layouts else "us"

        self.sidebar_layout.addWidget(self._section_header("Courses For Your Keyboard Layout"))
        group = QWidget()
        group_layout = QVBoxLayout(group)
        group_layout.setContentsMargins(0, 0, 0, 4)
        group_layout.setSpacing(1)
        group_layout.addWidget(self._layout_row(preferred, count=0, header_only=True))
        for course in self.library.courses_for_layout(preferred):
            group_layout.addWidget(self._course_row(course))
        group_layout.addWidget(self._custom_row(preferred))
        self.sidebar_layout.addWidget(group)

        others = [
            layout
            for layout in self.library.layouts
            if layout.name != preferred and self.library.courses_for_layout(layout.name)
        ]
        if others:
            self.sidebar_layout.addWidget(self._section_header("Other Courses"))
            for layout in sorted(others, key=lambda l: (l.title.casefold(), l.name)):
                wrapper = QWidget()
                wrapper_layout = QVBoxLayout(wrapper)
                wrapper_layout.setContentsMargins(0, 0, 0, 0)
                wrapper_layout.setSpacing(1)
                expanded = layout.name in self._expanded_layouts
                wrapper_layout.addWidget(self._layout_row(layout.name, count=len(self.library.courses_for_layout(layout.name))))
                if expanded:
                    for course in self.library.courses_for_layout(layout.name):
                        wrapper_layout.addWidget(self._course_row(course))
                    wrapper_layout.addWidget(self._custom_row(layout.name))
                self.sidebar_layout.addWidget(wrapper)
        self.sidebar_layout.addStretch(1)

    def _layout_row(self, name: str, *, count: int = 0, header_only: bool = False) -> QPushButton:
        button = QPushButton(self._layout_display(name))
        button.setProperty("row", "layout")
        button.setIcon(make_icon("keyboard", 15, PALETTE.text_soft))
        button.setIconSize(QSize(15, 15))
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.setCheckable(not header_only)
        button.setChecked(name in self._expanded_layouts)
        if not header_only:
            button.toggled.connect(lambda checked, n=name: self._toggle_layout_group(n, checked))
        else:
            button.setCheckable(False)
        return button

    def _toggle_layout_group(self, name: str, expanded: bool) -> None:
        if expanded:
            self._expanded_layouts.add(name)
        else:
            self._expanded_layouts.discard(name)
        self._rebuild_sidebar()

    def _course_row(self, course: Course) -> QPushButton:
        button = QPushButton(course.title)
        button.setProperty("row", "course")
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.setCheckable(True)
        button.setChecked(self._is_selected_course(course))
        button.setToolTip(course.description or course.title)
        button.clicked.connect(lambda checked=False, c=course: self._course_row_clicked(c))
        return button

    def _custom_row(self, layout_name: str) -> QPushButton:
        button = QPushButton("Custom Lessons")
        button.setProperty("row", "custom")
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.setCheckable(True)
        button.setChecked(self._is_custom_selected(layout_name))
        button.clicked.connect(lambda checked=False, name=layout_name: self._select_course(self._custom_course(name)))
        return button

    def _course_row_clicked(self, course: Course) -> None:
        self._select_course(course)

    def _is_selected_course(self, course: Course) -> bool:
        if not self.course:
            return False
        if self.course.id == "custom_lessons" or course.id == "custom_lessons":
            return False
        return self.course.id == course.id

    def _is_custom_selected(self, layout_name: str) -> bool:
        return bool(self.course and self.course.id == "custom_lessons" and self.course.keyboard_layout == layout_name)

    def _clear_layout(self, layout) -> None:
        while layout.count():
            item = layout.takeAt(0)
            if item is None:
                continue
            widget = item.widget()
            if widget is not None:
                widget.hide()
                widget.setParent(None)
                widget.deleteLater()
            else:
                child = item.layout()
                if child is not None:
                    self._clear_layout(child)

    # ------------------------------------------------------------------
    def _render_course(self) -> None:
        if not self.course:
            self.course_title.setText("No courses available")
            self.layout_badge.setText("")
            self.layout_badge.hide()
            self.info_button.setEnabled(False)
            self.add_lesson_button.hide()
            self._clear_grid("No courses are installed.")
            return
        course = self.course
        self.course_title.setText(course.title)
        self.info_button.setEnabled(bool(course.description.strip()))
        description = course.description.strip()
        self.description_label.setText(description)
        if not description:
            self.description_panel.hide()

        layout_name = course.keyboard_layout
        self.layout_badge.setText(self._layout_title(layout_name))
        self.layout_badge.setToolTip(f"Keyboard layout: {self._layout_title(layout_name)}")
        self.layout_badge.show()
        self.add_lesson_button.setVisible(course.id == "custom_lessons")

        active_layout = str(self.settings.get("keyboard_layout", "us")) if self.settings else "us"
        mismatched = active_layout != layout_name and self.library.layout_by_name(layout_name) is not None
        if mismatched:
            self.mismatch_label.setText(
                f"This course was made for the \u201c{self._layout_title(layout_name)}\u201d keyboard layout. "
                f"Your configured layout is \u201c{self._layout_title(active_layout)}\u201d. "
                "The course layout will be used during training."
            )
            self.mismatch_panel.show()
        else:
            self.mismatch_panel.hide()

        self._rebuild_grid()
        self._update_selection_footer()

    def _toggle_description(self, checked: bool) -> None:
        self._show_description = checked
        self.description_panel.setVisible(bool(checked and self.course and self.course.description.strip()))
        self.info_button.setIcon(
            make_icon("info" if not checked else "info", 16, PALETTE.accent if checked else PALETTE.text_soft)
        )

    def _update_selection_footer(self) -> None:
        if not self.course or not self.lesson:
            self.selection_label.setText("Select a lesson")
            self.selection_detail.setText("")
            self.start_button.setEnabled(False)
            return
        index = self.course.index_of(self.lesson)
        unlocked = self.profile.is_lesson_unlocked(self.course, index) if self.profile else False
        self.selection_label.setText(self.lesson.title)
        lines = len(self.lesson.lines)
        chars = sum(len(line) for line in self.lesson.lines)
        detail = f"{lines} line{'s' if lines != 1 else ''}  \u00b7  {chars} characters"
        if not unlocked:
            detail = "Locked \u2014 complete the previous lessons first"
        else:
            detail += "  \u00b7  double-click a lesson to start"
        self.selection_detail.setText(detail)
        self.start_button.setEnabled(unlocked and lines > 0)

    def _clear_grid(self, empty_message: str = "") -> None:
        self._cards = []
        while self.grid.count():
            item = self.grid.takeAt(0)
            if item is not None and item.widget() is not None:
                widget = item.widget()
                widget.hide()
                widget.setParent(None)
                widget.deleteLater()
        if empty_message:
            label = MutedLabel(empty_message)
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.grid.addWidget(label, 0, 0)

    def _rebuild_grid(self) -> None:
        self._clear_grid()
        self._columns = 0
        self._grid_width = 0.0
        if not self.course or not self.profile:
            return
        if not self.course.lessons:
            self._show_empty_state()
            return
        for lesson in self.course.lessons:
            self._cards.append(self._make_lesson_card(lesson))
        self._reflow_grid()

    def _show_empty_state(self) -> None:
        assert self.course is not None
        box = QFrame()
        box.setObjectName("Card")
        box.setMinimumHeight(260)
        layout = QVBoxLayout(box)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.setSpacing(10)
        icon = QLabel()
        icon.setPixmap(make_icon("book", 40, PALETTE.faint).pixmap(40, 40))
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title = Heading("No custom lessons yet", level=2)
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle = MutedLabel("Create your own practice text, tailored to this keyboard layout.")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle.setWordWrap(True)
        button = Button("Create a Custom Lesson", role="primary", icon_name="plus")
        button.setFixedWidth(230)
        button.clicked.connect(self._add_custom_lesson)
        layout.addStretch(1)
        layout.addWidget(icon)
        layout.addWidget(title)
        layout.addWidget(subtitle)
        row = QHBoxLayout()
        row.addStretch(1)
        row.addWidget(button)
        row.addStretch(1)
        layout.addLayout(row)
        layout.addStretch(1)
        self.grid.addWidget(box, 0, 0)
        self.grid.setColumnStretch(0, 1)
        self._columns = 1

    def _make_lesson_card(self, lesson: Lesson) -> LessonCard:
        assert self.course is not None and self.profile is not None
        index = self.course.index_of(lesson)
        unlocked = self.profile.is_lesson_unlocked(self.course, index)
        card = LessonCard()
        card.setObjectName("LessonCard")
        card.setProperty("selected", "false")
        card.setProperty("locked", "false" if unlocked else "true")
        card.setFixedHeight(210)
        card.setMinimumWidth(220)
        card.setCursor(Qt.CursorShape.PointingHandCursor)

        layout = QVBoxLayout(card)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(8)

        top = QHBoxLayout()
        top.setSpacing(3)
        title = QLabel(lesson.title)
        title.setObjectName("LessonTitle")
        title.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        title.setToolTip(lesson.title)
        stats_button = ToolButton("stats", tooltip="Lesson statistics", button_size=26, size=15)
        stats_button.clicked.connect(lambda checked=False, l=lesson: self._show_stats(l))
        top.addWidget(title, 1)
        if self.course.id == "custom_lessons":
            edit = ToolButton("edit", tooltip="Edit lesson", button_size=26, size=14)
            edit.clicked.connect(lambda checked=False, l=lesson: self._edit_custom_lesson(l))
            delete = ToolButton("trash", tooltip="Delete lesson", button_size=26, size=14)
            delete.clicked.connect(lambda checked=False, l=lesson: self._delete_custom_lesson(l))
            top.addWidget(edit)
            top.addWidget(delete)
        top.addWidget(stats_button)
        layout.addLayout(top)

        preview = QLabel("")
        preview.setObjectName("LessonPreview")
        preview_font = QFont("Consolas")
        preview_font.setPixelSize(11)
        preview.setFont(preview_font)
        preview.setWordWrap(False)
        preview.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        preview.setFixedHeight(150)
        preview.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        card.set_preview_source(lesson, preview)
        card.update_preview(320.0)

        stack = QWidget()
        stack.setFixedHeight(150)
        stack_layout = QGridLayout(stack)
        stack_layout.setContentsMargins(0, 0, 0, 0)
        stack_layout.addWidget(preview, 0, 0)
        if not unlocked:
            overlay = QFrame()
            overlay.setObjectName("LockPanel")
            overlay.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
            overlay.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
            overlay_layout = QVBoxLayout(overlay)
            overlay_layout.setContentsMargins(0, 0, 0, 0)
            overlay_layout.setSpacing(0)
            overlay_layout.addStretch(1)
            notice = QWidget()
            notice.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
            notice_layout = QVBoxLayout(notice)
            notice_layout.setContentsMargins(0, 0, 0, 0)
            notice_layout.setSpacing(4)
            lock_icon = QLabel()
            lock_icon.setPixmap(make_icon("lock", 56, PALETTE.text).pixmap(56, 56))
            lock_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
            text = QLabel("Complete Previous Lessons to Unlock")
            text.setObjectName("LockText")
            text.setWordWrap(False)
            text.setAlignment(Qt.AlignmentFlag.AlignCenter)
            chip = QFrame()
            chip.setObjectName("LockChip")
            chip_layout = QVBoxLayout(chip)
            chip_layout.setContentsMargins(16, 8, 16, 8)
            chip_layout.setSpacing(0)
            chip_layout.addWidget(text)
            notice_layout.addWidget(lock_icon, 0, Qt.AlignmentFlag.AlignHCenter)
            notice_layout.addWidget(chip, 0, Qt.AlignmentFlag.AlignHCenter)
            glow = QGraphicsDropShadowEffect(notice)
            glow.setBlurRadius(26)
            glow.setOffset(0, 0)
            glow.setColor(QColor(255, 255, 255, 235))
            notice.setGraphicsEffect(glow)
            overlay_layout.addWidget(notice, 0, Qt.AlignmentFlag.AlignHCenter)
            overlay_layout.addStretch(1)
            stack_layout.addWidget(overlay, 0, 0)
        layout.addWidget(stack, 1)
        card.clicked.connect(lambda c=card, l=lesson: self._card_clicked(c, l))
        card.double_clicked.connect(lambda l=lesson: self._card_double_clicked(l))
        card._index = index  # type: ignore[attr-defined]
        return card

    def _card_clicked(self, card: LessonCard, lesson: Lesson) -> None:
        if not self.course or not self.profile:
            return
        self.lesson = lesson
        assert self.profile_store is not None
        self.profile_store.save_last_selected(self.profile, self.course.id, lesson.id)
        self._update_card_selection()
        self._update_selection_footer()
        index = self.course.index_of(lesson)
        if not self.profile.is_lesson_unlocked(self.course, index):
            QToolTip.showText(
                card.mapToGlobal(card.rect().center()),
                "Complete the previous lessons to unlock this lesson.",
                card,
            )

    def _card_double_clicked(self, lesson: Lesson) -> None:
        if not self.course or not self.profile:
            return
        index = self.course.index_of(lesson)
        if not self.profile.is_lesson_unlocked(self.course, index):
            return
        self.lesson = lesson
        self._start_selected()

    def _update_card_selection(self) -> None:
        for card in self._cards:
            selected = bool(self.course and self.lesson and card._index == self.course.index_of(self.lesson))
            if str(card.property("selected")) != str(selected).lower():
                card.setProperty("selected", "true" if selected else "false")
                repolish(card)

    def _start_selected(self) -> None:
        if not self.course or not self.lesson or not self.profile:
            return
        index = self.course.index_of(self.lesson)
        if not self.profile.is_lesson_unlocked(self.course, index):
            return
        if not self.lesson.lines:
            QMessageBox.information(self, "Empty lesson", "This lesson has no text yet. Add some text before training.")
            return
        self.start_requested.emit(self.course, self.lesson)

    def _reflow_grid(self) -> None:
        if not self._cards:
            return
        width = max(300, self.scroll.viewport().width() - 32)
        gap = 14
        columns = max(1, int((width + gap) / 290))
        if columns == self._columns and abs(width - self._grid_width) < 2:
            return
        self._columns = columns
        self._grid_width = width
        card_width = (width - gap * (columns - 1)) / columns
        for card in self._cards:
            self.grid.removeWidget(card)
        for column in range(12):
            self.grid.setColumnStretch(column, 0)
        for index, card in enumerate(self._cards):
            row, column = divmod(index, columns)
            self.grid.addWidget(card, row, column)
            card.setMinimumWidth(240)
            card.setMaximumWidth(16777215)
            card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            card.update_preview(card_width)
        for column in range(max(columns, 1)):
            self.grid.setColumnStretch(column, 1)

    # ------------------------------------------------------------------
    def _show_stats(self, lesson: Lesson) -> None:
        if not self.course or not self.profile or not self.profile_store:
            return
        dialog = LessonStatsDialog(self.profile_store, self.profile, self.course, lesson, self)
        dialog.exec()

    def _add_custom_lesson(self) -> None:
        if not self.course or self.course.id != "custom_lessons" or not self.profile:
            return
        assert self.profile_store is not None
        lessons = self.profile.custom_lessons_for(self.course.keyboard_layout)
        lesson = Lesson(title=f"Custom Lesson {len(lessons) + 1}", text="")
        lessons.append(lesson)
        self.profile.store_custom_lessons(self.course.keyboard_layout, lessons)
        self.profile_store.update(self.profile)
        self._select_course(self._custom_course(self.course.keyboard_layout), restore_lesson=lesson.id)
        dialog = LessonEditorDialog(
            lesson,
            self.library.layout_by_name(self.course.keyboard_layout) if self.library else None,
            parent=self,
            is_new=True,
        )
        if dialog.exec():
            refreshed = dialog.lesson()
            lessons = [dialog.lesson() if l.id == lesson.id else l for l in lessons]
            self.profile.store_custom_lessons(self.course.keyboard_layout, lessons)
            self.profile_store.update(self.profile)
            self._select_course(self._custom_course(self.course.keyboard_layout), restore_lesson=refreshed.id)

    def _edit_custom_lesson(self, lesson: Lesson) -> None:
        if not self.course or not self.profile or not self.library:
            return
        assert self.profile_store is not None
        dialog = LessonEditorDialog(
            lesson,
            self.library.layout_by_name(self.course.keyboard_layout),
            parent=self,
        )
        if dialog.exec():
            lessons = self.profile.custom_lessons_for(self.course.keyboard_layout)
            lessons = [dialog.lesson() if l.id == lesson.id else l for l in lessons]
            self.profile.store_custom_lessons(self.course.keyboard_layout, lessons)
            self.profile_store.update(self.profile)
            self._select_course(self._custom_course(self.course.keyboard_layout), restore_lesson=lesson.id)

    def _delete_custom_lesson(self, lesson: Lesson) -> None:
        if not self.course or not self.profile:
            return
        assert self.profile_store is not None
        answer = QMessageBox.question(
            self,
            "Delete Lesson",
            f"Delete \u201c{lesson.title}\u201d?\n\nThis cannot be undone.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        lessons = [l for l in self.profile.custom_lessons_for(self.course.keyboard_layout) if l.id != lesson.id]
        self.profile.store_custom_lessons(self.course.keyboard_layout, lessons)
        self.profile_store.update(self.profile)
        self._select_course(self._custom_course(self.course.keyboard_layout))

    def manage_profiles(self) -> None:
        if not self.profile_store:
            return
        dialog = ProfileDialog(self.profile_store, self)
        dialog.exec()
        self.profile = self.profile_store.current()
        self.refresh(keep_course=False)

    # ------------------------------------------------------------------
    def eventFilter(self, watched, event) -> bool:  # noqa: N802
        if watched is self.scroll.viewport() and event.type() == QEvent.Type.Resize:
            self._reflow_grid()
        return super().eventFilter(watched, event)

    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        self._reflow_grid()
