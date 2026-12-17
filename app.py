"""Local browser interface for generating and recognizing synthetic text fixtures."""

import base64
from html import escape
from io import BytesIO
import json
import random
import secrets
from urllib.parse import parse_qs
from wsgiref.simple_server import make_server

from PIL import Image, ImageFont

from captcha import STYLES, Style, generate
from compare import render as render_comparison
from ocr import OCRError, Preprocessing, recognize
from web_results import dashboard


FIELDS = {
    "seed": ("Seed", 42, -(2**63), 2**63 - 1),
    "length": ("Characters", 6, 1, 20),
    "width": ("Width", 240, 32, 1000),
    "height": ("Height", 80, 24, 400),
    "font_size": ("Font size", 36, 8, 120),
    "rotation": ("Rotation", None, 0, 180),
    "distortion": ("Distortion", None, 0, 1),
    "noise": ("Noise points", None, 0, 5000),
    "lines": ("Interference lines", None, 0, 100),
    "spacing": ("Character spacing", None, -40, 100),
}


def render(query):
    values = {}
    action = query.get("action", [""])[0]
    difficulty = query.get("difficulty", ["medium"])[0]
    if difficulty not in STYLES:
        raise ValueError("Choose a supported difficulty.")
    style = STYLES[difficulty]
    controls = []
    for name, (label, default, minimum, maximum) in FIELDS.items():
        supplied = query.get(name, [""])[0]
        converter = float if name == "distortion" else int
        if supplied:
            try:
                value = converter(supplied)
            except ValueError:
                raise ValueError(f"{label} must be a number.") from None
        else:
            value = getattr(style, name) if default is None else default
        if not minimum <= value <= maximum:
            raise ValueError(f"{label} must be between {minimum} and {maximum}.")
        if name == "seed" and action == "new":
            new_seed = secrets.randbits(63)
            while new_seed == value:
                new_seed = secrets.randbits(63)
            value = new_seed
        values[name] = value
        step = ' step="any"' if name == "distortion" else ""
        controls.append(
            f'<label>{label}<input type="number" name="{name}" min="{minimum}" '
            f'max="{maximum}"{step} value="{value if supplied or default is not None else ""}"'
            f' placeholder="{value}"></label>'
        )
    options = "".join(
        f'<option{" selected" if name == difficulty else ""}>{name}</option>' for name in STYLES
    )
    font = ImageFont.load_default(values["font_size"])
    image, answer = generate(
        random.Random(values["seed"]), values["width"], values["height"], values["length"],
        font, Style(*(values[key] for key in ("rotation", "distortion", "noise", "lines", "spacing"))),
    )
    png = BytesIO()
    image.save(png, format="PNG")
    uri = "data:image/png;base64," + base64.b64encode(png.getvalue()).decode("ascii")
    snapshot = "".join(
        f'<input type="hidden" name="{name}" value="{value}">'
        for name, value in {"difficulty": difficulty, **values}.items()
        if name in ("difficulty", "seed") or name in query
    )
    settings = Preprocessing(
        grayscale="grayscale" in query,
        scale=int(query.get("scale", ["1"])[0]),
        threshold=int(query["threshold"][0]) if "threshold" in query else None,
        denoise="denoise" in query,
        contrast=float(query.get("contrast", ["1"])[0]),
    )
    if not 1 <= settings.scale <= 4 or not 0.1 <= settings.contrast <= 4:
        raise ValueError("Scale must be 1–4 and contrast must be 0.1–4.")
    if settings.threshold is not None and not 0 <= settings.threshold <= 255:
        raise ValueError("Threshold must be 0–255.")
    feedback = ""
    if action == "ocr":
        try:
            with Image.open(png) as displayed:
                raw = recognize(displayed)
                runs = [("Original", raw)]
                if settings != Preprocessing():
                    runs.append(("Preprocessed", recognize(displayed, settings)))
            feedback = "".join(
                f'<p><strong>{label}</strong> <output>{escape(text) if text else "(no text)"}'
                f' · {"Exact match" if text == answer else "No match"} · {duration:.2f} ms'
                f'</output></p>'
                for label, (text, duration) in runs
            )
        except OCRError as error:
            feedback = f'<p role="alert">{escape(str(error))}</p>'
    return f"""<!doctype html>
<html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Synthetic CAPTCHA lab</title>
<style>
body {{font:1rem system-ui;color:#182735;background:#f0f5fa;margin:0}}
main {{max-width:58rem;margin:auto;padding:clamp(1rem,4vw,3rem)}}
section,form {{background:white;border:1px solid #aebdc9;border-radius:.75rem;padding:1.25rem}}
form {{display:grid;grid-template-columns:repeat(auto-fit,minmax(10rem,1fr));gap:1rem;margin-bottom:1rem}}
label {{display:grid;gap:.35rem;align-content:start}}
input,select,button {{font:inherit;padding:.45rem;border:1px solid #63798c;border-radius:.375rem}}
button {{background:#173f67;color:white;align-self:end;cursor:pointer}}
section {{grid-column:1/-1}}
img {{display:block;max-width:100%;height:auto}}
</style>
<main><h1>Synthetic CAPTCHA lab</h1><p><a href="/statistics">Benchmark statistics</a> · <a href="/results">Basic report comparison</a></p>
<form><label>Difficulty<select name="difficulty">{options}</select></label>
{''.join(controls)}<button name="action" value="new">New CAPTCHA</button>
<button name="action" value="generate">Generate with seed</button>
</form>
<section><img alt="Generated CAPTCHA" src="{uri}">
<p>Expected answer <strong id="expected">{answer}</strong></p>
<a href="{uri}" download="captcha.png">Download PNG</a>
<form method="post">
{snapshot}
<label><span>Grayscale <input type="checkbox" name="grayscale"{" checked" if settings.grayscale else ""}></span></label>
<label>Resize factor <input type="number" name="scale" min="1" max="4" value="{settings.scale}"></label>
<label>Threshold <input type="number" name="threshold" min="0" max="255" placeholder="Off"
 value="{settings.threshold if settings.threshold is not None else ""}"></label>
<label><span>Median noise reduction <input type="checkbox" name="denoise"{" checked" if settings.denoise else ""}></span></label>
<label>Contrast factor <input type="number" name="contrast" min="0.1" max="4" step="any" value="{settings.contrast}"></label>
<button name="action" value="ocr">Run OCR</button>
</form>
<div aria-live="polite">{feedback}</div>
</section></main></html>"""


