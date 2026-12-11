# Changelog

## 1.1.0 - 2026-12-11

- Standardise every changepoint signal (z-score) before detection. PELT and
  KernelCPD gain a Penalty mode whose default, auto (BIC), uses 2·log(n);
  manual mode keeps the slider, and older reports that set only a penalty
  replay in manual mode. Fixed-count detectors now allow up to 20 changes.
- Add `sweep_alarms()` to threshold one PyOD run's saved scores at seven
  contamination levels (0.005–0.10) without refitting.
- Add the TCPD well-log example (examples/well_log.csv) with ten
  majority-vote changepoint labels and its MIT licence.
- Support Python 3.14 and later: install pure-Python ruptures 1.0.6 there,
  with a KernelCPD fallback that gives the same change points.
- Test on macOS in CI (pip on Python 3.10–3.14 and conda), alongside Ubuntu
  and Windows.

- Compute sweep PR-AUC as sampled average precision (recall steps from 0
  times precision). The previous trapezoid over the observed recall range
  gave 0 to a detector that found every event at every level.

- Add event precision-recall curves from the seven-level PyOD contamination
  sweep without refitting. Show sampled PR-AUC in Scores, save curves and
  integration settings in reports, verify them during reproduction, and
  optionally export a PR-curve PNG. Unavailable areas remain blank/null.

- Name the breadth-first augmenting-path matching method and document a
  three-event, four-alarm example showing why a greedy assignment can miss
  an event. Test the exact pairs, delays, and aggregate scores.

- Allow events to carry an optional reference row for detection delay. NAB
  windows can now use their labelled anomaly timestamp instead of the window
  start. Matching and other event scores are unchanged; old exports without
  reference points remain readable. Scores and export previews update when a
  reference changes. Document verified NAB timestamp-to-row mappings.

## 1.0.0 - 2026-12-08

First public release.

- Keep detector previews responsive when loading large CSVs: fit at most the
  first 1,000 samples in a background worker, label the preview scope, display
  fitting errors, and discard outdated results after data or settings changes.
  Full analysis continues to use the complete signal.
- Add the Export tab with file options, a destination picker, copyable session
  previews and background writing of portable session bundles.
- Add the Scores tab with numeric sorting, best values marked within detector
  type, run-status details and background scoring. Clear old results when the
  value column or missing-value policy changes.
- Add the Compare tab with background preparation, tolerance controls, detector
  visibility, a navigation toolbar and an overview strip for zooming.
- Add portable session exports with JSON signal/settings snapshots, a verified
  reproduction script, environment and pip freeze capture, and a comparison PNG.
- Add GUI-independent comparison figures with signal and detector rows,
  scoring-based alarm colors, detector selection, sample zoom and PNG export support.
- Add event-level alarm matching and scoring for completed detector runs,
  with type matching, sample tolerance, one-to-one matches and detection delay.
