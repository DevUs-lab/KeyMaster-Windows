from __future__ import annotations

import time

from PySide6.QtCore import (
    Property,
    QEasingCurve,
    QPointF,
    QPropertyAnimation,
    QRectF,
    QSize,
    Qt,
    QTimer,
    Signal,
)
from PySide6.QtGui import (
    QColor,
    QFont,
    QFontMetricsF,
    QKeyEvent,
    QPainter,
    QPen,
)
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from ..model import Course, KeyboardLayout, Lesson
from ..storage import SessionResult, format_duration, lesson_passed
from ..theme import PALETTE
from ..icons import make_icon
from .common import Button, MutedLabel, StatsCard, ToolButton
from .keyboard import KeyboardWidget


def format_elapsed(ms: int) -> str:
    seconds = max(0.0, ms / 1000.0)
    minutes = int(seconds // 60)
    secs = seconds - minutes * 60
    return f"{minutes:02d}:{secs:04.1f}"


class TrainingStats:
    """Mirrors KTouch's TrainingStats, including inactivity pausing."""

    def __init__(self) -> None:
        self.characters_typed = 0
        self.error_count = 0
        self.elapsed_ms = 0
        self.error_map: dict[str, int] = {}
        self.running = False
        self._start = 0.0

    def reset(self) -> None:
        self.stop()
        self.characters_typed = 0
        self.error_count = 0
        self.elapsed_ms = 0
        self.error_map = {}
        self.running = False

    def start(self) -> None:
        if not self.running:
            self.running = True
            self._start = time.monotonic()

    def stop(self) -> None:
        if self.running:
            self.elapsed_ms += int((time.monotonic() - self._start) * 1000)
            self.running = False

    def elapsed(self) -> int:
        if self.running:
            return self.elapsed_ms + int((time.monotonic() - self._start) * 1000)
        return self.elapsed_ms

    def log(self, reference_character: str, correct: bool) -> None:
        if correct:
            self.characters_typed += 1
        else:
            self.error_count += 1
            key = reference_character or " "
            self.error_map[key] = self.error_map.get(key, 0) + 1

    @property
    def accuracy(self) -> float:
        if self.characters_typed == 0:
            return 1.0 if self.error_count == 0 else 0.0
        return 1.0 - self.error_count / (self.error_count + self.characters_typed)

    @property
    def cpm(self) -> int:
        elapsed = self.elapsed()
        if elapsed == 0:
            return 0
        return self.characters_typed * 60000 // elapsed

    def result(self, course: Course, lesson: Lesson) -> SessionResult:
        return SessionResult(
            course_id=course.id,
            lesson_id=lesson.id,
            lesson_title=lesson.title,
            characters_typed=self.characters_typed,
            error_count=self.error_count,
            elapsed_ms=self.elapsed(),
            error_map=dict(self.error_map),
        )


class TypingArea(QWidget):
    """The white practice sheet: lesson title, lines, typed state and caret."""

    clicked = Signal()

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.lesson: Lesson | None = None
        self.actual_lines: list[str] = []
        self.current_index = 0
        self.enforce_correction = True
        self.active = False
        self._rows: list[list[tuple[int, int, float]]] = []
        self._line_tops: list[float] = []
        self._line_heights: list[float] = []
        self._title_height = 0.0
        self._content_height = 0.0
        self._layout_signature: tuple[int, str, int, int] | None = None
        self._scroll = 0.0
        self._caret_visible = True
        self._caret_timer = QTimer(self)
        self._caret_timer.setInterval(530)
        self._caret_timer.timeout.connect(self._toggle_caret)
        self._scroll_animation = QPropertyAnimation(self, b"scroll_offset", self)
        self._scroll_animation.setDuration(190)
        self._scroll_animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.setMinimumHeight(160)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)

        self._body_font = QFont("Segoe UI", 15)
        self._body_font.setStyleStrategy(QFont.StyleStrategy.PreferAntialias)
        self._title_font = QFont("Segoe UI", 20)
        self._title_font.setWeight(QFont.Weight.DemiBold)

    # ------------------------------------------------------------------
    def get_scroll_offset(self) -> float:
        return self._scroll

    def set_scroll_offset(self, value: float) -> None:
        maximum = max(0.0, self._content_height - self.height() + 16)
        self._scroll = max(0.0, min(float(value), maximum))
        self.update()

    scroll_offset = Property(float, get_scroll_offset, set_scroll_offset)

    # ------------------------------------------------------------------
    def set_lesson(self, lesson: Lesson | None, *, enforce_correction: bool = True) -> None:
        self.lesson = lesson
        self.enforce_correction = enforce_correction
        self.actual_lines = ["" for _ in lesson.lines] if lesson else []
        self.current_index = 0
        self._layout_signature = None
        self._rows = []
        self._line_tops = []
        self._line_heights = []
        self._title_height = 0.0
        self._content_height = 0.0
        self._scroll = 0.0
        self._caret_visible = True
        self._caret_timer.start()
        self.update()

    def reset(self) -> None:
        if self.lesson:
            self.actual_lines = ["" for _ in self.lesson.lines]
        self.current_index = 0
        self._scroll = 0.0
        self._caret_visible = True
        self.update()

    def set_state(self, actual_lines: list[str], current_index: int, *, ensure_visible: bool = True) -> None:
        self.actual_lines = list(actual_lines)
        self.current_index = current_index
        self._caret_visible = True
        if ensure_visible:
            self._ensure_cursor_visible(animated=True)
        self.update()

    def set_active(self, active: bool) -> None:
        self.active = active
        if active:
            self._caret_timer.start()
        else:
            self._caret_timer.stop()
            self._caret_visible = False
        self.update()

    def _toggle_caret(self) -> None:
        self._caret_visible = not self._caret_visible
        self.update()

    def refresh_caret(self) -> None:
        self._caret_visible = True
        self.update()

    # ------------------------------------------------------------------
    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        self._layout_signature = None
        self._ensure_cursor_visible(animated=False)

    def wheelEvent(self, event) -> None:  # noqa: N802
        delta = event.angleDelta().y()
        if delta:
            self._scroll_animation.stop()
            self.set_scroll_offset(self._scroll - delta * 0.5)
            event.accept()
        else:
            super().wheelEvent(event)

    def mousePressEvent(self, event) -> None:  # noqa: N802
        self.clicked.emit()
        super().mousePressEvent(event)

    # ------------------------------------------------------------------
    @property
    def lines(self) -> list[str]:
        return self.lesson.lines if self.lesson else []

    def _available_width(self) -> float:
        return max(240.0, self.width() - 96.0)

    def _screen_width(self) -> int:
        screen = self.screen()
        if screen is not None:
            return screen.availableGeometry().width()
        return max(1, self.width())

    def _update_font_sizes(self) -> None:
        # Scale the practice text with the monitor width: comfortable on a
        # 1366 px display, noticeably larger on 1920 px and wider screens.
        width = self._screen_width()
        body_pt = max(15, min(34, int(round(width * 0.018))))
        title_pt = max(body_pt + 2, min(40, int(round(body_pt * 1.2))))
        if self._body_font.pointSize() != body_pt or self._title_font.pointSize() != title_pt:
            self._body_font.setPointSize(body_pt)
            self._title_font.setPointSize(title_pt)
            self._layout_signature = None

    def _theme_key(self) -> tuple[int, str, int, int]:
        return (
            id(self.lesson),
            self.lesson.text if self.lesson else "",
            self.width(),
            self._body_font.pointSize(),
        )

    def _rebuild_layouts(self) -> None:
        self._update_font_sizes()
        if self._layout_signature == self._theme_key():
            return
        self._layout_signature = self._theme_key()
        self._rows = []
        self._line_tops = []
        self._line_heights = []
        self._title_height = 0.0
        if not self.lesson:
            self._content_height = 0.0
            return
        width = self._available_width()
        title_fm = QFontMetricsF(self._title_font)
        title_rect = title_fm.boundingRect(
            QRectF(0, 0, width, 100000.0),
            int(Qt.TextFlag.TextWordWrap) | int(Qt.AlignmentFlag.AlignLeft),
            self.lesson.title,
        )
        self._title_height = max(title_rect.height(), 30.0)
        body_fm = QFontMetricsF(self._body_font)
        line_height = body_fm.height() * 1.5
        y = 28.0 + self._title_height + 24.0
        for line in self.lesson.lines:
            rows = self._wrap_line(line, body_fm, width, line_height)
            self._rows.append(rows)
            self._line_tops.append(y)
            height = line_height * len(rows)
            self._line_heights.append(height)
            y += height + 12.0
        self._content_height = y + 30.0

    @staticmethod
    def _wrap_line(
        text: str,
        fm: QFontMetricsF,
        width: float,
        line_height: float,
    ) -> list[tuple[int, int, float]]:
        if not text:
            return [(0, 0, 0.0)]
        rows: list[tuple[int, int, float]] = []
        length = len(text)
        start = 0
        while start < length:
            if fm.horizontalAdvance(text[start:]) <= width:
                rows.append((start, length, 0.0))
                break
            fit = start + 1
            while fit < length and fm.horizontalAdvance(text[start:fit + 1]) <= width:
                fit += 1
            # Prefer breaking after a space so words stay intact, but fall back
            # to breaking inside an overlong word.
            space = text.rfind(" ", start, fit)
            cut = space + 1 if space > start else fit
            rows.append((start, cut, 0.0))
            start = cut
        return [(a, b, index * line_height) for index, (a, b, _) in enumerate(rows)]

    def _caret_rect(self) -> QRectF | None:
        if not self.lesson or self.current_index < 0 or self.current_index >= len(self._rows):
            return None
        self._rebuild_layouts()
        if self.current_index >= len(self._rows):
            return None
        rows = self._rows[self.current_index]
        if not rows:
            return None
        fm = QFontMetricsF(self._body_font)
        line_height = fm.height() * 1.5
        reference = self.lesson.lines[self.current_index]
        actual = self.actual_lines[self.current_index] if self.current_index < len(self.actual_lines) else ""
        position = min(len(actual), len(reference))
        row_start, row_end, row_top = rows[-1]
        for candidate in rows:
            if position < candidate[1]:
                row_start, row_end, row_top = candidate
                break
        x = fm.horizontalAdvance(reference[row_start:position])
        caret_height = max(18.0, fm.height() * 0.9)
        caret_width = max(2.2, fm.height() * 0.06)
        top = self._line_tops[self.current_index] + row_top + (line_height - caret_height) / 2
        return QRectF(48.0 + x, top, caret_width, caret_height)

    def _ensure_cursor_visible(self, *, animated: bool) -> None:
        self._rebuild_layouts()
        caret = self._caret_rect()
        if caret is None:
            return
        viewport = self.height()
        cursor_y = caret.y() + caret.height() / 2
        target = self._scroll
        if cursor_y < self._scroll + viewport * 0.16:
            target = cursor_y - viewport * 0.32
        elif cursor_y > self._scroll + viewport * 0.78:
            target = cursor_y - viewport * 0.46
        maximum = max(0.0, self._content_height - viewport + 16)
        target = max(0.0, min(target, maximum))
        if abs(target - self._scroll) < 1.0:
            return
        if animated:
            self._scroll_animation.stop()
            self._scroll_animation.setStartValue(self._scroll)
            self._scroll_animation.setEndValue(target)
            self._scroll_animation.start()
        else:
            self.set_scroll_offset(target)

    # ------------------------------------------------------------------
    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
        self._rebuild_layouts()

        sheet = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        painter.setPen(QPen(QColor(PALETTE.sheet_border), 1))
        painter.setBrush(QColor(PALETTE.sheet))
        painter.drawRoundedRect(sheet, 8, 8)

        painter.save()
        painter.setClipRect(sheet.adjusted(1, 1, -1, -1))
        painter.translate(0, -self._scroll)

        body_fm = QFontMetricsF(self._body_font)
        line_height = body_fm.height() * 1.5
        title_fm = QFontMetricsF(self._title_font)
        painter.setFont(self._title_font)
        painter.setPen(QColor(PALETTE.text))
        painter.drawText(
            QRectF(48.0, 28.0, self._available_width(), self._title_height + 4.0),
            int(Qt.TextFlag.TextWordWrap) | int(Qt.AlignmentFlag.AlignLeft)
            | int(Qt.AlignmentFlag.AlignTop),
            self.lesson.title if self.lesson else "",
        )
        painter.setFont(self._body_font)

        muted = QColor(PALETTE.muted)
        completed = QColor(PALETTE.text_soft)
        typed_correct = QColor(PALETTE.text)
        error_color = QColor(PALETTE.error_fg)
        error_bg = QColor(PALETTE.error_bg)
        error_line = QColor(PALETTE.error_line)
        baseline_offset = (line_height - body_fm.height()) / 2 + body_fm.ascent()

        for index, rows in enumerate(self._rows):
            line_top = self._line_tops[index]
            line_height_here = self._line_heights[index]
            if line_top - self._scroll > self.height() + 60:
                break
            if line_top + line_height_here - self._scroll < -20:
                continue
            reference = self.lesson.lines[index]
            actual = self.actual_lines[index] if index < len(self.actual_lines) else ""
            actual = actual[: len(reference)]
            if index < self.current_index:
                base_color = completed
                typed_color = completed
            elif index == self.current_index:
                base_color = muted
                typed_color = typed_correct
            else:
                base_color = QColor(PALETTE.faint)
                typed_color = typed_correct

            for start, end, row_top in rows:
                row_text = reference[start:end]
                if not row_text:
                    continue
                baseline = line_top + row_top + baseline_offset
                painter.setPen(base_color)
                painter.drawText(QPointF(48.0, baseline), row_text)
                typed_count = max(0, min(len(actual), end) - start)
                if typed_count <= 0:
                    continue
                painter.setPen(typed_color)
                painter.drawText(QPointF(48.0, baseline), row_text[:typed_count])
                for offset in range(typed_count):
                    position = start + offset
                    if actual[position] == reference[position]:
                        continue
                    error_x = 48.0 + body_fm.horizontalAdvance(reference[start:position])
                    char_width = body_fm.horizontalAdvance(reference[position])
                    pad_x = max(3.0, body_fm.height() * 0.10)
                    pad_y = max(1.5, body_fm.height() * 0.045)
                    border_w = max(1.2, body_fm.height() * 0.035)
                    radius = max(3.0, body_fm.height() * 0.10)
                    cell = QRectF(
                        error_x - pad_x,
                        line_top + row_top + pad_y,
                        char_width + pad_x * 2.0,
                        line_height - pad_y * 2.0,
                    )
                    painter.setPen(QPen(error_line, border_w))
                    painter.setBrush(error_bg)
                    painter.drawRoundedRect(cell, radius, radius)
                    painter.setPen(error_color)
                    painter.drawText(QPointF(error_x, baseline), reference[position])
                    underline = QPen(error_line, max(1.6, body_fm.height() * 0.05))
                    underline.setCapStyle(Qt.PenCapStyle.RoundCap)
                    painter.setPen(underline)
                    underline_y = min(
                        baseline + body_fm.descent() + max(1.0, body_fm.height() * 0.04),
                        cell.bottom() - max(1.0, body_fm.height() * 0.04),
                    )
                    painter.drawLine(
                        QPointF(error_x, underline_y),
                        QPointF(error_x + char_width, underline_y),
                    )
                    painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.setPen(typed_color)

        # caret
        if self.active and self._caret_visible:
            caret = self._caret_rect()
            if caret is not None:
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QColor("#1d2329"))
                painter.drawRoundedRect(caret, 1, 1)
        painter.restore()


