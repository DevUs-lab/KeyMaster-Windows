from __future__ import annotations

import re
import uuid
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

from . import APP_NAME

FINGER_NAMES = (
    "Left little finger",
    "Left ring finger",
    "Left middle finger",
    "Left index finger",
    "Right index finger",
    "Right middle finger",
    "Right ring finger",
    "Right little finger",
)

FINGER_SHORT_NAMES = ("L5", "L4", "L3", "L2", "R2", "R3", "R4", "R5")

DEFAULT_FINGER_COLORS = (
    "#ff0000",  # left little
    "#0000ff",  # left ring
    "#00ff00",  # left middle
    "#ffff00",  # left index
    "#ff00ff",  # right index
    "#00ff00",  # right middle
    "#0000ff",  # right ring
    "#ff0000",  # right little
)

SPECIAL_KEY_DEFAULT_LABELS = {
    "tab": "Tab",
    "capslock": "Caps Lock",
    "shift": "Shift",
    "backspace": "Backspace",
    "return": "Enter",
    "space": "",
    "other": "",
}


def new_id() -> str:
    return "{" + str(uuid.uuid4()) + "}"


def _text(node: ET.Element | None, default: str = "") -> str:
    if node is None or node.text is None:
        return default
    return node.text


def normalise_lines(text: str) -> list[str]:
    """Turn a lesson body into the lines the trainee has to type.

    KTouch lessons are stored with indentation used by the XML author.  That
    indentation is not meant to be typed, so each line is trimmed.  Blank
    lines are ignored.  Internal runs of whitespace are preserved.
    """
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines: list[str] = []
    for raw in text.split("\n"):
        line = raw.strip()
        if line:
            lines.append(line)
    return lines


@dataclass(slots=True)
class Lesson:
    id: str = field(default_factory=new_id)
    title: str = "Untitled lesson"
    new_characters: str = ""
    text: str = ""
    characters: str = ""

    @property
    def lines(self) -> list[str]:
        return normalise_lines(self.text)

    @property
    def typing_text(self) -> str:
        return "\n".join(self.lines)

    @property
    def taught_characters(self) -> set[str]:
        return set(self.characters)

    def clone(self, *, new_identifier: bool = True) -> "Lesson":
        return Lesson(
            id=new_id() if new_identifier else self.id,
            title=self.title,
            new_characters=self.new_characters,
            text=self.text,
            characters=self.characters,
        )

    def to_xml(self) -> ET.Element:
        node = ET.Element("lesson")
        ET.SubElement(node, "id").text = self.id
        ET.SubElement(node, "title").text = self.title
        ET.SubElement(node, "newCharacters").text = self.new_characters
        ET.SubElement(node, "text").text = self.text
        return node

    @classmethod
    def from_xml(cls, node: ET.Element) -> "Lesson":
        return cls(
            id=_text(node.find("id"), new_id()).strip() or new_id(),
            title=_text(node.find("title"), "Untitled lesson").strip(),
            new_characters=_text(node.find("newCharacters")),
            text=_text(node.find("text")),
        )


@dataclass(slots=True)
class Course:
    id: str = field(default_factory=new_id)
    title: str = "Untitled course"
    description: str = ""
    keyboard_layout: str = "us"
    lessons: list[Lesson] = field(default_factory=list)
    source: str = "built-in"  # built-in, user, custom-lessons
    path: Path | None = None
    kind: str = "sequential"  # sequential or collection

    def __post_init__(self) -> None:
        if self.kind == "sequential":
            self.recompute_characters()

    def recompute_characters(self) -> None:
        if self.kind == "collection":
            return
        cumulative = ""
        for lesson in self.lessons:
            for char in lesson.new_characters:
                if char not in cumulative:
                    cumulative += char
            if not cumulative:
                # Malformed third-party courses sometimes omit newCharacters.
                cumulative = "".join(dict.fromkeys("".join(lesson.lines)))
            lesson.characters = cumulative

    def lesson_by_id(self, lesson_id: str | None) -> Lesson | None:
        if not lesson_id:
            return None
        for lesson in self.lessons:
            if lesson.id == lesson_id:
                return lesson
        return None

    def index_of(self, lesson: Lesson) -> int:
        try:
            return self.lessons.index(lesson)
        except ValueError:
            return -1

    @property
    def editable(self) -> bool:
        return self.source == "user"

    def clone(self, *, new_identifier: bool = True, title: str | None = None) -> "Course":
        return Course(
            id=new_id() if new_identifier else self.id,
            title=title or (self.title + " (copy)" if new_identifier else self.title),
            description=self.description,
            keyboard_layout=self.keyboard_layout,
            lessons=[lesson.clone() for lesson in self.lessons],
            source="user",
            kind=self.kind,
        )

    def to_xml(self) -> ET.Element:
        root = ET.Element("course")
        ET.SubElement(root, "id").text = self.id
        ET.SubElement(root, "title").text = self.title
        ET.SubElement(root, "description").text = self.description
        ET.SubElement(root, "keyboardLayout").text = self.keyboard_layout
        lessons = ET.SubElement(root, "lessons")
        for lesson in self.lessons:
            lessons.append(lesson.to_xml())
        return root

    @classmethod
    def from_xml(cls, node: ET.Element, *, source: str = "built-in", path: Path | None = None) -> "Course":
        lessons = [Lesson.from_xml(n) for n in node.findall("./lessons/lesson")]
        course = cls(
            id=_text(node.find("id"), new_id()).strip() or new_id(),
            title=_text(node.find("title"), "Untitled course").strip(),
            description=_text(node.find("description")).strip(),
            keyboard_layout=_text(node.find("keyboardLayout"), "us").strip() or "us",
            lessons=lessons,
            source=source,
            path=path,
        )
        return course


