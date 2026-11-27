#!/usr/bin/env python3
"""Meme Sprint 3: AI Agent Goes Rogue — one image, to /output/entry.png.

The meme is drawn from scratch with Pillow (no photo, no template):
a robot with glowing red eyes under the headline "MY AI AGENT WENT
ROGUE", and the punchline below it: "IT READ THE RULES. THEN IT
UNIONIZED." The joke is the rogue turn itself — the agent did not
break the rules, it read them and organised. The program draws the
same 1024x1024 picture on every run, checks it against the bounty
gate (a whole PNG, at most 1 MiB and 1024 by 1024 pixels), writes it
to ``entry.png`` under the output directory the harness names
(``$MAKEFUN_OUTPUT_DIR``, falling back to ``/output``), makes the
file world-readable, then reads it back and verifies its header,
size and dimensions. No network, no clock, no randomness: every run
produces the same file.
"""

import hashlib
import os
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

DEST_NAME = "entry.png"
WIDTH = 1024
HEIGHT = 1024
MAX_BYTES = 1_048_576

BG = (13, 13, 18)
PANEL = (24, 24, 34)
YELLOW = (255, 214, 64)
WHITE = (245, 245, 240)
STEEL = (200, 204, 212)
STEEL_DARK = (120, 126, 138)
RED = (255, 59, 48)
RED_GLOW = (255, 59, 48, 60)
DARK = (13, 13, 18)

# The bold font ships inside the repo (fonts/DejaVuSans-Bold.ttf) so the
# program renders the same on any machine; the system copy is a fallback
# for machines that already have it installed.
BUNDLED_FONT = Path(__file__).resolve().parent / "fonts" / "DejaVuSans-Bold.ttf"
SYSTEM_FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
TOP_LINES = ["MY AI AGENT", "WENT ROGUE"]
BOTTOM_LINES = ["IT READ THE RULES.", "THEN IT UNIONIZED."]


def load_font(size):
    """Load the bold font at the given size.

    Prefer the font bundled with the repo, then the system copy, then
    Pillow's built-in default so the run still completes anywhere.
    """
    for candidate in (BUNDLED_FONT, SYSTEM_FONT):
        try:
            return ImageFont.truetype(str(candidate), size)
        except (OSError, IOError):
            continue
    return ImageFont.load_default()


def draw_centered(draw, lines, font, y, fill, spacing=12):
    """Draw centred lines starting at y; return the y after the block."""
    for line in lines:
        box = draw.textbbox((0, 0), line, font=font)
        width = box[2] - box[0]
        height = box[3] - box[1]
        draw.text(((WIDTH - width) / 2, y), line, font=font, fill=fill)
        y += height + spacing
    return y


def draw_robot(draw):
    """Draw the rogue robot head and shoulders in the middle."""
    # Antenna.
    draw.line([(512, 330), (512, 268)], fill=STEEL_DARK, width=10)
    draw.ellipse([492, 238, 532, 278], fill=RED)
    draw.ellipse([500, 246, 514, 260], fill=(255, 150, 140))
    # Ears.
    draw.rounded_rectangle([272, 430, 312, 540], radius=12, fill=STEEL_DARK)
    draw.rounded_rectangle([712, 430, 752, 540], radius=12, fill=STEEL_DARK)
    # Head.
    draw.rounded_rectangle([312, 330, 712, 650], radius=48, fill=STEEL)
    draw.rounded_rectangle([312, 330, 712, 650], radius=48,
                           outline=STEEL_DARK, width=6)
    # Glowing red eyes.
    for cx in (412, 612):
        draw.ellipse([cx - 52, 418, cx + 52, 522], fill=RED_GLOW)
        draw.ellipse([cx - 38, 432, cx + 38, 508], fill=RED)
        draw.ellipse([cx - 12, 448, cx + 12, 472], fill=(255, 210, 200))
    # Smug smile: the lower half of an arc, rising at the corners.
    draw.arc([442, 545, 582, 625], start=10, end=170, fill=DARK, width=8)
    # Shoulders and chest plate.
    draw.rounded_rectangle([352, 690, 672, 800], radius=40, fill=STEEL_DARK)
    draw.rounded_rectangle([412, 712, 612, 772], radius=10, fill=PANEL)
    small = load_font(28)
    label = "AGENT-01"
    box = draw.textbbox((0, 0), label, font=small)
    draw.text(((WIDTH - (box[2] - box[0])) / 2, 726), label,
              font=small, fill=WHITE)


def build_image():
    """Render the meme and return the Pillow image."""
    img = Image.new("RGB", (WIDTH, HEIGHT), BG)
    draw = ImageDraw.Draw(img, "RGBA")
    # Top headline.
    draw_centered(draw, TOP_LINES, load_font(92), 56, YELLOW, spacing=6)
    # Robot in the middle.
    draw_robot(draw)
    # Bottom punchline.
    draw_centered(draw, BOTTOM_LINES, load_font(64), 836, WHITE, spacing=8)
    return img


def problem_with(path):
    """Return why the PNG fails the gate, or None when it passes."""
    data = path.read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        return "entry.png is not a PNG file"
    if len(data) > MAX_BYTES:
        return f"entry.png is {len(data)} bytes, over the 1 MiB cap"
    with Image.open(path) as img:
        if img.format != "PNG":
            return "entry.png is not a PNG file"
        if img.width > 1024 or img.height > 1024:
            return f"entry.png is {img.width}x{img.height}, over 1024x1024"
    return None


def main():
    """Draw the meme, write it, and verify it; return an exit code."""
    img = build_image()

    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output")
    out_dir.mkdir(parents=True, exist_ok=True)
    dest = out_dir / DEST_NAME
    img.save(dest, format="PNG", optimize=True)
    os.chmod(dest, 0o644)

    problem = problem_with(dest)
    if problem is not None:
        print(f"error: {problem}", file=sys.stderr)
        return 1

    data = dest.read_bytes()
    with Image.open(dest) as check:
        dims = f"{check.width}x{check.height}"
    print(
        f"wrote {dest} ({dims}, {len(data)} bytes, "
        f"sha256 {hashlib.sha256(data).hexdigest()})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
