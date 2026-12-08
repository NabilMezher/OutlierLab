# Case studies (reproducible capsule)

Exported OutlierLab v1.0.0 sessions behind Section 4 of the SoftwareX paper. Each folder holds the session report (`report.json`), the reproduction script (`reproduce_run.py`), the environment (`environment.txt`, `pip_freeze.txt`) and the comparison figure (`comparison.png`).

| Folder | Dataset | Paper | Settings |
|---|---|---|---|
| `case1/` | `pump_sensor_demo.csv` (synthetic, bundled in `examples/`) | Section 4.1, Table 3 | registry defaults, seed 42, tolerance 6 |
| `case2/` | `nyc_taxi.csv` (NAB, in `examples/`) | Section 4.2, Table 4, Fig. 5 | defaults except PELT `model="l2"`; seed 42, tolerance 6 |
| `case3/` | `machine_temperature_system_failure.csv` (NAB, in `examples/`) | Section 4.3, Table 5 | defaults except PELT `model="l2"`, KernelCPD `kernel="linear"`; seed 42, tolerance 6 |

## Reproduce a case

```bash
pip install outlierlab==1.0.0
cd paper/case-studies/case1
python reproduce_run.py
```

The script reruns every completed detector on the signal saved in `report.json` and stops with an error if any recomputed score differs. It checks event scores, not runtimes. `reproduced_scores.json` in each folder is the output of our own run.

The NAB datasets and labels are MIT-licensed (Copyright Numenta Inc.); see `case3/NAB-LICENSE.txt` and `examples/README.md`.
