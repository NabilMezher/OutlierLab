"""Rerun completed OutlierLab detectors using the adjacent report.json.

Install OutlierLab and the captured dependency versions first. Run this
script from any working directory. Runtime is intentionally not compared.
"""
from dataclasses import asdict
import json
from pathlib import Path

import pandas as pd

from outlierlab.core.events import Event
from outlierlab.core.metrics import score
from outlierlab.core.runner import create_detector
from outlierlab.core.seeding import set_global_seed


def main():
    folder = Path(__file__).resolve().parent
    report = json.loads((folder / "report.json").read_text(encoding="utf-8"))
    if report["schema_version"] != 1:
        raise ValueError("Unsupported OutlierLab report schema")
    settings = report["settings"]
    signal = report["signal"]
    # Values already contain the analysis signal after preprocessing.
    series = pd.Series(signal["values"], dtype=float, name=settings["value_col"])
    if signal["timestamps"] is not None:
        index = pd.to_datetime(signal["timestamps"], utc=signal["timezone"] is not None)
        series.index = index.tz_convert(signal["timezone"]) if signal["timezone"] else index
    events = [Event(**event) for event in report["events"]]
    specs = {spec["key"]: spec for spec in report["detectors"]}
    actual_scores = {}
    skipped = {}
    for key, original in report["results"].items():
        if original["status"] != "done":
            skipped[key] = original["status"]
            continue
        set_global_seed(settings["seed"])
        result = create_detector(key).fit_detect(
            series, seed=settings["seed"], **specs[key]["params"]
        )
        actual_scores[key] = asdict(score(result, events, settings["tolerance"]))
    expected_scores = {key: value for key, value in report["scores"].items() if value is not None}
    output = {"scores": actual_scores, "skipped": skipped}
    (folder / "reproduced_scores.json").write_text(
        json.dumps(output, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    if actual_scores != expected_scores:
        raise RuntimeError(
            "Reproduced scores differ from report.json. Check the saved data, "
            "settings and dependency versions. See reproduced_scores.json."
        )
    print(f"Reproduced scores for {len(actual_scores)} completed detector(s).")
    if skipped:
        print(f"Skipped {len(skipped)} non-completed run(s); their statuses remain in report.json.")


if __name__ == "__main__":
    main()
