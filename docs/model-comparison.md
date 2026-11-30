# UCI model comparison

Four methods use the same eligible observations at each horizon. The validation runs nominate a candidate. Calibration then sets nominal 90% intervals using the absolute error quantile, and the locked periods provide an independent check of accuracy and coverage. A learned method can be registered only if it passes the test MAE and interval-coverage requirements.

## Locked chronological test

| Horizon | Model | Forecasts | MAE | RMSE | Bias | Coverage | Mean width |
|---|---|---:|---:|---:|---:|---:|---:|
| 1 h | Persistence | 46,034 | 11.77 | 23.42 | -0.00 | 85.4% | 37.38 |
| 1 h | Daily seasonal | 46,034 | 72.98 | 107.58 | +0.41 | 75.7% | 158.49 |
| 1 h | Ridge regression | 46,034 | 11.83 | 22.99 | -0.16 | 85.2% | 37.59 |
| 1 h | Histogram gradient boosting | 46,034 | 11.45 | 22.62 | -0.26 | 84.7% | 36.29 |
| 6 h | Persistence | 45,859 | 39.33 | 67.44 | +0.07 | 79.4% | 99.79 |
| 6 h | Daily seasonal | 45,859 | 73.11 | 107.74 | +0.40 | 75.6% | 158.54 |
| 6 h | Ridge regression | 45,859 | 39.20 | 62.03 | -1.62 | 80.3% | 105.90 |
| 6 h | Histogram gradient boosting | 45,859 | 36.58 | 61.39 | -2.16 | 80.1% | 100.25 |
| 24 h | Persistence | 45,837 | 73.28 | 107.82 | +0.35 | 75.6% | 158.70 |
| 24 h | Daily seasonal | 45,837 | 73.28 | 107.82 | +0.35 | 75.6% | 158.70 |
| 24 h | Ridge regression | 45,837 | 64.58 | 89.05 | -0.88 | 72.9% | 153.40 |
| 24 h | Histogram gradient boosting | 45,837 | 62.62 | 89.74 | -3.22 | 73.0% | 145.58 |

MAE, RMSE, bias and width are in µg/m³. Bias is the mean of forecast minus measurement. Interval lower bounds are clipped at zero.

## Held-out Dingling station

| Horizon | Model | Forecasts | MAE | Coverage | Mean width |
|---|---|---:|---:|---:|---:|
| 1 h | Persistence | 4,033 | 9.51 | 89.1% | 36.53 |
| 1 h | Daily seasonal | 4,033 | 60.67 | 81.1% | 150.97 |
| 1 h | Ridge regression | 4,033 | 10.07 | 88.7% | 36.84 |
| 1 h | Histogram gradient boosting | 4,033 | 9.44 | 88.2% | 35.65 |
| 6 h | Persistence | 4,020 | 28.53 | 87.0% | 95.70 |
| 6 h | Daily seasonal | 4,020 | 60.73 | 81.1% | 151.05 |
| 6 h | Ridge regression | 4,020 | 31.02 | 86.6% | 102.64 |
| 6 h | Histogram gradient boosting | 4,020 | 29.29 | 85.5% | 97.20 |
| 24 h | Persistence | 4,018 | 60.94 | 81.0% | 151.17 |
| 24 h | Daily seasonal | 4,018 | 60.94 | 81.0% | 151.17 |
| 24 h | Ridge regression | 4,018 | 54.87 | 79.1% | 148.48 |
| 24 h | Histogram gradient boosting | 4,018 | 51.86 | 78.8% | 141.52 |

Dingling was excluded from model fitting, validation and calibration. Forecasts can use Dingling's own readings at issue time. This measures transfer to a held-out station with existing observations.

## Promotion decisions

| Horizon | Validation choice | Registered | Decision |
|---|---|---|---|
| 1 h | Histogram gradient boosting | Persistence | Coverage below 85% on the locked test or at Dingling |
| 6 h | Histogram gradient boosting | Persistence | Coverage below 85% on the locked test or at Dingling |
| 24 h | Histogram gradient boosting | Persistence | Coverage below 85% on the locked test or at Dingling |

The bundled replay uses the independently calibrated baseline registry. The promotion output from this run is available for the full UCI pipeline, which requires the optional model dependencies.

[Full evaluation data](uci-full-evaluation.json) records the source hash, dependency versions, exact cutoffs, validation folds, station scores, high-pollution cases, and missing-input cases.

Run the comparison with

```powershell
python -m aq evaluate --out artifacts/local/reproduce-full
```
