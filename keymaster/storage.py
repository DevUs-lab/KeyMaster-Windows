from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from .library import detect_windows_layout, ensure_layouts_available
from .model import DEFAULT_FINGER_COLORS, Course, Lesson, new_id
from .paths import user_data_dir


DEFAULT_SETTINGS: dict[str, Any] = {
    "keyboard_layout": "",
    "last_profile_id": -1,
    "enforce_correction": True,
    "show_keyboard": True,
    "show_statistics": True,
    "next_line_with_return": True,
    "next_line_with_space": False,
    "required_cpm": 180,
    "required_accuracy": 98.0,
    "pause_after_seconds": 5,
    "finger_colors": list(DEFAULT_FINGER_COLORS),
    "finger_opacity": 12.5,
    "sound_enabled": True,
    "show_key_hints": True,
    "theme": "Breeze Light",
    "window_geometry": "",
    "window_state": "",
}


def _atomic_write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as handle:
        json.dump(data, handle, ensure_ascii=False, indent=2)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(tmp, path)


class Settings:
    def __init__(self) -> None:
        self.path = user_data_dir() / "settings.json"
        self.data = dict(DEFAULT_SETTINGS)
        self.load()

    def load(self) -> None:
        try:
            if self.path.exists():
                raw = json.loads(self.path.read_text(encoding="utf-8"))
                if isinstance(raw, dict):
                    self.data.update(raw)
        except Exception:
            pass
        if not self.data.get("keyboard_layout"):
            self.data["keyboard_layout"] = detect_windows_layout()

    def save(self) -> None:
        _atomic_write_json(self.path, self.data)

    def get(self, key: str, default: Any = None) -> Any:
        return self.data.get(key, DEFAULT_SETTINGS.get(key, default))

    def set(self, key: str, value: Any, *, save: bool = False) -> None:
        self.data[key] = value
        if save:
            self.save()

    def ensure_layout(self, available_names: set[str]) -> str:
        current = str(self.get("keyboard_layout", "us"))
        if current in available_names:
            return current
        # Use a lightweight fallback; the caller normally calls the richer
        # helper from library.py with the actual library instance.
        for candidate in ("us", "gb", "de", "fr", "es"):
            if candidate in available_names:
                current = candidate
                break
        else:
            current = sorted(available_names)[0] if available_names else "us"
        self.data["keyboard_layout"] = current
        self.save()
        return current


