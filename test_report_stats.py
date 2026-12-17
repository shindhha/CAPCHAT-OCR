import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from report_stats import summarize_files, wilson


def fixture(seed, first, last):
    return {"config": {"seed": seed, "difficulty": "test", "count": last-first,
                       "ocr": "test engine", "preprocessing_method": "raw"},
            "samples": [
                {"expected": "AB", "predicted": "AB" if i % 2 == 0 else "A",
                 "exact_match": i % 2 == 0, "edit_distance": i % 2,
                 "source_pixel_sha256": f"{i:064x}", "processing_time_ms": 1 + i % 20}
                for i in range(first, last)
            ]}


class TestReports(unittest.TestCase):
    def setUp(self):
        self.directory = Path(self.enterContext(TemporaryDirectory()))

    def save(self, name, data):
        file = self.directory / name
        file.write_text(json.dumps(data), encoding="utf-8")
        return file

    def test_large_multiseed_report_and_deduplication(self):
        a = self.save("a.json", {"reports": [fixture(1, 0, 50000), fixture(2, 50000, 100000)]})
        b = self.save("b.json", fixture(3, 0, 50))
        row, = summarize_files([a, b, a])
        self.assertEqual(row["attempts"], 100000)
        self.assertEqual(row["duplicates"], 50)
        self.assertEqual(row["exact_rate"], .5)
        self.assertEqual(row["character_similarity"], .75)
        self.assertEqual(row["median_ms"], 10.5)
        self.assertEqual(row["p95_ms"], 19)
        self.assertEqual(row["timed"], 100000)

    def test_zero_success_does_not_imply_zero_upper_bound(self):
        low, high = wilson(0, 20)
        self.assertEqual(low, 0)
        self.assertAlmostEqual(high, .161125, places=5)
        self.assertEqual(wilson(20, 20)[1], 1)

    def test_unknown_prediction_methods_stay_separate(self):
        report = fixture(1, 0, 2)
        report["config"].pop("ocr")
        for sample in report["samples"]:
            sample.pop("source_pixel_sha256")
        a, b = [self.save(name, report) for name in ("a.json", "b.json")]
        rows = summarize_files([a, b])
        self.assertEqual(len(rows), 2)
        self.assertFalse(any(row["verified_identifiers"] for row in rows))

    def test_conflicting_duplicates_are_not_silently_counted(self):
        a, b = fixture(1, 0, 2), fixture(1, 0, 2)
        b["samples"][0]["predicted"] = "A"
        b["samples"][0]["exact_match"] = False
        b["samples"][0]["edit_distance"] = 1
        with self.assertRaisesRegex(ValueError, "Conflicting outcomes"):
            summarize_files([self.save("a.json", a), self.save("b.json", b)])

    def test_malformed_and_empty_reports_are_rejected(self):
        for data in ({}, {"reports": []}, {"reports": [None]}):
            with self.subTest(data=data), self.assertRaisesRegex(ValueError, "bad.json"):
                summarize_files([self.save("bad.json", data)])


if __name__ == "__main__":
    unittest.main()
