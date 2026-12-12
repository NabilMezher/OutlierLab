"""Rerun completed OutlierLab detectors using the adjacent report.json.

Install OutlierLab and the captured dependency versions first. Run this
script from any working directory. Runtime is intentionally not compared.
"""
from dataclasses import asdict
import json
from pathlib import Path

import pandas as pd

from outlierlab.core.events import Event
from outlierlab.core.metrics import PR_AUC_RULE, pr_evaluation_settings, pr_summary, score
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
    has_pr = "pr_auc" in report
    actual_pr_auc = dict.fromkeys(report["results"])
    actual_pr_curves = dict.fromkeys(report["results"])
    if has_pr:
        evaluation = report["pr_evaluation"]
        if evaluation["area_rule"] != PR_AUC_RULE:
            raise ValueError("Unsupported PR-AUC integration rule")
        if evaluation["threshold_rule"] != pr_evaluation_settings()["threshold_rule"]:
            raise ValueError("Unsupported PR sweep threshold rule")
    for key, original in report["results"].items():
        if original["status"] != "done":
            skipped[key] = original["status"]
            continue
        set_global_seed(settings["seed"])
        result = create_detector(key).fit_detect(
            series, seed=settings["seed"], **specs[key]["params"]
        )
        actual_scores[key] = asdict(score(result, events, settings["tolerance"]))
        if has_pr:
            summary = pr_summary(
                result, events, settings["tolerance"], n_rows=len(series),
                levels=evaluation["contamination_levels"],
            )
            actual_pr_auc[key] = summary.auc
            actual_pr_curves[key] = (
                [list(point) for point in summary.points] if summary.auc is not None else None
            )
    expected_scores = {key: value for key, value in report["scores"].items() if value is not None}
    output = {"scores": actual_scores, "skipped": skipped}
    if has_pr:
        output.update(pr_auc=actual_pr_auc, pr_curves=actual_pr_curves)
    (folder / "reproduced_scores.json").write_text(
        json.dumps(output, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    if actual_scores != expected_scores:
        raise RuntimeError(
            "Reproduced scores differ from report.json. Check the saved data, "
            "settings and dependency versions. See reproduced_scores.json."
        )
    if has_pr and (actual_pr_auc != report["pr_auc"] or actual_pr_curves != report["pr_curves"]):
        raise RuntimeError(
            "Reproduced PR curves or PR-AUC differ from report.json. "
            "Check the sweep settings and dependency versions. See reproduced_scores.json."
        )
    print(f"Reproduced scores for {len(actual_scores)} completed detector(s).")
    if has_pr:
        print("Verified saved PR curves and sampled PR-AUC.")
    if skipped:
        print(f"Skipped {len(skipped)} non-completed run(s); their statuses remain in report.json.")


if __name__ == "__main__":
    main()