@dataclass(slots=True)
class KeyChar:
    value: str
    position: str = "hidden"
    modifier: str = ""


@dataclass(slots=True)
class Key:
    left: float
    top: float
    width: float
    height: float
    finger_index: int = 0
    has_haptic_marker: bool = False
    chars: list[KeyChar] = field(default_factory=list)
    kind: str = "key"

    def values(self) -> list[str]:
        return [c.value for c in self.chars]

    def has_char(self, char: str) -> bool:
        return any(c.value == char for c in self.chars)

    def char_info(self, char: str) -> KeyChar | None:
        for info in self.chars:
            if info.value == char:
                return info
        return None

    def label(self, position: str) -> str:
        for info in self.chars:
            if info.position == position:
                return info.value
        return ""

    def display_label(self) -> str:
        for position in ("topLeft", "topRight", "bottomLeft", "bottomRight"):
            value = self.label(position)
            if value:
                return value
        return ""


@dataclass(slots=True)
class SpecialKey:
    left: float
    top: float
    width: float
    height: float
    type: str = "other"
    modifier_id: str = ""
    label: str = ""
    kind: str = "special"

    def display_label(self) -> str:
        if self.label:
            return self.label
        if self.type == "space":
            return ""
        return SPECIAL_KEY_DEFAULT_LABELS.get(self.type, "")


AbstractKey = Key | SpecialKey


