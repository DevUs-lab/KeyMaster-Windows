from __future__ import annotations

from functools import lru_cache

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QIcon,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
)

from .theme import PALETTE


def _path(points: list[tuple[float, float]], close: bool = False) -> QPainterPath:
    path = QPainterPath()
    if not points:
        return path
    path.moveTo(*points[0])
    for point in points[1:]:
        path.lineTo(*point)
    if close:
        path.closeSubpath()
    return path


def _draw(name: str, p: QPainter, color: QColor, size: int) -> None:
    """Draw a crisp 24x24 line icon at the current painter scale."""
    pen = QPen(color, 1.8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
    p.setPen(pen)
    p.setBrush(Qt.BrushStyle.NoBrush)

    if name == "home":
        p.drawPath(_path([(3, 11), (12, 3.5), (21, 11)]))
        p.drawPath(_path([(5.5, 9.5), (5.5, 20.5), (18.5, 20.5), (18.5, 9.5)]))
        p.drawLine(QPointF(10, 20.5), QPointF(10, 14.5))
        p.drawLine(QPointF(10, 14.5), QPointF(14, 14.5))
        p.drawLine(QPointF(14, 14.5), QPointF(14, 20.5))
    elif name == "settings":
        p.drawEllipse(QRectF(9, 9, 6, 6))
        for angle in range(0, 360, 45):
            p.save()
            p.translate(12, 12)
            p.rotate(angle)
            p.drawLine(QPointF(0, -7.8), QPointF(0, -9.8))
            p.restore()
        p.drawEllipse(QRectF(4.2, 4.2, 15.6, 15.6))
    elif name == "sliders":
        for y, x in ((7, 9), (12, 15), (17, 7)):
            p.drawLine(QPointF(3, y), QPointF(21, y))
            p.setBrush(QColor(color))
            p.drawEllipse(QPointF(x, y), 2.2, 2.2)
            p.setBrush(Qt.BrushStyle.NoBrush)
    elif name == "chart":
        p.drawLine(QPointF(3, 20), QPointF(21, 20))
        p.drawLine(QPointF(3, 20), QPointF(3, 4))
        p.drawPath(_path([(6, 16), (10, 12.5), (13, 14.5), (20, 6)]))
    elif name == "stats":
        p.drawLine(QPointF(4, 20), QPointF(20, 20))
        p.drawRect(QRectF(5, 13, 3.2, 5))
        p.drawRect(QRectF(10.4, 8, 3.2, 10))
        p.drawRect(QRectF(15.8, 4, 3.2, 14))
    elif name == "lock":
        if size >= 32:
            p.drawArc(QRectF(7.4, 3.2, 9.2, 11.5), 0, 180 * 16)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(color)
            p.drawRoundedRect(QRectF(4.6, 10.2, 14.8, 10.8), 2.2, 2.2)
            p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Clear)
            p.drawEllipse(QPointF(12, 14.4), 1.5, 1.5)
            p.drawRoundedRect(QRectF(11.25, 14.6, 1.5, 3.2), 0.75, 0.75)
            p.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(pen)
        else:
            p.drawRoundedRect(QRectF(5, 10, 14, 10.5), 2.2, 2.2)
            p.drawArc(QRectF(7.5, 3.5, 9, 10), 0, 180 * 16)
            p.setBrush(color)
            p.drawEllipse(QPointF(12, 15), 1.1, 1.1)
            p.setBrush(Qt.BrushStyle.NoBrush)
    elif name == "unlock":
        p.drawRoundedRect(QRectF(5, 10, 14, 10.5), 2.2, 2.2)
        p.drawArc(QRectF(12, 3.5, 9, 10), 0, 180 * 16)
    elif name == "edit":
        p.drawPath(_path([(4, 20), (5.4, 14.5), (15.5, 4.6), (19.4, 8.5), (9.4, 18.6), (4, 20)], True))
        p.drawLine(QPointF(13.4, 6.7), QPointF(17.3, 10.6))
    elif name == "trash":
        p.drawLine(QPointF(4, 6.5), QPointF(20, 6.5))
        p.drawLine(QPointF(9, 3.5), QPointF(15, 3.5))
        p.drawRoundedRect(QRectF(6, 6.5, 12, 14), 1.5, 1.5)
        p.drawLine(QPointF(10, 10), QPointF(10, 17))
        p.drawLine(QPointF(14, 10), QPointF(14, 17))
    elif name == "plus":
        p.drawLine(QPointF(12, 5), QPointF(12, 19))
        p.drawLine(QPointF(5, 12), QPointF(19, 12))
    elif name == "minus":
        p.drawLine(QPointF(5, 12), QPointF(19, 12))
    elif name == "check":
        p.drawPath(_path([(4.5, 12.5), (9.7, 17.5), (19.5, 6.5)]))
    elif name == "close":
        p.drawLine(QPointF(6, 6), QPointF(18, 18))
        p.drawLine(QPointF(18, 6), QPointF(6, 18))
    elif name == "chevron-down":
        p.drawPath(_path([(6, 9.5), (12, 15.5), (18, 9.5)]))
    elif name == "chevron-up":
        p.drawPath(_path([(6, 14.5), (12, 8.5), (18, 14.5)]))
    elif name == "chevron-right":
        p.drawPath(_path([(9.5, 6), (15.5, 12), (9.5, 18)]))
    elif name == "chevron-left":
        p.drawPath(_path([(14.5, 6), (8.5, 12), (14.5, 18)]))
    elif name == "arrow-left":
        p.drawLine(QPointF(20, 12), QPointF(4, 12))
        p.drawPath(_path([(10, 6), (4, 12), (10, 18)]))
    elif name == "arrow-right":
        p.drawLine(QPointF(4, 12), QPointF(20, 12))
        p.drawPath(_path([(14, 6), (20, 12), (14, 18)]))
    elif name == "next":
        p.drawLine(QPointF(5, 12), QPointF(18, 12))
        p.drawPath(_path([(13, 7), (18, 12), (13, 17)]))
        p.drawLine(QPointF(21, 6), QPointF(21, 18))
    elif name == "refresh":
        p.drawArc(QRectF(4, 4, 16, 16), 35 * 16, 280 * 16)
        p.drawPath(_path([(17.5, 3.2), (18.2, 8.4), (13.1, 8.1)]))
    elif name == "keyboard":
        p.drawRoundedRect(QRectF(2.5, 6, 19, 12), 2.2, 2.2)
        for x in (6, 9, 12, 15, 18):
            p.drawPoint(QPointF(x, 10))
        for x in (6, 9, 12, 15, 18):
            p.drawPoint(QPointF(x, 13))
        p.drawLine(QPointF(7, 16), QPointF(17, 16))
    elif name == "layout":
        p.drawRoundedRect(QRectF(3, 4, 18, 16), 2, 2)
        p.drawLine(QPointF(3, 9), QPointF(21, 9))
        p.drawLine(QPointF(9, 9), QPointF(9, 20))
    elif name == "user":
        p.drawEllipse(QRectF(8.2, 3, 7.6, 7.6))
        p.drawPath(_path([(4, 21), (4.7, 16.2), (8, 14.4), (16, 14.4), (19.3, 16.2), (20, 21)]))
    elif name == "users":
        p.drawEllipse(QRectF(7.5, 4, 6, 6))
        p.drawPath(_path([(4, 19), (4.4, 15.1), (7, 13.6), (14, 13.6), (16.6, 15.1), (17, 19)]))
        p.drawArc(QRectF(14, 5, 6, 6), -90 * 16, 180 * 16)
        p.drawPath(_path([(18, 13.5), (20, 15), (20.5, 19)]))
    elif name == "play":
        p.setBrush(color)
        p.setPen(Qt.PenStyle.NoPen)
        p.drawPath(_path([(8, 5), (19, 12), (8, 19)], True))
    elif name == "pause":
        p.setBrush(color)
        p.setPen(Qt.PenStyle.NoPen)
        p.drawRoundedRect(QRectF(7, 5, 3.2, 14), 1, 1)
        p.drawRoundedRect(QRectF(13.8, 5, 3.2, 14), 1, 1)
    elif name == "info":
        p.drawEllipse(QRectF(3.5, 3.5, 17, 17))
        p.drawLine(QPointF(12, 10.5), QPointF(12, 17))
        p.setBrush(color)
        p.drawEllipse(QPointF(12, 7.3), 1.1, 1.1)
        p.setBrush(Qt.BrushStyle.NoBrush)
    elif name == "help":
        p.drawEllipse(QRectF(3.5, 3.5, 17, 17))
        p.drawArc(QRectF(8.5, 6.5, 7, 7), -30 * 16, 220 * 16)
        p.drawLine(QPointF(12, 12.5), QPointF(12, 14))
        p.setBrush(color)
        p.drawEllipse(QPointF(12, 17.5), 1.05, 1.05)
        p.setBrush(Qt.BrushStyle.NoBrush)
    elif name == "menu":
        for y in (6.5, 12, 17.5):
            p.drawLine(QPointF(4, y), QPointF(20, y))
    elif name == "more":
        p.setBrush(color)
        p.setPen(Qt.PenStyle.NoPen)
        for x in (6, 12, 18):
            p.drawEllipse(QPointF(x, 12), 1.5, 1.5)
    elif name == "search":
        p.drawEllipse(QRectF(4, 4, 12.5, 12.5))
        p.drawLine(QPointF(15, 15), QPointF(20.5, 20.5))
    elif name == "sound":
        p.drawPath(_path([(4, 9), (8, 9), (13, 5), (13, 19), (8, 15), (4, 15)], True))
        p.drawArc(QRectF(10, 8, 8, 8), -55 * 16, 110 * 16)
        p.drawArc(QRectF(10, 4, 12, 16), -50 * 16, 100 * 16)
    elif name == "mute":
        p.drawPath(_path([(4, 9), (8, 9), (13, 5), (13, 19), (8, 15), (4, 15)], True))
        p.drawLine(QPointF(16, 9), QPointF(21, 15))
        p.drawLine(QPointF(21, 9), QPointF(16, 15))
    elif name == "fullscreen":
        for x, y, dx, dy in ((4, 9, 0, 1), (4, 4, 1, 0), (20, 9, 0, 1), (20, 4, -1, 0),
                             (4, 15, 0, -1), (4, 20, 1, 0), (20, 15, 0, -1), (20, 20, -1, 0)):
            p.drawLine(QPointF(x, y), QPointF(x + dx * 4.5, y))
            p.drawLine(QPointF(x, y), QPointF(x, y + dy * 4.5))
    elif name == "download":
        p.drawLine(QPointF(12, 3.5), QPointF(12, 15))
        p.drawPath(_path([(7, 10.5), (12, 15.5), (17, 10.5)]))
        p.drawPath(_path([(4, 17), (4, 20.5), (20, 20.5), (20, 17)]))
    elif name == "upload":
        p.drawLine(QPointF(12, 16), QPointF(12, 4))
        p.drawPath(_path([(7, 9), (12, 4), (17, 9)]))
        p.drawPath(_path([(4, 17), (4, 20.5), (20, 20.5), (20, 17)]))
    elif name == "copy":
        p.drawRoundedRect(QRectF(8, 8, 12, 12), 1.8, 1.8)
        p.drawPath(_path([(5, 16), (4, 16), (4, 4), (16, 4), (16, 5)]))
    elif name == "book":
        p.drawPath(_path([(3, 5), (9, 4), (12, 6), (15, 4), (21, 5), (21, 19), (15, 18), (12, 20), (9, 18), (3, 19)], True))
        p.drawLine(QPointF(12, 6), QPointF(12, 20))
    elif name == "list":
        for y in (6, 12, 18):
            p.setBrush(color)
            p.setPen(Qt.PenStyle.NoPen)
            p.drawEllipse(QPointF(5, y), 1.2, 1.2)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(pen)
            p.drawLine(QPointF(9, y), QPointF(20, y))
    elif name == "eye":
        p.drawPath(_path([(2.5, 12), (5, 8), (9, 5.5), (12, 5), (15, 5.5), (19, 8), (21.5, 12), (19, 16), (15, 18.5), (12, 19), (9, 18.5), (5, 16)], True))
        p.drawEllipse(QRectF(9, 9, 6, 6))
    elif name == "clock":
        p.drawEllipse(QRectF(3.5, 3.5, 17, 17))
        p.drawLine(QPointF(12, 7), QPointF(12, 12))
        p.drawLine(QPointF(12, 12), QPointF(15.5, 14))
    elif name == "target":
        p.drawEllipse(QRectF(3, 3, 18, 18))
        p.drawEllipse(QRectF(7.2, 7.2, 9.6, 9.6))
        p.setBrush(color)
        p.drawEllipse(QPointF(12, 12), 1.5, 1.5)
        p.setBrush(Qt.BrushStyle.NoBrush)
    elif name == "trophy":
        p.drawRoundedRect(QRectF(7, 3, 10, 11), 2, 2)
        p.drawPath(_path([(7, 5), (4, 5), (4, 9), (7.5, 11)]))
        p.drawPath(_path([(17, 5), (20, 5), (20, 9), (16.5, 11)]))
        p.drawLine(QPointF(12, 14), QPointF(12, 18))
        p.drawLine(QPointF(8, 21), QPointF(16, 21))
        p.drawLine(QPointF(9, 18), QPointF(15, 18))
    elif name == "warning":
        p.drawPath(_path([(12, 3), (22, 21), (2, 21)], True))
        p.drawLine(QPointF(12, 9), QPointF(12, 14))
        p.setBrush(color)
        p.drawEllipse(QPointF(12, 17.5), 1.0, 1.0)
        p.setBrush(Qt.BrushStyle.NoBrush)
    elif name == "check-circle":
        p.drawEllipse(QRectF(3, 3, 18, 18))
        p.drawPath(_path([(7.5, 12.2), (10.7, 15.3), (16.7, 8.8)]))
    elif name == "x-circle":
        p.drawEllipse(QRectF(3, 3, 18, 18))
        p.drawLine(QPointF(8.5, 8.5), QPointF(15.5, 15.5))
        p.drawLine(QPointF(15.5, 8.5), QPointF(8.5, 15.5))
    elif name == "exit":
        p.drawPath(_path([(10, 4), (4, 4), (4, 20), (10, 20)]))
        p.drawLine(QPointF(9, 12), QPointF(21, 12))
        p.drawPath(_path([(17, 8), (21, 12), (17, 16)]))
    elif name == "star":
        path = QPainterPath()
        import math

        for i in range(10):
            angle = -math.pi / 2 + i * math.pi / 5
            radius = 9.5 if i % 2 == 0 else 4.2
            point = QPointF(12 + math.cos(angle) * radius, 12 + math.sin(angle) * radius)
            if i == 0:
                path.moveTo(point)
            else:
                path.lineTo(point)
        path.closeSubpath()
        p.drawPath(path)
    elif name == "dot":
        p.setBrush(color)
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(QPointF(12, 12), 3, 3)
    else:
        p.drawEllipse(QRectF(4, 4, 16, 16))


