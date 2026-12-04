"""End-to-end functional checks for KeyMaster.

Run with:
    python tests/test_functional.py

The test uses an isolated KEYMASTER_HOME and the offscreen Qt platform,
so it does not touch the real user profile.
"""

from __future__ import annotations

import os
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

TEST_HOME = Path(tempfile.gettempdir()) / "keymaster-functional-test"
if TEST_HOME.exists():
    shutil.rmtree(TEST_HOME)
os.environ["KEYMASTER_HOME"] = str(TEST_HOME)
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import QApplication, QLabel

from keymaster import APP_DISPLAY_NAME, APP_REPOSITORY_URL
from keymaster.app import create_application
from keymaster.library import ResourceLibrary
from keymaster.model import Course, KeyboardLayout, Lesson, new_id
from keymaster.storage import (
    ProfileStore,
    Settings,
    SessionResult,
    lesson_passed,
)
from keymaster.widgets.dialogs import AboutDialog, LessonEditorDialog, SettingsDialog
from keymaster.widgets.editor import ResourceEditorDialog
from keymaster.window import MainWindow


def send_char(page, char: str) -> None:
    QApplication.sendEvent(
        page, QKeyEvent(QEvent.Type.KeyPress, 0, Qt.KeyboardModifier.NoModifier, char)
    )


def send_key(page, key: Qt.Key) -> None:
    QApplication.sendEvent(
        page, QKeyEvent(QEvent.Type.KeyPress, key, Qt.KeyboardModifier.NoModifier, "")
    )


def type_line(page, line: str) -> None:
    for char in line:
        if char in "\r\n":
            continue
        send_char(page, char)


def type_lesson(window: MainWindow, lesson: Lesson) -> None:
    for index, line in enumerate(lesson.lines):
        type_line(window.training, line)
        send_key(window.training, Qt.Key.Key_Return)
        QApplication.processEvents()
        if window.training.finished_training:
            break
    QApplication.processEvents()


def check(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)
    print("  ok -", message)


