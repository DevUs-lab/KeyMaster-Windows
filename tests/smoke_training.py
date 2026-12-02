from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from PySide6.QtCore import QEvent, QTimer, Qt
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import QApplication

from ktouch_replica.app import create_application
from ktouch_replica.library import ResourceLibrary
from ktouch_replica.storage import ProfileStore, Settings
from ktouch_replica.window import MainWindow


def send_char(page, char: str) -> None:
    event = QKeyEvent(QEvent.Type.KeyPress, 0, Qt.KeyboardModifier.NoModifier, char)
    QApplication.sendEvent(page, event)


def send_key(page, key: Qt.Key) -> None:
    event = QKeyEvent(QEvent.Type.KeyPress, key, Qt.KeyboardModifier.NoModifier, "")
    QApplication.sendEvent(page, event)


app = create_application([])
settings = Settings()
profiles = ProfileStore(settings)
if profiles.current() is None:
    profiles.create("Tester", "advanced")
library = ResourceLibrary()
window = MainWindow(library, profiles, settings)
window.show()
app.processEvents()

course = library.course_by_id(next(c.id for c in library.courses if c.title.startswith("English (US)")))
lesson = course.lessons[0]
print("training", course.title, "|", lesson.title, "|", len(lesson.lines), "lines")
window._start_training(course, lesson)
app.processEvents()
assert window.stack.currentWidget() is window.training

for line in lesson.lines:
    for char in line:
        send_char(window.training, char)
    send_key(window.training, Qt.Key.Key_Return)
    app.processEvents()

app.processEvents()
print("finished flag", window.training.finished_training)
print("current page", type(window.stack.currentWidget()).__name__)
print("result", window.training.stats.characters_typed, window.training.stats.error_count, window.training.stats.elapsed())
print("score passed", window.score.passed, "| banner:", window.score.banner_title.text())
print("cards", len(window.home._cards))
window.home.refresh(keep_course=True)
app.processEvents()
window.stack.setCurrentWidget(window.home)
app.processEvents()
window.grab().save(os.path.join(os.environ["TEMP"], "ktouch-home.png"))
window.stack.setCurrentWidget(window.score)
app.processEvents()
window.grab().save(os.path.join(os.environ["TEMP"], "ktouch-score.png"))
print("screenshots saved")
QTimer.singleShot(200, app.quit)
app.exec()
