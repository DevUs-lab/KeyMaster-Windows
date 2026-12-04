from __future__ import annotations

from PySide6.QtCore import QObject, QUrl
from PySide6.QtMultimedia import QSoundEffect

from .paths import SOUNDS_DIR


class SoundPlayer(QObject):
    """Small wrapper around QSoundEffect for the bundled KTouch sounds."""

    def __init__(self, parent: QObject | None = None):
        super().__init__(parent)
        self.enabled = True
        self._effects: dict[str, QSoundEffect] = {}
        for name in ("typewriter", "error", "up", "down"):
            path = SOUNDS_DIR / f"{name}.wav"
            if not path.exists():
                continue
            effect = QSoundEffect(self)
            effect.setSource(QUrl.fromLocalFile(str(path)))
            effect.setVolume(0.22 if name == "typewriter" else 0.3)
            self._effects[name] = effect

    def set_enabled(self, enabled: bool) -> None:
        self.enabled = enabled

    def play(self, name: str) -> None:
        if not self.enabled:
            return
        effect = self._effects.get(name)
        if effect is None:
            return
        try:
            effect.play()
        except Exception:
            # Audio is a nicety; never let a missing device break training.
            pass
