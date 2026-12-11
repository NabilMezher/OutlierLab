# Pump case study on OutlierLab v1.1.0

This capsule replaces the earlier v1.0.0 pump experiment. It uses the unchanged bundled 600-row CSV, adds the variance-change label at row 400, and scores all ten detectors with release defaults, seed 42 and tolerance 6. The two change events and three anomaly events are stored in `report.json`.

## Reproduce

Use Python 3.11.8 for the captured environment. Create a fresh environment, activate it, then run:

```sh
python -m pip install -r pip_freeze.txt
python reproduce_run.py
```

Run these commands from this directory. Installing `outlierlab==1.1.0` alone is sufficient to access the API; the freeze file also pins the dependencies used here. The script checks event metrics, PR curves and sampled event-level PR-AUC for all ten completed detectors. Runtime is deliberately not compared. Success is captured in `reproduction-output.txt`; the recomputed values are in `reproduced_scores.json`.

## Evidence and manuscript text

- `results-table.csv` and `study_results.json`: full-precision Table 3 values.
- `paper-section.md`: replacement section 4.1, Table 3 and table notes. Renumber to section 3.1 when assembling the official five-section manuscript.
- `comparison.png` and `pr_curves.png`: actual exported plots.
- `protocol.json`: release commit, expected PyPI wheel digest, machine, settings, dataset digest and integration rule.
- `run-output.txt`: actual detector run output and Isolation Forest sensitivity at tolerances 0, 6 and 12.
- `tolerance_sensitivity.json`: that sensitivity check in structured form.
- `sha256.json`: SHA-256 checksums of every other capsule file.

All changepoint methods found row 150 and missed row 400 within tolerance 6. Their denominator is two. Anomaly results use three reference events. PR-AUC is the release's sampled average-precision step rule, not the earlier trapezoid implementation. The data are synthetic; these results do not demonstrate real equipment performance or advance warning.

The pump dataset and OutlierLab are MIT licensed; see `OutlierLab-LICENSE.txt`. This revision updates case 1 only. Cases 2 and 3 retain their separately documented protocols until their assigned reruns.
