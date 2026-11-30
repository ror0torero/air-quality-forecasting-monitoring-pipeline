# Real UCI baseline evaluation

Both methods were scored on the same eligible issues for each horizon. Validation selected last-reading persistence at all three horizons. At 24 hours both methods tie on the eligible rows because daily seasonal uses the measurement at the issue hour. Only finite target measurements and windows eligible for both models enter these numbers.

| Horizon | Method | Locked n | MAE | RMSE | Bias | Coverage | Mean interval width |
|---|---|---:|---:|---:|---:|---:|---:|
| 1 h | Persistence | 46,034 | 11.77 | 23.42 | −0.004 | 85.4% | 37.38 |
| 1 h | Daily seasonal | 46,034 | 72.98 | 107.58 | 0.41 | 75.7% | 158.49 |
| 6 h | Persistence | 45,859 | 39.33 | 67.44 | 0.07 | 79.4% | 99.79 |
| 6 h | Daily seasonal | 45,859 | 73.11 | 107.74 | 0.40 | 75.6% | 158.54 |
| 24 h | Both | 45,837 | 73.28 | 107.82 | 0.35 | 75.6% | 158.70 |

Errors and widths are in µg/m³. Bias is prediction minus measurement. Absolute residuals from a separate calibration period target 90% coverage. Locked chronological coverage falls short at every horizon and declines as the horizon grows. The dashboard shows a nominal calibration target and identifies the data as replay.

| Horizon | Dingling n | Persistence MAE | Persistence coverage | Daily seasonal MAE | Daily seasonal coverage |
|---|---:|---:|---:|---:|---:|
| 1 h | 4,033 | 9.51 | 89.1% | 60.67 | 81.1% |
| 6 h | 4,020 | 28.53 | 87.0% | 60.73 | 81.1% |
| 24 h | 4,018 | 60.94 | 81.0% | 60.94 | 81.0% |

Dingling was excluded from the fit, rolling validation, and calibration populations. The held-out experiment uses Dingling's own past readings at issue time. It measures transfer of the evaluation and calibration process to a station with existing sensors. For the fold scores, individual stations, the PM2.5 ≥150 µg/m³ slice, and the recent missing-input slice, see [the full baseline report](uci-baseline-evaluation.json).

Reproduce via python -m aq evaluate --baselines-only --out artifacts/local/baselines. The [data card](data-card.md) lists the verified source digest.
