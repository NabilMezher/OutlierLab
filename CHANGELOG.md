# Changelog

## Unreleased

- Keep detector previews responsive when loading large CSVs: fit at most the
  first 1,000 samples in a background worker, label the preview scope, display
  fitting errors, and discard outdated results after data or settings changes.
  Full analysis continues to use the complete signal.

## 1.0.0 - 2026-12-01

First public release.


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
