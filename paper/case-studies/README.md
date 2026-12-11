# Case studies (reproducible capsule)

Exported sessions behind Section 4 of the SoftwareX paper (renumber to Section 3 in the official five-section template). **Case 1 has been rerun on v1.1.0; cases 2 and 3 still contain their v1.0.0 experiments.** Each folder holds its session report, reproduction script, captured environment and comparison plot. Case 1 also includes the PR curves, replacement manuscript section and updated Table 3.

| Folder | Dataset | Paper | Settings |
|---|---|---|---|
| `case1/` | `pump_sensor_demo.csv` (synthetic, bundled in `examples/`) | Section 4.1, Table 3 | v1.1.0 registry defaults, seed 42, tolerance 6; changes at rows 150 and 400 |
| `case2/` | `nyc_taxi.csv` (NAB, in `examples/`) | Section 4.2, Table 4, Fig. 5 | defaults except PELT `model="l2"`; seed 42, tolerance 6 |
| `case3/` | `machine_temperature_system_failure.csv` (NAB, in `examples/`) | Section 4.3, Table 5 | defaults except PELT `model="l2"`, KernelCPD `kernel="linear"`; seed 42, tolerance 6 |

## Reproduce a case

```bash
cd paper/case-studies/case1
python -m pip install -r pip_freeze.txt
python reproduce_run.py
```

Use a fresh environment; the case-specific freeze file pins the package version and dependencies. See [the case 1 protocol](case1/README.md) for the release rerun. Cases 2 and 3 require their captured v1.0.0 environments.

The script reruns every completed detector on the signal saved in `report.json` and stops with an error if any recomputed score differs. It checks event scores, not runtimes. The v1.1.0 case 1 script also verifies saved PR curves and sampled event-level PR-AUC. `reproduced_scores.json` in each folder is the output of our own run.

The NAB datasets and labels are MIT-licensed (Copyright Numenta Inc.); see `case3/NAB-LICENSE.txt` and `examples/README.md`.
