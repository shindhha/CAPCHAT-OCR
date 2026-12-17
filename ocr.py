"""Recognize a single line of text from local image pixels using Tesseract."""

from dataclasses import dataclass
from io import BytesIO
import os
from pathlib import Path
import subprocess
from time import perf_counter

from PIL import Image, ImageEnhance, ImageFilter


@dataclass(frozen=True)
class Preprocessing:
    grayscale: bool = False
    scale: int = 1
    threshold: int | None = None
    denoise: bool = False
    contrast: float = 1.0


def preprocess(image, settings):
    if settings.grayscale:
        image = image.convert("L")
    if settings.scale != 1:
        image = image.resize(
            (image.width * settings.scale, image.height * settings.scale),
            Image.Resampling.LANCZOS,
        )
    if settings.denoise:
        image = image.filter(ImageFilter.MedianFilter(3))
    if settings.contrast != 1:
        image = ImageEnhance.Contrast(image).enhance(settings.contrast)
    if settings.threshold is not None:
        image = image.convert("L").point(
            [0 if value < settings.threshold else 255 for value in range(256)]
        )
    return image


class OCRError(RuntimeError):
    pass


def run_tesseract(*arguments, pixels=None):
    try:
        result = subprocess.run(
            ["tesseract", *arguments], input=pixels, capture_output=True,
            check=True, timeout=15, env={**os.environ, "OMP_THREAD_LIMIT": "1"},
        )
    except FileNotFoundError as error:
        raise OCRError("Install Tesseract with English language data and add it to PATH.") from error
    except subprocess.TimeoutExpired as error:
        raise OCRError("Tesseract timed out after 15 seconds.") from error
    except subprocess.CalledProcessError as error:
        detail = error.stderr.decode("utf-8", errors="replace").strip()
        raise OCRError(f"Tesseract exited with status {error.returncode}. {detail}") from error
    except OSError as error:
        raise OCRError(f"Could not start Tesseract. {error}") from error
    return result.stdout.decode("utf-8")


def recognize(image, settings=Preprocessing()):
    """Return recognized text and elapsed milliseconds, including preprocessing."""
    start = perf_counter()
    image = preprocess(image, settings)
    # Rebuild from pixels so metadata from the source is never sent to the engine.
    pixels = Image.frombytes(image.mode, image.size, image.tobytes())
    with BytesIO() as buffer:
        pixels.save(buffer, format="PNG")
        output = run_tesseract(
            "stdin", "stdout", "-l", "eng", "--psm", "13",
            "-c", "tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789",
            pixels=buffer.getvalue(),
        )
    return "".join(output.split()), (perf_counter() - start) * 1000


def main():
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path)
    parser.add_argument("--grayscale", action="store_true")
    parser.add_argument("--scale", type=int, choices=range(1, 5), default=1)
    parser.add_argument("--threshold", type=int, metavar="0–255")
    parser.add_argument("--denoise", action="store_true")
    parser.add_argument("--contrast", type=float, default=1)
    args = parser.parse_args()
    if args.threshold is not None and not 0 <= args.threshold <= 255:
        parser.error("threshold must be between 0 and 255")
    if not 0.1 <= args.contrast <= 4:
        parser.error("contrast must be between 0.1 and 4")
    settings = vars(args).copy()
    del settings["image"]
    try:
        with Image.open(args.image) as image:
            prediction, duration = recognize(image.convert("RGB"), Preprocessing(**settings))
    except (OSError, OCRError, Image.DecompressionBombError) as error:
        parser.error(str(error))
    print(f"{prediction}\n{duration:.2f} ms")


if __name__ == "__main__":
    main()
