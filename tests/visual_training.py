from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from PySide6.QtCore import QEvent, QTimer, Qt
from PySide6.QtGui import QFontDatabase, QKeyEvent
from PySide6.QtWidgets import QApplication

from ktouch_replica.app import create_application
from ktouch_replica.library import ResourceLibrary
from ktouch_replica.storage import ProfileStore, Settings
from ktouch_replica.window import MainWindow


def send(page, char: str) -> None:
    QApplication.sendEvent(page, QKeyEvent(QEvent.Type.KeyPress, 0, Qt.KeyboardModifier.NoModifier, char))


app = create_application([])
for name in ("segoeui.ttf", "segoeuib.ttf", "seguisb.ttf", "consola.ttf", "consolab.ttf"):
    QFontDatabase.addApplicationFont(os.path.join(os.environ["WINDIR"], "Fonts", name))
settings = Settings()
profiles = ProfileStore(settings)
if profiles.current() is None:
    profiles.create("Tester", "advanced")
library = ResourceLibrary()
window = MainWindow(library, profiles, settings)
window.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)
window.show()
app.processEvents()
course = next(c for c in library.courses if c.title.startswith("English (US)"))
lesson = course.lessons[0]
window._start_training(course, lesson)
app.processEvents()
line = lesson.lines[0]
print("line:", repr(line), flush=True)
for ch in line[:12]:
    send(window.training, ch)
app.processEvents()
window.grab().save(os.path.join(os.environ["TEMP"], "ktouch-training.png"))
window.training._open_menu()
app.processEvents()
window.grab().save(os.path.join(os.environ["TEMP"], "ktouch-pause.png"))
print("captured. stats", window.training.stats.characters_typed, window.training.stats.error_count, flush=True)
window.training.abort_training()
window.close()
QTimer.singleShot(100, app.quit)
app.exec()
