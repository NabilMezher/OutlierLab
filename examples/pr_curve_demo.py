"""Export a pump-data PR sweep demonstration without launching the GUI.

This illustrates the API, not the coordinated, release-pinned paper rerun.
"""
from __future__ import annotations

import argparse
from pathlib import Path

from outlierlab.core.events import Event
from outlierlab.core.metrics import pr_summary
from outlierlab.core.registry import make_default_spec
from outlierlab.core.runner import create_detector
from outlierlab.core.seeding import set_global_seed
from outlierlab.core.state import ComparatorState
from outlierlab.io.export import export_session
from outlierlab.io.loader import load_csv


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=Path('pr-demo'),
                        help='new or empty output folder')
    args = parser.parse_args()
    data = load_csv(Path(__file__).with_name('pump_sensor_demo.csv'))
    events = [Event(150, 150, 'change'), Event(400, 400, 'change'),
              Event(222, 222), Event(300, 312), Event(515, 515)]
    specs = [make_default_spec(key) for key in ('iforest', 'lof', 'knn', 'ecod', 'ocsvm')]
    state = ComparatorState(data=data, value_col='bearing_temp_c', seed=42,
                            events=events, detectors=specs, tolerance=6,
                            source_path='pump_sensor_demo.csv')
    for spec in specs:
        set_global_seed(state.seed)
        result = create_detector(spec.key).fit_detect(state.series, seed=state.seed, **spec.params)
        state.results[spec.key] = result
        summary = pr_summary(result, events, state.tolerance)
        print(f'{spec.name}: {len(summary.points)} levels, sampled PR-AUC={summary.auc:.6f}')
    paths = export_session(state, args.output, include_environment=False,
                           include_pip_freeze=False, include_plot=False)
    print(f'Exported demonstration to {paths["report.json"].parent}')


if __name__ == '__main__':
    main()
