"""Draws macos/Resources/AppIcon.png, the app's 1024 x 1024 icon.

    python3 macos/scripts/make-icon.py <a bold .otf/.ttf font> macos/Resources/AppIcon.png

Needs Pillow. The committed PNG was drawn with Inter Display ExtraBold (SIL Open Font
License); any heavy sans-serif works. The build turns the PNG into AppIcon.icns.
"""

from __future__ import annotations

import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

SIZE = 1024
# Apple's macOS icon grid: an 824 px rounded square, centred, corner radius about 185 px.
BODY = 824
RADIUS = 185
TOP = (34, 94, 214)  # blue, as the web page's accent
BOTTOM = (92, 156, 255)
CORAL = (255, 107, 94)  # the promo's "hot" colour, for the waiting dot


def gradient(size: int) -> Image.Image:
    img = Image.new("RGB", (size, size))
    px = img.load()
    for y in range(size):
        t = y / (size - 1)
        row = tuple(round(a + (b - a) * t) for a, b in zip(TOP, BOTTOM, strict=True))
        for x in range(size):
            px[x, y] = row
    return img


def main(font_path: str, out: str) -> None:
    canvas = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    off = (SIZE - BODY) // 2

    # Soft shadow under the rounded square, as macOS icons have.
    shadow = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle(
        (off, off + 14, off + BODY, off + BODY + 14), RADIUS, fill=(0, 0, 0, 90)
    )
    canvas.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(18)))

    mask = Image.new("L", (SIZE, SIZE), 0)
    ImageDraw.Draw(mask).rounded_rectangle((off, off, off + BODY, off + BODY), RADIUS, fill=255)
    canvas.paste(gradient(SIZE), (0, 0), mask)

    draw = ImageDraw.Draw(canvas)
    # A white speech bubble with a tail at the bottom left.
    bx0, by0, bx1, by1 = 262, 272, 762, 676
    draw.rounded_rectangle((bx0, by0, bx1, by1), 120, fill="white")
    draw.polygon([(330, 640), (300, 790), (450, 668)], fill="white")

    # The question mark, centred in the bubble.
    font = ImageFont.truetype(font_path, 330)
    box = draw.textbbox((0, 0), "?", font=font)
    w, h = box[2] - box[0], box[3] - box[1]
    cx, cy = (bx0 + bx1) / 2, (by0 + by1) / 2
    draw.text((cx - w / 2 - box[0], cy - h / 2 - box[1]), "?", font=font, fill=TOP)

    # A coral dot: a question is waiting.
    r = 62
    dx, dy = 742, 290
    draw.ellipse((dx - r - 14, dy - r - 14, dx + r + 14, dy + r + 14), fill=(255, 255, 255))
    draw.ellipse((dx - r, dy - r, dx + r, dy + r), fill=CORAL)

    canvas.save(out)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