class PauseOverlay(QWidget):
    resume_requested = Signal()
    restart_requested = Signal()
    home_requested = Signal()

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, False)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addStretch(1)
        row = QHBoxLayout()
        row.addStretch(1)
        card = QFrame()
        card.setObjectName("PauseCard")
        card.setFixedWidth(360)
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(28, 26, 28, 24)
        card_layout.setSpacing(12)
        title = QLabel("Training paused")
        title_font = title.font()
        title_font.setPointSizeF(19)
        title_font.setWeight(QFont.Weight.DemiBold)
        title.setFont(title_font)
        subtitle = MutedLabel("Your time is stopped while this menu is open.")
        subtitle.setWordWrap(True)
        card_layout.addWidget(title)
        card_layout.addWidget(subtitle)
        card_layout.addSpacing(8)

        resume = Button("Resume Training", role="primary", icon_name="play")
        resume.clicked.connect(self.resume_requested)
        restart = Button("Restart Lesson", icon_name="refresh")
        restart.clicked.connect(self.restart_requested)
        home = Button("Return to Home Screen", icon_name="home")
        home.clicked.connect(self.home_requested)
        card_layout.addWidget(resume)
        card_layout.addWidget(restart)
        card_layout.addWidget(home)
        hint = MutedLabel("Press Esc to resume")
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hint.setStyleSheet("font-size: 11px;")
        card_layout.addWidget(hint)
        row.addWidget(card)
        row.addStretch(1)
        layout.addLayout(row)
        layout.addStretch(1)
        self.hide()
        self._card = card

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.fillRect(self.rect(), QColor(20, 26, 32, 168))
        painter.end()


