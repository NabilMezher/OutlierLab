# Case studies (reproducible capsule)

Exported sessions behind Section 3 of the SoftwareX paper. **All four case studies were run on OutlierLab v1.1.0** (case 2 from commit 8e8fdea, whose package code is identical to the v1.1.0 tag). Each folder holds its session report, reproduction script, captured environment, comparison plot and PR curves.

| Folder | Dataset | Paper | Settings |
|---|---|---|---|
| `case1/` | `pump_sensor_demo.csv` (synthetic, bundled in `examples/`) | Section 3.1, Table 3 | v1.1.0 registry defaults, seed 42, tolerance 6; changes at rows 150 and 400 |
| `case2/` | `nyc_taxi.csv` (NAB, in `examples/`) | Section 3.2, Table 4, Fig. 5 | defaults except PELT `model="l2"`; seed 42, tolerance 6 |
| `case3/` | `machine_temperature_system_failure.csv` (NAB, in `examples/`) | Section 3.3, Table 5 | defaults except PELT `model="l2"`, KernelCPD `kernel="linear"`; seed 42, tolerance 6 |
| `case4/` | `well_log.csv` (TCPD, in `examples/`) | Section 3.4, Table 6, Fig. 6 | v1.1.0 registry defaults, seed 42, tolerance 6; ten annotated changepoints |

## Reproduce a case

```bash
cd paper/case-studies/case1
python -m pip install -r pip_freeze.txt
python reproduce_run.py
```

Use a fresh environment; the case-specific freeze file pins the package version and dependencies. See [the case 1 protocol](case1/README.md) for the release rerun.

The script reruns every completed detector on the signal saved in `report.json` and stops with an error if any recomputed score differs. It checks event scores, not runtimes. It also verifies the saved PR curves and sampled event-level PR-AUC. `reproduced_scores.json` in each folder is the output of our own run.

The NAB datasets and labels are MIT-licensed (Copyright Numenta Inc.); see `case3/NAB-LICENSE.txt` and `examples/README.md`. The TCPD well-log series is MIT-licensed; see `examples/TCPD-LICENSE.txt`.
