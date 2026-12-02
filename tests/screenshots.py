"""Capture UI snapshots for visual review (offscreen)."""

from __future__ import annotations

import os
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

OUT = Path(tempfile.gettempdir()) / "ktouch-shots"
if OUT.exists():
    shutil.rmtree(OUT)
OUT.mkdir(parents=True)
os.environ["KTOUCH_REPLICA_HOME"] = str(OUT / "home")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QFontDatabase, QKeyEvent
from PySide6.QtWidgets import QApplication

from ktouch_replica.app import create_application
from ktouch_replica.library import ResourceLibrary
from ktouch_replica.storage import ProfileStore, Settings
from ktouch_replica.widgets.dialogs import SettingsDialog
from ktouch_replica.widgets.editor import ResourceEditorDialog
from ktouch_replica.window import MainWindow


def send_char(page, char: str) -> None:
    QApplication.sendEvent(page, QKeyEvent(QEvent.Type.KeyPress, 0, Qt.KeyboardModifier.NoModifier, char))


def send_key(page, key: Qt.Key) -> None:
    QApplication.sendEvent(page, QKeyEvent(QEvent.Type.KeyPress, key, Qt.KeyboardModifier.NoModifier, ""))


app = create_application([])
for name in ("segoeui.ttf", "segoeuib.ttf", "seguisb.ttf", "consola.ttf", "consolab.ttf"):
    QFontDatabase.addApplicationFont(os.path.join(os.environ["WINDIR"], "Fonts", name))

settings = Settings()
settings.set("required_cpm", 180)
settings.set("required_accuracy", 98.0)
profiles = ProfileStore(settings)
profile = profiles.create("Alex", "beginner")
library = ResourceLibrary()
window = MainWindow(library, profiles, settings)
window.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)
window._geometry_checked = True
window.resize(1220, 664)
window.show()
app.processEvents()
window.grab().save(str(OUT / "01-home.png"))

course = next(c for c in library.courses if c.title.startswith("English (US)"))
lesson = course.lessons[1]
window._start_training(course, lesson)
app.processEvents()
app.processEvents()
line = lesson.lines[0]
for char in line[:18]:
    send_char(window.training, char)
app.processEvents()
window.grab().save(str(OUT / "02-training.png"))

window.training.abort_training()
app.processEvents()

# Finish a lesson to capture the score screen.
lesson = course.lessons[0]
window._start_training(course, lesson)
app.processEvents()
for line in lesson.lines:
    for char in line:
        send_char(window.training, char)
    send_key(window.training, Qt.Key.Key_Return)
    app.processEvents()
window.grab().save(str(OUT / "03-score.png"))

window.stack.setCurrentWidget(window.home)
window.home.refresh(keep_course=True)
app.processEvents()
window.grab().save(str(OUT / "04-home-after.png"))

settings_dialog = SettingsDialog(settings, library, profiles, window)
settings_dialog.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)
settings_dialog.resize(840, 680)
settings_dialog.show()
app.processEvents()
settings_dialog.grab().save(str(OUT / "05-settings.png"))
settings_dialog.reject()
app.processEvents()

editor = ResourceEditorDialog(library, settings, window)
editor.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)
editor.resize(1160, 680)
editor.show()
app.processEvents()
editor.grab().save(str(OUT / "06-editor-course.png"))
editor.tabs.setCurrentIndex(1)
app.processEvents()
editor.grab().save(str(OUT / "07-editor-layout.png"))
editor.reject()
app.processEvents()

window.close()
app.processEvents()
print("saved to", OUT)
