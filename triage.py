"""Compare two transparent alert policies on ordered synthetic device events."""

import argparse
import csv
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent


def load_events(path):
    groups = defaultdict(list)
    with path.open(encoding="utf-8-sig", newline="") as stream:
        for line, row in enumerate(csv.DictReader(stream), 2):
            key, kind, dest = (row[k].strip() for k in ("scenario", "kind", "destination"))
            size = int(row["kb"])
            if not key or kind not in {"transfer", "failed_login", "login_ok"}:
                raise ValueError(f"Invalid scenario or event at line {line}")
            if kind == "transfer":
                if not dest or size < 0:
                    raise ValueError(f"Invalid transfer at line {line}")
            elif size or dest:
                raise ValueError(f"Unexpected login payload at line {line}")
            groups[key].append((kind, dest, size))
    if not groups:
        raise ValueError("No events")
    return groups


def reasons(events, contextual, threshold=1500):
    """Return unique alert reasons. An empty set means no alert."""
    flags = set()
    failures = 0
    for kind, dest, size in events:
        if kind == "failed_login":
            failures += 1
            if contextual and failures >= 4:
                flags.add("failed login burst")
        elif kind == "login_ok":
            failures = 0
        elif kind == "transfer":
            if contextual and dest not in {"ward", "backup"}:
                flags.add("unknown destination")
            if size >= threshold and not (contextual and dest == "backup"):
                flags.add("large transfer")
    return flags


def score(predictions, truth):
    if predictions.keys() != truth.keys():
        raise ValueError("Scenario IDs must match in events and truth")
    counts = dict.fromkeys(("TP", "FP", "TN", "FN"), 0)
    outcomes = {}
    for key, flags in predictions.items():
        actual = truth[key]
        outcome = ("T" if bool(flags) == actual else "F") + ("P" if flags else "N")
        counts[outcome] += 1
        outcomes[key] = outcome
    return counts, outcomes


def percent(num, denom):
    return f"{num / denom:.1%}" if denom else "N/A"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--events", type=Path, default=HERE / "events.csv")
    parser.add_argument("--truth", type=Path, default=HERE / "truth.csv")
    parser.add_argument("--threshold", type=int, default=1500, help="minimum KB per transfer")
    args = parser.parse_args()
    if args.threshold <= 0:
        parser.error("threshold must be positive")
    try:
        groups = load_events(args.events)
        truth = {}
        with args.truth.open(encoding="utf-8-sig", newline="") as stream:
            for row in csv.DictReader(stream):
                key = row["scenario"].strip()
                if key in truth or row["label"] not in {"normal", "suspicious"}:
                    raise ValueError(f"Duplicate ID or invalid label for {key}")
                truth[key] = row["label"] == "suspicious"
        for contextual in (False, True):
            predictions = {k: reasons(v, contextual, args.threshold) for k, v in groups.items()}
            counts, outcomes = score(predictions, truth)
            print("\nContext rule" if contextual else "Size rule")
            for key, flags in predictions.items():
                print(f"{key:12} {outcomes[key]}  {', '.join(sorted(flags)) or 'no alert'}")
            tp, fp, tn, fn = (counts[k] for k in ("TP", "FP", "TN", "FN"))
            print(f"TP={tp} FP={fp} TN={tn} FN={fn}")
            print("Precision", percent(tp, tp + fp), "Recall", percent(tp, tp + fn),
                  "F1", percent(2 * tp, 2 * tp + fp + fn), "FPR", percent(fp, fp + tn))
    except (OSError, KeyError, ValueError, AttributeError, TypeError, csv.Error) as exc:
        parser.error(f"Check CSV input: {exc}")


if __name__ == "__main__":
    main()
