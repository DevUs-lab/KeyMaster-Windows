"""Generate the original KeyMaster application icon.

The icon is drawn from simple geometric shapes so it stays crisp at small
Windows sizes.  It is not derived from KDE or KTouch artwork.

Run from the project root:

    python tools/make_icons.py

Outputs:
    keymaster/assets/keymaster.ico
    keymaster/assets/keymaster-logo.png
    branding/*.png
    branding/alternates/*.png
"""

from __future__ import annotations

import io
import os
import struct
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

S = 4
SIZE = 1024
CANVAS = SIZE * S
ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "keymaster" / "assets"
BRANDING = ROOT / "branding"
ALTERNATES = BRANDING / "alternates"

NAVY_TOP = (27, 58, 92, 255)
NAVY_BOTTOM = (14, 32, 54, 255)
ORANGE = (242, 140, 40, 255)
ORANGE_LIGHT = (248, 168, 82, 255)
ORANGE_DARK = (201, 106, 18, 255)
TEAL = (21, 155, 139, 255)
WHITE = (255, 255, 255, 255)
SKIN = (217, 165, 124, 255)
SKIN_DARK = (170, 112, 76, 255)
SKIN_LIGHT = (232, 190, 154, 255)
BLUE = (22, 135, 217, 255)
KEY_LIGHT = (249, 250, 253, 255)
KEY_EDGE = (199, 207, 224, 255)


def sc(value: float) -> int:
    return int(round(value * S))


def box(x1: float, y1: float, x2: float, y2: float) -> tuple[int, int, int, int]:
    return (sc(x1), sc(y1), sc(x2), sc(y2))


def load_font(size: float, name: str = "seguibl.ttf") -> ImageFont.FreeTypeFont:
    windows = Path(os.environ.get("WINDIR", "C:/Windows"))
    path = windows / "Fonts" / name
    if path.exists():
        return ImageFont.truetype(str(path), sc(size))
    return ImageFont.load_default(size=sc(size))


def vertical_gradient(width: int, height: int, top, bottom) -> Image.Image:
    image = Image.new("RGBA", (1, height))
    pixels = image.load()
    for y in range(height):
        t = y / max(1, height - 1)
        pixels[0, y] = tuple(int(top[i] * (1 - t) + bottom[i] * t) for i in range(4))
    return image.resize((width, height), Image.Resampling.BILINEAR)


def rounded_mask(width: int, height: int, radius: int) -> Image.Image:
    mask = Image.new("L", (width, height), 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        (0, 0, width - 1, height - 1), radius=radius, fill=255
    )
    return mask


def paste_gradient(canvas: Image.Image, bounds, radius: int, top, bottom) -> None:
    x1, y1, x2, y2 = bounds
    width, height = x2 - x1, y2 - y1
    if width <= 0 or height <= 0:
        return
    canvas.paste(
        vertical_gradient(width, height, top, bottom),
        (x1, y1),
        rounded_mask(width, height, radius),
    )


def capsule(draw: ImageDraw.ImageDraw, p1, p2, width: float, fill) -> None:
    x1, y1 = p1
    x2, y2 = p2
    stroke = sc(width)
    draw.line((sc(x1), sc(y1), sc(x2), sc(y2)), fill=fill, width=stroke)
    radius = stroke / 2
    for x, y in (p1, p2):
        draw.ellipse(
            (sc(x) - radius, sc(y) - radius, sc(x) + radius, sc(y) + radius),
            fill=fill,
        )


def outlined_capsule(
    draw: ImageDraw.ImageDraw,
    p1,
    p2,
    width: float,
    fill,
    outline,
    outline_width: float = 4,
) -> None:
    capsule(draw, p1, p2, width + outline_width * 2, outline)
    capsule(draw, p1, p2, width, fill)


