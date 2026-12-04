"""Capture UI snapshots for the KeyMaster documentation (offscreen)."""

from __future__ import annotations

import os
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

TEMP_OUT = Path(tempfile.gettempdir()) / "keymaster-shots"
if TEMP_OUT.exists():
    shutil.rmtree(TEMP_OUT)
TEMP_OUT.mkdir(parents=True)
DOCS_OUT = Path(__file__).resolve().parents[1] / "docs" / "screenshots"
DOCS_OUT.mkdir(parents=True, exist_ok=True)
for old in DOCS_OUT.glob("*.png"):
    old.unlink()
os.environ["KEYMASTER_HOME"] = str(TEMP_OUT / "home")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QFontDatabase, QKeyEvent
from PySide6.QtWidgets import QApplication

from keymaster.app import create_application
from keymaster.library import ResourceLibrary
from keymaster.storage import ProfileStore, Settings
from keymaster.widgets.dialogs import AboutDialog, SettingsDialog
from keymaster.widgets.editor import ResourceEditorDialog
from keymaster.window import MainWindow


def send_char(page, char: str) -> None:
    QApplication.sendEvent(page, QKeyEvent(QEvent.Type.KeyPress, 0, Qt.KeyboardModifier.NoModifier, char))


def send_key(page, key: Qt.Key) -> None:
    QApplication.sendEvent(page, QKeyEvent(QEvent.Type.KeyPress, key, Qt.KeyboardModifier.NoModifier, ""))


def save_shot(widget, name: str) -> None:
    path = TEMP_OUT / f"{name}.png"
    widget.grab().save(str(path))
    shutil.copy2(path, DOCS_OUT / f"{name}.png")


app = create_application([])
for name in ("segoeui.ttf", "segoeuib.ttf", "seguisb.ttf", "consola.ttf", "consolab.ttf"):
    QFontDatabase.addApplicationFont(os.path.join(os.environ["WINDIR"], "Fonts", name))

settings = Settings()
settings.set("required_cpm", 180)
settings.set("required_accuracy", 98.0)
profiles = ProfileStore(settings)
profile = profiles.create("Alex", "advanced")
library = ResourceLibrary()
window = MainWindow(library, profiles, settings)
window.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)
window._geometry_checked = True
window.resize(1220, 664)
window.show()
app.processEvents()
save_shot(window, "01-home")

course = next(c for c in library.courses if c.title.startswith("English (US)"))
lesson = course.lessons[1]
window._start_training(course, lesson)
app.processEvents()
app.processEvents()
line = lesson.lines[0]
for char in line[:18]:
    send_char(window.training, char)
window.training.stats._start -= 7.0
window.training._refresh_stats()
app.processEvents()
save_shot(window, "02-training")

window.training.abort_training()
app.processEvents()

# Finish a lesson to capture the score screen with a realistic speed.
lesson = course.lessons[0]
window._start_training(course, lesson)
app.processEvents()
for index, line in enumerate(lesson.lines):
    for char in line:
        send_char(window.training, char)
    send_key(window.training, Qt.Key.Key_Return)
    app.processEvents()
    if index == 0:
        window.training.stats._start -= 295
save_shot(window, "03-score")

window.stack.setCurrentWidget(window.home)
window.home.refresh(keep_course=True)
app.processEvents()
save_shot(window, "04-home-after")

settings_dialog = SettingsDialog(settings, library, profiles, window)
settings_dialog.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)
settings_dialog.resize(840, 680)
settings_dialog.show()
app.processEvents()
save_shot(settings_dialog, "05-settings")
settings_dialog.reject()
app.processEvents()

editor = ResourceEditorDialog(library, settings, window)
editor.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)
editor.resize(1160, 680)
editor.show()
app.processEvents()
save_shot(editor, "06-editor-course")
editor.tabs.setCurrentIndex(1)
app.processEvents()
save_shot(editor, "07-editor-layout")
editor.reject()
app.processEvents()

about = AboutDialog(window)
about.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)
about.resize(720, 620)
about.show()
app.processEvents()
save_shot(about, "08-about")
about.close()
app.processEvents()

window.close()
app.processEvents()
print("saved to", DOCS_OUT)