class TrainingPage(QWidget):
    finished = Signal(object)  # SessionResult
    aborted = Signal()
    menu_requested = Signal()
    key_typed = Signal(bool)  # True when the keystroke contained an error
    line_advanced = Signal()

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.settings = None
        self.course: Course | None = None
        self.lesson: Lesson | None = None
        self.layout: KeyboardLayout | None = None
        self.reference: SessionResult | None = None
        self.stats = TrainingStats()
        self.line_index = 0
        self.actual_lines: list[str] = []
        self.hint_backspace_streak = 0
        self.hint_next_streak = 0
        self.finished_training = True

        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setObjectName("TrainingPage")

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # toolbar ---------------------------------------------------------
        toolbar = QFrame()
        toolbar.setObjectName("TopBar")
        toolbar_layout = QHBoxLayout(toolbar)
        toolbar_layout.setContentsMargins(14, 8, 14, 8)
        toolbar_layout.setSpacing(8)
        home = ToolButton("home", tooltip="Return to Home Screen")
        home.clicked.connect(self._abort)
        self.title_label = QLabel("")
        title_font = self.title_label.font()
        title_font.setPointSizeF(12.5)
        title_font.setWeight(QFont.Weight.DemiBold)
        self.title_label.setFont(title_font)
        self.course_label = MutedLabel("")
        self.course_label.setStyleSheet("font-size: 11px;")
        title_box = QVBoxLayout()
        title_box.setSpacing(0)
        title_box.addWidget(self.title_label)
        title_box.addWidget(self.course_label)
        menu_button = ToolButton("menu", tooltip="Training menu")
        menu_button.clicked.connect(self._open_menu)
        toolbar_layout.addWidget(home)
        toolbar_layout.addLayout(title_box, 1)
        toolbar_layout.addWidget(menu_button)
        root.addWidget(toolbar)

        # interruption banner --------------------------------------------
        self.banner = QFrame()
        self.banner.setObjectName("Banner")
        banner_layout = QHBoxLayout(self.banner)
        banner_layout.setContentsMargins(16, 7, 16, 7)
        banner_layout.setSpacing(8)
        banner_icon = QLabel()
        banner_icon.setPixmap(make_icon("info", 16, PALETTE.amber).pixmap(16, 16))
        self.banner_label = QLabel("")
        self.banner_label.setStyleSheet(f"color: {PALETTE.amber}; font-size: 12px;")
        banner_layout.addWidget(banner_icon)
        banner_layout.addWidget(self.banner_label, 1)
        self.banner.hide()
        root.addWidget(self.banner)

        # stats ------------------------------------------------------------
        self.stats_container = QWidget()
        stats_layout = QHBoxLayout(self.stats_container)
        stats_layout.setContentsMargins(16, 12, 16, 6)
        stats_layout.setSpacing(12)
        self.time_card = StatsCard("Elapsed time", mode="clock")
        self.cpm_card = StatsCard("Characters per Minute", mode="cpm")
        self.accuracy_card = StatsCard("Accuracy", mode="accuracy")
        for card in (self.time_card, self.cpm_card, self.accuracy_card):
            stats_layout.addWidget(card, 1)
        root.addWidget(self.stats_container)

        # practice sheet ---------------------------------------------------
        body = QWidget()
        body_layout = QVBoxLayout(body)
        body_layout.setContentsMargins(16, 8, 16, 10)
        body_layout.setSpacing(8)
        self.typing_area = TypingArea()
        self.typing_area.clicked.connect(self.setFocus)
        body_layout.addWidget(self.typing_area, 1)

        self.hint_chip = QLabel("")
        self.hint_chip.setObjectName("HintChip")
        self.hint_chip.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.hint_chip.hide()
        self.hint_row_widget = QWidget()
        self.hint_row_widget.setFixedHeight(30)
        hint_row = QHBoxLayout(self.hint_row_widget)
        hint_row.setContentsMargins(0, 0, 0, 0)
        hint_row.addStretch(1)
        hint_row.addWidget(self.hint_chip)
        hint_row.addStretch(1)
        body_layout.addWidget(self.hint_row_widget)

        self.keyboard = KeyboardWidget()
        self.keyboard.setMinimumHeight(150)
        body_layout.addWidget(self.keyboard, 0)
        self.body_widget = body
        self.body_layout = body_layout
        root.addWidget(body, 1)

        # timers -----------------------------------------------------------
        self._refresh_timer = QTimer(self)
        self._refresh_timer.setInterval(150)
        self._refresh_timer.timeout.connect(self._refresh_stats)
        self._inactivity_timer = QTimer(self)
        self._inactivity_timer.setSingleShot(True)
        self._inactivity_timer.setInterval(5000)
        self._inactivity_timer.timeout.connect(self._pause_for_inactivity)

        # overlay ----------------------------------------------------------
        self.overlay = PauseOverlay(self)
        self.overlay.resume_requested.connect(self.resume_training)
        self.overlay.restart_requested.connect(self._restart)
        self.overlay.home_requested.connect(self._abort)

        self._menu_open = False


    # ------------------------------------------------------------------
    def start_training(
        self,
        course: Course,
        lesson: Lesson,
        layout: KeyboardLayout | None,
        settings,
        *,
        reference: SessionResult | None = None,
    ) -> None:
        self.settings = settings
        self.course = course
        self.lesson = lesson
        self.layout = layout
        self.reference = reference
        self.stats.reset()
        self.line_index = 0
        self.actual_lines = ["" for _ in lesson.lines]
        self.hint_backspace_streak = 0
        self.hint_next_streak = 0
        self.finished_training = False
        self._menu_open = False
        self.overlay.hide()

        enforce = bool(settings.get("enforce_correction", True))
        self.typing_area.set_lesson(lesson, enforce_correction=enforce)
        self.typing_area.set_active(True)
        self.typing_area.set_state(self.actual_lines, self.line_index)

        self.title_label.setText(lesson.title)
        self.course_label.setText(course.title + ("  \u2022  " + layout.title if layout else ""))
        self.keyboard.set_layout(layout)
        self.keyboard.set_colors(
            settings.get("finger_colors", []),
            settings.get("finger_opacity", 12.5),
        )
        self.keyboard.set_lesson_chars(set(lesson.characters or "".join(lesson.lines)))
        self.banner.hide()
        self.stats_container.setVisible(bool(settings.get("show_statistics", True)))
        self.keyboard.setVisible(bool(settings.get("show_keyboard", True)))
        self._refresh_stats()
        self._update_hint()
        self._update_keyboard()
        self._refresh_timer.start()
        self._inactivity_timer.setInterval(
            max(1, int(self.settings.get("pause_after_seconds", 5))) * 1000
        )
        self._inactivity_timer.stop()
        self.setFocus()
        self._apply_keyboard_height()
        QTimer.singleShot(0, self._apply_keyboard_height)

    def reset_training(self) -> None:
        if not self.lesson:
            return
        self.stats.reset()
        self.line_index = 0
        self.actual_lines = ["" for _ in self.lesson.lines]
        self.hint_backspace_streak = 0
        self.hint_next_streak = 0
        self.finished_training = False
        self.typing_area.reset()
        self.typing_area.set_active(True)
        self.typing_area.set_state(self.actual_lines, self.line_index)
        self.banner.hide()
        self.overlay.hide()
        self._menu_open = False
        self._refresh_stats()
        self._update_hint()
        self._update_keyboard()
        self._refresh_timer.start()
        self._inactivity_timer.setInterval(
            max(1, int(self.settings.get("pause_after_seconds", 5))) * 1000
        )
        self._inactivity_timer.stop()
        self.setFocus()

    def resume_training(self) -> None:
        self.overlay.hide()
        self._menu_open = False
        self.banner.hide()
        self.setFocus()
        self.typing_area.set_active(True)
        self.typing_area.refresh_caret()

    def interrupt_training(self) -> None:
        if self.finished_training or not self.lesson:
            return
        if self.stats.running:
            self._refresh_stats()
        self.stats.stop()
        self._inactivity_timer.stop()
        self.banner.show()
        self.banner_label.setText("Training session interrupted. Time begins running again with next keystroke.")

    def _pause_for_inactivity(self) -> None:
        if self.finished_training or self._menu_open:
            return
        self._update_elapsed()
        self.stats.stop()
        self.banner.show()
        self.banner_label.setText("Training session interrupted. Time begins running again with next keystroke.")
        self._refresh_stats()
        self._update_keyboard()

    def _abort(self) -> None:
        if self.finished_training:
            self.aborted.emit()
            return
        self.stats.stop()
        self._refresh_timer.stop()
        self._inactivity_timer.stop()
        self.typing_area.set_active(False)
        self.finished_training = True
        self.aborted.emit()

    def abort_training(self) -> None:
        self._abort()

    def _restart(self) -> None:
        self.overlay.hide()
        self._menu_open = False
        self.reset_training()

    def _open_menu(self) -> None:
        if self.finished_training:
            return
        self._menu_open = True
        self.stats.stop()
        self._inactivity_timer.stop()
        self._refresh_stats()
        self.typing_area.set_active(False)
        self.overlay.setGeometry(self.rect())
        self.overlay.show()
        self.overlay.raise_()
        self.overlay.setFocus()

    def _update_elapsed(self) -> None:
        pass

    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        if self.overlay.isVisible():
            self.overlay.setGeometry(self.rect())
        self._apply_keyboard_height()

    def _apply_keyboard_height(self) -> None:
        if not self.keyboard.isVisible() or self.layout is None:
            return
        aspect = self.layout.width / max(1.0, self.layout.height)
        available = max(150, int(self.body_widget.height() * 0.42))
        height = min(available, int(self.width() / max(1.0, aspect)), 360)
        height = max(150, height)
        if abs(self.keyboard.height() - height) > 2:
            self.keyboard.setFixedHeight(height)

    # ------------------------------------------------------------------
    def _advance_key(self) -> str:
        assert self.settings is not None
        if bool(self.settings.get("next_line_with_return", True)):
            return "return"
        if bool(self.settings.get("next_line_with_space", False)):
            return "space"
        return "return"

    def _update_keyboard(self) -> None:
        if not self.lesson:
            return
        reference = self._reference_line()
        actual = self.actual_lines[self.line_index] if self.line_index < len(self.actual_lines) else ""
        complete = len(actual) == len(reference)
        wrong = bool(self.settings.get("enforce_correction", True)) and not reference.startswith(actual)
        next_char = reference[len(actual)] if len(actual) < len(reference) else None
        self.keyboard.set_state(
            next_char=next_char,
            requires_correction=wrong,
            line_complete=complete and not wrong,
            advance_key=self._advance_key(),
            active_chars=set(self.lesson.characters or "".join(self.lesson.lines)),
        )

    def _reference_line(self) -> str:
        if not self.lesson or not self.lesson.lines:
            return ""
        if 0 <= self.line_index < len(self.lesson.lines):
            return self.lesson.lines[self.line_index]
        return ""

    def _update_hint(self) -> None:
        reference = self._reference_line()
        actual = self.actual_lines[self.line_index] if self.line_index < len(self.actual_lines) else ""
        enforce = bool(self.settings.get("enforce_correction", True)) if self.settings else True
        correct = reference.startswith(actual) or not enforce
        complete = len(actual) == len(reference)
        if complete and correct:
            key_name = "Enter" if self._advance_key() == "return" else "Space"
            self.hint_chip.setText(f"Press {key_name} to continue")
            self.hint_chip.show()
        elif enforce and not correct and (complete or self.hint_backspace_streak >= 3):
            # A full line with a mistake used to be a silent dead end: Enter
            # was refused and all further typing was discarded. Always show
            # the way out once the line cannot accept more characters.
            self.hint_chip.setText("Press Backspace to correct your mistake")
            self.hint_chip.show()
        else:
            self.hint_chip.hide()

    def _refresh_stats(self) -> None:
        elapsed = self.stats.elapsed()
        self.time_card.update_values(
            format_elapsed(elapsed),
            elapsed,
            self._time_detail(elapsed),
        )
        self.cpm_card.update_values(
            f"{self.stats.cpm}",
            self.stats.cpm,
            self._cpm_detail(),
        )
        self.accuracy_card.update_values(
            f"{self.stats.accuracy * 100:.1f}%",
            self.stats.accuracy * 100,
            self._accuracy_detail(),
        )

    def _time_detail(self, elapsed: int) -> str:
        if not self.reference:
            return ""
        delta = elapsed - self.reference.elapsed_ms
        sign = "+" if delta >= 0 else "-"
        return "\u00b1 " + sign + format_elapsed(abs(delta)).lstrip(sign)

    def _cpm_detail(self) -> str:
        if not self.reference:
            return ""
        delta = self.stats.cpm - self.reference.cpm
        return f"{delta:+d}" if delta else "\u00b1 0"

    def _accuracy_detail(self) -> str:
        if not self.reference:
            return ""
        delta = (self.stats.accuracy - self.reference.accuracy) * 100
        return f"{delta:+.1f}%"

    # ------------------------------------------------------------------
    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802
        if event.key() == Qt.Key.Key_Escape:
            if self._menu_open:
                self.resume_training()
            else:
                self._open_menu()
            event.accept()
            return
        if self._menu_open:
            event.accept()
            return
        if self.finished_training or not self.lesson or self.settings is None:
            super().keyPressEvent(event)
            return

        self.stats.start()
        self._inactivity_timer.start()
        self.banner.hide()
        self.typing_area.refresh_caret()

        enforce = bool(self.settings.get("enforce_correction", True))
        reference = self._reference_line()
        actual = self.actual_lines[self.line_index] if self.line_index < len(self.actual_lines) else ""
        complete = len(actual) == len(reference)
        is_correct = reference.startswith(actual) or not enforce
        advance_key = self._advance_key()

        if complete and is_correct:
            if advance_key == "return" and event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
                self._finish_line()
                event.accept()
                self._after_key()
                return
            if advance_key == "space" and event.key() == Qt.Key.Key_Space:
                self._finish_line()
                event.accept()
                self._after_key()
                return
            if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space):
                self.hint_next_streak += 1
                event.accept()
                self._after_key()
                return

        if event.key() == Qt.Key.Key_Space:
            # A space is genuine lesson content unless the line is complete and
            # the user configured Space as the key that advances to the next line.
            self._type_text(" ", reference, enforce)
            event.accept()
            self._after_key()
            return

        if event.key() == Qt.Key.Key_Backspace:
            ctrl = bool(event.modifiers() & Qt.KeyboardModifier.ControlModifier)
            if enforce and actual:
                if ctrl:
                    trimmed = actual.rstrip()
                    cut = trimmed.rfind(" ") + 1
                    if cut <= 0:
                        cut = 0
                    updated = actual[:cut]
                else:
                    updated = actual[:-1]
                self.actual_lines[self.line_index] = updated
                # Keep the correction hint until the line is a correct prefix
                # again, matching KTouch's TrainingLineCore behaviour.
                if reference.startswith(updated):
                    self.hint_backspace_streak = 0
            event.accept()
            self._after_key()
            return

        text = event.text()
        if text:
            printable = "".join(ch for ch in text if ch.isprintable() and ch != "\r" and ch != "\n")
            if printable:
                self._type_text(printable, reference, enforce)
        event.accept()
        self._after_key()

    def _type_text(self, text: str, reference: str, enforce: bool) -> None:
        actual = self.actual_lines[self.line_index]
        remaining = len(reference) - len(actual)
        if remaining <= 0:
            # The line is full. If it still contains an error, make the
            # required correction visible instead of silently eating keys.
            if enforce and not reference.startswith(actual):
                self.hint_backspace_streak += 1
            return
        fragment = text[:remaining]
        any_error = False
        for offset, char in enumerate(fragment):
            expected = reference[len(actual) + offset]
            correct = char == expected
            self.stats.log(expected, correct)
            if not correct:
                any_error = True
        updated = actual + fragment
        self.actual_lines[self.line_index] = updated
        if enforce and not reference.startswith(updated):
            # Every keystroke typed while the line is incorrect keeps the
            # Backspace hint alive, even if the new characters themselves
            # happen to match the lesson text.
            self.hint_backspace_streak += len(fragment)
        else:
            self.hint_backspace_streak = 0
        self.key_typed.emit(any_error)

    def _finish_line(self) -> None:
        if not self.lesson:
            return
        self.hint_next_streak = 0
        self.hint_backspace_streak = 0
        self.line_advanced.emit()
        if self.line_index >= len(self.lesson.lines) - 1:
            self._finish_training()
            return
        self.line_index += 1
        self.typing_area.set_state(self.actual_lines, self.line_index)

    def _after_key(self) -> None:
        self.typing_area.set_state(self.actual_lines, self.line_index)
        self._refresh_stats()
        self._update_hint()
        self._update_keyboard()

    def _finish_training(self) -> None:
        if not self.lesson or not self.course:
            return
        self.finished_training = True
        self.stats.stop()
        self._refresh_timer.stop()
        self._inactivity_timer.stop()
        self.typing_area.set_active(False)
        self._refresh_stats()
        self._update_keyboard()
        self.hint_chip.hide()
        result = self.stats.result(self.course, self.lesson)
        self.finished.emit(result)