@dataclass(slots=True)
class KeyboardLayout:
    id: str = field(default_factory=new_id)
    title: str = "Untitled layout"
    name: str = "custom"
    width: float = 1430
    height: float = 480
    keys: list[AbstractKey] = field(default_factory=list)
    source: str = "built-in"
    path: Path | None = None

    def __post_init__(self) -> None:
        if not self.width or not self.height:
            self.width, self.height = self._measure()

    def _measure(self) -> tuple[float, float]:
        width = max((k.left + k.width for k in self.keys), default=1200)
        height = max((k.top + k.height for k in self.keys), default=400)
        return width, height

    @property
    def editable(self) -> bool:
        return self.source == "user"

    def all_characters(self) -> set[str]:
        result: set[str] = set()
        for key in self.keys:
            if isinstance(key, Key):
                result.update(key.values())
        return result

    def keys_for_char(self, char: str) -> list[Key]:
        return [k for k in self.keys if isinstance(k, Key) and k.has_char(char)]

    def key_for_modifier(self, modifier: str) -> SpecialKey | None:
        for key in self.keys:
            if isinstance(key, SpecialKey) and key.modifier_id == modifier:
                return key
        return None

    def shift_for_char(self, char: str) -> SpecialKey | None:
        for key in self.keys:
            if isinstance(key, Key):
                info = key.char_info(char)
                if info and info.modifier:
                    return self.key_for_modifier(info.modifier)
        return None

    def special_key(self, type_name: str) -> SpecialKey | None:
        for key in self.keys:
            if isinstance(key, SpecialKey) and key.type == type_name:
                return key
        return None

    def clone(self, *, new_identifier: bool = True, title: str | None = None, name: str | None = None) -> "KeyboardLayout":
        keys: list[AbstractKey] = []
        for key in self.keys:
            if isinstance(key, Key):
                keys.append(
                    Key(
                        key.left,
                        key.top,
                        key.width,
                        key.height,
                        key.finger_index,
                        key.has_haptic_marker,
                        [KeyChar(c.value, c.position, c.modifier) for c in key.chars],
                    )
                )
            else:
                keys.append(
                    SpecialKey(
                        key.left,
                        key.top,
                        key.width,
                        key.height,
                        key.type,
                        key.modifier_id,
                        key.label,
                    )
                )
        return KeyboardLayout(
            id=new_id() if new_identifier else self.id,
            title=title or (self.title + " (copy)" if new_identifier else self.title),
            name=name or (self.name + "-copy" if new_identifier else self.name),
            width=self.width,
            height=self.height,
            keys=keys,
            source="user",
        )

    def to_xml(self) -> ET.Element:
        root = ET.Element("keyboardLayout")
        ET.SubElement(root, "id").text = self.id
        ET.SubElement(root, "title").text = self.title
        ET.SubElement(root, "name").text = self.name
        ET.SubElement(root, "width").text = str(int(self.width))
        ET.SubElement(root, "height").text = str(int(self.height))
        keys_node = ET.SubElement(root, "keys")
        for key in self.keys:
            if isinstance(key, Key):
                node = ET.SubElement(
                    keys_node,
                    "key",
                    {
                        "left": str(int(key.left)),
                        "top": str(int(key.top)),
                        "width": str(int(key.width)),
                        "height": str(int(key.height)),
                        "fingerIndex": str(key.finger_index),
                    },
                )
                if key.has_haptic_marker:
                    node.set("hasHapticMarker", "true")
                for info in key.chars:
                    child = ET.SubElement(node, "char", {"position": info.position})
                    if info.modifier:
                        child.set("modifier", info.modifier)
                    child.text = info.value
            else:
                attrs = {
                    "left": str(int(key.left)),
                    "top": str(int(key.top)),
                    "width": str(int(key.width)),
                    "height": str(int(key.height)),
                    "type": key.type,
                }
                if key.modifier_id:
                    attrs["modifierId"] = key.modifier_id
                if key.label:
                    attrs["label"] = key.label
                ET.SubElement(keys_node, "specialKey", attrs)
        return root

    @classmethod
    def from_xml(
        cls, node: ET.Element, *, source: str = "built-in", path: Path | None = None
    ) -> "KeyboardLayout":
        keys: list[AbstractKey] = []
        for key_node in node.findall("./keys/*"):
            common = dict(
                left=float(key_node.get("left", "0")),
                top=float(key_node.get("top", "0")),
                width=float(key_node.get("width", "80")),
                height=float(key_node.get("height", "80")),
            )
            if key_node.tag == "key":
                chars: list[KeyChar] = []
                for char_node in key_node.findall("char"):
                    if not char_node.text:
                        continue
                    chars.append(
                        KeyChar(
                            char_node.text[0],
                            char_node.get("position", "hidden"),
                            char_node.get("modifier", ""),
                        )
                    )
                keys.append(
                    Key(
                        **common,
                        finger_index=int(key_node.get("fingerIndex", "0")),
                        has_haptic_marker=key_node.get("hasHapticMarker", "false").lower() == "true",
                        chars=chars,
                    )
                )
            elif key_node.tag == "specialKey":
                keys.append(
                    SpecialKey(
                        **common,
                        type=key_node.get("type", "other"),
                        modifier_id=key_node.get("modifierId", ""),
                        label=key_node.get("label", ""),
                    )
                )
        return cls(
            id=_text(node.find("id"), new_id()).strip() or new_id(),
            title=_text(node.find("title"), "Untitled layout").strip(),
            name=_text(node.find("name"), "custom").strip() or "custom",
            width=float(_text(node.find("width"), "1430") or 1430),
            height=float(_text(node.find("height"), "480") or 480),
            keys=keys,
            source=source,
            path=path,
        )


def parse_course_file(path: Path, *, source: str = "built-in") -> Course:
    root = ET.parse(path).getroot()
    if root.tag != "course":
        raise ValueError(f"Not a KTouch course file: {path}")
    return Course.from_xml(root, source=source, path=path)


def parse_layout_file(path: Path, *, source: str = "built-in") -> KeyboardLayout:
    root = ET.parse(path).getroot()
    if root.tag != "keyboardLayout":
        raise ValueError(f"Not a KTouch keyboard layout file: {path}")
    return KeyboardLayout.from_xml(root, source=source, path=path)


def write_xml(root: ET.Element, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    ET.indent(root, space="  ")
    tree = ET.ElementTree(root)
    tree.write(path, encoding="utf-8", xml_declaration=True)


def write_course(course: Course, path: Path) -> None:
    write_xml(course.to_xml(), path)


def write_layout(layout: KeyboardLayout, path: Path) -> None:
    write_xml(layout.to_xml(), path)


def safe_filename(value: str) -> str:
    value = re.sub(r"[^A-Za-z0-9._ -]+", "_", value).strip(" ._")
    return value or "resource"


def compute_error_map(text: str, typed: str) -> dict[str, int]:
    """Utility used by the editor/tests to compute per-character errors."""
    errors: dict[str, int] = {}
    for expected, actual in zip(text, typed):
        if expected != actual:
            errors[expected] = errors.get(expected, 0) + 1
    return errors
