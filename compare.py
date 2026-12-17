"""Compare offline evaluation reports in a standalone HTML table and chart."""

import argparse
from html import escape
import json
from pathlib import Path


def expand_reports(reports):
    for path, report in reports:
        if "reports" not in report:
            yield path, report
            continue
        for run in report["reports"]:
            config = run["config"]
            yield f"{path} / {config['variation']} / {config['preprocessing_method']}", run


def render(reports):
    rows = []
    settings = []
    for path, report in expand_reports(reports):
        metrics = []
        for key in ("exact_match_accuracy", "character_accuracy"):
            value = report[key]
            if not 0 <= value <= 1:
                raise ValueError(f"{key} must be between 0 and 1")
            metrics.append(
                f'<td><meter min="0" max="1" value="{value}"></meter> {value:.1%}</td>'
            )
        config = report["config"]
        difficulty = escape(str(config["difficulty"]))
        settings.append(
            f"<details><summary>{escape(str(path))}</summary>"
            f"<pre>{escape(json.dumps(config, indent=2, sort_keys=True))}</pre></details>"
        )
        duration = report.get("average_processing_time_ms")
        duration_label = f"{duration:.2f} ms" if duration is not None else "Unavailable"
        rows.append(
            f"<tr><th scope='row'>{escape(str(path))}</th><td>{difficulty}</td>"
            f"<td>{len(report['samples'])}</td>{''.join(metrics)}<td>{duration_label}</td></tr>"
        )
    return (
        '<!doctype html><html lang="en"><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        '<title>CAPTCHA evaluation results</title>'
        '<style>body{font:16px system-ui;margin:2rem}table{border-collapse:collapse}'
        'td,th{text-align:left;padding:.6rem;border-bottom:1px solid #aaa}'
        'meter{width:7rem;vertical-align:middle}</style>'
        '<h1>CAPTCHA evaluation results</h1><table><thead><tr>'
        '<th scope="col">Report</th><th scope="col">Difficulty</th><th scope="col">Images</th>'
        '<th scope="col">Exact match</th><th scope="col">Character accuracy</th>'
        '<th scope="col">Mean processing time</th>'
        '</tr></thead><tbody>' + ''.join(rows) + '</tbody></table>'
        '<h2>Run settings</h2>' + ''.join(settings) + '</html>'
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reports", nargs="+", type=Path)
    args = parser.parse_args()
    try:
        print(render([
            (path, json.loads(path.read_text(encoding="utf-8"))) for path in args.reports
        ]))
    except (OSError, KeyError, TypeError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
