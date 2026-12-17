"""Score supplied predictions against a synthetic CAPTCHA fixture manifest."""

import argparse
import json
from math import isfinite
from pathlib import Path
from statistics import mean


def edit_distance(expected, predicted):
    previous = list(range(len(predicted) + 1))
    for index, expected_character in enumerate(expected, start=1):
        current = [index]
        for column, predicted_character in enumerate(predicted, start=1):
            current.append(min(
                previous[column] + 1,
                current[-1] + 1,
                previous[column - 1] + (expected_character != predicted_character),
            ))
        previous = current
    return previous[-1]


def score(manifest, predictions, timings=None):
    samples = manifest["samples"]
    if not samples or {sample["image"] for sample in samples} != set(predictions):
        raise ValueError("Provide exactly one prediction for every image in a nonempty manifest.")
    if timings is not None and (
        not isinstance(timings, dict)
        or set(timings) != set(predictions)
        or any(type(value) not in (int, float) or not isfinite(value) or value < 0
               for value in timings.values())
    ):
        raise ValueError("Provide one finite, nonnegative duration in milliseconds for each image.")
    rows = []
    for sample in samples:
        expected = sample["expected"]
        predicted = predictions[sample["image"]]
        if not isinstance(predicted, str):
            raise ValueError("Predictions must be strings.")
        rows.append({
            **sample,
            "predicted": predicted,
            "exact_match": expected == predicted,
            "edit_distance": edit_distance(expected, predicted),
        })
    report = {
        "config": manifest["config"],
        "exact_match_accuracy": mean(row["exact_match"] for row in rows),
        "character_accuracy": mean(
            1 - row["edit_distance"] / max(len(row["expected"]), len(row["predicted"]), 1)
            for row in rows
        ),
        "samples": rows,
    }
    if timings is not None:
        for row in rows:
            row["processing_time_ms"] = timings[row["image"]]
        report["average_processing_time_ms"] = mean(timings.values())
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("predictions", type=Path)
    parser.add_argument("--timings", type=Path, help="JSON object of durations in milliseconds by filename")
    args = parser.parse_args()
    try:
        report = score(
            json.loads(args.manifest.read_text(encoding="utf-8")),
            json.loads(args.predictions.read_text(encoding="utf-8")),
            json.loads(args.timings.read_text(encoding="utf-8")) if args.timings else None,
        )
    except (OSError, ValueError, TypeError, KeyError, OverflowError) as error:
        parser.error(str(error))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