def main() -> int:
    app = create_application([])
    settings = Settings()
    profiles = ProfileStore(settings)
    profile = profiles.create("Functional Tester", "beginner")
    library = ResourceLibrary()

    print("Resources")
    check(len(library.courses) == 46, "46 bundled courses loaded")
    check(len(library.layouts) == 48, "48 bundled keyboard layouts loaded")
    check(not library.load_errors, "no resource parse errors")
    check(sum(len(c.lessons) for c in library.courses) >= 1200, "more than 1,200 lessons available")

    window = MainWindow(library, profiles, settings)
    window.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)
    window.show()
    app.processEvents()

    course = next(c for c in library.courses if c.title.startswith("English (US)"))
    first, second = course.lessons[0], course.lessons[1]
    check(window.stack.currentWidget() is window.home, "application starts on the home screen")
    check(profile.unlocked_index(course) == 0, "beginner profile starts with one unlocked lesson")

    print("Passing a lesson and unlocking the next one")
    window._start_training(course, first)
    app.processEvents()
    check(window.stack.currentWidget() is window.training, "training screen opens")
    check(window.training.lesson is first, "selected lesson is active")
    type_lesson(window, first)
    check(window.training.finished_training, "typing every line finishes the training")
    check(window.stack.currentWidget() is window.score, "result screen opens after training")
    check(window.score.passed, "clean fast run passes the requirements")
    check(len(profile.results) == 1, "session result was saved")
    check(
        profile.last_unlocked_lesson_id(course.id) == second.id,
        "next lesson was unlocked",
    )
    check(window.score.next_button.isEnabled(), "Next Lesson button is enabled")
    check(window.score.chart_container.layout().count() > 0, "result chart was rendered")

    print("Repeat and Next actions")
    window._repeat_lesson()
    app.processEvents()
    check(window.stack.currentWidget() is window.training, "Repeat Lesson restarts training")
    window.training.abort_training()
    app.processEvents()
    check(window.stack.currentWidget() is window.home, "aborting training returns home")
    window._start_training(course, first)
    app.processEvents()
    window.training.abort_training()
    app.processEvents()
    window._next_lesson()
    app.processEvents()
    check(window.training.lesson is second, "Next Lesson starts the following lesson")
    window.training.abort_training()
    app.processEvents()

    print("Error correction, hints and Backspace")
    window._start_training(course, first)
    app.processEvents()
    reference = first.lines[0]
    wrong = "q" if reference[0] != "q" else "z"
    for _ in range(3):
        send_char(window.training, wrong)
    check(window.training.stats.error_count == 3, "mistakes are counted")
    check(window.training.actual_lines[0].endswith(wrong * 3), "mistakes are appended to the line")
    check(window.training.hint_chip.isVisible(), "Backspace hint appears after repeated mistakes")
    for _ in range(3):
        send_key(window.training, Qt.Key.Key_Backspace)
    check(window.training.actual_lines[0] == "", "Backspace removes typed characters")
    check(not window.training.hint_chip.isVisible(), "hint disappears after correction")
    check(window.training.stats.characters_typed == 0, "erased characters were not counted as correct")
    send_char(window.training, reference[0])
    check(window.training.stats.characters_typed == 1, "typing resumes after correction")
    window.training.abort_training()
    app.processEvents()

    print("Full line with an uncorrected error")
    window._start_training(course, first)
    app.processEvents()
    reference = first.lines[0]
    wrong = "q" if reference[0] != "q" else "z"
    send_char(window.training, wrong)
    type_line(window.training, reference[1:])
    check(
        len(window.training.actual_lines[0]) == len(reference),
        "line can be typed to the end while containing a mistake",
    )
    check(window.training.hint_chip.isVisible(), "Backspace hint is shown at the end of a wrong line")
    check(
        "Backspace" in window.training.hint_chip.text(),
        "hint explains how to recover from the mistake",
    )
    send_key(window.training, Qt.Key.Key_Return)
    check(window.training.line_index == 0, "Return is refused while the line contains a mistake")
    check(window.training.hint_chip.isVisible(), "hint remains visible after Return is refused")
    send_char(window.training, "f")
    check(
        len(window.training.actual_lines[0]) == len(reference),
        "extra keys on a full wrong line do not corrupt the text",
    )
    check(window.training.hint_chip.isVisible(), "hint remains visible when extra keys are ignored")
    send_key(window.training, Qt.Key.Key_Backspace)
    check(window.training.hint_chip.isVisible(), "hint stays until the whole mistake is erased")
    for _ in range(len(reference) - 1):
        send_key(window.training, Qt.Key.Key_Backspace)
    check(window.training.actual_lines[0] == "", "Backspace clears the wrong line")
    check(not window.training.hint_chip.isVisible(), "hint disappears once the line is correct")
    type_line(window.training, reference)
    send_key(window.training, Qt.Key.Key_Return)
    check(window.training.line_index == 1, "corrected line advances normally")
    window.training.abort_training()
    app.processEvents()

    print("Space as the line-advance key")
    settings.set("next_line_with_return", False)
    settings.set("next_line_with_space", True)
    window._start_training(course, first)
    app.processEvents()
    type_line(window.training, first.lines[0])
    send_key(window.training, Qt.Key.Key_Space)
    check(window.training.line_index == 1, "Space advances a completed line")
    check(
        window.training.actual_lines[0] == first.lines[0],
        "advance Space is not added to the lesson text",
    )
    second_line = first.lines[1]
    type_line(window.training, second_line)
    send_key(window.training, Qt.Key.Key_Return)
    check(window.training.line_index == 1, "Return no longer advances when Space is configured")
    send_key(window.training, Qt.Key.Key_Space)
    check(window.training.line_index == 2, "Space still advances the next completed line")
    settings.set("next_line_with_return", True)
    settings.set("next_line_with_space", False)
    window.training.abort_training()
    app.processEvents()

    print("Inactivity pause")
    settings.set("pause_after_seconds", 1)
    window._start_training(course, first)
    app.processEvents()
    check(window.training._inactivity_timer.interval() == 1000, "pause delay comes from settings")
    send_char(window.training, first.lines[0][0])
    window.training._pause_for_inactivity()
    check(not window.training.stats.running, "inactivity stops the training clock")
    check(window.training.banner.isVisible(), "interruption banner is shown")
    send_char(window.training, first.lines[0][1])
    check(window.training.stats.running, "next keystroke resumes the clock")
    check(not window.training.banner.isVisible(), "banner is hidden after resuming")
    window.training.abort_training()
    app.processEvents()
    settings.set("pause_after_seconds", 5)

    print("Responsive practice text")
    area = window.training.typing_area
    original_screen_width = type(area)._screen_width
    try:
        type(area)._screen_width = lambda self: 1366
        area._update_font_sizes()
        check(area._body_font.pointSize() == 25, "practice text scales for a 1366 px screen")
        check(area._title_font.pointSize() == 30, "lesson title scales with the practice text")
        type(area)._screen_width = lambda self: 1920
        area._update_font_sizes()
        check(area._body_font.pointSize() == 34, "practice text grows for a 1920 px screen")
    finally:
        type(area)._screen_width = original_screen_width
        area._update_font_sizes()

    print("Custom lessons")
    custom = Lesson(
        id=new_id(),
        title="Functional custom lesson",
        new_characters="abc",
        text="abc",
    )
    profile.store_custom_lessons("us", [custom])
    profiles.save()
    window.home.refresh(keep_course=False)
    custom_course = window.home._custom_course("us")
    window.home._select_course(custom_course)
    app.processEvents()
    check(len(custom_course.lessons) == 1, "custom lesson appears in the profile collection")
    check(len(window.home._cards) == 1, "custom lesson card is shown")
    window._start_training(custom_course, custom_course.lessons[0])
    app.processEvents()
    send_char(window.training, "a")
    send_char(window.training, "x")
    send_char(window.training, "x")
    send_key(window.training, Qt.Key.Key_Backspace)
    send_key(window.training, Qt.Key.Key_Backspace)
    send_char(window.training, "b")
    send_char(window.training, "c")
    send_key(window.training, Qt.Key.Key_Return)
    app.processEvents()
    check(not window.score.passed, "accuracy failure is reported on the score screen")
    check(not window.score.next_button.isEnabled(), "next lesson is unavailable after a failed run")
    check(window.training.stats.error_count == 2, "error map data was recorded")

    print("Pass/fail helper")
    sample = SessionResult(
        course_id="c", lesson_id="l", characters_typed=990, error_count=10, elapsed_ms=60000
    )
    check(sample.accuracy == 0.99, "accuracy uses typed / (typed + errors)")
    check(lesson_passed(sample, required_accuracy=98.0, required_cpm=900), "pass threshold works")
    check(not lesson_passed(sample, required_accuracy=99.5, required_cpm=900), "accuracy failure detected")
    check(not lesson_passed(sample, required_accuracy=90.0, required_cpm=1200), "speed failure detected")

    print("Settings dialog")
    settings_dialog = SettingsDialog(settings, library, profiles, window)
    settings_dialog.show()
    app.processEvents()
    settings_dialog._apply()
    app.processEvents()
    check(settings.path.exists(), "settings file exists after applying preferences")
    check(settings.get("next_line_with_return") is True, "Return advance preference persisted")

    print("Course editor")
    editor = ResourceEditorDialog(library, settings, window)
    editor.show()
    app.processEvents()
    check(editor.course_list.count() >= 46, "editor lists bundled courses")
    check(editor.key_table.rowCount() > 0, "editor loads keyboard keys")
    editor.reject()
    app.processEvents()

    print("Lesson editor")
    lesson_editor = LessonEditorDialog(custom, library.layout_by_name("us"), window, is_new=False, settings=settings)
    lesson_editor.show()
    app.processEvents()
    check(lesson_editor.lesson().text == "abc", "lesson editor loads the custom lesson")
    lesson_editor.reject()
    app.processEvents()

    print("Custom resource round trip")
    layout = library.layout_by_name("us")
    assert layout is not None
    copy = layout.clone(new_identifier=True)
    copy.name = "functional-test"
    copy.title = "Functional Test Layout"
    path = library.save_layout(copy)
    check(path.exists(), "custom layout was written")
    reloaded = ResourceLibrary()
    check(
        any(l.name == "functional-test" for l in reloaded.layouts),
        "custom layout reloads from disk",
    )
    test_course = Course(
        id=new_id(),
        title="Functional Test Course",
        description="Created by the functional test.",
        keyboard_layout="us",
        lessons=[Lesson(id=new_id(), title="Letters", new_characters="abc", text="abc")],
    )
    course_path = library.save_course(test_course)
    check(course_path.exists(), "custom course was written")
    reloaded = ResourceLibrary()
    loaded_course = reloaded.course_by_id(test_course.id)
    check(loaded_course is not None, "custom course reloads from disk")
    assert loaded_course is not None
    check(loaded_course.lessons[0].text == "abc", "custom course lesson text survived XML round trip")
    library.delete_course(test_course)
    library.delete_layout(copy)
    check(not course_path.exists() and not path.exists(), "custom resources can be deleted")

    print("Branding and About")
    check(window.windowTitle() == APP_DISPLAY_NAME, "window title uses the KeyMaster name")
    check(not window.windowIcon().isNull(), "window icon is loaded")
    about = AboutDialog(window)
    about.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)
    about.show()
    app.processEvents()
    labels = about.findChildren(QLabel)
    text = "\n".join(label.text() for label in labels)
    check(APP_REPOSITORY_URL in text, "About screen contains the GitHub source URL")
    check("Source code on GitHub" in text, "About screen labels the source link")
    link_labels = [label for label in labels if "<a " in label.text()]
    check(
        bool(link_labels) and all(label.openExternalLinks() for label in link_labels),
        "About links open in the external browser",
    )
    about.close()
    app.processEvents()

    print("Persistence")
    profiles.save()
    settings.save()
    fresh_settings = Settings()
    fresh_profiles = ProfileStore(fresh_settings)
    fresh_profile = fresh_profiles.current()
    check(fresh_profile is not None, "profile store reloads")
    assert fresh_profile is not None
    check(fresh_profile.name == "Functional Tester", "profile name persisted")
    check(len(fresh_profile.custom_lessons.get("us", [])) == 1, "custom lessons persisted")
    check(fresh_profile.last_unlocked_lesson_id(course.id) == second.id, "unlock progress persisted")
    check(len(fresh_profile.results) >= 2, "training history persisted")

    window.training.abort_training()
    window.close()
    QApplication.processEvents()
    print("\nAll functional checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