def base_square() -> Image.Image:
    canvas = Image.new("RGBA", (CANVAS, CANVAS), (0, 0, 0, 0))
    paste_gradient(canvas, box(64, 64, 960, 960), sc(190), NAVY_TOP, NAVY_BOTTOM)
    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle(
        box(64, 64, 960, 960),
        radius=sc(190),
        outline=(255, 255, 255, 20),
        width=sc(2),
    )
    return canvas


def clip_square(canvas: Image.Image) -> Image.Image:
    mask = Image.new("L", (CANVAS, CANVAS), 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        box(64, 64, 960, 960), radius=sc(190), fill=255
    )
    canvas.putalpha(mask)
    return canvas.resize((SIZE, SIZE), Image.Resampling.LANCZOS)


def draw_keyboard(canvas: Image.Image) -> None:
    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle(
        box(150, 384, 874, 772),
        radius=sc(42),
        fill=(226, 230, 241, 255),
        outline=(185, 194, 215, 255),
        width=sc(3),
    )
    draw.rounded_rectangle(box(178, 412, 846, 744), radius=sc(28), fill=(247, 248, 252, 255))
    key_width, key_height, gap = 96, 58, 14
    start_x, start_y = 214, 436
    colors = {
        (0, 2): ORANGE,
        (0, 4): (123, 91, 214, 255),
        (1, 1): (229, 72, 77, 255),
        (1, 4): (47, 128, 237, 255),
        (2, 2): TEAL,
    }
    for row in range(3):
        for column in range(6):
            x1 = start_x + column * (key_width + gap)
            y1 = start_y + row * (key_height + gap)
            x2, y2 = x1 + key_width, y1 + key_height
            fill = colors.get((row, column), KEY_LIGHT)
            draw.rounded_rectangle(
                box(x1, y1 + 4, x2, y2 + 4), radius=sc(13), fill=(199, 206, 222, 255)
            )
            draw.rounded_rectangle(
                box(x1, y1, x2, y2),
                radius=sc(13),
                fill=fill,
                outline=KEY_EDGE,
                width=sc(1.5),
            )
    draw.rounded_rectangle(box(300, 676, 724, 728), radius=sc(17), fill=(199, 206, 222, 255))
    draw.rounded_rectangle(
        box(300, 671, 724, 723),
        radius=sc(17),
        fill=KEY_LIGHT,
        outline=KEY_EDGE,
        width=sc(1.5),
    )


def draw_hands(canvas: Image.Image) -> None:
    draw = ImageDraw.Draw(canvas)

    # Left palm and outline.
    draw.rounded_rectangle(box(250, 768, 506, 954), radius=sc(78), fill=SKIN_DARK)
    draw.ellipse(box(252, 742, 504, 910), fill=SKIN_DARK)
    draw.rounded_rectangle(box(256, 774, 500, 950), radius=sc(74), fill=SKIN)
    draw.ellipse(box(258, 748, 498, 904), fill=SKIN)
    outlined_capsule(draw, (300, 800), (292, 646), 42, SKIN, SKIN_DARK)
    outlined_capsule(draw, (356, 796), (351, 610), 44, SKIN, SKIN_DARK)
    outlined_capsule(draw, (412, 798), (417, 628), 43, SKIN, SKIN_DARK)
    outlined_capsule(draw, (462, 816), (477, 668), 40, SKIN, SKIN_DARK)
    outlined_capsule(draw, (455, 880), (505, 826), 45, SKIN, SKIN_DARK)
    capsule(draw, (286, 900), (304, 884), 34, SKIN_LIGHT)

    # Right palm and outline.
    draw.rounded_rectangle(box(518, 768, 774, 954), radius=sc(78), fill=SKIN_DARK)
    draw.ellipse(box(520, 742, 772, 910), fill=SKIN_DARK)
    draw.rounded_rectangle(box(524, 774, 768, 950), radius=sc(74), fill=SKIN)
    draw.ellipse(box(526, 748, 766, 904), fill=SKIN)
    outlined_capsule(draw, (724, 800), (732, 646), 42, SKIN, SKIN_DARK)
    outlined_capsule(draw, (668, 796), (673, 610), 44, SKIN, SKIN_DARK)
    outlined_capsule(draw, (612, 798), (607, 628), 43, SKIN, SKIN_DARK)
    outlined_capsule(draw, (562, 816), (547, 668), 40, SKIN, SKIN_DARK)
    outlined_capsule(draw, (569, 880), (519, 826), 45, SKIN, SKIN_DARK)
    capsule(draw, (738, 900), (720, 884), 34, SKIN_LIGHT)

    # Blue cuffs.
    draw.rounded_rectangle(box(232, 918, 512, 1030), radius=sc(30), fill=BLUE)
    draw.rounded_rectangle(box(512, 918, 792, 1030), radius=sc(30), fill=BLUE)
    draw.rounded_rectangle(
        box(254, 938, 490, 954), radius=sc(8), fill=(83, 177, 238, 255)
    )
    draw.rounded_rectangle(
        box(534, 938, 770, 954), radius=sc(8), fill=(83, 177, 238, 255)
    )