@dataclass
class SessionResult:
    course_id: str
    lesson_id: str
    lesson_title: str = ""
    date: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))
    characters_typed: int = 0
    error_count: int = 0
    elapsed_ms: int = 0
    error_map: dict[str, int] = field(default_factory=dict)

    @property
    def accuracy(self) -> float:
        total = self.characters_typed + self.error_count
        if total == 0:
            return 1.0 if self.error_count == 0 else 0.0
        return self.characters_typed / total

    @property
    def cpm(self) -> int:
        if self.elapsed_ms <= 0:
            return 0
        return round(self.characters_typed * 60000 / self.elapsed_ms)

    @property
    def date_obj(self) -> datetime:
        try:
            return datetime.fromisoformat(self.date)
        except ValueError:
            return datetime.now()

    def to_dict(self) -> dict[str, Any]:
        return {
            "course_id": self.course_id,
            "lesson_id": self.lesson_id,
            "lesson_title": self.lesson_title,
            "date": self.date,
            "characters_typed": self.characters_typed,
            "error_count": self.error_count,
            "elapsed_ms": self.elapsed_ms,
            "error_map": self.error_map,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "SessionResult":
        return cls(
            course_id=str(data.get("course_id", "")),
            lesson_id=str(data.get("lesson_id", "")),
            lesson_title=str(data.get("lesson_title", "")),
            date=str(data.get("date", datetime.now().isoformat(timespec="seconds"))),
            characters_typed=int(data.get("characters_typed", 0)),
            error_count=int(data.get("error_count", 0)),
            elapsed_ms=int(data.get("elapsed_ms", 0)),
            error_map={str(k): int(v) for k, v in (data.get("error_map") or {}).items()},
        )


@dataclass
class Profile:
    id: int
    name: str
    skill_level: str = "beginner"  # beginner | advanced
    last_used_course_id: str = ""
    created_at: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))
    progress: dict[str, dict[str, str]] = field(default_factory=dict)
    custom_lessons: dict[str, list[dict[str, Any]]] = field(default_factory=dict)
    results: list[SessionResult] = field(default_factory=list)

    @property
    def advanced(self) -> bool:
        return self.skill_level == "advanced"

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "skill_level": self.skill_level,
            "last_used_course_id": self.last_used_course_id,
            "created_at": self.created_at,
            "progress": self.progress,
            "custom_lessons": self.custom_lessons,
            "results": [result.to_dict() for result in self.results],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Profile":
        return cls(
            id=int(data.get("id", -1)),
            name=str(data.get("name", "Typist")),
            skill_level="advanced" if data.get("skill_level") == "advanced" else "beginner",
            last_used_course_id=str(data.get("last_used_course_id", "")),
            created_at=str(data.get("created_at", datetime.now().isoformat(timespec="seconds"))),
            progress=dict(data.get("progress") or {}),
            custom_lessons={
                str(k): list(v) for k, v in (data.get("custom_lessons") or {}).items() if isinstance(v, list)
            },
            results=[SessionResult.from_dict(r) for r in data.get("results") or [] if isinstance(r, dict)],
        )

    # ------------------------------------------------------------------
    def lesson_progress(self, course_id: str) -> dict[str, str]:
        return self.progress.get(course_id, {})

    def last_selected_lesson_id(self, course_id: str) -> str:
        return self.lesson_progress(course_id).get("last_selected", "")

    def last_unlocked_lesson_id(self, course_id: str) -> str:
        return self.lesson_progress(course_id).get("last_unlocked", "")

    def unlocked_index(self, course: Course) -> int:
        if self.advanced or course.kind == "collection":
            return max(0, len(course.lessons) - 1)
        last_id = self.last_unlocked_lesson_id(course.id)
        if last_id:
            for index, lesson in enumerate(course.lessons):
                if lesson.id == last_id:
                    return index
        return 0

    def is_lesson_unlocked(self, course: Course, index: int) -> bool:
        if self.advanced or course.kind == "collection":
            return True
        return 0 <= index <= self.unlocked_index(course)

    def custom_lessons_for(self, layout_name: str) -> list[Lesson]:
        lessons: list[Lesson] = []
        for item in self.custom_lessons.get(layout_name, []):
            if not isinstance(item, dict):
                continue
            lessons.append(
                Lesson(
                    id=str(item.get("id") or new_id()),
                    title=str(item.get("title") or "Custom lesson"),
                    new_characters=str(item.get("new_characters") or ""),
                    text=str(item.get("text") or ""),
                )
            )
        return lessons

    def store_custom_lessons(self, layout_name: str, lessons: list[Lesson]) -> None:
        self.custom_lessons[layout_name] = [
            {
                "id": lesson.id,
                "title": lesson.title,
                "new_characters": lesson.new_characters,
                "text": lesson.text,
            }
            for lesson in lessons
        ]