def results_page(environ):
    if environ["REQUEST_METHOD"] == "GET":
        return "200 OK", """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Evaluation results</title><main><h1>Evaluation results</h1>
<p><a href="/">Generate fixtures</a></p>
<form method="post"><p><label>Evaluation report JSON<br>
<textarea name="report" rows="8" cols="44" required></textarea></label></p>
<p><label>Comparison report JSON (optional)<br>
<textarea name="report" rows="8" cols="44"></textarea></label></p>
<button>Show results</button></form></main></html>"""
    if environ["REQUEST_METHOD"] != "POST":
        return "405 Method Not Allowed", "<h1>Method not allowed</h1>"
    try:
        length = int(environ.get("CONTENT_LENGTH") or "0")
        if not 0 < length <= 8_000_000:
            raise ValueError("Submit a report form no larger than 8 MB.")
        form = parse_qs(environ["wsgi.input"].read(length).decode("utf-8"), max_num_fields=2)
        reports = [
            (f"Report {number}", json.loads(value))
            for number, value in enumerate(form.get("report", []), 1) if value.strip()
        ]
        if not reports:
            raise ValueError("Enter an evaluation report.")
        return "200 OK", render_comparison(reports)
    except (ValueError, TypeError, KeyError, OverflowError, RecursionError) as error:
        return "400 Bad Request", (
            f'<h1>Invalid report</h1><p>{escape(str(error))}</p><a href="/results">Back to results</a>'
        )


def application(environ, start_response):
    if environ["PATH_INFO"] in ("/statistics", "/statistics/example", "/statistics/analyze"):
        return dashboard(environ, start_response)
    if environ["PATH_INFO"] == "/results":
        status, body = results_page(environ)
    elif environ["PATH_INFO"] != "/":
        status, body = "404 Not Found", "<h1>Page not found</h1>"
    elif environ["REQUEST_METHOD"] not in ("GET", "POST"):
        status, body = "405 Method Not Allowed", "<h1>Method not allowed</h1>"
    else:
        try:
            if environ["REQUEST_METHOD"] == "POST":
                length = int(environ.get("CONTENT_LENGTH") or "0")
                if not 0 < length <= 4096:
                    raise ValueError("Submit OCR settings no larger than 4 KB.")
                payload = environ["wsgi.input"].read(length).decode("utf-8")
                query = parse_qs(payload, max_num_fields=len(FIELDS) + 7)
                if query.get("action") != ["ocr"]:
                    raise ValueError("Choose Run OCR.")
            else:
                query = parse_qs(environ["QUERY_STRING"], max_num_fields=len(FIELDS) + 2)
                if query.get("action") == ["ocr"]:
                    raise ValueError("Use the Run OCR form.")
            status, body = "200 OK", render(query)
        except ValueError as error:
            status = "400 Bad Request"
            body = f'<h1>Invalid settings</h1><p>{escape(str(error))}</p><a href="/">Reset settings</a>'
    result = body.encode("utf-8")
    start_response(status, [("Content-Type", "text/html; charset=utf-8"),
                            ("Content-Length", str(len(result)))])
    return [result]


if __name__ == "__main__":
    with make_server("127.0.0.1", 8000, application) as server:
        print("http://127.0.0.1:8000", flush=True)
        server.serve_forever()
