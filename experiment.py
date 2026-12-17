"""Run paired OCR experiments on locally generated synthetic text."""

import argparse
from dataclasses import asdict, fields, replace
from hashlib import sha256
import json
import platform
import random

import PIL
from PIL import ImageFont

from captcha import STYLES, generate
from evaluate import score
from ocr import OCRError, Preprocessing, recognize, run_tesseract


BASELINE = Preprocessing()
COMBINED = Preprocessing(grayscale=True, scale=2, threshold=128, denoise=True, contrast=1.5)


def experiment(seed, count, difficulties):
    engine = run_tesseract("--version").splitlines()[0]
    font = ImageFont.load_default(36)
    preprocessing_runs = {"raw": BASELINE, "combined": COMBINED}
    for field in fields(COMBINED):
        preprocessing_runs[field.name] = replace(
            BASELINE, **{field.name: getattr(COMBINED, field.name)}
        )

    reports = []
    for difficulty in difficulties:
        style = STYLES[difficulty]
        conditions = [("preset", style, name, settings)
                      for name, settings in preprocessing_runs.items()]
        for field in fields(style):
            if getattr(style, field.name) != 0:
                conditions.append((
                    f"without {field.name}", replace(style, **{field.name: 0}), "raw", BASELINE
                ))

        for variation, style_used, method, settings in conditions:
            rng = random.Random(seed)
            samples, predictions, timings = [], {}, {}
            for index in range(count):
                image, expected = generate(rng, 240, 80, 6, font, style_used)
                filename = f"{index:06d}.png"
                predictions[filename], timings[filename] = recognize(image, settings)
                samples.append({
                    "image": filename,
                    "expected": expected,
                    "source_pixel_sha256": sha256(image.tobytes()).hexdigest(),
                })
            config = {
                "difficulty": difficulty, "variation": variation,
                "preprocessing_method": method, "preprocessing": asdict(settings),
                "seed": seed, "count": count, "randomization": "paired",
                "width": 240, "height": 80, "length": 6, "font": None, "font_size": 36,
                **asdict(style_used), "ocr": engine, "pillow": PIL.__version__,
                "python": platform.python_version(),
            }
            reports.append(score({"config": config, "samples": samples}, predictions, timings))
    return {"reports": reports}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--count", type=int, default=20, help="Images per condition")
    parser.add_argument("--difficulty", nargs="+", choices=STYLES, default=list(STYLES))
    args = parser.parse_args()
    if args.count < 1:
        parser.error("count must be positive")
    try:
        results = experiment(args.seed, args.count, dict.fromkeys(args.difficulty))
    except OCRError as error:
        parser.error(str(error))
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
