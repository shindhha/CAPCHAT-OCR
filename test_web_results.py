from io import BytesIO
import json
import unittest
from unittest.mock import patch

from app import application
from test_report_stats import fixture


def request(path, method="GET", body=None, size=None):
    raw = json.dumps(body).encode() if body is not None else b""
    response = {}
    def start(status, headers):
        response.update(status=status, headers=dict(headers))
    output = b"".join(application({
        "PATH_INFO": path, "REQUEST_METHOD": method, "QUERY_STRING": "",
        "CONTENT_TYPE": "application/json", "CONTENT_LENGTH": str(len(raw) if size is None else size),
        "wsgi.input": BytesIO(raw),
    }, start))
    return response["status"], response["headers"], output


class TestDashboard(unittest.TestCase):
    def test_dashboard_and_example_do_not_call_ocr(self):
        with patch("app.recognize", side_effect=AssertionError("Unexpected recognition")):
            status, _, page = request("/statistics")
            self.assertEqual(status, "200 OK")
            self.assertIn(b"Load seed 42 example", page)
            status, _, body = request("/statistics/example")
        rows = json.loads(body)["rows"]
        self.assertEqual(status, "200 OK")
        self.assertEqual(len(rows), 34)
        self.assertEqual(sum(row["attempts"] for row in rows), 680)

    def test_import_100000_attempts_from_multiple_reports(self):
        docs = [
            {"name": "a.json", "data": fixture(1, 0, 50000)},
            {"name": "b.json", "data": fixture(2, 50000, 100000)},
        ]
        status, headers, body = request("/statistics/analyze", "POST", docs)
        self.assertEqual(status, "200 OK")
        self.assertEqual(headers["Cache-Control"], "no-store")
        row, = json.loads(body)["rows"]
        self.assertEqual(row["attempts"], 100000)
        self.assertEqual(row["exact_rate"], .5)
        self.assertEqual(row["p95_ms"], 19)

    def test_bad_input_and_unsupported_methods(self):
        for body, size in (([], None), ([{}], None), ([], 32_000_001)):
            with self.subTest(body=body, size=size):
                status, _, payload = request("/statistics/analyze", "POST", body, size)
                self.assertEqual(status, "400 Bad Request")
                self.assertIn("error", json.loads(payload))
        status, headers, _ = request("/statistics/analyze")
        self.assertEqual(status, "405 Method Not Allowed")
        self.assertEqual(headers["Allow"], "POST")


if __name__ == "__main__":
    unittest.main()