class ProfileStore:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.path = user_data_dir() / "profiles.json"
        self.profiles: list[Profile] = []
        self.load()

    def load(self) -> None:
        self.profiles = []
        if not self.path.exists():
            return
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            for item in raw.get("profiles", []):
                if isinstance(item, dict):
                    self.profiles.append(Profile.from_dict(item))
        except Exception:
            # Preserve a damaged file instead of silently deleting user data.
            try:
                self.path.replace(self.path.with_suffix(".json.corrupt"))
            except OSError:
                pass

    def save(self) -> None:
        _atomic_write_json(
            self.path,
            {
                "version": 1,
                "profiles": [profile.to_dict() for profile in self.profiles],
            },
        )

    def all(self) -> list[Profile]:
        return list(self.profiles)

    def by_id(self, profile_id: int | None) -> Profile | None:
        for profile in self.profiles:
            if profile.id == profile_id:
                return profile
        return None

    def current(self) -> Profile | None:
        profile = self.by_id(int(self.settings.get("last_profile_id", -1)))
        if profile is None and self.profiles:
            profile = self.profiles[0]
            self.settings.set("last_profile_id", profile.id, save=True)
        return profile

    def select(self, profile: Profile) -> None:
        self.settings.set("last_profile_id", profile.id, save=True)

    def create(self, name: str, skill_level: str) -> Profile:
        name = name.strip() or "Typist"
        skill = "advanced" if skill_level == "advanced" else "beginner"
        next_id = max((profile.id for profile in self.profiles), default=0) + 1
        profile = Profile(id=next_id, name=name, skill_level=skill)
        self.profiles.append(profile)
        self.save()
        self.select(profile)
        return profile

    def update(self, profile: Profile) -> None:
        for index, existing in enumerate(self.profiles):
            if existing.id == profile.id:
                self.profiles[index] = profile
                break
        self.save()

    def delete(self, profile: Profile) -> None:
        self.profiles = [p for p in self.profiles if p.id != profile.id]
        if int(self.settings.get("last_profile_id", -1)) == profile.id:
            self.settings.set("last_profile_id", self.profiles[0].id if self.profiles else -1)
            self.settings.save()
        self.save()

    # ------------------------------------------------------------------
    def save_last_course(self, profile: Profile, course: Course) -> None:
        if profile.last_used_course_id != course.id:
            profile.last_used_course_id = course.id
            self.save()

    def save_last_selected(self, profile: Profile, course_id: str, lesson_id: str) -> None:
        entry = profile.progress.setdefault(course_id, {})
        if entry.get("last_selected") != lesson_id:
            entry["last_selected"] = lesson_id
            self.save()

    def save_last_unlocked(self, profile: Profile, course_id: str, lesson_id: str) -> None:
        entry = profile.progress.setdefault(course_id, {})
        if entry.get("last_unlocked") != lesson_id:
            entry["last_unlocked"] = lesson_id
            self.save()

    def add_result(self, profile: Profile, result: SessionResult) -> None:
        profile.results.append(result)
        self.save()

    def reference_result(self, profile: Profile, course_id: str, lesson_id: str) -> SessionResult | None:
        for result in reversed(profile.results):
            if result.course_id == course_id and result.lesson_id == lesson_id:
                return result
        return None

    def results_for(
        self, profile: Profile, *, course_id: str | None = None, lesson_id: str | None = None
    ) -> list[SessionResult]:
        results = list(profile.results)
        if course_id is not None:
            results = [r for r in results if r.course_id == course_id]
        if lesson_id is not None:
            results = [r for r in results if r.lesson_id == lesson_id]
        results.sort(key=lambda r: r.date_obj)
        return results

    def total_training_time(self, profile: Profile) -> int:
        return sum(result.elapsed_ms for result in profile.results)

    def total_characters(self, profile: Profile) -> int:
        return sum(result.characters_typed for result in profile.results)

    def last_training(self, profile: Profile) -> SessionResult | None:
        if not profile.results:
            return None
        return max(profile.results, key=lambda r: r.date_obj)


def lesson_passed(
    result: SessionResult, *, required_accuracy: float, required_cpm: int
) -> bool:
    """Match KTouch's score screen comparison semantics."""
    accuracy_ok = round(1000 * result.accuracy) >= round(10 * required_accuracy)
    speed_ok = result.cpm >= required_cpm
    return accuracy_ok and speed_ok


def format_duration(ms: int) -> str:
    seconds = max(0, int(ms / 1000))
    hours, remainder = divmod(seconds, 3600)
    minutes, secs = divmod(remainder, 60)
    if hours:
        return f"{hours:d}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"


def format_duration_long(ms: int) -> str:
    seconds = max(0, int(ms / 1000))
    hours, remainder = divmod(seconds, 3600)
    minutes, secs = divmod(remainder, 60)
    parts: list[str] = []
    if hours:
        parts.append(f"{hours} h")
    if minutes or hours:
        parts.append(f"{minutes} min")
    if not hours:
        parts.append(f"{secs} s")
    return " ".join(parts)


def friendly_date(value: str | datetime) -> str:
    if isinstance(value, str):
        try:
            value = datetime.fromisoformat(value)
        except ValueError:
            return value
    now = datetime.now()
    if value.date() == now.date():
        return "Today, " + value.strftime("%H:%M")
    return value.strftime("%d %b %Y, %H:%M")


def relative_time(value: str | datetime) -> str:
    if isinstance(value, str):
        try:
            value = datetime.fromisoformat(value)
        except ValueError:
            return value
    delta = int(time.time() - value.timestamp())
    if delta < 60:
        return "just now"
    if delta < 3600:
        return f"{delta // 60} min ago"
    if delta < 86400:
        return f"{delta // 3600} h ago"
    if delta < 86400 * 7:
        return f"{delta // 86400} d ago"
    return value.strftime("%d %b %Y")
