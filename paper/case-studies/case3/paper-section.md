# 4.3 Case study 3 machine temperature

We analyzed all 22,695 observations in NAB’s public machine_temperature_system_failure.csv, an industrial component-temperature series [6,30]. Four NAB anomaly windows were mapped to inclusive row intervals, with their original labelled anomaly timestamps stored as delay references. The release loader sorted timestamps and retained all rows, including twelve repeated timestamp occurrences; no samples were removed or resampled. These annotations are not independently verified physical failure times.

We used a clean PyPI installation of OutlierLab v1.1.0, Python 3.11.8, seed 42, and tolerance six on an Apple M2 with 8 GiB RAM and macOS 27.2.1. PELT used L2 costs and KernelCPD a linear kernel to avoid large full-signal RBF allocations; all other parameters retained registry defaults, including signal standardization and automatic BIC penalties. All ten detectors completed within the 60-second limit. The exported script reproduced their event scores, PR curves and sampled PR-AUC values.

One-class SVM achieved the highest anomaly F1 (0.571) and sampled event-level PR-AUC (0.594), matching two windows with one unmatched interval (Table 5). KNN alone found all four windows but produced 26 unmatched intervals, yielding F1 = 0.235. These results expose the alarm-review cost of complete recall in this configuration.

Mean nonnegative delay from the NAB reference timestamp was 0.00 samples for one-class SVM and 61.25 for KNN. KNN’s four matched offsets were 0, 0, 0 and 245 samples after clipping negative offsets to zero. Zero therefore does not imply immediate or prospective detection: the analysis uses the complete signal and centred windows. No changepoint labels were supplied, so changepoint quality is unassessed; their exported zero rates and unmatched-alarm counts cannot establish changepoint detection performance.

Table 5. Full machine-temperature signal with four NAB anomaly windows, reference timestamps and tolerance six on OutlierLab v1.1.0.

| Detector | Found | Missed | False alarms | Precision | Recall | F1 | Delay | Time s | PR-AUC |
|---|---|---|---|---|---|---|---|---|---|
| PELT (C) | 0 | 0 | 80 | 0.000 | 0.000 | 0.000 | — | 3.5897 | — |
| Binseg (C) | 0 | 0 | 4 | 0.000 | 0.000 | 0.000 | — | 0.4793 | — |
| Bottom-up (C) | 0 | 0 | 4 | 0.000 | 0.000 | 0.000 | — | 0.1576 | — |
| Window (C) | 0 | 0 | 4 | 0.000 | 0.000 | 0.000 | — | 0.0813 | — |
| KernelCPD (C) | 0 | 0 | 79 | 0.000 | 0.000 | 0.000 | — | 0.0753 | — |
| IForest (A) | 2 | 2 | 3 | 0.400 | 0.500 | 0.444 | 0.00 | 0.1588 | 0.257 |
| LOF (A) | 3 | 1 | 70 | 0.041 | 0.750 | 0.078 | 81.67 | 0.3575 | 0.103 |
| KNN (A) | 4 | 0 | 26 | 0.133 | 1.000 | 0.235 | 61.25 | 0.2294 | 0.233 |
| ECOD (A) | 2 | 2 | 5 | 0.286 | 0.500 | 0.364 | 0.00 | 0.3989 | 0.408 |
| OCSVM (A) | 2 | 2 | 1 | 0.667 | 0.500 | 0.571 | 0.00 | 17.1306 | 0.594 |

C = changepoint; A = anomaly. No C reference events exist: C precision, recall and F1 are zero by scoring convention, not performance estimates; all C alarms are unmatched by construction. PELT uses L2 costs and KernelCPD a linear kernel; remaining parameters are v1.1.0 defaults. Delay is the mean of max(0, alarm start − NAB reference row) over matched events only, in samples. A dash denotes an undefined delay or inapplicable PR-AUC. Runtime is a single wrapper measurement, excluding imports, GUI, export and feature preparation. PR-AUC is finite-sweep event-level average precision at seven contamination levels from 0.005 to 0.10, using the release step rule; it is not VUS-PR.

## Replacement abstract sentence

On a public machine-temperature dataset, KNN found all four NAB-labelled anomaly windows but produced 26 unmatched alarm intervals.
