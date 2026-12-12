# 4.4. Case study 4: well log with annotated changepoints

*Final numbers: OutlierLab 1.1.0 installed from PyPI (tag v1.1.0, commit 1ad9560), Python 3.13.14, Linux. The case4 export in this folder reproduced all ten score dictionaries.*

Case studies 2 and 3 carry only anomaly labels, so they cannot evaluate the changepoint family. To test both families against real ground truth, we analysed the well-log series from the Turing Change Point Dataset (TCPD) [28,34], originally from Ó Ruanaidh and Fitzgerald [33]. It contains 675 nuclear-magnetic-response measurements taken while drilling a well, and five annotators independently marked its changepoints. We kept a changepoint when more than half of the annotators marked it within ±5 samples, which gave ten events: rows 177, 255, 281, 311, 343, 402, 412, 422, 432 and 462. TCPD provides only a sample index, so we attached regular hourly timestamps; this does not affect any result. The series and annotations are MIT-licensed and taken from TCPD commit e8f19a3.

All ten detectors ran with registry defaults, seed 42 and tolerance six (Table 6, Fig. 6). With the default BIC penalty on the standardised series, KernelCPD found six of the ten changepoints with no false alarm (precision 1.000, recall 0.600, F1 0.750). PELT was more conservative and found four, also with no false alarm (F1 0.571). Binary segmentation and Bottom-up found four as well, because their default stops after four changepoints; on a series with ten labelled changes this caps recall at 0.400. The sliding-window detector found three and raised one false alarm. No detector separated the four changes at rows 402–432, which are only ten samples apart.

The five anomaly detectors flagged short dips near rows 200, 240 and 650. These are brief outliers rather than lasting changes and are not in the changepoint labels, so each of these alarms counts as a false alarm and the anomaly family scores zero by construction; PR-AUC is undefined without anomaly labels and is left blank. This mirrors case studies 2 and 3 in the opposite direction: each family can only be judged on labels of its own type.

**Table 6.** Well-log results with tolerance six and default detector parameters (ten annotated changepoints, no anomaly labels).

| Detector (type) | Found | Missed | False alarms | Precision | Recall | F1 | Delay (samples) | Runtime (s) |
|---|---|---|---|---|---|---|---|---|
| PELT (C) | 4 | 6 | 0 | 1.000 | 0.400 | 0.571 | 1.50 | 0.035 |
| Binseg (C) | 4 | 6 | 0 | 1.000 | 0.400 | 0.571 | 0.75 | 0.011 |
| Bottom-up (C) | 4 | 6 | 0 | 1.000 | 0.400 | 0.571 | 0.75 | 0.005 |
| Window (C) | 3 | 7 | 1 | 0.750 | 0.300 | 0.429 | 1.00 | 0.004 |
| KernelCPD (C) | 6 | 4 | 0 | 1.000 | 0.600 | 0.750 | 0.67 | 0.015 |
| IForest (A) | 0 | 0 | 6 | 0.000 | 0.000 | 0.000 | — | 0.092 |
| LOF (A) | 0 | 0 | 1 | 0.000 | 0.000 | 0.000 | — | 0.013 |
| KNN (A) | 0 | 0 | 1 | 0.000 | 0.000 | 0.000 | — | 0.004 |
| ECOD (A) | 0 | 0 | 1 | 0.000 | 0.000 | 0.000 | — | 0.466 |
| OCSVM (A) | 0 | 0 | 3 | 0.000 | 0.000 | 0.000 | — | 0.017 |

C = changepoint; A = anomaly. — = no matched event. Runtime is a single wrapper measurement, not a benchmark.

**Fig. 6.** Well-log signal with the ten annotated changepoints and each detector's alarms: matched in green, unmatched in red. (comparison.png in this folder.)

## Changes from the trial run (main f4ee6b8, before M4)

- PELT: 6 → 4 found (F1 0.750 → 0.571). With the BIC penalty it now finds rows 180, 255, 280 and 465 and misses 311 and 343. Still no false alarm.
- KernelCPD: unchanged, 6 found (F1 0.750).
- All other rows unchanged apart from runtimes.
