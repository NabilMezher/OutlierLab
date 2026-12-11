# 4.1 Case study 1 pump sensor

The bundled pump_sensor_demo.csv contains 600 synthetic bearing-temperature observations sampled every ten minutes. We annotated two changepoints: the level shift at row 150 and the variance increase beginning at row 400. The spike at 222, dropout over 300–312, and drop at 515 were marked as three anomaly events. Positions are zero-based and inclusive.

We ran all ten detectors with v1.1.0 registry defaults, seed 42, and tolerance six, using a clean PyPI installation in Python 3.11.8 on an Apple M2 with 8 GiB RAM and macOS 27.2.1. The public API applied the same detector and export functions used by the GUI. The exported reproduction script verified all ten event-score dictionaries and the saved PR curves and areas.

Every changepoint detector found row 150 but missed row 400 within tolerance six (Table 3). Their recall was therefore 0.500 against two reference events. Among anomaly detectors, KNN and one-class SVM achieved precision 1.000 but recall 0.333: each detected only the dropout. Isolation Forest split that dropout into two alarm intervals; one matched and the other counted as a false alarm. Its F1 remained 0.400 at tolerances zero, six, and twelve.

LOF had the highest sampled event-level PR-AUC (0.643) among the five anomaly detectors, although its default-threshold F1 was 0.333. These metrics describe different operating points: the area aggregates seven contamination settings without refitting. This small synthetic example illustrates annotation and alarm-review effects; it does not establish performance on real equipment or prospective warning ability.

Table 3. Pump sensor results for OutlierLab v1.1.0 with registry defaults, seed 42, and tolerance six.

| Detector | Found | Missed | False alarms | Precision | Recall | F1 | Delay | Time s | PR-AUC |
|---|---|---|---|---|---|---|---|---|---|
| PELT (C) | 1 | 1 | 6 | 0.143 | 0.500 | 0.222 | 0.00 | 0.0356 | — |
| Binseg (C) | 1 | 1 | 3 | 0.250 | 0.500 | 0.333 | 0.00 | 0.0057 | — |
| Bottom-up (C) | 1 | 1 | 3 | 0.250 | 0.500 | 0.333 | 0.00 | 0.0045 | — |
| Window (C) | 1 | 1 | 3 | 0.250 | 0.500 | 0.333 | 0.00 | 0.0024 | — |
| KernelCPD (C) | 1 | 1 | 6 | 0.143 | 0.500 | 0.222 | 0.00 | 0.0040 | — |
| IForest (A) | 1 | 2 | 1 | 0.500 | 0.333 | 0.400 | 0.00 | 0.0880 | 0.333 |
| LOF (A) | 1 | 2 | 2 | 0.333 | 0.333 | 0.333 | 0.00 | 0.0979 | 0.643 |
| KNN (A) | 1 | 2 | 0 | 1.000 | 0.333 | 0.500 | 1.00 | 0.0018 | 0.556 |
| ECOD (A) | 0 | 3 | 2 | 0.000 | 0.000 | 0.000 | — | 0.1540 | 0.067 |
| OCSVM (A) | 1 | 2 | 0 | 1.000 | 0.333 | 0.500 | 1.00 | 0.0117 | 0.556 |

C = changepoint (two reference events); A = anomaly (three reference events). Delay is the mean nonnegative offset in samples for matched events only. A dash denotes an undefined delay or an inapplicable PR-AUC. Runtime is one wrapper measurement: changepoint fit/predict or PyOD model fitting, excluding feature preparation, imports, GUI and export; it is not an end-to-end benchmark. PR-AUC is sampled event-level average precision: seven contamination levels (0.005, 0.01, 0.02, 0.03, 0.05, 0.075, 0.10), sorted by recall with maximum precision at ties, summed as recall increments from zero times precision. It is not VUS-PR or an exhaustive threshold sweep.
