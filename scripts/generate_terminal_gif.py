#!/usr/bin/env python3
"""Generate a looping neon developer-terminal GIF for the profile README.

The terminal text is an illustrative visual sequence, not a live build log.
"""
from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1000, 320
OUT = Path("assets/terminal-loop.gif")
FRAMES_PER_SCENE = 30

BG = (8, 13, 24)
PANEL = (10, 18, 33)
BAR = (19, 31, 52)
CYAN = (63, 216, 255)
GREEN = (76, 230, 170)
PURPLE = (172, 112, 255)
TEXT = (220, 232, 247)
MUTED = (119, 143, 171)


def load_font(size: int, bold: bool = False):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationMono-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation2/LiberationMono-Regular.ttf",
    ]
    for candidate in candidates:
        if Path(candidate).exists():
            return ImageFont.truetype(candidate, size=size)
    return ImageFont.load_default()


FONT = load_font(20)
FONT_BOLD = load_font(20, True)
SMALL = load_font(11, True)
TITLE = load_font(13, True)

SCENES = [
    {
        "command": "cargo build --release",
        "output": [
            ("[ok]", " Compiling systems toolkit", GREEN),
            ("[ok]", " Optimizing release artifacts", GREEN),
            ("[ok]", " Build profile: release", GREEN),
        ],
        "label": "RUST TOOLCHAIN",
    },
    {
        "command": "./muvdump --help",
        "output": [
            ("Usage:", " muvdump [OPTIONS] <COMMAND>", TEXT),
            ("Commands:", " inspect   dump   generate", CYAN),
            ("Options:", " --help   --version", MUTED),
        ],
        "label": "IL2CPP TOOLING",
    },
    {
        "command": "git status --short",
        "output": [
            ("##", " main", PURPLE),
            (" M", " src/parser.rs", TEXT),
            ("??", " target/", MUTED),
        ],
        "label": "DEVELOPER WORKFLOW",
    },
]


def gradient_background():
    im = Image.new("RGB", (W, H), BG)
    px = im.load()
    for y in range(H):
        for x in range(W):
            dx = (x - W * 0.5) / (W * 0.75)
            dy = (y - H * 0.5) / (H * 0.8)
            edge = max(0.0, 1.0 - (dx * dx + dy * dy))
            px[x, y] = (
                int(BG[0] + 3 * edge),
                int(BG[1] + 6 * edge),
                int(BG[2] + 12 * edge),
            )
    return im


def draw_frame(frame_index: int):
    scene_index = (frame_index // FRAMES_PER_SCENE) % len(SCENES)
    local = frame_index % FRAMES_PER_SCENE
    scene = SCENES[scene_index]
    image = gradient_background().convert("RGBA")

    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse((-170, -160, 430, 330), fill=(0, 190, 255, 30))
    gd.ellipse((660, -130, 1180, 400), fill=(140, 60, 255, 32))
    glow = glow.filter(ImageFilter.GaussianBlur(70))
    image = Image.alpha_composite(image, glow)

    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.rounded_rectangle((18, 18, 982, 302), radius=20, fill=(0, 0, 0, 155))
    shadow = shadow.filter(ImageFilter.GaussianBlur(12))
    image = Image.alpha_composite(image, shadow)
    d = ImageDraw.Draw(image)
    d.rounded_rectangle((18, 16, 982, 300), radius=18, fill=PANEL + (255,), outline=(47, 73, 107, 255), width=2)
    d.rounded_rectangle((20, 18, 980, 58), radius=15, fill=BAR + (255,))
    d.rectangle((20, 43, 980, 58), fill=BAR + (255,))

    for x in range(24, 977):
        t = (x - 24) / 953
        c = tuple(int(CYAN[i] * (1 - t) + PURPLE[i] * t) for i in range(3))
        d.line((x, 17, x, 19), fill=c + (255,))
        d.line((x, 298, x, 299), fill=c + (255,))

    d.ellipse((36, 31, 47, 42), fill=(255, 91, 105, 255))
    d.ellipse((55, 31, 66, 42), fill=(255, 194, 75, 255))
    d.ellipse((74, 31, 85, 42), fill=(61, 220, 151, 255))
    d.text((107, 29), "dev@ahbabahsb01  —  terminal", font=TITLE, fill=MUTED + (255,))
    d.text((810, 30), "NEON WORKSPACE", font=SMALL, fill=(103, 133, 169, 255))

    d.text((43, 75), f"SESSION 0{scene_index + 1}  /  {scene['label']}", font=SMALL, fill=(105, 139, 174, 255))

    command = scene["command"]
    typed_count = min(len(command), int(local / 16 * len(command)))
    typed = command[:typed_count]
    command_y = 108
    d.text((43, command_y), "$", font=FONT_BOLD, fill=CYAN + (255,))
    d.text((66, command_y), typed, font=FONT, fill=TEXT + (255,))
    cursor_box = d.textbbox((66, command_y), typed, font=FONT)
    cursor_x = cursor_box[2] + 3
    if local < 19 or (local % 8) < 5:
        d.rounded_rectangle((cursor_x, command_y + 4, cursor_x + 9, command_y + 25), radius=2, fill=CYAN + (225,))

    if local >= 17:
        visible = min(len(scene["output"]), 1 + (local - 17) // 3)
        for i, (prefix, rest, color) in enumerate(scene["output"][:visible]):
            y = 145 + i * 31
            d.text((43, y), prefix, font=FONT_BOLD, fill=color + (255,))
            prefix_width = d.textbbox((43, y), prefix, font=FONT_BOLD)[2] - 43
            d.text((43 + prefix_width + 8, y), rest, font=FONT, fill=(176, 197, 219, 255))

    d.line((38, 268, 962, 268), fill=(39, 59, 84, 255), width=1)
    d.text((43, 278), scene["label"], font=SMALL, fill=(104, 133, 164, 255))
    d.text((770, 278), "BUILD  /  INSPECT  /  GENERATE", font=SMALL, fill=(83, 205, 190, 255))
    return image.convert("RGB")


def main():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    frames = [draw_frame(i) for i in range(FRAMES_PER_SCENE * len(SCENES))]
    frames[0].save(
        OUT,
        save_all=True,
        append_images=frames[1:],
        duration=95,
        loop=0,
        optimize=True,
        disposal=2,
    )
    print(f"Generated {OUT} ({OUT.stat().st_size:,} bytes), {len(frames)} frames, {W}x{H}.")


if __name__ == "__main__":
    main()
