from __future__ import annotations

from typing import Iterable

from PySide6.QtCharts import (
    QBarCategoryAxis,
    QBarSeries,
    QBarSet,
    QChart,
    QChartView,
    QLineSeries,
    QValueAxis,
)
from PySide6.QtCore import QMargins, QPointF, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import QSizePolicy

from ..storage import SessionResult
from ..theme import PALETTE

ACCURACY_COLOR = QColor("#f0a336")
CPM_COLOR = QColor("#3aa7d8")
GRID_COLOR = QColor("#e6eaef")
TEXT_COLOR = QColor("#7a8592")


def _style_chart(chart: QChart) -> None:
    chart.setBackgroundVisible(False)
    chart.setPlotAreaBackgroundVisible(False)
    chart.setMargins(QMargins(0, 0, 0, 0))
    chart.legend().setVisible(True)
    chart.legend().setAlignment(Qt.AlignmentFlag.AlignTop)
    chart.legend().setLabelColor(QColor(PALETTE.text_soft))
    font = QFont("Segoe UI", 8.5)
    chart.legend().setFont(font)
    chart.setAnimationOptions(QChart.AnimationOption.SeriesAnimations)


def _style_axis(axis: QValueAxis, title: str, color: QColor) -> None:
    axis.setTitleText(title)
    axis.setTitleBrush(color)
    axis.setLabelsBrush(QColor(PALETTE.muted))
    axis.setGridLineColor(GRID_COLOR)
    axis.setLinePenColor(QColor(PALETTE.border))
    axis.setLabelsFont(QFont("Segoe UI", 8))
    axis.setTitleFont(QFont("Segoe UI", 8))
    axis.setTickCount(5)


def progress_chart(results: list[SessionResult]) -> QChart:
    chart = QChart()
    _style_chart(chart)
    attempts = results[-14:]
    count = len(attempts)
    accuracy = QLineSeries()
    accuracy.setName("Accuracy %")
    accuracy.setPen(QPen(ACCURACY_COLOR, 2.2))
    accuracy.setPointsVisible(True)
    accuracy.setPointLabelsVisible(False)
    if hasattr(accuracy, "setMarkerSize"):
        accuracy.setMarkerSize(7)
    cpm = QLineSeries()
    cpm.setName("Characters per minute")
    cpm.setPen(QPen(CPM_COLOR, 2.4))
    cpm.setPointsVisible(True)
    if hasattr(cpm, "setMarkerSize"):
        cpm.setMarkerSize(7)
    for index, result in enumerate(attempts):
        x = index + 1
        accuracy.append(QPointF(x, result.accuracy * 100.0))
        cpm.append(QPointF(x, result.cpm))
    chart.addSeries(accuracy)
    chart.addSeries(cpm)

    max_cpm = max([r.cpm for r in attempts] + [120])
    cpm_axis = QValueAxis()
    nice_max = max(120, int(((max_cpm * 1.2) + 49) // 50) * 50)
    cpm_axis.setRange(0, nice_max)
    cpm_axis.setLabelFormat("%d")
    _style_axis(cpm_axis, "CPM", CPM_COLOR)
    chart.addAxis(cpm_axis, Qt.AlignmentFlag.AlignRight)
    cpm.attachAxis(cpm_axis)

    max_acc = max([r.accuracy * 100.0 for r in attempts] + [99.0])
    min_acc = min([r.accuracy * 100.0 for r in attempts] + [97.0])
    accuracy_axis = QValueAxis()
    low = max(0.0, min(90.0, min_acc - 2.0))
    accuracy_axis.setRange(low, 100.0)
    accuracy_axis.setLabelFormat("%.0f")
    _style_axis(accuracy_axis, "Accuracy %", ACCURACY_COLOR)
    chart.addAxis(accuracy_axis, Qt.AlignmentFlag.AlignLeft)
    accuracy.attachAxis(accuracy_axis)

    x_axis = QValueAxis()
    if count <= 1:
        x_axis.setRange(0, 2)
        x_axis.setTickCount(3)
    else:
        x_axis.setRange(1, count)
        x_axis.setTickCount(min(count, 8))
    x_axis.setLabelFormat("%d")
    x_axis.setTitleText("Attempts")
    x_axis.setLabelsBrush(QColor(PALETTE.muted))
    x_axis.setGridLineVisible(False)
    x_axis.setLinePenColor(QColor(PALETTE.border))
    x_axis.setTitleBrush(QColor(PALETTE.muted))
    x_axis.setLabelsFont(QFont("Segoe UI", 8))
    x_axis.setTitleFont(QFont("Segoe UI", 8))
    chart.addAxis(x_axis, Qt.AlignmentFlag.AlignBottom)
    accuracy.attachAxis(x_axis)
    cpm.attachAxis(x_axis)
    return chart


def error_chart(error_map: dict[str, int]) -> QChart:
    chart = QChart()
    _style_chart(chart)
    chart.legend().setVisible(False)
    items = sorted(error_map.items(), key=lambda item: item[1], reverse=True)[:14]
    bar_set = QBarSet("Errors")
    bar_set.setColor(QColor(PALETTE.red))
    bar_set.setBorderColor(QColor(PALETTE.red))
    labels: list[str] = []
    for char, count in items:
        bar_set.append(count)
        if char == " ":
            labels.append("\u2423")
        elif char == "\t":
            labels.append("\u21e5")
        elif char == "\n":
            labels.append("\u21b5")
        else:
            labels.append(char)
    series = QBarSeries()
    series.append(bar_set)
    chart.addSeries(series)
    axis_x = QBarCategoryAxis()
    axis_x.append(labels or ["\u2014"])
    axis_x.setLabelsBrush(QColor(PALETTE.text_soft))
    axis_x.setLabelsFont(QFont("Segoe UI", 9))
    axis_x.setGridLineVisible(False)
    chart.addAxis(axis_x, Qt.AlignmentFlag.AlignBottom)
    series.attachAxis(axis_x)
    axis_y = QValueAxis()
    maximum = max(error_map.values(), default=1)
    axis_y.setRange(0, max(1, maximum))
    axis_y.setLabelFormat("%d")
    axis_y.setTickCount(min(maximum + 1, 6))
    _style_axis(axis_y, "Errors", QColor(PALETTE.red))
    chart.addAxis(axis_y, Qt.AlignmentFlag.AlignLeft)
    series.attachAxis(axis_y)
    return chart


def chart_view(chart: QChart) -> QChartView:
    view = QChartView(chart)
    view.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    view.setStyleSheet("background: transparent;")
    view.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
    view.setMinimumHeight(220)
    return view
