"""Generate labeled synthetic text CAPTCHA fixtures for offline evaluation."""

import argparse
from dataclasses import asdict, dataclass
import json
from pathlib import Path
import random
import string
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFont


@dataclass(frozen=True)
class Style:
    rotation: int
    distortion: float
    noise: int
    lines: int
    spacing: int


STYLES = {
    "easy": Style(5, 0.0, 30, 0, 8),
    "medium": Style(18, 0.12, 140, 2, 2),
    "hard": Style(30, 0.24, 360, 5, -4),
}


def generate(rng, width, height, length, font, style, *, randomization="paired"):
    """Return an RGB fixture and its expected answer."""
    answer = "".join(rng.choices(string.ascii_uppercase + string.digits, k=length))
    noise_rng = line_rng = glyph_rng = rng
    if randomization == "paired":
        noise_rng = random.Random(rng.getrandbits(64))
        line_rng = random.Random(rng.getrandbits(64))
        glyph_rng = random.Random(rng.getrandbits(64))
    image = Image.new("RGB", (width, height), "#f5f5ef")
    draw = ImageDraw.Draw(image)
    for _ in range(style.noise):
        draw.point((noise_rng.randrange(width), noise_rng.randrange(height)), fill="#a8a69d")
    for _ in range(style.lines):
        draw.line(
            (0, line_rng.randrange(height), width - 1, line_rng.randrange(height)),
            fill="#88887d",
        )

    glyphs = []
    for character in answer:
        left, top, right, bottom = font.getbbox(character)
        glyph = Image.new("L", (right - left, bottom - top))
        ImageDraw.Draw(glyph).text((-left, -top), character, font=font, fill=255)
        shear = glyph_rng.uniform(-style.distortion, style.distortion)
        margin = round(abs(shear) * glyph.height)
        glyph = glyph.transform(
            (glyph.width + margin, glyph.height),
            Image.Transform.AFFINE,
            (1, shear, -margin if shear >= 0 else 0, 0, 1, 0),
            resample=Image.Resampling.BICUBIC,
        ).rotate(glyph_rng.uniform(-style.rotation, style.rotation), expand=True,
                 resample=Image.Resampling.BICUBIC)
        glyphs.append(glyph)

    advances = [max(1, glyph.width + style.spacing) for glyph in glyphs]
    offsets = [0]
    for advance in advances[:-1]:
        offsets.append(offsets[-1] + advance)
    strip = Image.new("L", (max(x + g.width for x, g in zip(offsets, glyphs)),
                            max(g.height for g in glyphs)))
    for x, glyph in zip(offsets, glyphs):
        # Combine overlapping glyphs without erasing earlier strokes.
        y = (strip.height - glyph.height) // 2
        box = (x, y, x + glyph.width, y + glyph.height)
        strip.paste(ImageChops.lighter(strip.crop(box), glyph), (x, y))
    strip.thumbnail((width - 4, height - 4), Image.Resampling.LANCZOS)
    image.paste("#292c35", ((width - strip.width) // 2, (height - strip.height) // 2), strip)
    return image, answer


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New directory for PNGs and manifest.json")
    parser.add_argument("--replay", type=Path, help="Use settings saved in a generated manifest")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--randomization", choices=("paired", "legacy"), default="paired")
    parser.add_argument("--count", type=int, default=20)
    parser.add_argument("--length", type=int, default=6)
    parser.add_argument("--width", type=int, default=240)
    parser.add_argument("--height", type=int, default=80)
    parser.add_argument("--font", type=Path)
    parser.add_argument("--font-size", type=int, default=36)
    parser.add_argument("--difficulty", choices=STYLES, default="medium")
    for name, converter in (("rotation", int), ("distortion", float),
                            ("noise", int), ("lines", int), ("spacing", int)):
        parser.add_argument("--" + name, type=converter)
    args = parser.parse_args()
    if args.replay:
        try:
            saved = json.loads(args.replay.read_text(encoding="utf-8"))["config"]
            if isinstance(saved, dict):
                saved = {"randomization": "legacy", **saved}
            keys = set(vars(args)) - {"output", "replay"}
            if not isinstance(saved, dict) or set(saved) != keys:
                raise ValueError("manifest must contain all generation settings")
            settings = [
                f"--{key.replace('_', '-')}={value}"
                for key, value in saved.items() if value is not None
            ]
            # Explicit command-line settings take precedence over saved settings.
            args = parser.parse_args([*settings, *sys.argv[1:]])
        except (OSError, KeyError, TypeError, ValueError) as error:
            parser.error(str(error))
    if min(args.width, args.height) < 8 or min(args.length, args.count, args.font_size) < 1:
        parser.error("dimensions must be at least 8 and length, count and font size must be positive")
    values = asdict(STYLES[args.difficulty])
    for name in values:
        override = getattr(args, name)
        if override is not None:
            values[name] = override
    if min(values["rotation"], values["noise"], values["lines"]) < 0 or not 0 <= values["distortion"] <= 1:
        parser.error("rotation, noise and lines must be nonnegative and distortion must be between 0 and 1")
    font = ImageFont.truetype(args.font, args.font_size) if args.font else ImageFont.load_default(args.font_size)
    args.output.mkdir(parents=True, exist_ok=False)
    rng = random.Random(args.seed)
    samples = []
    for index in range(args.count):
        image, answer = generate(
            rng, args.width, args.height, args.length, font, Style(**values),
            randomization=args.randomization,
        )
        filename = f"{index:06d}.png"
        image.save(args.output / filename)
        samples.append({"image": filename, "expected": answer})
    config = vars(args).copy()
    del config["output"]
    del config["replay"]
    config["font"] = str(args.font) if args.font else None
    config.update(values)
    (args.output / "manifest.json").write_text(
        json.dumps({"config": config, "samples": samples}, indent=2) + "\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
