from __future__ import annotations

import os
from pathlib import Path

from PySide6.QtCore import QSize, Qt, QUrl
from PySide6.QtGui import QColor, QDesktopServices, QFont, QPixmap
from PySide6.QtWidgets import (
    QCheckBox,
    QColorDialog,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QRadioButton,
    QScrollArea,
    QSlider,
    QSpinBox,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from .. import (
    APP_DEVELOPER,
    APP_LICENSE,
    APP_PLATFORM,
    APP_PUBLISHER,
    APP_REPOSITORY_URL,
    APP_SUPPORT_EMAIL,
    APP_TAGLINE,
    __version__,
)
from ..library import ResourceLibrary
from ..model import DEFAULT_FINGER_COLORS, FINGER_NAMES, KeyboardLayout, Lesson
from ..paths import LOGO_FILE, user_data_dir
from ..storage import (
    Profile,
    ProfileStore,
    SessionResult,
    Settings,
    format_duration,
    format_duration_long,
    friendly_date,
    relative_time,
)
from ..theme import PALETTE
from ..icons import make_icon
from .charts import chart_view, progress_chart
from .common import Button, Heading, MutedLabel, ToolButton, fit_window_to_screen, horizontal_rule, repolish
from .keyboard import KeyboardWidget


def _dialog_header(title: str, subtitle: str = "", icon_name: str | None = None) -> QVBoxLayout:
    layout = QVBoxLayout()
    layout.setSpacing(3)
    row = QHBoxLayout()
    row.setSpacing(10)
    if icon_name:
        icon = QLabel()
        icon.setPixmap(make_icon(icon_name, 22, PALETTE.accent).pixmap(22, 22))
        row.addWidget(icon, 0, Qt.AlignmentFlag.AlignTop)
    heading = Heading(title, level=1)
    row.addWidget(heading)
    row.addStretch(1)
    layout.addLayout(row)
    if subtitle:
        label = MutedLabel(subtitle)
        label.setWordWrap(True)
        layout.addWidget(label)
    return layout


class InitialProfileDialog(QDialog):
    def __init__(self, store: ProfileStore, parent: QWidget | None = None):
        super().__init__(parent)
        self.store = store
        self.setWindowTitle("Welcome")
        self.setModal(True)
        self.setMinimumWidth(480)
        root = QVBoxLayout(self)
        root.setContentsMargins(30, 26, 30, 22)
        root.setSpacing(14)

        logo = QLabel()
        if LOGO_FILE.exists():
            logo.setPixmap(QPixmap(str(LOGO_FILE)).scaled(72, 72, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        root.addWidget(logo)
        title = Heading("Welcome to KeyMaster", level=1)
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        root.addWidget(title)
        subtitle = MutedLabel(
            f"{APP_TAGLINE}\n\n"
            "Learn touch typing with guided lessons and your own keyboard layout. "
            "Create a profile to keep track of your progress."
        )
        subtitle.setWordWrap(True)
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        root.addWidget(subtitle)

        form = QFormLayout()
        form.setSpacing(10)
        self.name_edit = QLineEdit("Typist")
        self.name_edit.selectAll()
        form.addRow("Name:", self.name_edit)
        self.beginner = QRadioButton("Beginner \u2014 lessons unlock one after another")
        self.advanced = QRadioButton("Advanced \u2014 all lessons are available immediately")
        self.beginner.setChecked(True)
        skill_box = QVBoxLayout()
        skill_box.setSpacing(4)
        skill_box.addWidget(self.beginner)
        skill_box.addWidget(self.advanced)
        skill_widget = QWidget()
        skill_widget.setLayout(skill_box)
        form.addRow("Skill level:", skill_widget)
        root.addLayout(form)

        root.addStretch(1)
        create = Button("Create Profile", role="primary", icon_name="check")
        create.setMinimumHeight(36)
        create.clicked.connect(self._create)
        root.addWidget(create)

    def _create(self) -> None:
        name = self.name_edit.text().strip() or "Typist"
        self.store.create(name, "advanced" if self.advanced.isChecked() else "beginner")
        self.accept()


class ProfileDialog(QDialog):
    def __init__(self, store: ProfileStore, parent: QWidget | None = None):
        super().__init__(parent)
        self.store = store
        self._current: Profile | None = None
        self.setWindowTitle("Manage Profiles")
        self.setMinimumSize(790, 540)
        fit_window_to_screen(self, 860, 580)

        root = QVBoxLayout(self)
        root.setContentsMargins(22, 18, 22, 18)
        root.setSpacing(12)
        root.addLayout(_dialog_header("Manage Profiles", "Each profile keeps its own progress, custom lessons and statistics."))
        root.addWidget(horizontal_rule())

        body = QHBoxLayout()
        body.setSpacing(18)

        left = QVBoxLayout()
        left.setSpacing(8)
        self.list = QListWidget()
        self.list.setMinimumWidth(260)
        self.list.setMaximumWidth(310)
        self.list.currentItemChanged.connect(self._selection_changed)
        self.list.setStyleSheet(
            f"QListWidget {{ border: 1px solid {PALETTE.border}; border-radius: 9px; background: white; padding: 5px; }}"
            f"QListWidget::item {{ padding: 9px 8px; border-radius: 6px; }}"
            f"QListWidget::item:selected {{ background: {PALETTE.accent_soft}; color: {PALETTE.text}; }}"
        )
        new_button = Button("New Profile", icon_name="plus")
        new_button.clicked.connect(self._new_profile)
        left.addWidget(self.list, 1)
        left.addWidget(new_button)
        body.addLayout(left)

        right = QVBoxLayout()
        right.setSpacing(10)
        form = QFormLayout()
        form.setSpacing(10)
        self.name_edit = QLineEdit()
        self.name_edit.editingFinished.connect(self._commit)
        self.skill_combo = QComboBox()
        self.skill_combo.addItem("Beginner", "beginner")
        self.skill_combo.addItem("Advanced", "advanced")
        self.skill_combo.currentIndexChanged.connect(self._skill_changed)
        self.skill_hint = MutedLabel("")
        self.skill_hint.setWordWrap(True)
        self.skill_hint.setStyleSheet("font-size: 11px;")
        form.addRow("Name:", self.name_edit)
        form.addRow("Skill level:", self.skill_combo)
        form.addRow("", self.skill_hint)
        right.addLayout(form)

        self.summary_box = QGroupBox("Statistics")
        summary_layout = QFormLayout(self.summary_box)
        summary_layout.setSpacing(8)
        self.created_label = MutedLabel("")
        self.trained_label = MutedLabel("")
        self.time_label = MutedLabel("")
        self.char_label = MutedLabel("")
        summary_layout.addRow("Profile created:", self.created_label)
        summary_layout.addRow("Sessions:", self.trained_label)
        summary_layout.addRow("Training time:", self.time_label)
        summary_layout.addRow("Characters typed:", self.char_label)
        right.addWidget(self.summary_box)
        right.addStretch(1)

        actions = QHBoxLayout()
        self.delete_button = Button("Delete Profile", role="danger", icon_name="trash", icon_color=PALETTE.red)
        self.delete_button.clicked.connect(self._delete_profile)
        actions.addWidget(self.delete_button)
        actions.addStretch(1)
        right.addLayout(actions)
        body.addLayout(right, 1)
        root.addLayout(body, 1)

        bottom = QHBoxLayout()
        bottom.addStretch(1)
        done = Button("Done", role="primary")
        done.setMinimumWidth(110)
        done.clicked.connect(self._done)
        bottom.addWidget(done)
        root.addLayout(bottom)

        self._reload(select_id=store.current().id if store.current() else None)

    # ------------------------------------------------------------------
    def _reload(self, select_id: int | None = None) -> None:
        profiles = self.store.all()
        self.list.blockSignals(True)
        self.list.clear()
        for profile in profiles:
            item = QListWidgetItem(profile.name)
            item.setIcon(make_icon("user", 16, PALETTE.text_soft))
            item.setData(Qt.ItemDataRole.UserRole, profile.id)
            item.setToolTip(f"{profile.name} \u2014 {'Advanced' if profile.advanced else 'Beginner'}")
            self.list.addItem(item)
        self.list.blockSignals(False)
        if not profiles:
            self._current = None
            return
        target = 0
        for index, profile in enumerate(profiles):
            if profile.id == select_id:
                target = index
                break
        self.list.setCurrentRow(target)
        self._load(profiles[target])

    def _selected_profile(self) -> Profile | None:
        item = self.list.currentItem()
        if item is None:
            return None
        return self.store.by_id(int(item.data(Qt.ItemDataRole.UserRole)))

    def _selection_changed(self, current, previous) -> None:
        if current is None:
            return
        self._commit_previous()
        self._load(self._selected_profile())

    def _commit_previous(self) -> None:
        if self._current is None:
            return
        name = self.name_edit.text().strip()
        if name and name != self._current.name:
            old_id = self._current.id
            self._current.name = name
            self.store.update(self._current)
            for row in range(self.list.count()):
                item = self.list.item(row)
                if item is not None and int(item.data(Qt.ItemDataRole.UserRole)) == old_id:
                    item.setText(name)
                    item.setToolTip(f"{name} \u2014 {'Advanced' if self._current.advanced else 'Beginner'}")
                    break

    def _load(self, profile: Profile | None) -> None:
        self._current = profile
        enabled = profile is not None
        for widget in (self.name_edit, self.skill_combo):
            widget.setEnabled(enabled)
        self.delete_button.setEnabled(enabled and len(self.store.all()) > 1)
        if profile is None:
            self.name_edit.clear()
            self.created_label.setText("")
            self.trained_label.setText("")
            self.time_label.setText("")
            self.char_label.setText("")
            self.skill_hint.setText("")
            return
        self.store.select(profile)
        self.name_edit.setText(profile.name)
        self.skill_combo.blockSignals(True)
        self.skill_combo.setCurrentIndex(1 if profile.advanced else 0)
        self.skill_combo.blockSignals(False)
        self._skill_changed()
        self.created_label.setText(friendly_date(profile.created_at))
        self.trained_label.setText(str(len(profile.results)))
        self.time_label.setText(format_duration_long(self.store.total_training_time(profile)) or "\u2014")
        self.char_label.setText(f"{self.store.total_characters(profile):,}".replace(",", " "))

    def _skill_changed(self) -> None:
        if self._current is None:
            return
        advanced = self.skill_combo.currentData() == "advanced"
        if advanced != self._current.advanced:
            self._current.skill_level = "advanced" if advanced else "beginner"
            self.store.update(self._current)
            item = self.list.currentItem()
            if item is not None:
                item.setToolTip(f"{self._current.name} \u2014 {'Advanced' if advanced else 'Beginner'}")
        self.skill_hint.setText(
            "All lessons and custom lessons are available immediately."
            if advanced
            else "Lessons unlock in order as you pass the quality requirements."
        )

    def _new_profile(self) -> None:
        self._commit_previous()
        number = len(self.store.all()) + 1
        profile = self.store.create(f"Profile {number}", "beginner")
        self._reload(select_id=profile.id)
        self.name_edit.setFocus()
        self.name_edit.selectAll()

    def _delete_profile(self) -> None:
        profile = self._current
        if profile is None:
            return
        if len(self.store.all()) <= 1:
            return
        answer = QMessageBox.question(
            self,
            "Delete Profile",
            f"Delete the profile \u201c{profile.name}\u201d?\n\nAll progress and statistics for this profile will be lost.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        self.store.delete(profile)
        self._current = None
        next_profile = self.store.current()
        self._reload(select_id=next_profile.id if next_profile else None)

    def _done(self) -> None:
        self._commit_previous()
        self.accept()


class LessonEditorDialog(QDialog):
    def __init__(
        self,
        lesson: Lesson,
        layout: KeyboardLayout | None,
        parent: QWidget | None = None,
        *,
        is_new: bool = False,
        settings: Settings | None = None,
    ):
        super().__init__(parent)
        self._lesson = lesson
        self._layout = layout
        self._settings = settings
        self.setWindowTitle("New Custom Lesson" if is_new else "Edit Custom Lesson")
        self.setMinimumSize(820, 660)
        fit_window_to_screen(self, 900, 720)

        root = QVBoxLayout(self)
        root.setContentsMargins(22, 18, 22, 16)
        root.setSpacing(12)
        root.addLayout(
            _dialog_header(
                "New Custom Lesson" if is_new else "Edit Custom Lesson",
                "Custom lessons are private to the current profile and keyboard layout.",
                "book",
            )
        )

        form = QFormLayout()
        form.setSpacing(9)
        self.title_edit = QLineEdit(lesson.title)
        self.characters_edit = QLineEdit(lesson.new_characters)
        self.characters_edit.setPlaceholderText("Characters introduced in this lesson (optional)")
        form.addRow("Title:", self.title_edit)
        form.addRow("New characters:", self.characters_edit)
        root.addLayout(form)

        text_header = QHBoxLayout()
        text_header.addWidget(QLabel("Lesson text:"))
        text_header.addStretch(1)
        self.meta_label = MutedLabel("")
        self.meta_label.setStyleSheet("font-size: 11px;")
        text_header.addWidget(self.meta_label)
        root.addLayout(text_header)

        body = QHBoxLayout()
        body.setSpacing(14)
        self.text_edit = QPlainTextEdit()
        self.text_edit.setPlainText(lesson.text)
        self.text_edit.setPlaceholderText(
            "Type or paste the exercise text here.\nOne line becomes one line on the training sheet."
        )
        font = QFont("Cascadia Mono", 11)
        font.setStyleHint(QFont.StyleHint.Monospace)
        self.text_edit.setFont(font)
        self.text_edit.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self.text_edit.textChanged.connect(self._update_meta)
        body.addWidget(self.text_edit, 1)
        root.addLayout(body, 1)

        self.warning = QLabel("")
        self.warning.setWordWrap(True)
        self.warning.setStyleSheet(f"color: {PALETTE.amber}; font-size: 11px;")
        self.warning.hide()
        root.addWidget(self.warning)

        if layout is not None:
            preview_label = MutedLabel("Keyboard layout preview")
            preview_label.setStyleSheet("font-size: 11px; font-weight: 600;")
            root.addWidget(preview_label)
            self.keyboard = KeyboardWidget()
            self.keyboard.setFixedHeight(150)
            self.keyboard.set_preview_mode(True)
            self.keyboard.set_layout(layout)
            if settings is not None:
                self.keyboard.set_colors(
                    settings.get("finger_colors", []), settings.get("finger_opacity", 12.5)
                )
            root.addWidget(self.keyboard)

        buttons = QHBoxLayout()
        buttons.addStretch(1)
        cancel = Button("Cancel")
        cancel.clicked.connect(self.reject)
        save = Button("Save Lesson", role="primary", icon_name="check")
        save.setMinimumWidth(140)
        save.clicked.connect(self._save)
        buttons.addWidget(cancel)
        buttons.addWidget(save)
        root.addLayout(buttons)

        self._update_meta()
        if is_new:
            self.title_edit.selectAll()
            self.title_edit.setFocus()
        else:
            self.text_edit.setFocus()

    def _update_meta(self) -> None:
        text = self.text_edit.toPlainText()
        lines = [line for line in text.splitlines() if line.strip()]
        characters = sum(len(line.strip()) for line in lines)
        self.meta_label.setText(f"{len(lines)} lines \u00b7 {characters} characters")
        if self._layout is not None:
            allowed = self._layout.all_characters() | {" ", "\t"}
            unsupported = sorted({ch for ch in text if ch not in "\r\n" and ch not in allowed})
            shown = " ".join(ch if ch.isprintable() else "?" for ch in unsupported[:12])
            if unsupported:
                self.warning.setText(
                    f"Some characters are not available on \u201c{self._layout.title}\u201d: {shown}"
                    + (" \u2026" if len(unsupported) > 12 else "")
                )
                self.warning.show()
            else:
                self.warning.hide()

    def _save(self) -> None:
        title = self.title_edit.text().strip()
        text = self.text_edit.toPlainText()
        if not title:
            QMessageBox.warning(self, "Missing title", "Give the lesson a title before saving it.")
            self.title_edit.setFocus()
            return
        if not any(line.strip() for line in text.splitlines()):
            QMessageBox.warning(self, "Empty lesson", "Enter some text for the lesson.")
            self.text_edit.setFocus()
            return
        self._lesson.title = title
        self._lesson.new_characters = self.characters_edit.text()
        self._lesson.text = text
        self.accept()

    def lesson(self) -> Lesson:
        return self._lesson


class LessonStatsDialog(QDialog):
    def __init__(
        self,
        store: ProfileStore,
        profile: Profile,
        course,
        lesson: Lesson,
        parent: QWidget | None = None,
    ):
        super().__init__(parent)
        self.setWindowTitle("Lesson Statistics")
        self.setMinimumSize(760, 600)
        fit_window_to_screen(self, 820, 660)
        results = store.results_for(profile, course_id=course.id, lesson_id=lesson.id)

        root = QVBoxLayout(self)
        root.setContentsMargins(22, 18, 22, 16)
        root.setSpacing(12)
        root.addLayout(_dialog_header(lesson.title, f"{course.title} \u2014 lesson statistics", "stats"))

        summary = QHBoxLayout()
        summary.setSpacing(10)
        def summary_card(title: str, value: str) -> QFrame:
            frame = QFrame()
            frame.setObjectName("Card")
            layout = QVBoxLayout(frame)
            layout.setContentsMargins(14, 10, 14, 10)
            layout.setSpacing(2)
            label = MutedLabel(title)
            label.setStyleSheet("font-size: 11px;")
            val = QLabel(value)
            font = val.font()
            font.setPointSizeF(18)
            font.setWeight(QFont.Weight.DemiBold)
            val.setFont(font)
            layout.addWidget(label)
            layout.addWidget(val)
            return frame

        best_cpm = max((r.cpm for r in results), default=0)
        best_accuracy = max((r.accuracy * 100 for r in results), default=0)
        total_time = sum(r.elapsed_ms for r in results)
        summary.addWidget(summary_card("Attempts", str(len(results))))
        summary.addWidget(summary_card("Best speed", f"{best_cpm} CPM"))
        summary.addWidget(summary_card("Best accuracy", f"{best_accuracy:.1f}%"))
        summary.addWidget(summary_card("Total time", format_duration(total_time)))
        root.addLayout(summary)

        if results:
            view = chart_view(progress_chart(results))
            view.setMinimumHeight(230)
            root.addWidget(view, 1)
        else:
            empty = MutedLabel("No training data for this lesson yet.")
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty.setMinimumHeight(120)
            root.addWidget(empty, 1)

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["Date", "Speed", "Accuracy", "Time", "Errors"])
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionMode(QTableWidget.SelectionMode.NoSelection)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setAlternatingRowColors(True)
        self.table.setStyleSheet("QTableWidget { border: 1px solid #dde3e9; border-radius: 8px; background: white; }")
        for row, result in enumerate(reversed(results)):
            self.table.insertRow(row)
            values = [
                friendly_date(result.date),
                f"{result.cpm} CPM",
                f"{result.accuracy * 100:.1f}%",
                format_duration(result.elapsed_ms),
                str(result.error_count),
            ]
            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                item.setTextAlignment(
                    Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
                    if column == 0
                    else Qt.AlignmentFlag.AlignCenter
                )
                self.table.setItem(row, column, item)
        self.table.setMinimumHeight(160)
        root.addWidget(self.table)

        bottom = QHBoxLayout()
        bottom.addStretch(1)
        close = Button("Close", role="primary")
        close.clicked.connect(self.accept)
        bottom.addWidget(close)
        root.addLayout(bottom)


class SettingsDialog(QDialog):
    def __init__(self, settings: Settings, library: ResourceLibrary, profiles: ProfileStore, parent: QWidget | None = None):
        super().__init__(parent)
        self.settings = settings
        self.library = library
        self.profiles = profiles
        self.setWindowTitle("Preferences")
        self.setMinimumSize(780, 650)
        fit_window_to_screen(self, 840, 700)
        self._colors = list(settings.get("finger_colors", DEFAULT_FINGER_COLORS))
        self._color_buttons: list[QPushButton] = []

        root = QVBoxLayout(self)
        root.setContentsMargins(18, 16, 18, 14)
        root.setSpacing(10)
        root.addLayout(_dialog_header("Configure KeyMaster", "Training, keyboard and colour preferences.", "settings"))

        self.tabs = QTabWidget()
        self.tabs.addTab(self._training_tab(), "Training")
        self.tabs.addTab(self._colors_tab(), "Finger Colors")
        self.tabs.addTab(self._general_tab(), "General")
        root.addWidget(self.tabs, 1)
        self._update_preview()

        bottom = QHBoxLayout()
        bottom.addStretch(1)
        cancel = Button("Cancel")
        cancel.clicked.connect(self.reject)
        ok = Button("Save Settings", role="primary", icon_name="check")
        ok.setMinimumWidth(150)
        ok.clicked.connect(self._apply)
        bottom.addWidget(cancel)
        bottom.addWidget(ok)
        root.addLayout(bottom)

    # ------------------------------------------------------------------
    def _training_tab(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(14, 16, 14, 14)
        layout.setSpacing(12)

        training = QGroupBox("Training")
        training_layout = QVBoxLayout(training)
        training_layout.setSpacing(8)
        self.enforce_check = QCheckBox("Require correction of typing errors")
        self.enforce_check.setChecked(bool(self.settings.get("enforce_correction", True)))
        self.show_keyboard_check = QCheckBox("Show the on-screen keyboard during training")
        self.show_keyboard_check.setChecked(bool(self.settings.get("show_keyboard", True)))
        self.show_stats_check = QCheckBox("Show real-time statistics during training")
        self.show_stats_check.setChecked(bool(self.settings.get("show_statistics", True)))
        training_layout.addWidget(self.enforce_check)
        training_layout.addWidget(self.show_keyboard_check)
        training_layout.addWidget(self.show_stats_check)
        layout.addWidget(training)

        next_line = QGroupBox("Advance to the next line")
        next_line_layout = QVBoxLayout(next_line)
        self.return_radio = QRadioButton("With the Return key")
        self.space_radio = QRadioButton("With the Space key")
        if bool(self.settings.get("next_line_with_space", False)):
            self.space_radio.setChecked(True)
        else:
            self.return_radio.setChecked(True)
        next_line_layout.addWidget(self.return_radio)
        next_line_layout.addWidget(self.space_radio)
        layout.addWidget(next_line)

        quality = QGroupBox("Quality standards for passing a lesson")
        quality_layout = QFormLayout(quality)
        quality_layout.setSpacing(9)
        self.cpm_spin = QSpinBox()
        self.cpm_spin.setRange(0, 360)
        self.cpm_spin.setSingleStep(10)
        self.cpm_spin.setSuffix(" characters / minute")
        self.cpm_spin.setValue(int(self.settings.get("required_cpm", 180)))
        self.accuracy_spin = QDoubleSpinBox()
        self.accuracy_spin.setRange(90.0, 100.0)
        self.accuracy_spin.setDecimals(1)
        self.accuracy_spin.setSingleStep(0.5)
        self.accuracy_spin.setSuffix(" %")
        self.accuracy_spin.setValue(float(self.settings.get("required_accuracy", 98.0)))
        quality_layout.addRow("Required speed:", self.cpm_spin)
        quality_layout.addRow("Required accuracy:", self.accuracy_spin)
        hint = MutedLabel("A lesson is passed only when both requirements are met. "
                          "Passing a lesson unlocks the next one (Beginner profiles).")
        hint.setWordWrap(True)
        quality_layout.addRow("", hint)
        layout.addWidget(quality)
        layout.addStretch(1)
        return page

    def _colors_tab(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(12)

        header = MutedLabel("The keyboard tinting colour used to highlight the keys for each finger.")
        header.setWordWrap(True)
        layout.addWidget(header)

        grid = QGridLayout()
        grid.setHorizontalSpacing(14)
        grid.setVerticalSpacing(7)
        for index, finger_name in enumerate(FINGER_NAMES):
            label = QLabel(finger_name)
            button = QPushButton()
            button.setFixedSize(52, 26)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.clicked.connect(lambda checked=False, i=index: self._pick_color(i))
            self._color_buttons.append(button)
            grid.addWidget(label, index, 0)
            grid.addWidget(button, index, 1)
        self._refresh_color_buttons()
        layout.addLayout(grid)
        reset = Button("Reset to Default Colors")
        reset.clicked.connect(self._reset_colors)
        reset_row = QHBoxLayout()
        reset_row.addWidget(reset)
        reset_row.addStretch(1)
        layout.addLayout(reset_row)

        opacity_row = QHBoxLayout()
        opacity_row.setSpacing(10)
        opacity_label = QLabel("Colour opacity:")
        self.opacity_slider = QSlider(Qt.Orientation.Horizontal)
        self.opacity_slider.setRange(0, 100)
        self.opacity_slider.setValue(int(self.settings.get("finger_opacity", 12.5)))
        self.opacity_value = QLabel(f"{self.opacity_slider.value()}%")
        self.opacity_value.setFixedWidth(40)
        self.opacity_slider.valueChanged.connect(self._opacity_changed)
        opacity_row.addWidget(opacity_label)
        opacity_row.addWidget(self.opacity_slider, 1)
        opacity_row.addWidget(self.opacity_value)
        layout.addLayout(opacity_row)

        layout.addWidget(MutedLabel("Preview"))
        self.color_preview = KeyboardWidget()
        self.color_preview.set_preview_mode(True)
        self.color_preview.setMinimumHeight(150)
        layout.addWidget(self.color_preview, 1)
        layout.addStretch(1)
        return page

    def _general_tab(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(14, 16, 14, 14)
        layout.setSpacing(12)

        general = QGroupBox("Application")
        general_layout = QFormLayout(general)
        general_layout.setSpacing(9)
        self.layout_combo = QComboBox()
        for layout_resource in self.library.layouts:
            suffix = "  (custom)" if layout_resource.source == "user" else ""
            self.layout_combo.addItem(layout_resource.title + suffix, layout_resource.name)
        current = str(self.settings.get("keyboard_layout", "us"))
        index = self.layout_combo.findData(current)
        if index >= 0:
            self.layout_combo.setCurrentIndex(index)
        hint = MutedLabel("The layout used for the course list and for new custom lessons.")
        hint.setWordWrap(True)
        general_layout.addRow("Keyboard layout:", self.layout_combo)
        general_layout.addRow("", hint)

        self.sound_check = QCheckBox("Play typing sounds")
        self.sound_check.setChecked(bool(self.settings.get("sound_enabled", True)))
        general_layout.addRow("", self.sound_check)
        layout.addWidget(general)

        data_group = QGroupBox("Profile Data")
        data_layout = QVBoxLayout(data_group)
        data_layout.setSpacing(8)
        path_label = QLabel(str(user_data_dir()))
        path_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        path_label.setStyleSheet(f"color: {PALETTE.muted}; font-size: 11px;")
        path_label.setWordWrap(True)
        buttons = QHBoxLayout()
        manage = Button("Manage Profiles\u2026", icon_name="users")
        manage.clicked.connect(self._manage_profiles)
        open_folder = Button("Open Data Folder", icon_name="download")
        open_folder.clicked.connect(self._open_data_folder)
        buttons.addWidget(manage)
        buttons.addWidget(open_folder)
        buttons.addStretch(1)
        data_layout.addWidget(path_label)
        data_layout.addLayout(buttons)
        layout.addWidget(data_group)
        layout.addStretch(1)
        return page

    # ------------------------------------------------------------------
    def _refresh_color_buttons(self) -> None:
        for button, color in zip(self._color_buttons, self._colors):
            button.setStyleSheet(
                f"QPushButton {{ background: {color}; border: 1px solid {PALETTE.border_strong}; "
                f"border-radius: 6px; }} QPushButton:hover {{ border: 2px solid {PALETTE.text}; }}"
            )
            button.setToolTip(color)

    def _pick_color(self, index: int) -> None:
        color = QColorDialog.getColor(QColor(self._colors[index]), self, "Select Finger Color")
        if color.isValid():
            self._colors[index] = color.name()
            self._refresh_color_buttons()
            self._update_preview()

    def _reset_colors(self) -> None:
        self._colors = list(DEFAULT_FINGER_COLORS)
        self.opacity_slider.setValue(13)
        self._refresh_color_buttons()
        self._update_preview()

    def _opacity_changed(self, value: int) -> None:
        self.opacity_value.setText(f"{value}%")
        self._update_preview()

    def _update_preview(self) -> None:
        layout = self.library.layout_by_name(self.layout_combo.currentData())
        if layout is not None:
            self.color_preview.set_layout(layout)
            self.color_preview.set_colors(self._colors, self.opacity_slider.value())

    def _manage_profiles(self) -> None:
        dialog = ProfileDialog(self.profiles, self)
        dialog.exec()

    def _open_data_folder(self) -> None:
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(user_data_dir())))

    def _apply(self) -> None:
        s = self.settings
        s.set("enforce_correction", self.enforce_check.isChecked())
        s.set("show_keyboard", self.show_keyboard_check.isChecked())
        s.set("show_statistics", self.show_stats_check.isChecked())
        s.set("next_line_with_return", self.return_radio.isChecked())
        s.set("next_line_with_space", self.space_radio.isChecked())
        s.set("required_cpm", self.cpm_spin.value())
        s.set("required_accuracy", round(self.accuracy_spin.value(), 1))
        s.set("finger_colors", list(self._colors))
        s.set("finger_opacity", float(self.opacity_slider.value()))
        s.set("keyboard_layout", self.layout_combo.currentData())
        s.set("sound_enabled", self.sound_check.isChecked())
        s.save()
        self.accept()


class AboutDialog(QDialog):
    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setWindowTitle("About KeyMaster")
        self.setMinimumWidth(640)
        fit_window_to_screen(self, 720, 650)
        root = QVBoxLayout(self)
        root.setContentsMargins(30, 24, 30, 20)
        root.setSpacing(8)

        logo = QLabel()
        if LOGO_FILE.exists():
            logo.setPixmap(
                QPixmap(str(LOGO_FILE)).scaled(
                    96,
                    96,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
            )
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        root.addWidget(logo)

        title = Heading("KeyMaster", level=1)
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        root.addWidget(title)

        version = MutedLabel(f"Touch Typing Tutor \u2014 version {__version__}")
        version.setAlignment(Qt.AlignmentFlag.AlignCenter)
        root.addWidget(version)

        tagline = QLabel(APP_TAGLINE)
        tagline.setAlignment(Qt.AlignmentFlag.AlignCenter)
        tagline.setStyleSheet(
            f"color: {PALETTE.accent_strong}; font-size: 13px; font-weight: 600;"
        )
        root.addWidget(tagline)
        root.addSpacing(2)
        root.addWidget(horizontal_rule())

        description = QLabel(
            "KeyMaster is an independent Windows touch-typing tutor with guided "
            "lessons, custom courses, an adaptive on-screen keyboard and progress "
            "tracking."
        )
        description.setWordWrap(True)
        description.setAlignment(Qt.AlignmentFlag.AlignCenter)
        root.addWidget(description)

        details = QLabel(
            f"<b>Developer:</b> {APP_DEVELOPER}<br>"
            f"<b>Publisher:</b> {APP_PUBLISHER}<br>"
            f"<b>Platform:</b> {APP_PLATFORM}"
        )
        details.setAlignment(Qt.AlignmentFlag.AlignCenter)
        details.setStyleSheet(f"color: {PALETTE.text_soft}; font-size: 12px;")
        root.addWidget(details)

        links = QLabel(
            f'<a href="mailto:{APP_SUPPORT_EMAIL}" style="color: {PALETTE.accent};">'
            f"{APP_SUPPORT_EMAIL}</a>"
            " &nbsp;&nbsp;|&nbsp;&nbsp; "
            f'<a href="{APP_REPOSITORY_URL}" style="color: {PALETTE.accent};">'
            "Source code on GitHub</a>"
        )
        links.setTextFormat(Qt.TextFormat.RichText)
        links.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextBrowserInteraction
        )
        links.setOpenExternalLinks(True)
        links.setAlignment(Qt.AlignmentFlag.AlignCenter)
        links.setStyleSheet("font-size: 12px;")
        root.addWidget(links)
        root.addSpacing(4)

        credits = QLabel(
            "Based on KTouch, originally developed by Sebastian Gottfried and "
            "KDE contributors. KeyMaster is an independent project and is not "
            "affiliated with or endorsed by KDE.<br><br>"
            f"Licensed under the GNU General Public License, version 2 or later "
            f"({APP_LICENSE}). The complete source code for this version is included "
            "with the installer and available at the repository link above. "
            "KTouch copyright and license notices are preserved."
        )
        credits.setWordWrap(True)
        credits.setAlignment(Qt.AlignmentFlag.AlignCenter)
        credits.setStyleSheet(f"color: {PALETTE.text_soft}; font-size: 11px;")
        root.addWidget(credits)
        root.addStretch(1)

        close = Button("Close", role="primary")
        close.clicked.connect(self.accept)
        row = QHBoxLayout()
        row.addStretch(1)
        row.addWidget(close)
        root.addLayout(row)
