from __future__ import annotations

import math
from typing import Iterable

from PySide6.QtCore import QPoint, QRect, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QCursor, QFont, QFontMetrics, QGuiApplication, QPainter, QPen
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QLayout,
    QPushButton,
    QSizePolicy,
    QStyle,
    QToolButton,
    QVBoxLayout,
    QWidget,
    QWidgetItem,
)

from ..icons import make_icon
from ..theme import PALETTE


def repolish(widget: QWidget) -> None:
    style = widget.style()
    style.unpolish(widget)
    style.polish(widget)
    widget.update()


def app_icon(name: str, size: int = 18, color: str = PALETTE.text_soft):
    return make_icon(name, size, color)


def fit_window_to_screen(window: QWidget, width: int, height: int) -> None:
    """Resize a dialog to its preferred size, clamped to the current desktop.

    Dialogs that ask for more than the screen can show would otherwise open
    with their title bar or buttons outside the usable area on small laptops.
    """
    screen = QGuiApplication.screenAt(QCursor.pos()) or QGuiApplication.primaryScreen()
    if screen is not None:
        available = screen.availableGeometry()
        width = min(width, available.width() - 80)
        height = min(height, available.height() - 48)
    width = max(window.minimumWidth(), width)
    height = max(window.minimumHeight(), height)
    window.resize(width, height)


class FlowLayout(QLayout):
    """A layout that wraps its children like the KTouch lesson grid."""

    def __init__(self, parent: QWidget | None = None, margin: int = 0, h_spacing: int = 16, v_spacing: int = 16):
        super().__init__(parent)
        self._items: list[QWidgetItem] = []
        self._h_spacing = h_spacing
        self._v_spacing = v_spacing
        if margin:
            self.setContentsMargins(margin, margin, margin, margin)

    def addItem(self, item) -> None:  # noqa: N802 (Qt API)
        self._items.append(item)

    def count(self) -> int:
        return len(self._items)

    def itemAt(self, index: int):  # noqa: N802
        if 0 <= index < len(self._items):
            return self._items[index]
        return None

    def takeAt(self, index: int):  # noqa: N802
        if 0 <= index < len(self._items):
            return self._items.pop(index)
        return None

    def expandingDirections(self):  # noqa: N802
        return Qt.Orientation(0)

    def hasHeightForWidth(self) -> bool:  # noqa: N802
        return True

    def heightForWidth(self, width: int) -> int:  # noqa: N802
        return self._do_layout(QRect(0, 0, width, 0), test_only=True)

    def setGeometry(self, rect: QRect) -> None:  # noqa: N802
        super().setGeometry(rect)
        self._do_layout(rect, test_only=False)

    def sizeHint(self) -> QSize:  # noqa: N802
        return self.minimumSize()

    def minimumSize(self) -> QSize:  # noqa: N802
        size = QSize()
        for item in self._items:
            size = size.expandedTo(item.minimumSize())
        margins = self.contentsMargins()
        size += QSize(margins.left() + margins.right(), margins.top() + margins.bottom())
        return size

    def _do_layout(self, rect: QRect, *, test_only: bool) -> int:
        margins = self.contentsMargins()
        effective = rect.adjusted(margins.left(), margins.top(), -margins.right(), -margins.bottom())
        x = effective.x()
        y = effective.y()
        line_height = 0
        for item in self._items:
            widget = item.widget()
            if widget is not None and widget.isHidden():
                continue
            hint = item.sizeHint()
            next_x = x + hint.width() + self._h_spacing
            if next_x - self._h_spacing > effective.right() + 1 and line_height > 0:
                x = effective.x()
                y = y + line_height + self._v_spacing
                next_x = x + hint.width() + self._h_spacing
                line_height = 0
            if not test_only:
                item.setGeometry(QRect(QPoint(x, y), hint))
            x = next_x
            line_height = max(line_height, hint.height())
        return y + line_height - rect.y() + margins.bottom()


class Card(QFrame):
    def __init__(self, parent: QWidget | None = None, *, padding: int = 16, spacing: int = 12):
        super().__init__(parent)
        self.setObjectName("Card")
        self.body = QVBoxLayout(self)
        self.body.setContentsMargins(padding, padding, padding, padding)
        self.body.setSpacing(spacing)


