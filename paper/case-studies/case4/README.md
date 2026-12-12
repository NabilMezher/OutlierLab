# Case study 4: TCPD well log (real changepoint labels)

Answers review point M3: a real series with human-annotated changepoints, so the five changepoint detectors are scored against ground truth.

- **Data:** `examples/well_log.csv` (675 nuclear-magnetic-response readings) and `examples/well_log_changepoints.json`, from the Turing Change Point Dataset (MIT licence, revision e8f19a3635e3b7f1a8aff59ce7f4d9bea17525c0; see `examples/TCPD-LICENSE.txt`).
- **Events:** a changepoint is kept when more than half of the five annotators marked it within ±5 samples, giving ten events at rows 177, 255, 281, 311, 343, 402, 412, 422, 432 and 462.
- **Settings:** OutlierLab 1.1.0 from PyPI, all ten detectors with registry defaults (BIC penalty on the standardised series), seed 42, tolerance 6.
- **Paper:** Section 3.4, Table 6, Fig. 6. `paper-section.md` holds the section text.

Reproduce:

```bash
python -m pip install -r pip_freeze.txt
python reproduce_run.py
```

The script reruns every detector on the signal saved in `report.json` and stops with an error if any score, PR curve or PR-AUC differs. `reproduced_scores.json` is the output of our own run.
