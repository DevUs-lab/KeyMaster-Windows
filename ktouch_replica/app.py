from __future__ import annotations

import ctypes
import sys
import traceback
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QIcon
from PySide6.QtWidgets import QApplication, QMessageBox

from . import APP_DISPLAY_NAME, APP_NAME, __version__
from .library import ResourceLibrary
from .paths import ICON_FILE, user_data_dir
from .storage import ProfileStore, Settings
from .theme import application_stylesheet
from .window import MainWindow


def _set_windows_app_id() -> None:
    """Give Windows a stable taskbar identity instead of python.exe."""
    if sys.platform != "win32":
        return
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
            "org.kde.ktouch.replica"
        )
    except Exception:
        pass


def _write_crash_log(message: str) -> Path | None:
    try:
        log_path = user_data_dir() / "ktouch-crash.log"
        with log_path.open("a", encoding="utf-8") as handle:
            handle.write(f"\n===== {datetime.now().isoformat(timespec='seconds')} =====\n")
            handle.write(message)
            handle.write("\n")
        return log_path
    except Exception:
        return None


def _install_exception_hook() -> None:
    def hook(exc_type, exc_value, exc_tb):  # noqa: ANN001
        if issubclass(exc_type, KeyboardInterrupt):
            sys.__excepthook__(exc_type, exc_value, exc_tb)
            return
        message = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
        log_path = _write_crash_log(message)
        try:
            detail = f"\n\nThe details were written to:\n{log_path}" if log_path else ""
            QMessageBox.critical(
                None,
                "KTouch - Unexpected Error",
                "An unexpected error occurred.\n\n"
                f"{exc_type.__name__}: {exc_value}{detail}",
            )
        except Exception:
            sys.__excepthook__(exc_type, exc_value, exc_tb)

    sys.excepthook = hook


def create_application(argv: list[str] | None = None) -> QApplication:
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    app = QApplication(argv if argv is not None else sys.argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationDisplayName(APP_DISPLAY_NAME)
    app.setApplicationVersion(__version__)
    app.setOrganizationName("KTouch Replica")
    app.setOrganizationDomain("kde.org")
    app.setStyle("Fusion")
    app.setFont(QFont("Segoe UI", 10))
    app.setStyleSheet(application_stylesheet())
    if ICON_FILE.exists():
        app.setWindowIcon(QIcon(str(ICON_FILE)))
    return app


def main(argv: list[str] | None = None) -> int:
    _set_windows_app_id()
    app = create_application(argv)
    _install_exception_hook()

    settings = Settings()
    profiles = ProfileStore(settings)
    library = ResourceLibrary()

    if not library.courses or not library.layouts:
        QMessageBox.critical(
            None,
            "KTouch - Missing Resources",
            "No courses or keyboard layouts could be loaded.\n\n"
            "Reinstall KTouch, or make sure the application's assets folder "
            "contains the bundled course and keyboard-layout files.",
        )
        return 1

    window = MainWindow(library, profiles, settings)
    window.show()
    return app.exec()
