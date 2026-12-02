from __future__ import annotations

import ctypes
import shutil
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

from .model import (
    Course,
    KeyboardLayout,
    Lesson,
    new_id,
    parse_course_file,
    parse_layout_file,
    safe_filename,
    write_course,
    write_layout,
)
from .paths import COURSES_DIR, LAYOUTS_DIR, custom_courses_dir, custom_layouts_dir


# Windows language identifiers -> KTouch layout names.  The list covers the
# layouts shipped with KTouch; the preference can always be changed manually.
_WINDOWS_LAYOUT_MAP = {
    0x0401: "ara",
    0x0402: "bg",
    0x0405: "cz",
    0x0406: "dk",
    0x0407: "de",
    0x0408: "gr",
    0x0409: "us",
    0x040A: "es",
    0x040B: "fi",
    0x040C: "fr",
    0x040D: "il",
    0x040E: "hu",
    0x040F: "is",
    0x0410: "it",
    0x0411: "jp",
    0x0412: "kr",
    0x0413: "nl",
    0x0414: "no",
    0x0415: "pl",
    0x0416: "br",
    0x0418: "ro",
    0x0419: "ru",
    0x041A: "hr",
    0x041B: "sk",
    0x041D: "se",
    0x041E: "th",
    0x041F: "tr",
    0x0422: "ua",
    0x0423: "be",
    0x0424: "si",
    0x0426: "lv",
    0x0427: "lt",
    0x0429: "ir",
    0x042A: "vn",
    0x042B: "hy",
    0x042C: "az",
    0x042D: "eu",
    0x042F: "mk",
    0x0436: "af",
    0x0439: "in",
    0x043E: "in(mal_enhanced)",
    0x0807: "ch",
    0x0809: "gb",
    0x080A: "latam",
    0x080C: "be",
    0x0816: "br",
    0x0C09: "us",
    0x1009: "us",
    0x1409: "us",
    0x1809: "us",
    0x0C0A: "es",
    0x100C: "fr",
    0x180C: "fr",
}


def detect_windows_layout() -> str:
    """Return the KTouch layout name closest to the active Windows layout."""
    if sys.platform != "win32":
        return "us"
    try:
        hkl = ctypes.windll.user32.GetKeyboardLayout(0)
        lang_id = int(hkl) & 0xFFFF
        return _WINDOWS_LAYOUT_MAP.get(lang_id, "us")
    except Exception:
        return "us"


