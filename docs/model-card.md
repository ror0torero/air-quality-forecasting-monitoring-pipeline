# Model card

**Purpose.** Short-horizon PM2.5 point forecasts and prediction intervals for educational station monitoring and historical replay. Horizons are 1, 6 and 24 hours. Forecasts are in µg/m³.

**Comparators.** Last valid reading, daily seasonal at target time minus 24 hours, ridge with training-only median imputation and scaling, and histogram gradient boosting with native missingness. The learned candidates use issue-time weather measurements, calendar features and trailing PM2.5 measurements. The seasonal 24-hour comparison uses the issue-hour measurement.

**Split.** Three expanding fits validate on September–December 2014, January–April 2015 and May–August 2015. The final fit uses 2013-03 through 2016-02, followed by calibration through 2016-08 and locked testing from 2016-09 through 2017-02. Every partition requires the target time to fall before its end. Evaluation aligns comparator rows and excludes Dingling from fit, rolling validation and calibration. A separate final Dingling result allows its own issue-time measurements. Repeated events and stations may be dependent.

**Decision.** For each horizon, choose the lowest validation MAE. A learned candidate must improve on the best baseline by at least 2%. Freeze that choice before reviewing final-test metrics. Review chronological coverage, high-pollution error, missing-input slices and Dingling results before promotion. Report MAE, RMSE, forecast-minus-actual bias, coverage, average clipped interval width and sample counts. Absolute residual ranks on the calibration window set target 90% intervals. Autocorrelation and drift limit coverage guarantees.

**Release candidate.** Synthetic fixture outputs use clearly labeled fixed demonstration intervals. A verified UCI evaluation, empirical coverage and learned-model promotion are pending. The implementation generates a report, records ratings by station and horizon, and stores a manifest and verified digest for enabled learned artifacts. Unavailable or invalid models fall back to persistence. Stale real-data persistence and unregistered baselines omit intervals.

**Interview guide.** Explain why random splitting leaks across overlapping time windows, why fitting an imputer across all data leaks future information, and how target-time boundaries solve a different problem from limiting feature time. Compare 24-hour persistence with same-time seasonal references. Describe the distinction between a calibration target and empirical test coverage, then trace a worker restart from lease expiry through atomic publication and browser recovery.
