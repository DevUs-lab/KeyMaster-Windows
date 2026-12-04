from __future__ import annotations

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPen
from PySide6.QtWidgets import QSizePolicy, QWidget

from ..model import Key, KeyboardLayout, SpecialKey
from ..theme import PALETTE

BASE_KEY = QColor("#3b444d")
BASE_KEY_TEXT = QColor("#eef2f6")
SPECIAL_KEY = QColor("#2b3239")
SPECIAL_KEY_TEXT = QColor("#c3ccd5")
DISABLED_KEY = QColor("#30373e")
DISABLED_TEXT = QColor("#69737d")
HIGHLIGHT_FILL = QColor("#fdf4cf")
HIGHLIGHT_TEXT = QColor("#17222b")
HIGHLIGHT_BORDER = QColor("#55b7e8")


class KeyboardWidget(QWidget):
    """Paints a KTouch keyboard layout with finger tinting and key hints."""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.layout: KeyboardLayout | None = None
        self.next_char: str | None = None
        self.requires_correction = False
        self.line_complete = False
        self.advance_key = "return"
        self.active_chars: set[str] | None = None
        self.finger_colors: list[str] = []
        self.finger_opacity = 12.5
        self.missing = False
        self.preview_mode = False
        self.setMinimumHeight(120)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, False)

    # ------------------------------------------------------------------
    def set_layout(self, layout: KeyboardLayout | None) -> None:
        self.layout = layout
        self.missing = layout is None
        self.update()

    def set_colors(self, colors: list[str], opacity: float) -> None:
        self.finger_colors = list(colors)
        self.finger_opacity = max(0.0, min(100.0, float(opacity)))
        self.update()

    def set_preview_mode(self, preview: bool) -> None:
        self.preview_mode = preview
        self.update()

    def set_lesson_chars(self, chars: set[str] | None) -> None:
        self.active_chars = chars
        self.update()

    def set_state(
        self,
        *,
        next_char: str | None,
        requires_correction: bool = False,
        line_complete: bool = False,
        advance_key: str = "return",
        active_chars: set[str] | None = None,
    ) -> None:
        self.next_char = next_char
        self.requires_correction = requires_correction
        self.line_complete = line_complete
        self.advance_key = advance_key
        if active_chars is not None:
            self.active_chars = active_chars
        self.update()

    # ------------------------------------------------------------------
    def _blend(self, base: QColor, tint: QColor, amount: float) -> QColor:
        return QColor(
            int(base.red() + (tint.red() - base.red()) * amount),
            int(base.green() + (tint.green() - base.green()) * amount),
            int(base.blue() + (tint.blue() - base.blue()) * amount),
        )

    def _highlight_info(self) -> tuple[set[str], set[str]]:
        """Return values to highlight and required modifier ids."""
        chars: set[str] = set()
        modifiers: set[str] = set()
        if self.layout is None or self.preview_mode:
            return chars, modifiers
        if self.requires_correction:
            chars.add("__backspace__")
            return chars, modifiers
        if self.line_complete or not self.next_char:
            chars.add("__" + self.advance_key + "__")
            return chars, modifiers
        if self.next_char == " ":
            chars.add("__space__")
        chars.add(self.next_char)
        for key in self.layout.keys:
            if isinstance(key, Key):
                info = key.char_info(self.next_char)
                if info and info.modifier:
                    modifiers.add(info.modifier)
        return chars, modifiers

    def _key_enabled(self, key: Key) -> bool:
        if self.active_chars is None:
            return True
        return any(value in self.active_chars for value in key.values())

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)

        panel = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        painter.setPen(QPen(QColor("#2a3138"), 1))
        painter.setBrush(QColor("#232a31"))
        painter.drawRoundedRect(panel, 11, 11)

        if self.layout is None:
            painter.setPen(QColor(PALETTE.dark_muted))
            font = painter.font()
            font.setPointSizeF(11)
            font.setWeight(QFont.Weight.Medium)
            painter.setFont(font)
            painter.drawText(panel, Qt.AlignmentFlag.AlignCenter, "No keyboard layout available")
            return

        layout = self.layout
        margin = 10.0
        available_w = max(10.0, self.width() - 2 * margin)
        available_h = max(10.0, self.height() - 2 * margin)
        scale = min(available_w / max(1.0, layout.width), available_h / max(1.0, layout.height))
        offset_x = (self.width() - layout.width * scale) / 2
        offset_y = (self.height() - layout.height * scale) / 2

        painter.save()
        painter.translate(offset_x, offset_y)
        painter.scale(scale, scale)

        highlight_values, highlight_modifiers = self._highlight_info()
        opacity = self.finger_opacity / 100.0
        finger_colors = [QColor(c) for c in self.finger_colors]
        while len(finger_colors) < 8:
            finger_colors.append(QColor(PALETTE.accent))

        for key in layout.keys:
            if isinstance(key, Key):
                self._paint_key(
                    painter,
                    key,
                    highlight_values,
                    highlight_modifiers,
                    finger_colors,
                    opacity,
                )
            elif isinstance(key, SpecialKey):
                self._paint_special(painter, key, highlight_values, highlight_modifiers)

        painter.restore()

    # ------------------------------------------------------------------
    def _paint_key(
        self,
        painter: QPainter,
        key: Key,
        highlight_values: set[str],
        highlight_modifiers: set[str],
        finger_colors: list[QColor],
        opacity: float,
    ) -> None:
        rect = QRectF(key.left, key.top, key.width, key.height)
        enabled = self._key_enabled(key)
        finger = finger_colors[key.finger_index % 8] if self.finger_colors else QColor(PALETTE.accent)
        fill = self._blend(BASE_KEY, finger, opacity)
        if not enabled:
            fill = self._blend(DISABLED_KEY, finger, opacity * 0.25)

        highlighted = any(value in highlight_values for value in key.values())
        if not enabled and not highlighted:
            fill = DISABLED_KEY

        border = QColor("#48525c")
        text_color = BASE_KEY_TEXT if enabled else DISABLED_TEXT
        width = 1.0
        if highlighted:
            fill = HIGHLIGHT_FILL
            border = HIGHLIGHT_BORDER
            text_color = HIGHLIGHT_TEXT
            width = 2.4
        elif self.active_chars is not None and enabled:
            border = self._blend(QColor("#48525c"), finger, 0.55)

        if key.has_haptic_marker:
            border = QColor("#77828d") if not highlighted else border

        painter.setPen(QPen(border, width))
        painter.setBrush(fill)
        painter.drawRoundedRect(rect.adjusted(1, 1, -1, -1), 7, 7)

        if key.has_haptic_marker:
            painter.setPen(QPen(text_color, 2.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            y = rect.bottom() - 5
            painter.drawLine(rect.center().x() - 8, y, rect.center().x() + 8, y)

        painter.setPen(QPen(text_color))
        font = QFont("Segoe UI")
        font.setPixelSize(max(10, int(key.height * 0.215)))
        font.setWeight(QFont.Weight.Medium if highlighted else QFont.Weight.Normal)
        painter.setFont(font)
        metrics = QFontMetrics(font)

        labels = {position: key.label(position) for position in ("topLeft", "topRight", "bottomLeft", "bottomRight")}
        hidden = [c.value for c in key.chars if c.position == "hidden"]
        if hidden:
            if not labels["bottomLeft"]:
                labels["bottomLeft"] = hidden[0]
            elif not labels["topLeft"]:
                labels["topLeft"] = hidden[0]
        visible = [value for value in labels.values() if value]
        pad = 7
        if len(visible) == 1 and not labels["topLeft"]:
            painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, visible[0])
            return
        if labels["topLeft"]:
            painter.drawText(
                QRectF(rect.left() + pad, rect.top() + 4, rect.width() - 2 * pad, metrics.height()),
                Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop,
                labels["topLeft"],
            )
        if labels["topRight"]:
            painter.drawText(
                QRectF(rect.left() + pad, rect.top() + 4, rect.width() - 2 * pad, metrics.height()),
                Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop,
                labels["topRight"],
            )
        if labels["bottomLeft"]:
            painter.drawText(
                QRectF(rect.left() + pad, rect.bottom() - metrics.height() - 4, rect.width() - 2 * pad, metrics.height()),
                Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignBottom,
                labels["bottomLeft"],
            )
        if labels["bottomRight"]:
            painter.drawText(
                QRectF(rect.left() + pad, rect.bottom() - metrics.height() - 4, rect.width() - 2 * pad, metrics.height()),
                Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignBottom,
                labels["bottomRight"],
            )

    def _paint_special(
        self,
        painter: QPainter,
        key: SpecialKey,
        highlight_values: set[str],
        highlight_modifiers: set[str],
    ) -> None:
        rect = QRectF(key.left, key.top, key.width, key.height)
        highlighted = ("__" + key.type + "__") in highlight_values
        if key.modifier_id and key.modifier_id in highlight_modifiers:
            highlighted = True

        fill = QColor("#39424c") if highlighted else SPECIAL_KEY
        border = HIGHLIGHT_BORDER if highlighted else QColor("#46505a")
        text_color = HIGHLIGHT_TEXT if highlighted else SPECIAL_KEY_TEXT
        painter.setPen(QPen(border, 2.0 if highlighted else 1.0))
        painter.setBrush(fill)
        painter.drawRoundedRect(rect.adjusted(1, 1, -1, -1), 7, 7)

        label = key.display_label()
        if key.type == "space":
            painter.setPen(QPen(QColor("#58636e"), 2.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            y = rect.center().y()
            half = min(90.0, rect.width() * 0.22)
            painter.drawLine(rect.center().x() - half, y, rect.center().x() + half, y)
            return
        if not label:
            return
        font = QFont("Segoe UI")
        font.setPixelSize(max(10, int(key.height * 0.2)))
        font.setWeight(QFont.Weight.Medium if highlighted else QFont.Weight.Normal)
        painter.setFont(font)
        painter.setPen(QPen(text_color))
        # Common keyboard abbreviations keep long labels readable.
        replacements = {
            "Backspace": "\u232b",
            "Enter": "\u21b5",
            "Caps Lock": "Caps",
        }
        label = replacements.get(label, label)
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, label)