def icon_keyboard_hands() -> Image.Image:
    canvas = base_square()
    draw_keyboard(canvas)
    draw_hands(canvas)
    return clip_square(canvas)


def icon_key_k() -> Image.Image:
    canvas = base_square()
    draw = ImageDraw.Draw(canvas)

    # Teal base and dark-orange lower lip give the keycap depth.
    draw.rounded_rectangle(box(216, 286, 808, 844), radius=sc(104), fill=TEAL)
    draw.rounded_rectangle(box(216, 242, 808, 802), radius=sc(104), fill=ORANGE_DARK)
    paste_gradient(canvas, box(216, 226, 808, 780), sc(104), ORANGE_LIGHT, ORANGE)
    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle(
        box(216, 226, 808, 780),
        radius=sc(104),
        outline=(255, 216, 170, 170),
        width=sc(4),
    )

    letter_font = load_font(500)
    text = "K"
    bounds = draw.textbbox((0, 0), text, font=letter_font)
    text_width = bounds[2] - bounds[0]
    text_height = bounds[3] - bounds[1]
    x = (CANVAS - text_width) / 2 - bounds[0]
    y = sc(504) - text_height / 2 - bounds[1]
    draw.text((x + sc(6), y + sc(10)), text, font=letter_font, fill=(120, 56, 6, 70))
    draw.text((x, y), text, font=letter_font, fill=WHITE)
    return clip_square(canvas)


def simple_key_k(size: int) -> Image.Image:
    """Small-size key+K variant with a thicker, clearer letter."""
    scale = 8
    canvas = size * scale
    image = Image.new("RGBA", (canvas, canvas), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)

    def p(value: float) -> int:
        return int(round(value * scale))

    def rect(x1, y1, x2, y2, radius, fill):
        draw.rounded_rectangle(
            (p(x1), p(y1), p(x2), p(y2)), radius=p(radius), fill=fill
        )

    margin = max(1.0, size * 0.06)
    radius = size * 0.22
    rect(margin, margin, size - margin, size - margin, radius, NAVY_TOP)
    key_margin = size * 0.16
    key_radius = size * 0.22
    # A 1 px teal lip and dark-orange base keep the brand palette at 16-32 px.
    rect(key_margin, key_margin + size * 0.055, size - key_margin, size - key_margin + size * 0.055, key_radius, TEAL)
    rect(key_margin, key_margin + size * 0.025, size - key_margin, size - key_margin + size * 0.025, key_radius, ORANGE_DARK)
    rect(key_margin, key_margin, size - key_margin, size - key_margin, key_radius, ORANGE)

    # Geometric K, thick enough to survive 16 px.
    stroke = max(1.4, size * 0.11)
    left = size * 0.38
    top = size * 0.31
    bottom = size * 0.69
    middle = (top + bottom) / 2
    right_top = size * 0.66
    right_bottom = size * 0.69

    def line(p1, p2):
        width = max(1, int(round(stroke * scale)))
        draw.line(
            (p(p1[0]), p(p1[1]), p(p2[0]), p(p2[1])),
            fill=WHITE,
            width=width,
        )
        radius = width / 2
        for x, y in (p1, p2):
            draw.ellipse(
                (p(x) - radius, p(y) - radius, p(x) + radius, p(y) + radius),
                fill=WHITE,
            )

    line((left, top), (left, bottom))
    line((left, middle), (right_top, top))
    line((left, middle), (right_bottom, bottom))
    return image.resize((size, size), Image.Resampling.LANCZOS)


