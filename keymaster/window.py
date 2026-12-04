from __future__ import annotations

from PySide6.QtCore import QByteArray, QTimer, Qt
from PySide6.QtGui import QAction, QCloseEvent, QCursor, QGuiApplication, QIcon
from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QMenu,
    QMessageBox,
    QStackedWidget,
)

from . import APP_DISPLAY_NAME
from .icons import make_icon
from .library import ResourceLibrary, ensure_layouts_available
from .model import Course, Lesson
from .paths import ICON_FILE
from .sound import SoundPlayer
from .storage import ProfileStore, SessionResult, Settings, lesson_passed
from .theme import PALETTE
from .widgets.dialogs import AboutDialog, InitialProfileDialog, ProfileDialog, SettingsDialog
from .widgets.editor import ResourceEditorDialog
from .widgets.home import HomePage
from .widgets.score import ScorePage
from .widgets.training import TrainingPage


class MainWindow(QMainWindow):
    def __init__(self, library: ResourceLibrary, profiles: ProfileStore, settings: Settings):
        super().__init__()
        self.library = library
        self.profiles = profiles
        self.settings = settings
        self.sound = SoundPlayer(self)
        self.sound.set_enabled(bool(settings.get("sound_enabled", True)))
        self._active_course: Course | None = None
        self._active_lesson: Lesson | None = None
        self._score_course: Course | None = None
        self._score_lesson: Lesson | None = None

        self.setWindowTitle(APP_DISPLAY_NAME)
        if ICON_FILE.exists():
            self.setWindowIcon(QIcon(str(ICON_FILE)))
        self.setMinimumSize(980, 640)
        self.resize(1220, 820)
        self._geometry_checked = False

        self.stack = QStackedWidget()
        self.setCentralWidget(self.stack)

        self.home = HomePage()
        self.training = TrainingPage()
        self.score = ScorePage()
        self.stack.addWidget(self.home)
        self.stack.addWidget(self.training)
        self.stack.addWidget(self.score)

        self.home.start_requested.connect(self._start_training)
        self.home.manage_profiles_requested.connect(self._manage_profiles)
        self.home.menu_requested.connect(self._show_menu)

        self.training.finished.connect(self._training_finished)
        self.training.aborted.connect(self._go_home)
        self.training.key_typed.connect(self._key_typed)
        self.training.line_advanced.connect(lambda: self.sound.play("down"))

        self.score.home_requested.connect(self._go_home)
        self.score.repeat_requested.connect(self._repeat_lesson)
        self.score.next_requested.connect(self._next_lesson)
        self.score.menu_requested.connect(self._show_menu)

        self._build_menu()
        self._restore_geometry()

        names = {layout.name for layout in self.library.layouts}
        self.settings.ensure_layout(names)
        self.home.bind(self.library, self.profiles, self.settings)

        app = QApplication.instance()
        if app is not None:
            app.applicationStateChanged.connect(self._app_state_changed)

        QTimer.singleShot(0, self._ensure_profile)

    # ------------------------------------------------------------------
    def _restore_geometry(self) -> None:
        geometry = self.settings.get("window_geometry", "")
        restored = False
        if geometry:
            try:
                restored = self.restoreGeometry(QByteArray.fromBase64(str(geometry).encode("ascii")))
            except Exception:
                restored = False
        if not restored:
            self._use_default_geometry()

    def _use_default_geometry(self) -> None:
        """Pick a comfortable initial size that fits the current desktop."""
        screen = QGuiApplication.primaryScreen()
        self.resize(1220, 820)
        if screen is None:
            return
        available = screen.availableGeometry()
        width = max(self.minimumWidth(), min(self.width(), available.width() - 80))
        height = max(self.minimumHeight(), min(self.height(), available.height() - 64))
        self.resize(width, height)
        self.move(
            available.center().x() - width // 2,
            available.center().y() - height // 2,
        )

    def _clamp_to_screen(self) -> None:
        """Keep the restored window fully usable after a resolution change."""
        screen = QGuiApplication.screenAt(self.frameGeometry().center())
        if screen is None:
            screen = QGuiApplication.primaryScreen()
        if screen is None:
            return
        available = screen.availableGeometry()
        frame = self.frameGeometry()
        width = min(self.width(), max(self.minimumWidth(), available.width() - 16))
        height = min(self.height(), max(self.minimumHeight(), available.height() - 48))
        if (width, height) != (self.width(), self.height()):
            self.resize(width, height)
            frame = self.frameGeometry()
        if frame.width() > available.width():
            x = available.left()
        else:
            x = min(max(frame.left(), available.left() + 8), available.left() + available.width() - frame.width() - 8)
        if frame.height() > available.height():
            y = available.top()
        else:
            y = min(max(frame.top(), available.top() + 8), available.top() + available.height() - frame.height() - 8)
        if (x, y) != (frame.left(), frame.top()):
            self.move(x, y)

    def showEvent(self, event) -> None:  # noqa: N802
        super().showEvent(event)
        if not self._geometry_checked:
            self._geometry_checked = True
            self._clamp_to_screen()

    def _save_geometry(self) -> None:
        try:
            self.settings.set("window_geometry", bytes(self.saveGeometry().toBase64()).decode("ascii"))
            self.settings.save()
        except Exception:
            pass

    def _build_menu(self) -> None:
        self.menu = QMenu(self)
        self.home_action = QAction(make_icon("home", 17, PALETTE.text_soft), "Home", self)
        self.home_action.triggered.connect(self._menu_home)
        self.menu.addAction(self.home_action)
        self.menu.addSeparator()

        preferences = QAction(make_icon("settings", 17, PALETTE.text_soft), "Preferences\u2026", self)
        preferences.setShortcut("Ctrl+,")
        preferences.triggered.connect(self._open_settings)
        self.menu.addAction(preferences)

        profiles = QAction(make_icon("users", 17, PALETTE.text_soft), "Manage Profiles\u2026", self)
        profiles.triggered.connect(self._manage_profiles)
        self.menu.addAction(profiles)

        self.menu.addSeparator()
        editor = QAction(make_icon("layout", 17, PALETTE.text_soft), "Course and Keyboard Layout Editor\u2026", self)
        editor.triggered.connect(self._open_editor)
        self.menu.addAction(editor)

        self.menu.addSeparator()
        self.fullscreen_action = QAction("Full Screen", self)
        self.fullscreen_action.setCheckable(True)
        self.fullscreen_action.setShortcut("F11")
        self.fullscreen_action.triggered.connect(self._toggle_fullscreen)
        self.menu.addAction(self.fullscreen_action)

        about = QAction(make_icon("help", 17, PALETTE.text_soft), "About KeyMaster", self)
        about.triggered.connect(self._show_about)
        self.menu.addAction(about)

        self.menu.addSeparator()
        quit_action = QAction(make_icon("exit", 17, PALETTE.text_soft), "Quit", self)
        quit_action.setShortcut("Ctrl+Q")
        quit_action.triggered.connect(self.close)
        self.menu.addAction(quit_action)
        self.menu.aboutToShow.connect(self._sync_menu)

    def _sync_menu(self) -> None:
        current = self.stack.currentWidget()
        self.home_action.setEnabled(current is not self.home)
        self.fullscreen_action.setChecked(self.isFullScreen())

    def _show_menu(self) -> None:
        self._sync_menu()
        position = QCursor.pos()
        self.menu.exec(position)

    # ------------------------------------------------------------------
    def _ensure_profile(self) -> None:
        if self.profiles.current() is not None:
            return
        dialog = InitialProfileDialog(self.profiles, self)
        accepted = dialog.exec()
        if self.profiles.current() is None:
            self.profiles.create("Typist", "beginner")
        self.home.refresh(keep_course=False)

    def _manage_profiles(self) -> None:
        dialog = ProfileDialog(self.profiles, self)
        if dialog.exec():
            self.home.refresh(keep_course=False)
        else:
            self.home.refresh(keep_course=False)

    def _open_settings(self) -> None:
        dialog = SettingsDialog(self.settings, self.library, self.profiles, self)
        if dialog.exec():
            self.sound.set_enabled(bool(self.settings.get("sound_enabled", True)))
            names = {layout.name for layout in self.library.layouts}
            self.settings.ensure_layout(names)
            self.home.refresh(keep_course=True)

    def _open_editor(self) -> None:
        dialog = ResourceEditorDialog(self.library, self.settings, self)
        dialog.exec()
        self.home.refresh(keep_course=True)

    def _show_about(self) -> None:
        AboutDialog(self).exec()

    def _toggle_fullscreen(self, checked: bool) -> None:
        if checked:
            self.showFullScreen()
        else:
            self.showNormal()

    def changeEvent(self, event) -> None:  # noqa: N802
        super().changeEvent(event)
        if event.type() == event.Type.WindowStateChange:
            self.fullscreen_action.setChecked(self.isFullScreen())

    # ------------------------------------------------------------------
    def _start_training(self, course: Course, lesson: Lesson) -> None:
        profile = self.profiles.current()
        if profile is None:
            self._ensure_profile()
            profile = self.profiles.current()
            if profile is None:
                return
        if not lesson.lines:
            QMessageBox.information(
                self,
                "Empty lesson",
                "This lesson does not contain any text. Add some text first.",
            )
            return
        layout = self.library.layout_by_name(course.keyboard_layout)
        if layout is None:
            fallback = ensure_layouts_available(
                self.library, str(self.settings.get("keyboard_layout", "us"))
            )
            layout = self.library.layout_by_name(fallback)
        self.profiles.save_last_course(profile, course)
        self.profiles.save_last_selected(profile, course.id, lesson.id)
        reference = self.profiles.reference_result(profile, course.id, lesson.id)
        self._active_course = course
        self._active_lesson = lesson
        self.training.start_training(course, lesson, layout, self.settings, reference=reference)
        self.stack.setCurrentWidget(self.training)

    def _training_finished(self, result: SessionResult) -> None:
        profile = self.profiles.current()
        course = self._active_course
        lesson = self._active_lesson
        if profile is None or course is None or lesson is None:
            self._go_home()
            return
        reference = self.profiles.reference_result(profile, course.id, lesson.id)
        self.profiles.add_result(profile, result)
        passed = lesson_passed(
            result,
            required_accuracy=float(self.settings.get("required_accuracy", 98.0)),
            required_cpm=int(self.settings.get("required_cpm", 180)),
        )
        index = course.index_of(lesson)
        next_lesson = course.lessons[index + 1] if 0 <= index < len(course.lessons) - 1 else None
        if (
            passed
            and not profile.advanced
            and course.kind != "collection"
            and next_lesson is not None
            and index >= profile.unlocked_index(course)
        ):
            self.profiles.save_last_unlocked(profile, course.id, next_lesson.id)
        self.profiles.save_last_selected(profile, course.id, lesson.id)
        self.sound.play("up")
        self._score_course = course
        self._score_lesson = lesson
        self.score.show_result(
            self.profiles,
            self.settings,
            self.library,
            profile,
            course,
            lesson,
            result,
            reference,
            next_lesson,
        )
        self.stack.setCurrentWidget(self.score)

    def _repeat_lesson(self) -> None:
        if self._score_course and self._score_lesson:
            self._start_training(self._score_course, self._score_lesson)

    def _next_lesson(self) -> None:
        if not self._score_course or not self._score_lesson:
            return
        index = self._score_course.index_of(self._score_lesson)
        if 0 <= index < len(self._score_course.lessons) - 1:
            self._start_training(self._score_course, self._score_course.lessons[index + 1])

    def _go_home(self) -> None:
        self.training.stats.stop()
        self.home.refresh(keep_course=True)
        self.stack.setCurrentWidget(self.home)

    def _menu_home(self) -> None:
        current = self.stack.currentWidget()
        if current is self.training:
            self.training.abort_training()
        else:
            self._go_home()

    # ------------------------------------------------------------------
    def _key_typed(self, has_error: bool) -> None:
        self.sound.play("error" if has_error else "typewriter")

    def _app_state_changed(self, state) -> None:
        if self.stack.currentWidget() is self.training and state != Qt.ApplicationState.ApplicationActive:
            self.training.interrupt_training()

    def closeEvent(self, event: QCloseEvent) -> None:  # noqa: N802
        if (
            self.stack.currentWidget() is self.training
            and not self.training.finished_training
        ):
            answer = QMessageBox.question(
                self,
                "Quit KeyMaster",
                "A training session is in progress. Quit anyway?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if answer != QMessageBox.StandardButton.Yes:
                event.ignore()
                return
            self.training.stats.stop()
        self._save_geometry()
        self.profiles.save()
        event.accept()
