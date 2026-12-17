import json
from shutil import which
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from threading import Thread
from tempfile import TemporaryDirectory
from wsgiref.simple_server import make_server

from playwright.sync_api import sync_playwright, expect
from app import application
from test_report_stats import fixture

with TemporaryDirectory() as temp, make_server("127.0.0.1", 0, application) as server:
    Thread(target=server.serve_forever, daemon=True).start()
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path=which("google-chrome") or which("chromium"))
            page = browser.new_page(viewport={"width": 390, "height": 850})
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(f"http://127.0.0.1:{server.server_port}/statistics")
            page.get_by_role("button", name="Load seed 42 example").click()
            expect(page.locator("tbody tr")).to_have_count(34)
            expect(page.get_by_role("status")).to_contain_text("680 attempts")
            first = Path(temp) / "test-first.json"
            second = Path(temp) / "test-second.json"
            first.write_text(json.dumps(fixture(1, 0, 50000)))
            second.write_text(json.dumps(fixture(2, 50000, 100000)))
            page.locator("input[type=file]").set_input_files([str(first), str(second)])
            page.get_by_role("button", name="Analyze selected files").click()
            expect(page.get_by_role("status")).to_contain_text("100,000 attempts")
            expect(page.locator("tbody tr")).to_have_count(1)
            with page.expect_download() as downloaded:
                page.get_by_role("button", name="Download stats JSON").click()
            data = json.loads(downloaded.value.path().read_text())
            assert data[0]["attempts"] == 100000 and data[0]["exact_rate"] == .5
            assert not errors, errors
            print("Browser passed: mobile viewport, example, 100k attempts, and export.")
    finally:
        server.shutdown()