class Heading(QLabel):
    def __init__(self, text: str, parent: QWidget | None = None, level: int = 2):
        super().__init__(text, parent)
        sizes = {1: 22, 2: 17, 3: 14, 4: 12}
        weight = {
            1: QFont.Weight.DemiBold,
            2: QFont.Weight.DemiBold,
            3: QFont.Weight.DemiBold,
            4: QFont.Weight.DemiBold,
        }[level]
        font = self.font()
        font.setPointSizeF(sizes[level])
        font.setWeight(weight)
        self.setFont(font)
        self.setProperty("heading", "true")


class MutedLabel(QLabel):
    def __init__(self, text: str = "", parent: QWidget | None = None):
        super().__init__(text, parent)
        self.setProperty("muted", "true")


class ElidedLabel(QLabel):
    def __init__(self, text: str = "", parent: QWidget | None = None):
        super().__init__(text, parent)
        self._full_text = text
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)

    def setText(self, text: str) -> None:  # noqa: N802
        self._full_text = text
        self.setToolTip(text if len(text) > 40 else "")
        self._update_elide()

    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        self._update_elide()

    def _update_elide(self) -> None:
        metrics = QFontMetrics(self.font())
        super().setText(metrics.elidedText(self._full_text, Qt.TextElideMode.ElideRight, max(10, self.width())))


class Badge(QLabel):
    def __init__(self, text: str = "", parent: QWidget | None = None, tone: str = "neutral"):
        super().__init__(text, parent)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setProperty("badge", tone)

    def set_tone(self, tone: str) -> None:
        self.setProperty("badge", tone)
        repolish(self)


class ToolButton(QToolButton):
    def __init__(
        self,
        icon_name: str,
        parent: QWidget | None = None,
        *,
        size: int = 18,
        button_size: int = 34,
        tooltip: str = "",
        color: str = PALETTE.text_soft,
    ):
        super().__init__(parent)
        self.setIcon(make_icon(icon_name, size, color))
        self.setIconSize(QSize(size, size))
        self.setFixedSize(button_size, button_size)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip(tooltip)
        self.setAutoRaise(True)


class Button(QPushButton):
    def __init__(
        self,
        text: str,
        parent: QWidget | None = None,
        *,
        role: str = "",
        icon_name: str | None = None,
        icon_color: str = PALETTE.white,
        icon_size: int = 16,
    ):
        super().__init__(text, parent)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        if role:
            self.setProperty("role", role)
        if icon_name:
            self.setIcon(make_icon(icon_name, icon_size, icon_color))
            self.setIconSize(QSize(icon_size, icon_size))


class Separator(QFrame):
    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setFrameShape(QFrame.Shape.HLine)
        self.setStyleSheet(f"color: {PALETTE.border};")
        self.setFixedHeight(1)


