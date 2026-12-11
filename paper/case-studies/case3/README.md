# Machine temperature case study on OutlierLab v1.1.0

This capsule replaces the v1.0.0 machine-temperature experiment. It retains all 22,695 original rows, uses four NAB windows with their verified anomaly timestamps as delay references, and runs all ten detectors with seed 42 and tolerance 6. PELT uses L2 costs and KernelCPD a linear kernel, retaining the documented memory overrides on the 8 GiB machine. Other settings are v1.1.0 registry defaults, including standardization and automatic BIC penalties. This is an exploratory comparison with documented overrides, not a default-RBF benchmark.

## Reproduce

Use Python 3.11.8 for the captured environment. Create and activate a fresh environment, then run from this directory:

```sh
python -m pip install -r pip_freeze.txt
python reproduce_run.py
```

The script checks all ten event-score dictionaries and the saved PR curves and sampled PR-AUC. It does not compare runtimes. Successful output is captured in `reproduction-output.txt`; recomputed results are in `reproduced_scores.json`. The complete source signal and detector settings are embedded in `report.json`.

## Annotations and delay

`combined_labels.json` and `combined_windows.json` are the original NAB annotations at commit `ea702d75cc2258d9d7dd35ca8e5e2539d71f3140`. `reference-points.json` records the exact mapping:

| Reference timestamp | Window start | Window end | Reference row |
|---|---:|---:|---:|
| 2013-12-11 06:00:00 | 2126 | 2692 | 2409 |
| 2013-12-16 17:25:00 | 3703 | 4269 | 3986 |
| 2014-01-28 13:55:00 | 16057 | 16623 | 16340 |
| 2014-02-08 14:30:00 | 19232 | 19798 | 19515 |

Rows are zero-based and inclusive after the release loader sorts timestamps. All twelve duplicate timestamp occurrences in the original data are retained. Each reference timestamp occurs once. No samples are removed or resampled. Delay is a row offset, not an assumed elapsed duration across irregular or repeated timestamps.

`delay-audit.json` records every matched alarm, reference and clipped offset. Mean delay is max(0, alarm start − reference row), averaged over matched events. A zero offset can represent an alarm preceding the reference. These offline, centred-window results do not establish warning before a physical failure.

## Results and manuscript handoff

- `paper-section.md`: replacement section 4.3, Table 5, notes and abstract sentence. Renumber the section to 3.3 in the official five-section template. Existing reference numbers [6,30] should be reconciled with the final bibliography.
- `results-table.csv` and `study_results.json`: full-precision values.
- `comparison.png` and `pr_curves.png`: actual exported plots.
- `protocol.json`: release, environment, dataset digest, memory overrides and PR integration rule.
- `run-output.txt`: actual run progress and results.
- `sha256.json`: checksums for all other capsule files.

One-class SVM has the highest anomaly F1 (0.571) and sampled PR-AUC (0.594). KNN alone finds all four windows, with 26 unmatched intervals and F1 0.235. Their new reference-based mean delays are 0.00 and 61.25 samples, respectively. Do not reuse the old window-start delays of 209.00 and 192.25 samples. No changepoint annotations are available: zero C quality rates are API conventions, not evidence of detector failure.

PR-AUC is sampled event-level average precision over seven contamination settings, not an exhaustive threshold sweep, sample-wise average precision, or VUS-PR. The published v1.1.0 step rule starts at recall zero and keeps the highest measured precision at duplicate recall.

## Source and licenses

NAB source: https://github.com/numenta/NAB/tree/ea702d75cc2258d9d7dd35ca8e5e2539d71f3140

The CSV is byte-identical to that pinned NAB source. Data and labels are MIT licensed by Numenta; see `NAB-LICENSE.txt` and `NAB-data-README.md`. OutlierLab is MIT licensed; see `OutlierLab-LICENSE.txt`. This revision updates case 3 only.
