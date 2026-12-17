"""Descriptive statistics for saved results. No recognition or network access."""
from dataclasses import dataclass, field
import json
from math import ceil, isfinite, sqrt
from pathlib import Path
import re
from statistics import median


def wilson(successes, n):
    if not n:
        return None
    z = 1.959963984540054
    p = successes / n
    scale = 1 + z * z / n
    center = (p + z * z / (2 * n)) / scale
    radius = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / scale
    return (0.0 if successes == 0 else center - radius,
            1.0 if successes == n else center + radius)


@dataclass
class Group:
    config: dict
    source: str = ""
    count: int = 0
    exact: int = 0
    similarity: float = 0
    times: list = field(default_factory=list)
    seeds: set = field(default_factory=set)
    seen: dict = field(default_factory=dict)
    duplicates: int = 0
    verified_identifiers: bool = True

    def summarize(self):
        ordered = sorted(self.times)
        n = len(ordered)
        return {
            "condition": " / ".join(str(self.config.get(key, default)) for key, default in
                                    (("difficulty", "unspecified"), ("variation", "preset"),
                                     ("preprocessing_method", "supplied predictions"))),
            "source": self.source,
            "settings": self.config,
            "seeds": sorted(self.seeds, key=str),
            "attempts": self.count,
            "exact": self.exact,
            "exact_rate": self.exact / self.count,
            "wilson_95": wilson(self.exact, self.count),
            "character_similarity": self.similarity / self.count,
            "timed": n,
            "median_ms": median(ordered) if n else None,
            "p95_ms": ordered[ceil(.95 * n) - 1] if n else None,
            "duplicates": self.duplicates,
            "verified_identifiers": self.verified_identifiers,
        }


def add_report(groups, report, origin, source):
    config = report["config"]
    rows = report["samples"]
    if not isinstance(config, dict) or not isinstance(rows, list) or not rows:
        raise ValueError("Expected settings and a non-empty list of samples")
    settings = {key: value for key, value in config.items() if key not in {"seed", "count"}}
    # External predictions have no provenance for the recognition method.
    # Do not silently pool them across files, even if the generator settings match.
    pool = None if all(settings.get(key) for key in ("ocr", "preprocessing_method")) else origin
    key = json.dumps([pool, settings], sort_keys=True, allow_nan=False)
    group = groups.setdefault(key, Group(settings, "" if pool is None else source))
    seed = config.get("seed")
    if seed is not None:
        if type(seed) is not int:
            raise ValueError("Expected an integer seed")
        group.seeds.add(seed)
    for row in rows:
        expected, predicted = row["expected"], row["predicted"]
        exact, distance = row["exact_match"], row["edit_distance"]
        if not isinstance(expected, str) or not isinstance(predicted, str):
            raise ValueError("Expected sample text strings")
        length = max(len(expected), len(predicted), 1)
        if (type(exact) is not bool or exact != (expected == predicted)
                or type(distance) is not int or not 0 <= distance <= length
                or exact != (distance == 0)):
            raise ValueError("Inconsistent exact match or edit distance in saved data")
        ms = row.get("processing_time_ms")
        if ms is not None and (type(ms) not in (int, float) or not isfinite(ms) or ms < 0):
            raise ValueError("Expected a finite, non-negative timing")
        digest = row.get("source_pixel_sha256")
        if isinstance(digest, str) and re.fullmatch(r"[a-fA-F0-9]{64}", digest):
            digest = digest.lower()
            result = (expected, predicted, distance)
            if digest in group.seen:
                if group.seen[digest] != result:
                    raise ValueError("Conflicting outcomes for duplicate input pixels under the same settings")
                group.duplicates += 1
                continue
            group.seen[digest] = result
        else:
            group.verified_identifiers = False
        group.count += 1
        group.exact += exact
        group.similarity += 1 - distance / length
        if ms is not None:
            group.times.append(ms)


def summarize_documents(documents):
    groups = {}
    for number, (name, data) in enumerate(documents, 1):
        try:
            if not isinstance(data, dict):
                raise ValueError("Expected a report object")
            reports = data.get("reports", [data])
            if not isinstance(reports, list) or not reports:
                raise ValueError("Expected at least one report")
            for index, report in enumerate(reports, 1):
                add_report(groups, report, [number, index], name)
        except (ValueError, TypeError, KeyError) as error:
            raise ValueError(f"{name}: {error}") from error
    return [group.summarize() for group in groups.values()]


def read_documents(paths):
    seen_files = set()
    for path in paths:
        path = Path(path).resolve()
        if path in seen_files:
            continue
        seen_files.add(path)
        try:
            with path.open(encoding="utf-8-sig") as file:
                data = json.load(file)
        except (OSError, ValueError) as error:
            raise ValueError(f"{path.name}: {error}") from error
        yield path.name, data


def summarize_files(paths):
    return summarize_documents(read_documents(paths))
