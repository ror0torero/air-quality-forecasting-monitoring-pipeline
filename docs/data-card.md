# Data card

Song Chen. (2017). Beijing Multi-Site Air Quality [Dataset]. UCI Machine Learning Repository. DOI [10.24432/C5RK5G](https://doi.org/10.24432/C5RK5G). The Beijing Municipal Environmental Monitoring Center supplied air-quality observations. Weather observations come from the nearest China Meteorological Administration stations. UCI distributes the data under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [Official dataset page and download](https://archive.ics.uci.edu/dataset/501/beijing+multi+site+air+quality+data)

The source describes 420,768 hourly records across 12 stations from 2013-03-01 through 2017-02-28 inclusive, in Beijing local time. Ingest maps UTC+08:00 event times to UTC. `NA` denotes missing data. Duplicate station-hour keys or broken source chronology fail archive validation. The database accepts valid out-of-order additions for recomputation and retains the first canonical row for duplicate keys. Invalid operational records are counted.

| Field | Unit or form | Pipeline use |
|---|---|---|
| No, year, month, day, hour, station | Row number, local civil time, station name | Identity and validation |
| PM2.5 | µg/m³ | Target and trailing features |
| PM10, SO2, NO2, CO, O3 | µg/m³ | Present in archive |
| TEMP, DEWP | °C | TEMP enters features at issue time |
| PRES | hPa | Issue-time feature |
| RAIN | mm | Present in archive |
| wd | Compass category | Present in archive |
| WSPM | m/s | Issue-time feature |

The original 8,192,212-byte UCI archive validated at 35,064 hourly rows per station. Its SHA-256 is **b04da438b2f331ac0ffd45aebdfec0d20d2367feb5f6948c4b1f7ce1191e33c4**.

The default demo redistributes a normalized 73-hour window for each station under CC BY 4.0, derived from the credited UCI source. It includes a limited set of PM2.5 and weather columns and records UTC offsets relative to the replay issue. The raw archive is excluded. The separate, deterministic synthetic fixture is available with the preview command's synthetic option and never enters reported scoring.
