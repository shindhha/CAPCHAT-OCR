import base64
from io import BytesIO
import random
import re
import shutil
import subprocess
import unittest
from unittest.mock import patch
from urllib.parse import urlencode

from PIL import Image, ImageFont

from app import application
from captcha import STYLES, Style, generate
from compare import render
from experiment import experiment
from ocr import Preprocessing, preprocess, recognize


class OCRTests(unittest.TestCase):
    def test_preprocessing_and_pixel_only_engine_input(self):
        image = Image.new("RGB", (20, 10), "white")
        image.info["expected"] = "SECRET"
        image.putpixel((5, 5), (0, 0, 0))
        settings = Preprocessing(True, 2, 120, True, 1.5)
        processed = preprocess(image, settings)
        self.assertEqual(processed.size, (40, 20))
        self.assertEqual(processed.mode, "L")
        self.assertLessEqual(set(processed.getdata()), {0, 255})
        with patch("ocr.run_tesseract", return_value="AB 12\n") as engine:
            text, duration = recognize(image)
        with Image.open(BytesIO(engine.call_args.kwargs["pixels"])) as received:
            self.assertEqual(received.tobytes(), image.tobytes())
            self.assertNotIn("expected", received.info)
        self.assertEqual(text, "AB12")
        self.assertGreaterEqual(duration, 0)

    def test_run_ocr_reuses_displayed_image(self):
        def request(method, query="", form=b""):
            statuses = []
            body = application({
                "PATH_INFO": "/", "REQUEST_METHOD": method, "QUERY_STRING": query,
                "CONTENT_LENGTH": str(len(form)), "wsgi.input": BytesIO(form),
            }, lambda status, headers: statuses.append(status))
            self.assertEqual(statuses, ["200 OK"])
            return b"".join(body).decode()

        display = request("GET", "action=new&difficulty=hard&noise=7")
        expected = re.search(r'id="expected">(\w+)', display)[1]
        snapshot = dict(re.findall(r'type="hidden" name="(\w+)" value="([^"]+)"', display))
        form = urlencode({**snapshot, "action": "ocr", "scale": 2}).encode()
        calls = []

        def fake_recognize(image, settings=Preprocessing()):
            calls.append((image.tobytes(), settings.scale))
            return expected if settings.scale == 1 else "", 5.0

        with patch("app.recognize", side_effect=fake_recognize):
            result = request("POST", form=form)
        png = base64.b64decode(re.search(r'src="data:image/png;base64,([^"]+)', display)[1])
        with Image.open(BytesIO(png)) as image:
            self.assertEqual(calls, [(image.tobytes(), 1), (image.tobytes(), 2)])
        self.assertIn(f"{expected} · Exact match · 5.00 ms", result)
        self.assertIn("(no text) · No match · 5.00 ms", result)

    def test_experiment_pairs_conditions_and_renders_results(self):
        with patch("experiment.run_tesseract", return_value="tesseract test\n"), patch(
            "experiment.recognize", return_value=("", 5.0)
        ):
            result = experiment(42, 2, ["easy", "medium", "hard"])
            self.assertEqual(result, experiment(42, 2, ["easy", "medium", "hard"]))
        reports = result["reports"]
        self.assertEqual(len(reports), 34)
        expected = [row["expected"] for row in reports[0]["samples"]]
        for report in reports:
            self.assertEqual([row["expected"] for row in report["samples"]], expected)
            self.assertEqual(report["exact_match_accuracy"], 0)
            self.assertEqual(report["character_accuracy"], 0)
            self.assertEqual(report["average_processing_time_ms"], 5)
        for difficulty in ("easy", "medium", "hard"):
            preset_runs = [
                report for report in reports if report["config"]["difficulty"] == difficulty
                and report["config"]["variation"] == "preset"
            ]
            self.assertEqual(len(preset_runs), 7)
            self.assertEqual(len({
                tuple(row["source_pixel_sha256"] for row in report["samples"])
                for report in preset_runs
            }), 1)
        self.assertIn("without distortion / raw", render([("Experiment", result)]))

    @unittest.skipUnless(shutil.which("tesseract"), "Tesseract executable unavailable")
    def test_live_tesseract_recognizes_generated_text(self):
        languages = subprocess.check_output(["tesseract", "--list-langs"], text=True)
        if "eng" not in languages.splitlines():
            self.skipTest("Tesseract English language data unavailable")
        image, expected = generate(
            random.Random(123), 300, 100, 6, ImageFont.load_default(48), Style(0, 0, 0, 0, 8),
        )
        text, duration = recognize(image)
        self.assertEqual(text, expected)
        self.assertGreater(duration, 0)


    @unittest.skipUnless(shutil.which("tesseract"), "Tesseract executable unavailable")
    def test_live_tesseract_handles_upscaled_hard_fixture(self):
        languages = subprocess.check_output(["tesseract", "--list-langs"], text=True)
        if "eng" not in languages.splitlines():
            self.skipTest("Tesseract English language data unavailable")
        rng = random.Random(42)
        font = ImageFont.load_default(36)
        # The 17th hard fixture caused an arithmetic exception in page segmentation mode 7.
        for _ in range(17):
            image, _ = generate(rng, 240, 80, 6, font, STYLES["hard"])
        text, duration = recognize(image, Preprocessing(scale=2))
        self.assertRegex(text, r"^[A-Z0-9]*$")
        self.assertGreater(duration, 0)
