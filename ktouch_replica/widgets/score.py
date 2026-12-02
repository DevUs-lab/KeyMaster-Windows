from __future__ import annotations

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from ..library import ResourceLibrary
from ..model import Course, Lesson
from ..storage import (
    Profile,
    ProfileStore,
    SessionResult,
    Settings,
    format_duration,
    lesson_passed,
)
from ..theme import PALETTE
from ..icons import make_icon
from .charts import chart_view, error_chart, progress_chart
from .common import Button, ElidedLabel, MutedLabel, StatsCard, ToolButton, repolish


def _delta_time(delta_ms: int) -> str:
    sign = "+" if delta_ms >= 0 else "-"
    seconds = abs(delta_ms) / 1000.0
    minutes = int(seconds // 60)
    secs = seconds - minutes * 60
    return f"{sign}{minutes:02d}:{secs:04.1f}"


class ScorePage(QWidget):
    home_requested = Signal()
    repeat_requested = Signal()
    next_requested = Signal()
    menu_requested = Signal()

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.profile_store: ProfileStore | None = None
        self.settings: Settings | None = None
        self.library: ResourceLibrary | None = None
        self.profile: Profile | None = None
        self.course: Course | None = None
        self.lesson: Lesson | None = None
        self.result: SessionResult | None = None
        self.reference: SessionResult | None = None
        self.next_lesson: Lesson | None = None
        self.passed = False

        self.setObjectName("ScorePage")
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # toolbar
        toolbar = QFrame()
        toolbar.setObjectName("TopBar")
        toolbar_layout = QHBoxLayout(toolbar)
        toolbar_layout.setContentsMargins(14, 8, 14, 8)
        toolbar_layout.setSpacing(8)
        home = ToolButton("home", tooltip="Return to Home Screen")
        home.clicked.connect(self.home_requested)
        self.title_label = QLabel("Training Results")
        title_font = self.title_label.font()
        title_font.setPointSizeF(12.5)
        title_font.setWeight(QFont.Weight.DemiBold)
        self.title_label.setFont(title_font)
        self.course_label = ElidedLabel("")
        self.course_label.setStyleSheet("font-size: 11px;")
        title_box = QVBoxLayout()
        title_box.setSpacing(0)
        title_box.addWidget(self.title_label)
        title_box.addWidget(self.course_label)
        menu = ToolButton("menu", tooltip="Open menu")
        menu.clicked.connect(self.menu_requested)
        self.repeat_button = Button("Repeat Lesson", icon_name="refresh")
        self.repeat_button.clicked.connect(self.repeat_requested)
        self.next_button = Button("Next Lesson", role="primary", icon_name="next")
        self.next_button.clicked.connect(self.next_requested)
        toolbar_layout.addWidget(home)
        toolbar_layout.addLayout(title_box, 1)
        toolbar_layout.addWidget(self.repeat_button)
        toolbar_layout.addWidget(self.next_button)
        toolbar_layout.addWidget(menu)
        root.addWidget(toolbar)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        content = QWidget()
        self.content_layout = QVBoxLayout(content)
        self.content_layout.setContentsMargins(20, 16, 20, 20)
        self.content_layout.setSpacing(14)
        scroll.setWidget(content)
        root.addWidget(scroll, 1)

        # result banner -----------------------------------------------------
        self.banner = QFrame()
        self.banner.setObjectName("ResultBanner")
        banner_layout = QHBoxLayout(self.banner)
        banner_layout.setContentsMargins(20, 14, 20, 14)
        banner_layout.setSpacing(14)
        self.banner_icon = QLabel()
        self.banner_icon.setFixedSize(40, 40)
        self.banner_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        banner_text = QVBoxLayout()
        banner_text.setSpacing(2)
        self.banner_title = QLabel("")
        banner_font = self.banner_title.font()
        banner_font.setPointSizeF(15)
        banner_font.setWeight(QFont.Weight.DemiBold)
        self.banner_title.setFont(banner_font)
        self.banner_subtitle = QLabel("")
        self.banner_subtitle.setWordWrap(True)
        self.banner_subtitle.setStyleSheet(f"color: {PALETTE.text_soft}; font-size: 12px;")
        banner_text.addWidget(self.banner_title)
        banner_text.addWidget(self.banner_subtitle)
        banner_layout.addWidget(self.banner_icon)
        banner_layout.addLayout(banner_text, 1)
        self.content_layout.addWidget(self.banner)

        # requirement / action row -------------------------------------------
        action_row = QHBoxLayout()
        action_row.setSpacing(8)
        self.req_speed = self._requirement_chip("Speed")
        self.req_accuracy = self._requirement_chip("Accuracy")
        self.compare_label = MutedLabel("")
        self.compare_label.setStyleSheet("font-size: 11px;")
        action_row.addWidget(self.req_speed)
        action_row.addWidget(self.req_accuracy)
        action_row.addWidget(self.compare_label)
        action_row.addStretch(1)
        self.content_layout.addLayout(action_row)

        # stats cards ---------------------------------------------------------
        stats = QHBoxLayout()
        stats.setSpacing(12)
        self.time_card = StatsCard("Elapsed time", mode="clock", big=True)
        self.cpm_card = StatsCard("Characters per Minute", mode="cpm", big=True)
        self.accuracy_card = StatsCard("Accuracy", mode="accuracy", big=True)
        for card in (self.time_card, self.cpm_card, self.accuracy_card):
            stats.addWidget(card, 1)
        self.content_layout.addLayout(stats)

        # chart panel ---------------------------------------------------------
        chart_panel = QFrame()
        chart_panel.setObjectName("Card")
        chart_layout = QVBoxLayout(chart_panel)
        chart_layout.setContentsMargins(16, 12, 16, 14)
        chart_layout.setSpacing(8)
        chart_head = QHBoxLayout()
        chart_head.setSpacing(8)
        show_label = MutedLabel("Show")
        show_label.setStyleSheet("font-size: 11px;")
        self.show_combo = QComboBox()
        self.show_combo.addItem("Progress", "progress")
        self.show_combo.addItem("Errors", "errors")
        self.show_combo.setFixedWidth(150)
        scope_label = MutedLabel("Scope")
        scope_label.setStyleSheet("font-size: 11px;")
        self.scope_combo = QComboBox()
        self.scope_combo.addItem("This Lesson", "lesson")
        self.scope_combo.addItem("All Lessons", "all")
        self.scope_combo.setFixedWidth(160)
        self.chart_note = MutedLabel("")
        self.chart_note.setStyleSheet("font-size: 11px;")
        chart_head.addWidget(show_label)
        chart_head.addWidget(self.show_combo)
        chart_head.addSpacing(6)
        chart_head.addWidget(scope_label)
        chart_head.addWidget(self.scope_combo)
        chart_head.addStretch(1)
        chart_head.addWidget(self.chart_note)
        chart_layout.addLayout(chart_head)
        self.chart_container = QWidget()
        self.chart_layout = QVBoxLayout(self.chart_container)
        self.chart_layout.setContentsMargins(0, 0, 0, 0)
        self.chart_container.setMinimumHeight(280)
        chart_layout.addWidget(self.chart_container, 1)
        self.content_layout.addWidget(chart_panel, 1)
        self.content_layout.addStretch(1)

        self.show_combo.currentIndexChanged.connect(self._render_chart)
        self.scope_combo.currentIndexChanged.connect(self._render_chart)

    # ------------------------------------------------------------------
    def _requirement_chip(self, title: str) -> QFrame:
        chip = QFrame()
        chip.setObjectName("RequirementChip")
        layout = QHBoxLayout(chip)
        layout.setContentsMargins(9, 4, 10, 4)
        layout.setSpacing(5)
        icon = QLabel()
        icon.setFixedSize(14, 14)
        text = QLabel(f"{title}: \u2014")
        text.setStyleSheet(f"font-size: 11px; font-weight: 600; color: {PALETTE.text_soft};")
        layout.addWidget(icon)
        layout.addWidget(text)
        chip._icon = icon  # type: ignore[attr-defined]
        chip._text = text  # type: ignore[attr-defined]
        chip.setStyleSheet(
            f"QFrame#RequirementChip {{ background: {PALETTE.surface}; "
            f"border: 1px solid {PALETTE.border}; border-radius: 9px; }}"
        )
        return chip

    def show_result(
        self,
        profile_store: ProfileStore,
        settings: Settings,
        library: ResourceLibrary,
        profile: Profile,
        course: Course,
        lesson: Lesson,
        result: SessionResult,
        reference: SessionResult | None,
        next_lesson: Lesson | None,
    ) -> None:
        self.profile_store = profile_store
        self.settings = settings
        self.library = library
        self.profile = profile
        self.course = course
        self.lesson = lesson
        self.result = result
        self.reference = reference
        self.next_lesson = next_lesson
        self.passed = lesson_passed(
            result,
            required_accuracy=float(settings.get("required_accuracy", 98.0)),
            required_cpm=int(settings.get("required_cpm", 180)),
        )

        self.title_label.setText("Training Results")
        layout = library.layout_by_name(course.keyboard_layout)
        subtitle = f"{course.title}  \u2022  {lesson.title}"
        if layout is not None:
            subtitle += f"  \u2022  {layout.title}"
        self.course_label.setText(subtitle)

        if self.passed:
            self.banner.setStyleSheet(
                f"QFrame#ResultBanner {{ background: {PALETTE.green_soft}; border: 1px solid #c4e6d5; border-radius: 12px; }}"
            )
            self.banner_title.setText("Congratulations! You have passed the lesson.")
            self.banner_title.setStyleSheet(f"color: {PALETTE.green};")
            self.banner_icon.setPixmap(make_icon("check-circle", 34, PALETTE.green).pixmap(34, 34))
            if self.next_lesson is not None:
                self.banner_subtitle.setText(f"Next lesson unlocked: {self.next_lesson.title}")
            else:
                self.banner_subtitle.setText("You have completed the last lesson in this course.")
        else:
            self.banner.setStyleSheet(
                f"QFrame#ResultBanner {{ background: {PALETTE.amber_soft}; border: 1px solid #ecd9a8; border-radius: 12px; }}"
            )
            self.banner_title.setText("You have not passed the lesson.")
            self.banner_title.setStyleSheet(f"color: {PALETTE.amber};")
            self.banner_icon.setPixmap(make_icon("x-circle", 34, PALETTE.amber).pixmap(34, 34))
            self.banner_subtitle.setText("Repeat the lesson. Your skills will improve automatically over time.")
        repolish(self.banner)

        required_cpm = int(settings.get("required_cpm", 180))
        required_accuracy = float(settings.get("required_accuracy", 98.0))
        speed_ok = result.cpm >= required_cpm
        accuracy_ok = round(1000 * result.accuracy) >= round(10 * required_accuracy)
        self._set_requirement(self.req_speed, "Speed", f"{result.cpm} / {required_cpm} CPM", speed_ok)
        self._set_requirement(
            self.req_accuracy,
            "Accuracy",
            f"{result.accuracy * 100:.1f}% / {required_accuracy:.1f}%",
            accuracy_ok,
        )
        if reference is not None:
            self.compare_label.setText("Compared with your previous attempt")
        else:
            self.compare_label.setText("First attempt for this lesson")
        self.compare_label.setVisible(True)

        self.time_card.update_values(
            self._format_time(result.elapsed_ms),
            result.elapsed_ms,
            _delta_time(result.elapsed_ms - reference.elapsed_ms) if reference else "",
        )
        self.cpm_card.update_values(
            f"{result.cpm}",
            result.cpm,
            f"{result.cpm - reference.cpm:+d}" if reference else "",
        )
        self.accuracy_card.update_values(
            f"{result.accuracy * 100:.1f}%",
            result.accuracy * 100,
            f"{(result.accuracy - reference.accuracy) * 100:+.1f}%" if reference else "",
        )

        self.next_button.setEnabled(self.passed and self.next_lesson is not None)
        if self.passed and self.next_lesson is not None:
            self.next_button.setToolTip(f"Continue with \u201c{self.next_lesson.title}\u201d")
        elif self.next_lesson is not None:
            self.next_button.setToolTip("Pass this lesson to unlock the next one")
        else:
            self.next_button.setToolTip("This is the last lesson in this course")

        self._render_chart()

    @staticmethod
    def _format_time(ms: int) -> str:
        seconds = max(0.0, ms / 1000.0)
        minutes = int(seconds // 60)
        secs = seconds - minutes * 60
        return f"{minutes:02d}:{secs:04.1f}"

    def _set_requirement(self, chip: QFrame, title: str, value: str, ok: bool) -> None:
        icon = "check-circle" if ok else "x-circle"
        color = PALETTE.green if ok else PALETTE.red
        chip._icon.setPixmap(make_icon(icon, 14, color).pixmap(14, 14))
        chip._text.setText(f"{title}: {value}")
        chip._text.setStyleSheet(f"font-size: 11px; font-weight: 600; color: {color};")
        chip.setStyleSheet(
            f"QFrame#RequirementChip {{ background: {PALETTE.green_soft if ok else PALETTE.red_soft}; "
            f"border: 1px solid {'#c4e6d5' if ok else '#f0c9c9'}; border-radius: 9px; }}"
        )

    # ------------------------------------------------------------------
    def _scoped_results(self) -> list[SessionResult]:
        if not self.profile_store or not self.profile or not self.course:
            return []
        scope = self.scope_combo.currentData()
        if scope == "all":
            return self.profile_store.results_for(self.profile, course_id=self.course.id)
        if not self.lesson:
            return []
        return self.profile_store.results_for(
            self.profile, course_id=self.course.id, lesson_id=self.lesson.id
        )

    def _clear_chart(self) -> None:
        while self.chart_layout.count():
            item = self.chart_layout.takeAt(0)
            if item is not None and item.widget() is not None:
                widget = item.widget()
                widget.hide()
                widget.setParent(None)
                widget.deleteLater()

    def _render_chart(self, *args) -> None:
        self._clear_chart()
        if self.show_combo.currentData() == "errors":
            results = self._scoped_results()
            error_map: dict[str, int] = {}
            for result in results:
                for char, count in result.error_map.items():
                    error_map[char] = error_map.get(char, 0) + count
            if not error_map:
                empty = MutedLabel("No typing errors in this selection. Excellent!")
                empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
                self.chart_layout.addWidget(empty, 1)
                self.chart_note.setText("")
                return
            self.chart_note.setText(f"{sum(error_map.values())} errors over {len(results)} attempt(s)")
            self.chart_layout.addWidget(chart_view(error_chart(error_map)), 1)
            return
        results = self._scoped_results()
        if not results:
            empty = MutedLabel("No attempts recorded yet.")
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.chart_layout.addWidget(empty, 1)
            self.chart_note.setText("")
            return
        self.chart_note.setText(f"{len(results)} attempt(s)")
        self.chart_layout.addWidget(chart_view(progress_chart(results)), 1)