class ResourceLibrary:
    """Loads built-in and user KTouch courses/layouts."""

    def __init__(self) -> None:
        self.courses: list[Course] = []
        self.layouts: list[KeyboardLayout] = []
        self.load_errors: list[str] = []
        self.reload()

    # ------------------------------------------------------------------
    def reload(self) -> None:
        self.courses = []
        self.layouts = []
        self.load_errors = []
        self._load_dir(COURSES_DIR, "built-in")
        self._load_dir(LAYOUTS_DIR, "built-in")
        self._load_dir(custom_courses_dir(), "user")
        self._load_dir(custom_layouts_dir(), "user")
        self.courses.sort(key=lambda c: ((c.source != "built-in"), c.title.casefold()))
        self.layouts.sort(key=lambda l: ((l.source != "built-in"), l.title.casefold()))

    def _load_dir(self, directory: Path, source: str) -> None:
        if not directory.exists():
            return
        for path in sorted(directory.glob("*.xml")):
            try:
                root = ET.parse(path).getroot()
                if root.tag == "keyboardLayout":
                    layout = KeyboardLayout.from_xml(root, source=source, path=path)
                    self.layouts.append(layout)
                elif root.tag == "course":
                    course = Course.from_xml(root, source=source, path=path)
                    self.courses.append(course)
                else:
                    raise ValueError(f"unexpected root element <{root.tag}>")
            except Exception as exc:  # Keep third-party/broken files from breaking startup.
                self.load_errors.append(f"{path.name}: {exc}")

    # ------------------------------------------------------------------
    def layout_by_name(self, name: str | None) -> KeyboardLayout | None:
        if not name:
            return None
        for layout in self.layouts:
            if layout.name == name:
                return layout
        # The original data has a few courses whose declared layout is missing
        # (notably "gr" and "pl").  Fall back to a close layout so those courses
        # remain trainable rather than showing an empty keyboard.
        aliases = {
            "gr": ["us", "gb"],
            "pl": ["us", "de"],
            "kr": ["us"],
            "is": ["us"],
            "ro": ["us"],
        }
        for alias in aliases.get(name, []):
            for layout in self.layouts:
                if layout.name == alias:
                    return layout
        return None

    def layout_by_title(self, title: str) -> KeyboardLayout | None:
        for layout in self.layouts:
            if layout.title == title:
                return layout
        return None

    def course_by_id(self, course_id: str | None) -> Course | None:
        if not course_id:
            return None
        for course in self.courses:
            if course.id == course_id:
                return course
        return None

    def courses_for_layout(self, layout_name: str) -> list[Course]:
        return [course for course in self.courses if course.keyboard_layout == layout_name]

    def other_courses(self, layout_name: str) -> list[Course]:
        aliases = {"gr": {"us", "gb"}, "pl": {"us", "de"}}
        matching = {layout_name} | aliases.get(layout_name, set())
        return [course for course in self.courses if course.keyboard_layout not in matching]

    def layouts_for_course(self, course: Course) -> KeyboardLayout | None:
        return self.layout_by_name(course.keyboard_layout)

    # ------------------------------------------------------------------
    def save_course(self, course: Course) -> Path:
        course.source = "user"
        course.recompute_characters()
        path = course.path if course.path and course.path.parent == custom_courses_dir() else None
        if not path:
            path = custom_courses_dir() / f"{safe_filename(course.title)}-{new_id()[1:9]}.xml"
            course.path = path
        write_course(course, path)
        if course not in self.courses:
            self.courses.append(course)
        self.courses.sort(key=lambda c: ((c.source != "built-in"), c.title.casefold()))
        return path

    def save_layout(self, layout: KeyboardLayout) -> Path:
        layout.source = "user"
        path = layout.path if layout.path and layout.path.parent == custom_layouts_dir() else None
        if not path:
            path = custom_layouts_dir() / f"{safe_filename(layout.name)}-{new_id()[1:9]}.xml"
            layout.path = path
        write_layout(layout, path)
        if layout not in self.layouts:
            self.layouts.append(layout)
        self.layouts.sort(key=lambda l: ((l.source != "built-in"), l.title.casefold()))
        return path

    def delete_course(self, course: Course) -> None:
        if course.source != "user" or not course.path:
            raise ValueError("Only user courses can be deleted")
        course.path.unlink(missing_ok=True)
        self.courses = [c for c in self.courses if c is not course]

    def delete_layout(self, layout: KeyboardLayout) -> None:
        if layout.source != "user" or not layout.path:
            raise ValueError("Only user layouts can be deleted")
        layout.path.unlink(missing_ok=True)
        self.layouts = [l for l in self.layouts if l is not layout]

    def duplicate_course(self, course: Course) -> Course:
        copy = course.clone(new_identifier=True)
        self.save_course(copy)
        return copy

    def duplicate_layout(self, layout: KeyboardLayout) -> KeyboardLayout:
        copy = layout.clone(new_identifier=True)
        base = f"{layout.name}-copy"
        name = base
        existing = {l.name for l in self.layouts}
        counter = 2
        while name in existing:
            name = f"{base}{counter}"
            counter += 1
        copy.name = name
        self.save_layout(copy)
        return copy

    def import_course(self, source_path: Path) -> Course:
        course = parse_course_file(source_path, source="user")
        course.id = new_id()
        for lesson in course.lessons:
            lesson.id = new_id()
        path = custom_courses_dir() / f"{safe_filename(course.title)}-{new_id()[1:9]}.xml"
        course.path = path
        write_course(course, path)
        self.courses.append(course)
        self.courses.sort(key=lambda c: ((c.source != "built-in"), c.title.casefold()))
        return course

    def import_layout(self, source_path: Path) -> KeyboardLayout:
        layout = parse_layout_file(source_path, source="user")
        layout.id = new_id()
        existing = {l.name for l in self.layouts}
        base = layout.name or "custom"
        name = base
        counter = 2
        while name in existing:
            name = f"{base}{counter}"
            counter += 1
        layout.name = name
        path = custom_layouts_dir() / f"{safe_filename(layout.name)}-{new_id()[1:9]}.xml"
        layout.path = path
        write_layout(layout, path)
        self.layouts.append(layout)
        self.layouts.sort(key=lambda l: ((l.source != "built-in"), l.title.casefold()))
        return layout


def custom_lessons_course(lessons: list[Lesson], layout_name: str, layout: KeyboardLayout | None) -> Course:
    """Build the per-profile virtual 'Custom Lessons' course."""
    course = Course(
        id="custom_lessons",
        title="Custom Lessons",
        description=(
            "Your own practice texts.  Custom lessons are private to the current profile "
            "and keyboard layout, and are never unlocked or hidden."
        ),
        keyboard_layout=layout_name,
        lessons=lessons,
        source="custom-lessons",
        kind="collection",
    )
    allowed = "".join(sorted(layout.all_characters())) if layout else ""
    for lesson in course.lessons:
        lesson.characters = allowed or "".join(dict.fromkeys("".join(lesson.lines)))
    return course


def ensure_layouts_available(library: ResourceLibrary, preferred: str) -> str:
    if library.layout_by_name(preferred):
        return preferred
    for candidate in ("us", "gb", "de"):
        if library.layout_by_name(candidate):
            return candidate
    return library.layouts[0].name if library.layouts else "us"


def copy_asset(source: Path, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)
