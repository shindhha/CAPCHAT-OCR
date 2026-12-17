import random
import unittest

from PIL import ImageFont

from captcha import STYLES, generate
from evaluate import score


class CaptchaTests(unittest.TestCase):
    def test_seed_reproduces_image_and_answer(self):
        font = ImageFont.load_default(36)
        for style in STYLES.values():
            first, answer = generate(random.Random(123), 240, 80, 6, font, style)
            second, repeated = generate(random.Random(123), 240, 80, 6, font, style)
            self.assertEqual(first.size, (240, 80))
            self.assertRegex(answer, r"^[A-Z0-9]{6}$")
            self.assertEqual(answer, repeated)
            self.assertEqual(first.tobytes(), second.tobytes())
            self.assertGreater(len(first.getcolors(maxcolors=240 * 80)), 1)

    def test_score(self):
        manifest = {
            "config": {},
            "samples": [
                {"image": "a.png", "expected": "ABC"},
                {"image": "b.png", "expected": "ABC"},
            ],
        }
        result = score(manifest, {"a.png": "ABC", "b.png": "AB"})
        self.assertEqual(result["exact_match_accuracy"], 0.5)
        self.assertAlmostEqual(result["character_accuracy"], 5 / 6)
        timed = score(manifest, {"a.png": "ABC", "b.png": "AB"},
                      {"a.png": 10, "b.png": 30})
        self.assertEqual(timed["average_processing_time_ms"], 20)
        self.assertEqual(timed["samples"][0]["processing_time_ms"], 10)
        with self.assertRaises(ValueError):
            score(manifest, {"a.png": "ABC", "b.png": "AB"}, {"a.png": 10})
        with self.assertRaises(ValueError):
            score(manifest, {"a.png": "ABC"})


if __name__ == "__main__":
    unittest.main()