@lru_cache(maxsize=512)
def _pixmap(name: str, size: int, color_name: str, dpr: float) -> QPixmap:
    pixmap = QPixmap(int(size * dpr), int(size * dpr))
    pixmap.setDevicePixelRatio(dpr)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    painter.scale(size / 24.0, size / 24.0)
    _draw(name, painter, QColor(color_name), size)
    painter.end()
    return pixmap


def icon_pixmap(name: str, size: int = 20, color: str = PALETTE.text_soft, dpr: float | None = None) -> QPixmap:
    if dpr is None:
        from PySide6.QtGui import QGuiApplication

        app = QGuiApplication.instance()
        dpr = app.devicePixelRatio() if app else 1.0
    return _pixmap(name, int(size), color, float(dpr))


def make_icon(
    name: str,
    size: int = 20,
    color: str = PALETTE.text_soft,
    disabled_color: str = PALETTE.faint,
) -> QIcon:
    icon = QIcon()
    icon.addPixmap(icon_pixmap(name, size, color), QIcon.Mode.Normal)
    icon.addPixmap(icon_pixmap(name, size, disabled_color), QIcon.Mode.Disabled)
    return icon


def set_button_icon(button, name: str, size: int = 18, color: str = PALETTE.text_soft) -> None:
    button.setIcon(make_icon(name, size, color))
    button.setIconSize(button.iconSize())
