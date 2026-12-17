"""Local results-only dashboard for the lab's WSGI server."""
import json
from pathlib import Path

from report_stats import summarize_documents, summarize_files

HERE = Path(__file__).resolve().parent
LIMIT = 32_000_000


def dashboard(environ, start_response):
    path = environ["PATH_INFO"]
    method = environ["REQUEST_METHOD"]
    status = "200 OK"
    mime = "application/json"
    allowed = "POST" if path == "/statistics/analyze" else "GET"
    headers = [("Cache-Control", "no-store"), ("X-Content-Type-Options", "nosniff")]
    try:
        if method != allowed:
            status = "405 Method Not Allowed"
            headers.append(("Allow", allowed))
            body = json.dumps({"error": f"Use {allowed} for this endpoint."})
        elif path == "/statistics":
            mime = "text/html"
            body = (HERE / "statistics.html").read_text(encoding="utf-8")
        elif path == "/statistics/example":
            body = json.dumps({"rows": summarize_files([HERE / "benchmark-seed42.json"])}, allow_nan=False)
        else:
            if environ.get("CONTENT_TYPE", "").split(";", 1)[0] != "application/json":
                raise ValueError("Send saved reports as JSON.")
            size = int(environ.get("CONTENT_LENGTH") or "0")
            if not 0 < size <= LIMIT:
                raise ValueError("Submit JSON reports totaling no more than 32 MB.")
            docs = json.loads(environ["wsgi.input"].read(size))
            if not isinstance(docs, list) or not docs:
                raise ValueError("Select one or more saved reports.")
            body = json.dumps({"rows": summarize_documents(
                (str(doc["name"])[:180], doc["data"]) for doc in docs
            )}, allow_nan=False)
    except (ValueError, KeyError, TypeError, AttributeError, OverflowError, RecursionError, OSError) as exc:
        status = "400 Bad Request"
        mime = "application/json"
        body = json.dumps({"error": str(exc)})
    result = body.encode("utf-8")
    headers += [("Content-Type", mime + "; charset=utf-8"), ("Content-Length", str(len(result)))]
    start_response(status, headers)
    return [result]