def simple_keyboard_hands(size: int) -> Image.Image:
    """Small-size keyboard+hands variant with fewer details."""
    scale = 8
    canvas = size * scale
    image = Image.new("RGBA", (canvas, canvas), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)

    def p(value: float) -> int:
        return int(round(value * scale))

    def rect(x1, y1, x2, y2, radius, fill, outline=None, width=1):
        draw.rounded_rectangle(
            (p(x1), p(y1), p(x2), p(y2)),
            radius=p(radius),
            fill=fill,
            outline=outline,
            width=max(1, p(width)),
        )

    margin = max(1.0, size * 0.06)
    rect(margin, margin, size - margin, size - margin, size * 0.22, NAVY_TOP)
    rect(size * 0.15, size * 0.33, size * 0.85, size * 0.66, size * 0.08, KEY_LIGHT, KEY_EDGE, size * 0.015)
    # A few colour keys remain visible at 24-32 px.
    if size >= 24:
        key_w = size * 0.10
        key_h = size * 0.075
        for row, y in enumerate((size * 0.39, size * 0.48)):
            for column, x in enumerate((size * 0.22, size * 0.36, size * 0.50, size * 0.64)):
                fill = KEY_LIGHT
                if row == 0 and column == 1:
                    fill = ORANGE
                elif row == 1 and column == 2:
                    fill = TEAL
                rect(x, y, x + key_w, y + key_h, size * 0.018, fill)
    # Two simplified hands with blue cuffs.
    rect(size * 0.24, size * 0.56, size * 0.49, size * 0.86, size * 0.12, SKIN)
    rect(size * 0.51, size * 0.56, size * 0.76, size * 0.86, size * 0.12, SKIN)
    rect(size * 0.27, size * 0.55, size * 0.34, size * 0.78, size * 0.05, SKIN)
    rect(size * 0.35, size * 0.53, size * 0.42, size * 0.78, size * 0.05, SKIN)
    rect(size * 0.58, size * 0.53, size * 0.65, size * 0.78, size * 0.05, SKIN)
    rect(size * 0.66, size * 0.55, size * 0.73, size * 0.78, size * 0.05, SKIN)
    rect(size * 0.22, size * 0.84, size * 0.50, size * 0.92, size * 0.035, BLUE)
    rect(size * 0.50, size * 0.84, size * 0.78, size * 0.92, size * 0.035, BLUE)
    return image.resize((size, size), Image.Resampling.LANCZOS)


def write_ico(path: Path, images: list[Image.Image]) -> None:
    """Write a multi-resolution ICO with a separate image for each size."""
    images = sorted(images, key=lambda item: item.width)
    header = struct.pack("<HHH", 0, 1, len(images))
    entries = bytearray()
    payload = bytearray()
    offset = 6 + 16 * len(images)
    for image in images:
        buffer = io.BytesIO()
        image.save(buffer, format="PNG")
        data = buffer.getvalue()
        width, height = image.size
        entries.extend(
            struct.pack(
                "<BBBBHHII",
                0 if width >= 256 else width,
                0 if height >= 256 else height,
                0,
                0,
                1,
                32,
                len(data),
                offset,
            )
        )
        payload.extend(data)
        offset += len(data)
    path.write_bytes(header + bytes(entries) + bytes(payload))


