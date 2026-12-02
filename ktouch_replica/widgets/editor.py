from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPlainTextEdit,
    QScrollArea,
    QSpinBox,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
    QDialog,
)

from ..library import ResourceLibrary
from ..model import (
    Course,
    Key,
    KeyChar,
    KeyboardLayout,
    Lesson,
    SpecialKey,
    new_id,
    parse_course_file,
    parse_layout_file,
    safe_filename,
    write_course,
    write_layout,
)
from ..storage import Settings
from ..theme import PALETTE
from ..icons import make_icon
from .common import Button, Heading, MutedLabel, ToolButton, fit_window_to_screen, horizontal_rule, repolish
from .keyboard import KeyboardWidget


class ResourceEditorDialog(QDialog):
    def __init__(
        self,
        library: ResourceLibrary,
        settings: Settings,
        parent: QWidget | None = None,
    ):
        super().__init__(parent)
        self.library = library
        self.settings = settings
        self._course: Course | None = None
        self._lesson: Lesson | None = None
        self._layout: KeyboardLayout | None = None
        self._key: Key | SpecialKey | None = None
        self._loading_course = False
        self._loading_layout = False
        self._loading_key = False

        self.setWindowTitle("Course and Keyboard Layout Editor")
        self.setMinimumSize(1000, 660)
        fit_window_to_screen(self, 1160, 800)

        root = QVBoxLayout(self)
        root.setContentsMargins(18, 14, 18, 12)
        root.setSpacing(10)
        header = QHBoxLayout()
        title = Heading("Course and Keyboard Layout Editor", level=1)
        subtitle = MutedLabel("Create, duplicate and edit courses and keyboard layouts. Built-in resources are read-only.")
        subtitle.setWordWrap(True)
        header_box = QVBoxLayout()
        header_box.setSpacing(1)
        header_box.addWidget(title)
        header_box.addWidget(subtitle)
        header.addLayout(header_box, 1)
        root.addLayout(header)
        root.addWidget(horizontal_rule())

        self.tabs = QTabWidget()
        self.tabs.addTab(self._build_course_tab(), "Courses")
        self.tabs.addTab(self._build_layout_tab(), "Keyboard Layouts")
        root.addWidget(self.tabs, 1)

        bottom = QHBoxLayout()
        hint = MutedLabel("Changes are kept when you close the editor with the button below.")
        hint.setStyleSheet("font-size: 11px;")
        bottom.addWidget(hint)
        bottom.addStretch(1)
        close = Button("Close Editor", role="primary", icon_name="check")
        close.setMinimumWidth(150)
        close.clicked.connect(self._finish)
        bottom.addWidget(close)
        root.addLayout(bottom)

        self._reload_course_list(select_id=None)
        self._reload_layout_list(select_id=None)

    # ==================================================================
    # course tab
    # ==================================================================
    def _build_course_tab(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(12, 12, 12, 12)
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setChildrenCollapsible(False)

        left = QFrame()
        left.setObjectName("Card")
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(10, 10, 10, 10)
        left_layout.setSpacing(6)
        list_title = QLabel("Courses")
        list_title.setStyleSheet("font-weight: 700;")
        self.course_list = QListWidget()
        self.course_list.currentItemChanged.connect(self._course_selected)
        self.course_list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.course_list.setTextElideMode(Qt.TextElideMode.ElideRight)
        self.course_list.setStyleSheet(
            f"QListWidget {{ border: 1px solid {PALETTE.border}; border-radius: 7px; background: white; }}"
            f"QListWidget::item {{ padding: 7px 6px; }}"
            f"QListWidget::item:selected {{ background: {PALETTE.accent_soft}; color: {PALETTE.text}; }}"
        )
        left_layout.addWidget(list_title)
        left_layout.addWidget(self.course_list, 1)
        buttons = QGridLayout()
        buttons.setSpacing(6)
        new_course = Button("New", icon_name="plus")
        new_course.clicked.connect(self._new_course)
        duplicate = Button("Duplicate", icon_name="copy")
        duplicate.clicked.connect(self._duplicate_course)
        import_button = Button("Import\u2026", icon_name="download")
        import_button.clicked.connect(self._import_course)
        export_button = Button("Export\u2026", icon_name="upload")
        export_button.clicked.connect(self._export_course)
        self.delete_course_button = Button("Delete", role="danger", icon_name="trash", icon_color=PALETTE.red)
        self.delete_course_button.clicked.connect(self._delete_course)
        buttons.addWidget(new_course, 0, 0)
        buttons.addWidget(duplicate, 0, 1)
        buttons.addWidget(import_button, 1, 0)
        buttons.addWidget(export_button, 1, 1)
        buttons.addWidget(self.delete_course_button, 2, 0, 1, 2)
        left_layout.addLayout(buttons)
        left.setMinimumWidth(230)
        left.setMaximumWidth(290)
        splitter.addWidget(left)

        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(12, 0, 0, 0)
        right_layout.setSpacing(8)

        self.course_readonly = QFrame()
        self.course_readonly.setObjectName("Banner")
        ro_layout = QHBoxLayout(self.course_readonly)
        ro_layout.setContentsMargins(12, 7, 12, 7)
        ro_icon = QLabel()
        ro_icon.setPixmap(make_icon("lock", 15, PALETTE.amber).pixmap(15, 15))
        self.course_ro_label = QLabel("This course is built in and cannot be edited directly.")
        self.course_ro_label.setStyleSheet(f"color: {PALETTE.amber}; font-size: 11.5px;")
        duplicate_here = Button("Duplicate to Edit", icon_name="copy")
        duplicate_here.clicked.connect(self._duplicate_course)
        ro_layout.addWidget(ro_icon)
        ro_layout.addWidget(self.course_ro_label, 1)
        ro_layout.addWidget(duplicate_here)
        self.course_readonly.hide()
        right_layout.addWidget(self.course_readonly)

        self.course_fields = QWidget()
        fields_layout = QVBoxLayout(self.course_fields)
        fields_layout.setContentsMargins(0, 0, 0, 0)
        fields_layout.setSpacing(8)
        form = QFormLayout()
        form.setSpacing(8)
        self.course_title_edit = QLineEdit()
        self.course_title_edit.textChanged.connect(self._course_title_changed)
        self.course_layout_combo = QComboBox()
        self.course_layout_combo.currentIndexChanged.connect(self._course_layout_changed)
        self.course_description_edit = QPlainTextEdit()
        self.course_description_edit.setFixedHeight(56)
        self.course_description_edit.textChanged.connect(self._course_description_changed)
        form.addRow("Title:", self.course_title_edit)
        form.addRow("Keyboard layout:", self.course_layout_combo)
        form.addRow("Description:", self.course_description_edit)
        fields_layout.addLayout(form)

        lessons_split = QSplitter(Qt.Orientation.Horizontal)
        lessons_split.setChildrenCollapsible(False)
        lessons_left = QWidget()
        lessons_left_layout = QVBoxLayout(lessons_left)
        lessons_left_layout.setContentsMargins(0, 0, 8, 0)
        lessons_left_layout.setSpacing(5)
        lessons_label = QLabel("Lessons")
        lessons_label.setStyleSheet("font-weight: 600;")
        self.lesson_list = QListWidget()
        self.lesson_list.currentItemChanged.connect(self._lesson_selected)
        self.lesson_list.setStyleSheet(
            f"QListWidget {{ border: 1px solid {PALETTE.border}; border-radius: 7px; background: white; }}"
            f"QListWidget::item {{ padding: 6px; }}"
            f"QListWidget::item:selected {{ background: {PALETTE.accent_soft}; color: {PALETTE.text}; }}"
        )
        lesson_buttons = QHBoxLayout()
        add_lesson = ToolButton("plus", tooltip="Add lesson")
        add_lesson.clicked.connect(self._add_lesson)
        remove_lesson = ToolButton("minus", tooltip="Remove lesson")
        remove_lesson.clicked.connect(self._remove_lesson)
        up_lesson = ToolButton("chevron-up", tooltip="Move lesson up")
        up_lesson.clicked.connect(lambda: self._move_lesson(-1))
        down_lesson = ToolButton("chevron-down", tooltip="Move lesson down")
        down_lesson.clicked.connect(lambda: self._move_lesson(1))
        lesson_buttons.addWidget(add_lesson)
        lesson_buttons.addWidget(remove_lesson)
        lesson_buttons.addWidget(up_lesson)
        lesson_buttons.addWidget(down_lesson)
        lesson_buttons.addStretch(1)
        lessons_left_layout.addWidget(lessons_label)
        lessons_left_layout.addWidget(self.lesson_list, 1)
        lessons_left_layout.addLayout(lesson_buttons)
        lessons_split.addWidget(lessons_left)

        lesson_form_widget = QWidget()
        lesson_form = QFormLayout(lesson_form_widget)
        lesson_form.setContentsMargins(8, 0, 0, 0)
        lesson_form.setSpacing(7)
        self.lesson_title_edit = QLineEdit()
        self.lesson_title_edit.textChanged.connect(self._lesson_title_changed)
        self.lesson_chars_edit = QLineEdit()
        self.lesson_chars_edit.textChanged.connect(self._lesson_chars_changed)
        self.lesson_text_edit = QPlainTextEdit()
        lesson_font = QFont("Cascadia Mono", 10)
        lesson_font.setStyleHint(QFont.StyleHint.Monospace)
        self.lesson_text_edit.setFont(lesson_font)
        self.lesson_text_edit.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self.lesson_text_edit.textChanged.connect(self._lesson_text_changed)
        self.lesson_meta = MutedLabel("")
        self.lesson_meta.setStyleSheet("font-size: 11px;")
        lesson_form.addRow("Title:", self.lesson_title_edit)
        lesson_form.addRow("New characters:", self.lesson_chars_edit)
        lesson_form.addRow("Text:", self.lesson_text_edit)
        lesson_form.addRow("", self.lesson_meta)
        lessons_split.addWidget(lesson_form_widget)
        lessons_split.setSizes([210, 540])
        fields_layout.addWidget(lessons_split, 1)

        save_row = QHBoxLayout()
        save_row.addStretch(1)
        self.save_course_button = Button("Save Course", role="primary", icon_name="check")
        self.save_course_button.clicked.connect(self._save_course_clicked)
        save_row.addWidget(self.save_course_button)
        fields_layout.addLayout(save_row)
        right_layout.addWidget(self.course_fields, 1)
        splitter.addWidget(right)
        splitter.setSizes([260, 800])
        layout.addWidget(splitter, 1)
        page.setEnabled(True)
        self._set_course_fields_enabled(False)
        return page

    def _reload_course_list(self, select_id: str | None) -> None:
        courses = self.library.courses
        self.course_list.blockSignals(True)
        self.course_list.clear()
        target = -1
        for index, course in enumerate(courses):
            label = course.title
            item = QListWidgetItem(label)
            item.setIcon(make_icon("book", 15, PALETTE.text_soft if course.source == "built-in" else PALETTE.accent))
            item.setData(Qt.ItemDataRole.UserRole, course.id)
            item.setToolTip(f"{course.title} \u2014 {'built-in' if course.source == 'built-in' else 'custom'}")
            self.course_list.addItem(item)
            if course.id == select_id:
                target = index
        self.course_list.blockSignals(False)
        if target < 0 and courses:
            target = 0
        if target >= 0:
            self.course_list.setCurrentRow(target)
            self._load_course(courses[target])

    def _course_selected(self, current, previous) -> None:
        if current is None:
            self._course = None
            self._set_course_fields_enabled(False)
            return
        course_id = str(current.data(Qt.ItemDataRole.UserRole))
        course = self.library.course_by_id(course_id)
        self._load_course(course)

    def _load_course(self, course: Course | None) -> None:
        self._course = course
        self._lesson = None
        self._loading_course = True
        editable = bool(course and course.source == "user")
        self._set_course_fields_enabled(course is not None)
        self.save_course_button.setEnabled(editable)
        self.delete_course_button.setEnabled(editable)
        self.course_readonly.setVisible(bool(course and not editable))
        self.course_layout_combo.blockSignals(True)
        self.course_layout_combo.clear()
        if course is not None:
            for layout_resource in self.library.layouts:
                self.course_layout_combo.addItem(layout_resource.title, layout_resource.name)
            index = self.course_layout_combo.findData(course.keyboard_layout)
            if index < 0:
                self.course_layout_combo.addItem(f"{course.keyboard_layout} (missing)", course.keyboard_layout)
                index = self.course_layout_combo.count() - 1
            self.course_layout_combo.setCurrentIndex(max(0, index))
            self.course_title_edit.setText(course.title)
            self.course_description_edit.setPlainText(course.description)
            self._reload_lesson_list()
        else:
            self.course_title_edit.clear()
            self.course_description_edit.clear()
            self.lesson_list.clear()
        self.course_layout_combo.blockSignals(False)
        for widget in (
            self.course_title_edit,
            self.course_layout_combo,
            self.course_description_edit,
            self.lesson_list,
            self.lesson_title_edit,
            self.lesson_chars_edit,
            self.lesson_text_edit,
        ):
            widget.setEnabled(editable)
        self._loading_course = False
        if course and course.id:
            for row in range(self.course_list.count()):
                item = self.course_list.item(row)
                if item and str(item.data(Qt.ItemDataRole.UserRole)) == course.id:
                    item.setText(course.title)
                    break

    def _set_course_fields_enabled(self, enabled: bool) -> None:
        self.course_fields.setEnabled(enabled)
        self.save_course_button.setEnabled(enabled)

    def _reload_lesson_list(self) -> None:
        self.lesson_list.blockSignals(True)
        self.lesson_list.clear()
        if self._course is not None:
            for lesson in self._course.lessons:
                item = QListWidgetItem(lesson.title)
                item.setData(Qt.ItemDataRole.UserRole, lesson.id)
                self.lesson_list.addItem(item)
        self.lesson_list.blockSignals(False)
        if self._course and self._course.lessons:
            self.lesson_list.setCurrentRow(0)
            self._select_lesson(self._course.lessons[0])
        else:
            self._select_lesson(None)

    def _lesson_selected(self, current, previous) -> None:
        if self._loading_course or current is None or self._course is None:
            self._select_lesson(None)
            return
        lesson_id = str(current.data(Qt.ItemDataRole.UserRole))
        self._select_lesson(self._course.lesson_by_id(lesson_id))

    def _select_lesson(self, lesson: Lesson | None) -> None:
        self._lesson = lesson
        self._loading_course = True
        editable = bool(self._course and self._course.source == "user")
        for widget in (self.lesson_title_edit, self.lesson_chars_edit, self.lesson_text_edit):
            widget.setEnabled(bool(lesson) and editable)
        if lesson is not None:
            self.lesson_title_edit.setText(lesson.title)
            self.lesson_chars_edit.setText(lesson.new_characters)
            self.lesson_text_edit.setPlainText(lesson.text)
            lines = len(lesson.lines)
            self.lesson_meta.setText(f"{lines} lines \u00b7 {sum(len(l) for l in lesson.lines)} characters")
        else:
            self.lesson_title_edit.clear()
            self.lesson_chars_edit.clear()
            self.lesson_text_edit.clear()
            self.lesson_meta.setText("")
        self._loading_course = False

    # ------------------------------------------------------------------
    def _course_title_changed(self, text: str) -> None:
        if self._loading_course or self._course is None:
            return
        self._course.title = text
        self._update_course_item()

    def _course_description_changed(self) -> None:
        if self._loading_course or self._course is None:
            return
        self._course.description = self.course_description_edit.toPlainText()

    def _course_layout_changed(self) -> None:
        if self._loading_course or self._course is None:
            return
        self._course.keyboard_layout = self.course_layout_combo.currentData()
        self._course.recompute_characters()

    def _lesson_title_changed(self, text: str) -> None:
        if self._loading_course or self._lesson is None or self._course is None:
            return
        self._lesson.title = text
        item = self.lesson_list.currentItem()
        if item is not None:
            item.setText(text)

    def _lesson_chars_changed(self, text: str) -> None:
        if self._loading_course or self._lesson is None:
            return
        self._lesson.new_characters = text
        if self._course is not None:
            self._course.recompute_characters()
        lines = len(self._lesson.lines)
        self.lesson_meta.setText(f"{lines} lines \u00b7 {sum(len(l) for l in self._lesson.lines)} characters")

    def _lesson_text_changed(self) -> None:
        if self._loading_course or self._lesson is None:
            return
        self._lesson.text = self.lesson_text_edit.toPlainText()
        lines = len(self._lesson.lines)
        self.lesson_meta.setText(f"{lines} lines \u00b7 {sum(len(l) for l in self._lesson.lines)} characters")

    def _update_course_item(self) -> None:
        if self._course is None:
            return
        for row in range(self.course_list.count()):
            item = self.course_list.item(row)
            if item and str(item.data(Qt.ItemDataRole.UserRole)) == self._course.id:
                item.setText(self._course.title)
                break

    # ------------------------------------------------------------------
    def _new_course(self) -> None:
        if not self.library.layouts:
            QMessageBox.warning(self, "No layouts", "No keyboard layouts are available.")
            return
        course = Course(
            title="New Course",
            description="",
            keyboard_layout=self.library.layouts[0].name,
            source="user",
            lessons=[Lesson(title="New Lesson", text="")],
        )
        self.library.save_course(course)
        self._reload_course_list(select_id=course.id)
        self.course_title_edit.setFocus()
        self.course_title_edit.selectAll()

    def _duplicate_course(self) -> None:
        if self._course is None:
            return
        copy = self.library.duplicate_course(self._course)
        self._reload_course_list(select_id=copy.id)

    def _import_course(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Import Course", "", "KTouch course (*.xml);;All files (*)")
        if not path:
            return
        try:
            course = self.library.import_course(Path(path))
        except Exception as exc:
            QMessageBox.critical(self, "Import failed", f"Could not import the course:\n{exc}")
            return
        self._reload_course_list(select_id=course.id)

    def _export_course(self) -> None:
        if self._course is None:
            return
        if self._course.source == "user":
            self._save_course(show_message=False)
        name = safe_filename(self._course.title) + ".xml"
        path, _ = QFileDialog.getSaveFileName(self, "Export Course", name, "KTouch course (*.xml)")
        if not path:
            return
        try:
            write_course(self._course, Path(path))
        except Exception as exc:
            QMessageBox.critical(self, "Export failed", f"Could not export the course:\n{exc}")

    def _delete_course(self) -> None:
        if self._course is None or self._course.source != "user":
            return
        answer = QMessageBox.question(
            self,
            "Delete Course",
            f"Delete \u201c{self._course.title}\u201d?\n\nThis cannot be undone.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        self.library.delete_course(self._course)
        self._course = None
        self._reload_course_list(None)

    def _add_lesson(self) -> None:
        if not self._course or self._course.source != "user":
            return
        lesson = Lesson(title="New Lesson", text="")
        self._course.lessons.append(lesson)
        self._course.recompute_characters()
        self._reload_lesson_list()
        for row in range(self.lesson_list.count()):
            item = self.lesson_list.item(row)
            if item and item.data(Qt.ItemDataRole.UserRole) == lesson.id:
                self.lesson_list.setCurrentRow(row)
                break
        self.lesson_title_edit.setFocus()
        self.lesson_title_edit.selectAll()

    def _remove_lesson(self) -> None:
        if not self._course or self._course.source != "user" or self.lesson is None:
            return
        self._course.lessons = [lesson for lesson in self._course.lessons if lesson is not self._lesson]
        self._course.recompute_characters()
        self._reload_lesson_list()

    def _move_lesson(self, delta: int) -> None:
        if not self._course or self._course.source != "user" or self._lesson is None:
            return
        index = self._course.index_of(self._lesson)
        target = index + delta
        if index < 0 or not (0 <= target < len(self._course.lessons)):
            return
        lessons = self._course.lessons
        lessons[index], lessons[target] = lessons[target], lessons[index]
        self._course.recompute_characters()
        self._reload_lesson_list()
        self.lesson_list.setCurrentRow(target)

    def _save_course(self, *, show_message: bool = True) -> bool:
        if self._course is None:
            return True
        title = self.course_title_edit.text().strip()
        if not title:
            QMessageBox.warning(self, "Missing title", "Give the course a title before saving.")
            return False
        if not self.course_layout_combo.currentData():
            QMessageBox.warning(self, "Missing layout", "Select a keyboard layout for the course.")
            return False
        self._course.title = title
        self._course.description = self.course_description_edit.toPlainText()
        self._course.keyboard_layout = self.course_layout_combo.currentData()
        self._course.recompute_characters()
        self.library.save_course(self._course)
        self._update_course_item()
        if show_message:
            QMessageBox.information(self, "Course saved", f"\u201c{self._course.title}\u201d has been saved.")
        return True

    def _save_course_clicked(self) -> None:
        self._save_course()

    # ==================================================================
    # layout tab
    # ==================================================================
    def _build_layout_tab(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(12, 12, 12, 12)
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setChildrenCollapsible(False)

        left = QFrame()
        left.setObjectName("Card")
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(10, 10, 10, 10)
        left_layout.setSpacing(6)
        title = QLabel("Keyboard Layouts")
        title.setStyleSheet("font-weight: 700;")
        self.layout_list = QListWidget()
        self.layout_list.currentItemChanged.connect(self._layout_selected)
        self.layout_list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.layout_list.setTextElideMode(Qt.TextElideMode.ElideRight)
        self.layout_list.setStyleSheet(
            f"QListWidget {{ border: 1px solid {PALETTE.border}; border-radius: 7px; background: white; }}"
            f"QListWidget::item {{ padding: 7px 6px; }}"
            f"QListWidget::item:selected {{ background: {PALETTE.accent_soft}; color: {PALETTE.text}; }}"
        )
        left_layout.addWidget(title)
        left_layout.addWidget(self.layout_list, 1)
        buttons = QGridLayout()
        buttons.setSpacing(6)
        duplicate = Button("Duplicate", icon_name="copy")
        duplicate.clicked.connect(self._duplicate_layout)
        import_button = Button("Import\u2026", icon_name="download")
        import_button.clicked.connect(self._import_layout)
        export_button = Button("Export\u2026", icon_name="upload")
        export_button.clicked.connect(self._export_layout)
        self.delete_layout_button = Button("Delete", role="danger", icon_name="trash", icon_color=PALETTE.red)
        self.delete_layout_button.clicked.connect(self._delete_layout)
        buttons.addWidget(duplicate, 0, 0, 1, 2)
        buttons.addWidget(import_button, 1, 0)
        buttons.addWidget(export_button, 1, 1)
        buttons.addWidget(self.delete_layout_button, 2, 0, 1, 2)
        left_layout.addLayout(buttons)
        left.setMinimumWidth(230)
        left.setMaximumWidth(280)
        splitter.addWidget(left)

        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(12, 0, 0, 0)
        right_layout.setSpacing(5)

        self.layout_readonly = QFrame()
        self.layout_readonly.setObjectName("Banner")
        ro_layout = QHBoxLayout(self.layout_readonly)
        ro_layout.setContentsMargins(12, 5, 12, 5)
        ro_icon = QLabel()
        ro_icon.setPixmap(make_icon("lock", 15, PALETTE.amber).pixmap(15, 15))
        label = QLabel("This keyboard layout is built in and cannot be edited directly.")
        label.setStyleSheet(f"color: {PALETTE.amber}; font-size: 11.5px;")
        duplicate_here = Button("Duplicate to Edit", icon_name="copy")
        duplicate_here.clicked.connect(self._duplicate_layout)
        ro_layout.addWidget(ro_icon)
        ro_layout.addWidget(label, 1)
        ro_layout.addWidget(duplicate_here)
        self.layout_readonly.hide()
        right_layout.addWidget(self.layout_readonly)

        meta_row = QHBoxLayout()
        meta_row.setSpacing(8)
        self.layout_title_edit = QLineEdit()
        self.layout_title_edit.setPlaceholderText("Title")
        self.layout_title_edit.textChanged.connect(self._layout_meta_changed)
        self.layout_name_edit = QLineEdit()
        self.layout_name_edit.setPlaceholderText("Name")
        self.layout_name_edit.setFixedWidth(120)
        self.layout_name_edit.textChanged.connect(self._layout_meta_changed)
        self.layout_width_spin = QSpinBox()
        self.layout_width_spin.setRange(100, 10000)
        self.layout_width_spin.setPrefix("W ")
        self.layout_width_spin.setFixedWidth(92)
        self.layout_width_spin.valueChanged.connect(self._layout_meta_changed)
        self.layout_height_spin = QSpinBox()
        self.layout_height_spin.setRange(100, 10000)
        self.layout_height_spin.setPrefix("H ")
        self.layout_height_spin.setFixedWidth(92)
        self.layout_height_spin.valueChanged.connect(self._layout_meta_changed)
        meta_row.addWidget(QLabel("Title:"))
        meta_row.addWidget(self.layout_title_edit, 1)
        meta_row.addWidget(QLabel("Name:"))
        meta_row.addWidget(self.layout_name_edit)
        meta_row.addWidget(self.layout_width_spin)
        meta_row.addWidget(self.layout_height_spin)
        right_layout.addLayout(meta_row)

        self.layout_preview = KeyboardWidget()
        self.layout_preview.set_preview_mode(True)
        self.layout_preview.setFixedHeight(130)
        if self.settings:
            self.layout_preview.set_colors(
                self.settings.get("finger_colors", []), self.settings.get("finger_opacity", 12.5)
            )
        right_layout.addWidget(self.layout_preview)

        content_split = QSplitter(Qt.Orientation.Horizontal)
        content_split.setChildrenCollapsible(False)
        keys_box = QWidget()
        keys_layout = QVBoxLayout(keys_box)
        keys_layout.setContentsMargins(0, 0, 8, 0)
        keys_layout.setSpacing(5)
        keys_label = QLabel("Keys")
        keys_label.setStyleSheet("font-weight: 600;")
        self.key_table = QTableWidget(0, 8)
        self.key_table.setHorizontalHeaderLabels(["Type", "Label", "Left", "Top", "W", "H", "Finger", "Chars"])
        self.key_table.verticalHeader().setVisible(False)
        self.key_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.key_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.key_table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.key_table.itemSelectionChanged.connect(self._key_selected)
        self.key_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.key_table.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.key_table.setStyleSheet(
            f"QTableWidget {{ border: 1px solid {PALETTE.border}; border-radius: 7px; background: white; }}"
        )
        keys_layout.addWidget(keys_label)
        keys_layout.addWidget(self.key_table, 1)
        key_buttons = QHBoxLayout()
        add_key = ToolButton("plus", tooltip="Add key")
        add_key.clicked.connect(self._add_key)
        remove_key = ToolButton("minus", tooltip="Delete key")
        remove_key.clicked.connect(self._remove_key)
        key_buttons.addWidget(add_key)
        key_buttons.addWidget(remove_key)
        key_buttons.addStretch(1)
        keys_layout.addLayout(key_buttons)
        content_split.addWidget(keys_box)

        editor_box = QGroupBox("Selected Key")
        editor_layout = QVBoxLayout(editor_box)
        editor_layout.setSpacing(7)
        geometry = QGridLayout()
        geometry.setSpacing(6)
        self.key_left = QSpinBox()
        self.key_left.setRange(-10000, 10000)
        self.key_top = QSpinBox()
        self.key_top.setRange(-10000, 10000)
        self.key_width = QSpinBox()
        self.key_width.setRange(1, 10000)
        self.key_height = QSpinBox()
        self.key_height.setRange(1, 10000)
        for spin in (self.key_left, self.key_top, self.key_width, self.key_height):
            spin.valueChanged.connect(self._key_geometry_changed)
        geometry.addWidget(QLabel("Left:"), 0, 0)
        geometry.addWidget(self.key_left, 0, 1)
        geometry.addWidget(QLabel("Top:"), 0, 2)
        geometry.addWidget(self.key_top, 0, 3)
        geometry.addWidget(QLabel("Width:"), 1, 0)
        geometry.addWidget(self.key_width, 1, 1)
        geometry.addWidget(QLabel("Height:"), 1, 2)
        geometry.addWidget(self.key_height, 1, 3)
        editor_layout.addLayout(geometry)

        self.key_normal_box = QWidget()
        normal_layout = QVBoxLayout(self.key_normal_box)
        normal_layout.setContentsMargins(0, 0, 0, 0)
        normal_layout.setSpacing(5)
        finger_row = QHBoxLayout()
        finger_row.addWidget(QLabel("Finger:"))
        self.key_finger = QComboBox()
        for index in range(8):
            self.key_finger.addItem(f"{index}", index)
        self.key_finger.currentIndexChanged.connect(self._key_finger_changed)
        finger_row.addWidget(self.key_finger, 1)
        normal_layout.addLayout(finger_row)
        chars_label = QLabel("Characters")
        chars_label.setStyleSheet("font-weight: 600;")
        normal_layout.addWidget(chars_label)
        self.char_table = QTableWidget(0, 3)
        self.char_table.setHorizontalHeaderLabels(["Position", "Character", "Modifier"])
        self.char_table.verticalHeader().setVisible(False)
        self.char_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.char_table.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.char_table.verticalHeader().setDefaultSectionSize(26)
        self.char_table.setMinimumHeight(90)
        self.char_table.itemChanged.connect(self._char_cell_changed)
        normal_layout.addWidget(self.char_table, 1)
        char_buttons = QHBoxLayout()
        add_char = ToolButton("plus", tooltip="Add character")
        add_char.clicked.connect(self._add_char)
        remove_char = ToolButton("minus", tooltip="Remove character")
        remove_char.clicked.connect(self._remove_char)
        char_buttons.addWidget(add_char)
        char_buttons.addWidget(remove_char)
        char_buttons.addStretch(1)
        normal_layout.addLayout(char_buttons)
        editor_layout.addWidget(self.key_normal_box, 1)

        self.key_special_box = QWidget()
        special_layout = QFormLayout(self.key_special_box)
        special_layout.setContentsMargins(0, 0, 0, 0)
        special_layout.setSpacing(6)
        self.special_type = QComboBox()
        self.special_type.addItems(["other", "shift", "return", "backspace", "space", "tab", "capslock"])
        self.special_type.currentTextChanged.connect(self._special_changed)
        self.special_modifier = QLineEdit()
        self.special_modifier.textChanged.connect(self._special_changed)
        self.special_label = QLineEdit()
        self.special_label.textChanged.connect(self._special_changed)
        special_layout.addRow("Type:", self.special_type)
        special_layout.addRow("Modifier ID:", self.special_modifier)
        special_layout.addRow("Label:", self.special_label)
        editor_layout.addWidget(self.key_special_box)
        editor_layout.setAlignment(self.key_special_box, Qt.AlignmentFlag.AlignTop)
        self.key_special_box.hide()
        content_split.addWidget(editor_box)
        content_split.setSizes([540, 340])
        content_split.setStretchFactor(0, 1)
        content_split.setStretchFactor(1, 0)
        right_layout.addWidget(content_split, 1)

        save_row = QHBoxLayout()
        save_row.addStretch(1)
        self.save_layout_button = Button("Save Layout", role="primary", icon_name="check")
        self.save_layout_button.clicked.connect(self._save_layout_clicked)
        save_row.addWidget(self.save_layout_button)
        right_scroll = QScrollArea()
        right_scroll.setFrameShape(QFrame.Shape.NoFrame)
        right_scroll.setWidgetResizable(True)
        right_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        right_scroll.setWidget(right)
        splitter.addWidget(right_scroll)
        splitter.setSizes([250, 880])
        layout.addWidget(splitter, 1)
        layout.addLayout(save_row)
        self._set_layout_fields_enabled(False)
        return page

    def _reload_layout_list(self, select_id: str | None) -> None:
        layouts = self.library.layouts
        self.layout_list.blockSignals(True)
        self.layout_list.clear()
        target = -1
        for index, layout_resource in enumerate(layouts):
            item = QListWidgetItem(f"{layout_resource.title}  ({layout_resource.name})")
            item.setIcon(make_icon("keyboard", 15, PALETTE.text_soft if layout_resource.source == "built-in" else PALETTE.accent))
            item.setData(Qt.ItemDataRole.UserRole, layout_resource.name)
            self.layout_list.addItem(item)
            if layout_resource.name == select_id:
                target = index
        self.layout_list.blockSignals(False)
        if target < 0 and layouts:
            target = 0
        if target >= 0:
            self.layout_list.setCurrentRow(target)
            self._load_layout(layouts[target])

    def _layout_selected(self, current, previous) -> None:
        if current is None:
            self._layout = None
            self._set_layout_fields_enabled(False)
            return
        name = str(current.data(Qt.ItemDataRole.UserRole))
        layout_resource = self.library.layout_by_name(name)
        self._load_layout(layout_resource)

    def _load_layout(self, layout_resource: KeyboardLayout | None) -> None:
        self._layout = layout_resource
        self._key = None
        self._loading_layout = True
        editable = bool(layout_resource and layout_resource.source == "user")
        self.layout_readonly.setVisible(bool(layout_resource and not editable))
        self._set_layout_fields_enabled(layout_resource is not None)
        self.save_layout_button.setEnabled(editable)
        self.delete_layout_button.setEnabled(editable)
        self.layout_title_edit.setEnabled(editable)
        self.layout_name_edit.setEnabled(editable)
        self.layout_width_spin.setEnabled(editable)
        self.layout_height_spin.setEnabled(editable)
        self.layout_preview.set_layout(layout_resource)
        if layout_resource is not None:
            self.layout_title_edit.setText(layout_resource.title)
            self.layout_name_edit.setText(layout_resource.name)
            self.layout_width_spin.setValue(int(layout_resource.width))
            self.layout_height_spin.setValue(int(layout_resource.height))
            self._reload_key_table()
        else:
            self.layout_title_edit.clear()
            self.layout_name_edit.clear()
            self.key_table.setRowCount(0)
            self._show_key(None)
        self._loading_layout = False

    def _set_layout_fields_enabled(self, enabled: bool) -> None:
        for widget in (
            self.key_table,
            self.char_table,
            self.key_normal_box,
            self.key_special_box,
        ):
            widget.setEnabled(enabled)

    def _reload_key_table(self, select_row: int | None = None) -> None:
        if self._layout is None:
            return
        self._loading_layout = True
        self.key_table.setRowCount(0)
        for key in self._layout.keys:
            row = self.key_table.rowCount()
            self.key_table.insertRow(row)
            if isinstance(key, Key):
                values = ["Key", key.display_label(), str(int(key.left)), str(int(key.top)), str(int(key.width)), str(int(key.height)), str(key.finger_index), " ".join(key.values())]
            else:
                values = ["Special", key.display_label(), str(int(key.left)), str(int(key.top)), str(int(key.width)), str(int(key.height)), "", key.type]
            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.key_table.setItem(row, column, item)
        self._loading_layout = False
        if self._layout.keys:
            row = 0 if select_row is None else max(0, min(select_row, len(self._layout.keys) - 1))
            self.key_table.selectRow(row)
            self._show_key(self._layout.keys[row])

    def _key_selected(self) -> None:
        if self._loading_layout or self._layout is None:
            return
        rows = self.key_table.selectionModel().selectedRows()
        if not rows:
            self._show_key(None)
            return
        index = rows[0].row()
        if 0 <= index < len(self._layout.keys):
            self._show_key(self._layout.keys[index])

    def _show_key(self, key: Key | SpecialKey | None) -> None:
        self._key = key
        self._loading_key = True
        editable = bool(key and self._layout and self._layout.source == "user")
        for spin in (self.key_left, self.key_top, self.key_width, self.key_height):
            spin.setEnabled(editable)
        if key is None:
            self.key_normal_box.hide()
            self.key_special_box.hide()
            self._loading_key = False
            return
        self.key_left.setValue(int(key.left))
        self.key_top.setValue(int(key.top))
        self.key_width.setValue(int(key.width))
        self.key_height.setValue(int(key.height))
        if isinstance(key, Key):
            self.key_normal_box.show()
            self.key_special_box.hide()
            self.key_finger.setCurrentIndex(max(0, min(7, key.finger_index)))
            self.key_finger.setEnabled(editable)
            self.char_table.setEditTriggers(
                QTableWidget.EditTrigger.DoubleClicked
                | QTableWidget.EditTrigger.EditKeyPressed
                if editable
                else QTableWidget.EditTrigger.NoEditTriggers
            )
            self._reload_char_table(key)
        else:
            self.key_normal_box.hide()
            self.key_special_box.show()
            self.special_type.setEnabled(editable)
            self.special_modifier.setEnabled(editable)
            self.special_label.setEnabled(editable)
            index = self.special_type.findText(key.type)
            self.special_type.setCurrentIndex(max(0, index))
            self.special_modifier.setText(key.modifier_id)
            self.special_label.setText(key.label)
        self._loading_key = False

    def _reload_char_table(self, key: Key) -> None:
        self.char_table.blockSignals(True)
        self.char_table.setRowCount(0)
        for info in key.chars:
            row = self.char_table.rowCount()
            self.char_table.insertRow(row)
            for column, value in enumerate((info.position, info.value, info.modifier)):
                item = QTableWidgetItem(value)
                self.char_table.setItem(row, column, item)
        self.char_table.blockSignals(False)

    def _layout_meta_changed(self) -> None:
        if self._loading_layout or self._layout is None:
            return
        self._layout.title = self.layout_title_edit.text()
        self._layout.name = self.layout_name_edit.text().strip() or self._layout.name
        self._layout.width = float(self.layout_width_spin.value())
        self._layout.height = float(self.layout_height_spin.value())
        self.layout_preview.update()

    def _key_geometry_changed(self) -> None:
        if self._loading_key or self._key is None:
            return
        if self._layout is None or self._layout.source != "user":
            return
        self._key.left = float(self.key_left.value())
        self._key.top = float(self.key_top.value())
        self._key.width = float(self.key_width.value())
        self._key.height = float(self.key_height.value())
        row = self.key_table.currentRow()
        if row >= 0:
            for column, value in ((2, str(self.key_left.value())), (3, str(self.key_top.value())), (4, str(self.key_width.value())), (5, str(self.key_height.value()))):
                item = self.key_table.item(row, column)
                if item is not None:
                    item.setText(value)
        self.layout_preview.update()

    def _key_finger_changed(self, index: int) -> None:
        if self._loading_key or not isinstance(self._key, Key):
            return
        if self._layout is None or self._layout.source != "user":
            return
        self._key.finger_index = index
        row = self.key_table.currentRow()
        if row >= 0:
            item = self.key_table.item(row, 6)
            if item is not None:
                item.setText(str(index))
        self.layout_preview.update()

    def _char_cell_changed(self, item: QTableWidgetItem) -> None:
        if self._loading_key or not isinstance(self._key, Key):
            return
        if self._layout is None or self._layout.source != "user":
            return
        row = item.row()
        if not (0 <= row < len(self._key.chars)):
            return
        info = self._key.chars[row]
        if item.column() == 0:
            position = item.text().strip()
            info.position = position or "hidden"
        elif item.column() == 1:
            text = item.text()
            info.value = text[0] if text else ""
        elif item.column() == 2:
            info.modifier = item.text().strip()
        self.layout_preview.update()
        current_row = self.key_table.currentRow()
        if current_row >= 0:
            chars_item = self.key_table.item(current_row, 7)
            if chars_item is not None:
                chars_item.setText(" ".join(self._key.values()))

    def _add_char(self) -> None:
        if not isinstance(self._key, Key) or self._layout is None or self._layout.source != "user":
            return
        self._key.chars.append(KeyChar("", "hidden", ""))
        self._reload_char_table(self._key)
        self.char_table.setCurrentCell(len(self._key.chars) - 1, 1)
        self.char_table.editItem(self.char_table.item(len(self._key.chars) - 1, 1))

    def _remove_char(self) -> None:
        if not isinstance(self._key, Key) or self._layout is None or self._layout.source != "user":
            return
        row = self.char_table.currentRow()
        if 0 <= row < len(self._key.chars):
            del self._key.chars[row]
            self._reload_char_table(self._key)
            self.layout_preview.update()

    def _special_changed(self) -> None:
        if self._loading_key or not isinstance(self._key, SpecialKey):
            return
        if self._layout is None or self._layout.source != "user":
            return
        self._key.type = self.special_type.currentText()
        self._key.modifier_id = self.special_modifier.text().strip()
        self._key.label = self.special_label.text()
        row = self.key_table.currentRow()
        if row >= 0:
            for column, value in ((1, self._key.display_label()), (7, self._key.type)):
                item = self.key_table.item(row, column)
                if item is not None:
                    item.setText(value)
        self.layout_preview.update()

    def _add_key(self) -> None:
        if self._layout is None or self._layout.source != "user":
            return
        self._layout.keys.append(
            Key(left=0, top=0, width=80, height=80, finger_index=0, chars=[KeyChar("x", "hidden", "")])
        )
        self._reload_key_table(select_row=len(self._layout.keys) - 1)
        self.layout_preview.update()

    def _remove_key(self) -> None:
        if self._layout is None or self._layout.source != "user" or self._key is None:
            return
        self._layout.keys = [key for key in self._layout.keys if key is not self._key]
        self._reload_key_table(select_row=0)
        self.layout_preview.update()

    def _duplicate_layout(self) -> None:
        if self._layout is None:
            return
        copy = self.library.duplicate_layout(self._layout)
        self._reload_layout_list(select_id=copy.name)

    def _import_layout(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Import Keyboard Layout", "", "KTouch keyboard layout (*.xml);;All files (*)")
        if not path:
            return
        try:
            layout_resource = self.library.import_layout(Path(path))
        except Exception as exc:
            QMessageBox.critical(self, "Import failed", f"Could not import the keyboard layout:\n{exc}")
            return
        self._reload_layout_list(select_id=layout_resource.name)

    def _export_layout(self) -> None:
        if self._layout is None:
            return
        if self._layout.source == "user":
            self._save_layout(show_message=False)
        path, _ = QFileDialog.getSaveFileName(self, "Export Keyboard Layout", safe_filename(self._layout.name) + ".xml", "KTouch keyboard layout (*.xml)")
        if not path:
            return
        try:
            write_layout(self._layout, Path(path))
        except Exception as exc:
            QMessageBox.critical(self, "Export failed", f"Could not export the keyboard layout:\n{exc}")

    def _delete_layout(self) -> None:
        if self._layout is None or self._layout.source != "user":
            return
        answer = QMessageBox.question(
            self,
            "Delete Keyboard Layout",
            f"Delete \u201c{self._layout.title}\u201d?\n\nCourses using this layout will no longer display the correct on-screen keyboard.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        self.library.delete_layout(self._layout)
        self._layout = None
        self._reload_layout_list(None)

    def _save_layout(self, *, show_message: bool = True) -> bool:
        if self._layout is None:
            return True
        title = self.layout_title_edit.text().strip()
        name = self.layout_name_edit.text().strip()
        if not title:
            QMessageBox.warning(self, "Missing title", "Give the keyboard layout a title before saving.")
            return False
        if not name:
            QMessageBox.warning(self, "Missing name", "Give the keyboard layout a unique name before saving.")
            return False
        for other in self.library.layouts:
            if other is not self._layout and other.name == name:
                QMessageBox.warning(self, "Duplicate name", f"A keyboard layout named \u201c{name}\u201d already exists.")
                return False
        self._layout.title = title
        self._layout.name = name
        self._layout.width = float(self.layout_width_spin.value())
        self._layout.height = float(self.layout_height_spin.value())
        self.library.save_layout(self._layout)
        for row in range(self.layout_list.count()):
            item = self.layout_list.item(row)
            if item and str(item.data(Qt.ItemDataRole.UserRole)) == name:
                item.setText(f"{title}  ({name})")
                break
        if show_message:
            QMessageBox.information(self, "Layout saved", f"\u201c{title}\u201d has been saved.")
        return True

    def _save_layout_clicked(self) -> None:
        self._save_layout()

    # ==================================================================
    def _finish(self) -> None:
        for course in list(self.library.courses):
            if course.source != "user":
                continue
            if not course.title.strip():
                QMessageBox.warning(self, "Missing title", "Every custom course needs a title. Give the course a title before closing.")
                self.tabs.setCurrentIndex(0)
                self._reload_course_list(select_id=course.id)
                return
            if not course.keyboard_layout:
                QMessageBox.warning(self, "Missing layout", "Every custom course needs a keyboard layout.")
                self.tabs.setCurrentIndex(0)
                self._reload_course_list(select_id=course.id)
                return
            self.library.save_course(course)
        for layout_resource in list(self.library.layouts):
            if layout_resource.source != "user":
                continue
            if not layout_resource.title.strip() or not layout_resource.name.strip():
                QMessageBox.warning(
                    self,
                    "Incomplete layout",
                    "Every custom keyboard layout needs a title and a unique name.",
                )
                self.tabs.setCurrentIndex(1)
                self._reload_layout_list(select_id=layout_resource.name)
                return
            if not self._save_layout_for(layout_resource):
                self.tabs.setCurrentIndex(1)
                self._reload_layout_list(select_id=layout_resource.name)
                return
        self.accept()

    def _save_layout_for(self, layout_resource: KeyboardLayout) -> bool:
        for other in self.library.layouts:
            if other is not layout_resource and other.name == layout_resource.name:
                QMessageBox.warning(
                    self,
                    "Duplicate layout name",
                    f"The keyboard layout name \u201c{layout_resource.name}\u201d is used more than once. "
                    "Rename one of the layouts before closing the editor.",
                )
                return False
        self.library.save_layout(layout_resource)
        return True

    def reject(self) -> None:
        # Discard in-memory edits by reloading from disk.
        self.library.reload()
        super().reject()