class StatDial(QWidget):
    """Small instrument-style dial reminiscent of KTouch's analog meters."""

    def __init__(self, parent: QWidget | None = None, *, mode: str = "cpm", size: int = 64):
        super().__init__(parent)
        self.mode = mode
        self.value = 0.0
        self.setFixedSize(size, size)

    def set_value(self, value: float) -> None:
        self.value = max(0.0, float(value))
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = QRectF(self.rect()).adjusted(3, 3, -3, -3)
        painter.setPen(QPen(QColor(PALETTE.border_strong), 1.2))
        painter.setBrush(QColor("#fbfcfd"))
        painter.drawEllipse(rect)

        center = rect.center()
        radius = rect.width() / 2

        if self.mode == "clock":
            painter.setPen(QPen(QColor(PALETTE.border), 1))
            for minute in range(60):
                angle = math.radians(minute * 6 - 90)
                inner = radius * (0.82 if minute % 5 else 0.74)
                outer = radius * 0.9
                painter.drawLine(
                    center + QPoint(int(math.cos(angle) * inner), int(math.sin(angle) * inner)),
                    center + QPoint(int(math.cos(angle) * outer), int(math.sin(angle) * outer)),
                )
            seconds = self.value / 1000.0
            minute_angle = math.radians((seconds / 60.0) * 360 - 90)
            second_angle = math.radians((seconds % 60) * 6 - 90)
            painter.setPen(QPen(QColor(PALETTE.text_soft), 1.8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            painter.drawLine(center, center + QPoint(int(math.cos(minute_angle) * radius * 0.45), int(math.sin(minute_angle) * radius * 0.45)))
            painter.setPen(QPen(QColor(PALETTE.red), 1.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            painter.drawLine(center, center + QPoint(int(math.cos(second_angle) * radius * 0.62), int(math.sin(second_angle) * radius * 0.62)))
            painter.setBrush(QColor(PALETTE.text))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(center, 2.0, 2.0)
            return

        if self.mode == "accuracy":
            low, high = 90.0, 100.0
            ratio = (self.value - low) / (high - low)
        else:
            low, high = 0.0, 360.0
            ratio = self.value / high
        ratio = min(1.0, max(0.0, ratio))

        start_angle = 140
        span = 260
        arc_rect = rect.adjusted(radius * 0.18, radius * 0.18, -radius * 0.18, -radius * 0.18)
        painter.setPen(QPen(QColor(PALETTE.border), 3.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.drawArc(arc_rect, int((start_angle) * 16), int((-span) * 16))
        # green target zone
        if self.mode == "accuracy":
            zone_start = 0.55
            zone_span = 0.45
        else:
            zone_start = 0.38
            zone_span = 0.34
        zone_rect = arc_rect
        painter.setPen(QPen(QColor(PALETTE.green), 3.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.drawArc(
            zone_rect,
            int((start_angle - span * zone_start) * 16),
            int((-span * zone_span) * 16),
        )
        angle = math.radians(start_angle - span * ratio)
        painter.setPen(QPen(QColor(PALETTE.text_soft), 1.1))
        for tick in range(11):
            tick_angle = math.radians(start_angle - span * (tick / 10))
            inner = radius * (0.53 if tick % 5 else 0.47)
            outer = radius * 0.62
            painter.drawLine(
                center + QPoint(int(math.cos(tick_angle) * inner), int(math.sin(tick_angle) * inner)),
                center + QPoint(int(math.cos(tick_angle) * outer), int(math.sin(tick_angle) * outer)),
            )
        painter.setPen(QPen(QColor(PALETTE.red), 1.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.drawLine(center, center + QPoint(int(math.cos(angle) * radius * 0.62), int(math.sin(angle) * radius * 0.62)))
        painter.setBrush(QColor(PALETTE.text))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(center, 1.8, 1.8)


class StatsCard(QFrame):
    def __init__(self, title: str, parent: QWidget | None = None, *, mode: str = "cpm", big: bool = False):
        super().__init__(parent)
        self.setObjectName("Card")
        self.setMinimumHeight(86 if big else 74)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 10, 16, 10)
        layout.setSpacing(12)
        self.dial = StatDial(self, mode=mode, size=64 if big else 56)
        layout.addWidget(self.dial, 0, Qt.AlignmentFlag.AlignVCenter)

        text_layout = QVBoxLayout()
        text_layout.setSpacing(1)
        self.title_label = MutedLabel(title)
        self.title_label.setStyleSheet("font-size: 12px;")
        self.value_label = QLabel("0")
        value_font = self.value_label.font()
        value_font.setPointSizeF(22 if big else 19)
        value_font.setWeight(QFont.Weight.DemiBold)
        self.value_label.setFont(value_font)
        self.detail_label = MutedLabel("")
        self.detail_label.setStyleSheet("font-size: 12px;")
        text_layout.addWidget(self.title_label)
        text_layout.addWidget(self.value_label)
        text_layout.addWidget(self.detail_label)
        layout.addLayout(text_layout, 1)
        self._mode = mode

    def update_values(self, value_text: str, dial_value: float, detail: str = "") -> None:
        self.value_label.setText(value_text)
        self.dial.set_value(dial_value)
        self.detail_label.setText(detail)
        self.detail_label.setVisible(bool(detail))


class IconTextButton(QPushButton):
    def __init__(
        self,
        text: str,
        icon_name: str,
        parent: QWidget | None = None,
        *,
        role: str = "",
        icon_color: str = PALETTE.text_soft,
    ):
        super().__init__(text, parent)
        self.setIcon(make_icon(icon_name, 16, icon_color))
        self.setIconSize(QSize(16, 16))
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        if role:
            self.setProperty("role", role)


def clear_layout(layout: QLayout) -> None:
    while layout.count():
        item = layout.takeAt(0)
        if item is None:
            continue
        widget = item.widget()
        if widget is not None:
            widget.deleteLater()
        else:
            child = item.layout()
            if child is not None:
                clear_layout(child)


def horizontal_rule() -> QFrame:
    line = QFrame()
    line.setFrameShape(QFrame.Shape.HLine)
    line.setStyleSheet(f"background: {PALETTE.border}; border: none;")
    line.setFixedHeight(1)
    return line
