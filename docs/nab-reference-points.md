# NAB event reference points

For case studies 2 and 3, construct an `Event(start, end, "anomaly", ref=ref)`
for each row below. All positions are **zero-based and inclusive**, after
loading and sorting the original CSV by timestamp, without dropping samples.
These references come from actual NAB labels, not a calculated window midpoint.

Source revision: `ea702d75cc2258d9d7dd35ca8e5e2539d71f3140`, checked 10 December 2026.
The NAB data and labels are MIT licensed; retain their license when redistributing.

- [Anomaly timestamps (`combined_labels.json`)](https://github.com/numenta/NAB/blob/ea702d75cc2258d9d7dd35ca8e5e2539d71f3140/labels/combined_labels.json)
- [Matching windows (`combined_windows.json`)](https://github.com/numenta/NAB/blob/ea702d75cc2258d9d7dd35ca8e5e2539d71f3140/labels/combined_windows.json)
- [Source CSV files](https://github.com/numenta/NAB/tree/ea702d75cc2258d9d7dd35ca8e5e2539d71f3140/data/realKnownCause)

## Case 2 NYC taxi

| NAB anomaly timestamp | Start | End | Reference row |
| --- | ---: | ---: | ---: |
| 2014-11-01 19:00:00 | 5839 | 6045 | 5942 |
| 2014-11-27 15:30:00 | 7080 | 7286 | 7183 |
| 2014-12-25 15:00:00 | 8423 | 8629 | 8526 |
| 2015-01-01 01:00:00 | 8731 | 8937 | 8834 |
| 2015-01-27 00:00:00 | 9977 | 10183 | 10080 |

## Case 3 Machine temperature

| NAB anomaly timestamp | Start | End | Reference row |
| --- | ---: | ---: | ---: |
| 2013-12-11 06:00:00 | 2126 | 2692 | 2409 |
| 2013-12-16 17:25:00 | 3703 | 4269 | 3986 |
| 2014-01-28 13:55:00 | 16057 | 16623 | 16340 |
| 2014-02-08 14:30:00 | 19232 | 19798 | 19515 |

## Verification and use

The timestamps were checked for exact membership in the sorted CSV timestamp
index, and each reference was checked to be inside its corresponding window.
No nearest-row approximation was used. If you remove, resample, or reorder rows,
map the timestamp to the new analyzed index rather than reusing these numbers.

```python
from outlierlab.core.events import Event

# Example: first machine-temperature window.
event = Event(2126, 2692, "anomaly", ref=2409)
# Delay for an assigned alarm starting at row 2420 is max(0, 2420 - 2409) = 11.
# Alarm eligibility still uses [2126, 2692] expanded by the chosen tolerance.
```

The feature is exposed through the core API and preserved by exports. The Events
plot does not yet have a reference-point editor: case-study scripts must attach
these reference rows when constructing annotations. Clipped delay is not a
signed early-warning metric and does not demonstrate online prediction.

Rerun the full case studies from the coordinated v1.1.0 release before changing
the manuscript tables. This mapping is a preparation artifact, not new results.