def save_pngs(image: Image.Image, directory: Path, stem: str) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    image.save(directory / f"{stem}-1024.png")
    for size in (512, 256, 128, 64, 32, 16):
        image.resize((size, size), Image.Resampling.LANCZOS).save(
            directory / f"{stem}-{size}.png"
        )


def build_variant(name: str, master: Image.Image, simple, directory: Path) -> None:
    save_pngs(master, directory, name)
    small = [simple(size) for size in (16, 24, 32)]
    large = [
        master.resize((size, size), Image.Resampling.LANCZOS)
        for size in (48, 64, 128, 256)
    ]
    write_ico(directory / f"{name}.ico", small + large)


def main() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    BRANDING.mkdir(parents=True, exist_ok=True)
    ALTERNATES.mkdir(parents=True, exist_ok=True)

    key_k = icon_key_k()
    keyboard_hands = icon_keyboard_hands()

    # Default: the key with a K remains legible at the smallest sizes.
    save_pngs(key_k, BRANDING, "keymaster")
    key_k.resize((512, 512), Image.Resampling.LANCZOS).save(ASSETS / "keymaster-logo.png")
    small = [simple_key_k(size) for size in (16, 24, 32)]
    large = [
        key_k.resize((size, size), Image.Resampling.LANCZOS)
        for size in (48, 64, 128, 256)
    ]
    write_ico(ASSETS / "keymaster.ico", small + large)

    # Alternate: the keyboard-and-hands direction.
    build_variant(
        "keymaster-keyboard-hands",
        keyboard_hands,
        simple_keyboard_hands,
        ALTERNATES,
    )

    # A combined contact sheet for review.
    width, height = 1500, 1060
    sheet = Image.new("RGB", (width, height), (243, 245, 248))
    draw = ImageDraw.Draw(sheet)
    title_font = ImageFont.truetype(str(Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts" / "segoeuib.ttf"), 30)
    small_font = ImageFont.truetype(str(Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts" / "segoeui.ttf"), 18)
    size_font = ImageFont.truetype(str(Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts" / "segoeui.ttf"), 14)
    draw.text((50, 28), "KeyMaster icon candidates", font=title_font, fill=(20, 43, 70))
    draw.text((50, 70), "A is the alternate. B is the default application icon.", font=small_font, fill=(80, 92, 112))
    rows = [("A - Keyboard + Hands", keyboard_hands), ("B - Key + K", key_k)]
    sizes = [256, 128, 64, 32, 16]
    for index, (title, image) in enumerate(rows):
        top = 130 + index * 460
        draw.text((50, top), title, font=title_font, fill=(20, 43, 70))
        card_y = top + 48
        draw.rounded_rectangle((50, card_y, 1030, card_y + 350), radius=18, fill=(255, 255, 255))
        draw.rounded_rectangle((1070, card_y, 1450, card_y + 350), radius=18, fill=(20, 43, 70))
        draw.text((75, card_y + 14), "Light background", font=small_font, fill=(80, 92, 112))
        draw.text((1095, card_y + 14), "Dark background", font=small_font, fill=(230, 235, 245))
        x = 85
        for size in sizes:
            icon = image.resize((size, size), Image.Resampling.LANCZOS)
            sheet.paste(icon, (x, card_y + 90), icon)
            draw.text((x, card_y + 90 + size + 14), f"{size}px", font=size_font, fill=(80, 92, 112))
            x += size + 58
        x = 1105
        for size in sizes:
            icon = image.resize((size, size), Image.Resampling.LANCZOS)
            sheet.paste(icon, (x, card_y + 90), icon)
            draw.text((x, card_y + 90 + size + 14), f"{size}px", font=size_font, fill=(220, 228, 240))
            x += size + 36
    sheet.save(BRANDING / "icon-candidates.png")
    print(BRANDING / "icon-candidates.png")
    print(ASSETS / "keymaster.ico")
    print(ASSETS / "keymaster-logo.png")


if __name__ == "__main__":
    main()
