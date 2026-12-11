# OutlierLab
![CI](https://github.com/NabilMezher/OutlierLab/actions/workflows/ci.yml/badge.svg) [![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24974271.svg)](https://doi.org/10.5281/zenodo.24974271) [![PyPI](https://img.shields.io/pypi/v/outlierlab.svg)](https://pypi.org/project/outlierlab/)

Offline desktop tool for comparing time-series anomaly and changepoint detectors side by side.

Load a CSV, mark the events you know about, run up to ten detectors on the same signal, and see which detector found which event, how fast, and with how many false alarms. Every run uses one random seed and can be exported with a script that reproduces the scores.

![The Compare tab](https://raw.githubusercontent.com/NabilMezher/OutlierLab/main/docs/images/compare.png)

## Features

- **Ten detectors in one place:** five changepoint detectors from [ruptures](https://centre-borelli.github.io/ruptures-docs/) (PELT, Binary segmentation, Bottom-up, Sliding window, Kernel change detection) and five outlier detectors from [PyOD](https://pyod.readthedocs.io/) (Isolation Forest, Local Outlier Factor, k-Nearest Neighbours, ECOD, One-class SVM).
- **Your own ground truth:** click or drag on the plot to mark point and range events, or load them from a 0/1 label column.
- **Fair scoring:** alarms are matched to events within a tolerance you choose. The Scores tab reports found and missed events, false alarms, precision, recall, F1, mean delay and runtime. Anomaly detectors also get PR curves and sampled PR-AUC from a seven-level contamination sweep without refitting.
- **Reproducible:** one seed for every random step. Export writes `report.json`, a `reproduce_run.py` script, the environment and pip freeze, and the comparison plot.
- **Works offline:** a desktop app built on CustomTkinter and Matplotlib. No server and no account.

## Install

Python 3.10 or newer (tested on 3.10 to 3.14).

On Python 3.14 and newer, pip installs the pure-Python ruptures 1.0.6, because ruptures 1.1 has no ready-made Windows or macOS packages for those versions yet. Everything works the same; only the Kernel change detection is slower on long signals.

**pip**

```bash
pip install outlierlab
```

To get the latest version from GitHub instead:

```bash
pip install git+https://github.com/NabilMezher/OutlierLab.git
```

**conda**

```bash
git clone https://github.com/NabilMezher/OutlierLab.git
cd OutlierLab
conda env create -f environment.yml
conda activate outlierlab
pip install -e . --no-deps
```

## Quick start

1. Start the app with `outlierlab` (or `python -m outlierlab`).
2. **Data:** click **Open CSV…** and choose `examples/pump_sensor_demo.csv`.
3. **Events:** click the spike near 3 March 13:00 to mark an anomaly. Switch to **Range** and drag over the dropout around 4 March 02:00.
4. **Detectors:** add a few detectors from **+ Add detector**, then **Run:** click **Run all detectors**.
5. **Compare** shows each detector's alarms under the signal (green = matched, red = false alarm). **Scores** ranks them, and **Export** saves the whole session.

The full walkthrough of all seven tabs is in the [user guide](https://github.com/NabilMezher/OutlierLab/blob/main/docs/user-guide.md).

Click a screenshot to open that tab's section of the user guide.

| [1. Data](https://github.com/NabilMezher/OutlierLab/blob/main/docs/user-guide.md#1-data) | [2. Events](https://github.com/NabilMezher/OutlierLab/blob/main/docs/user-guide.md#2-events) | [3. Detectors](https://github.com/NabilMezher/OutlierLab/blob/main/docs/user-guide.md#3-detectors) | [4. Run](https://github.com/NabilMezher/OutlierLab/blob/main/docs/user-guide.md#4-run) |
|---|---|---|---|
| [![Data tab](https://raw.githubusercontent.com/NabilMezher/OutlierLab/main/docs/images/data.png)](https://github.com/NabilMezher/OutlierLab/blob/main/docs/user-guide.md#1-data) | [![Events tab](https://raw.githubusercontent.com/NabilMezher/OutlierLab/main/docs/images/events.png)](https://github.com/NabilMezher/OutlierLab/blob/main/docs/user-guide.md#2-events) | [![Detectors tab](https://raw.githubusercontent.com/NabilMezher/OutlierLab/main/docs/images/detectors.png)](https://github.com/NabilMezher/OutlierLab/blob/main/docs/user-guide.md#3-detectors) | [![Run tab](https://raw.githubusercontent.com/NabilMezher/OutlierLab/main/docs/images/run.png)](https://github.com/NabilMezher/OutlierLab/blob/main/docs/user-guide.md#4-run) |

| [5. Compare](https://github.com/NabilMezher/OutlierLab/blob/main/docs/user-guide.md#5-compare) | [6. Scores](https://github.com/NabilMezher/OutlierLab/blob/main/docs/user-guide.md#6-scores) | [7. Export](https://github.com/NabilMezher/OutlierLab/blob/main/docs/user-guide.md#7-export) |
|---|---|---|
| [![Compare tab](https://raw.githubusercontent.com/NabilMezher/OutlierLab/main/docs/images/compare.png)](https://github.com/NabilMezher/OutlierLab/blob/main/docs/user-guide.md#5-compare) | [![Scores tab](https://raw.githubusercontent.com/NabilMezher/OutlierLab/main/docs/images/scores.png)](https://github.com/NabilMezher/OutlierLab/blob/main/docs/user-guide.md#6-scores) | [![Export tab](https://raw.githubusercontent.com/NabilMezher/OutlierLab/main/docs/images/export.png)](https://github.com/NabilMezher/OutlierLab/blob/main/docs/user-guide.md#7-export) |

## Use it without the GUI

The core works from plain Python, so you can script it or run it on a server:

```bash
python examples/run_headless_demo.py
```

See [examples/README.md](https://github.com/NabilMezher/OutlierLab/blob/main/examples/README.md) for the example datasets: a synthetic pump sensor and the real NYC taxi series from the Numenta Anomaly Benchmark.

## Precision-recall sweep

The **PR-AUC (sweep)** column in Scores summarizes event matching across
contamination levels 0.005–0.10. Export records the measured points and can
save `pr_curves.png` beside the session report. The reproduction script
verifies the saved curves and areas. The area is the sampled average
precision over the sweep (1.0 = every event found with no false alarms); it
is not VUS-PR. See the
[precise scoring conventions](docs/metrics.md#precision-recall-curves-and-sampled-area).

![Illustrative pump-data PR curves](docs/images/pr-curves-example.png)

Generate this API demonstration with
`python examples/pr_curve_demo.py --output pr-demo` (choose a new folder).
It uses the bundled pump signal and five anomaly detectors with seed 42;
it is an illustration, not the coordinated v1.1.0 case-study rerun. Keep
case-study PR plots as supplementary artifacts unless the team chooses to
incorporate one into an existing paper figure.

## Run the tests

```bash
pip install -e ".[dev]"
pytest --cov=outlierlab
```

CI runs the tests on Ubuntu, Windows and macOS with Python 3.10 to 3.14 (pip) and with conda on all three systems.

## Documentation

- [User guide](https://github.com/NabilMezher/OutlierLab/blob/main/docs/user-guide.md): every tab, step by step
- [Metrics](https://github.com/NabilMezher/OutlierLab/blob/main/docs/metrics.md): how alarms are matched and scored
- [Compare](https://github.com/NabilMezher/OutlierLab/blob/main/docs/compare.md), [Scores](https://github.com/NabilMezher/OutlierLab/blob/main/docs/scores.md), [Export](https://github.com/NabilMezher/OutlierLab/blob/main/docs/export.md), [Plotting](https://github.com/NabilMezher/OutlierLab/blob/main/docs/plotting.md)
- [CHANGELOG](https://github.com/NabilMezher/OutlierLab/blob/main/CHANGELOG.md)

## How to cite

If you use OutlierLab in your work, please cite it. GitHub shows a **Cite this repository** button built from [CITATION.cff](https://github.com/NabilMezher/OutlierLab/blob/main/CITATION.cff).

DOI: [10.5281/zenodo.24974271](https://doi.org/10.5281/zenodo.24974271)

## Team

- Nabil Mezher (@nabilmezher): data loading, events, app shell, packaging and CI
- Mohammad Yosser Sayyour (@sirasayyour2006): detectors, runner, settings and examples
- Georges Levonian (@GeorgesxD21): metrics, plots, Compare, Scores and Export

## License

MIT. See [LICENSE](https://github.com/NabilMezher/OutlierLab/blob/main/LICENSE).
