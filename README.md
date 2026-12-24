# Synthetic bus fleet data for the rotation study of vehicle–driver fuel attribution

This package contains the data generator, a SHA-256 hash manifest and six reference data sets of a simulation study on how much vehicle–driver rotation a bus operator needs before excess fuel use and CO₂ can be attributed reliably to vehicles and to drivers. All data are synthetic. No operator data were used; the fleet is a generic mid-sized urban fleet in round numbers (500 buses, 1,800 drivers, 6 bus models, 8 depots with 12 lines each, 120,000 or 60,000 trips a month, 0.45 L/km on average).

## Contents

| Path | Content |
|:--|:--|
| `config.py` | Master seed, scenario grid (160 scenarios) and fleet parameters |
| `determinism.py` | Seeding, thread pinning, library version check and table hashing |
| `generator/dgp2.py` | Data-generating process: rostering, trips, vehicle, driver and match effects, departures from the additive model |
| `generate_data.py` | Regenerates every replication and checks it against the manifest |
| `generate_data.bat`, `generate_data.sh` | One-click runners for Windows and Linux/macOS |
| `requirements.txt` | Exact library versions |
| `data/MANIFEST.csv` | SHA-256 hash and row count of each table of all 1,920 replications (160 scenarios × 12) |
| `data/<scenario>/rep_000_*.parquet` | Replication 0 of six reference scenarios |

## Scenarios

A scenario name is `<model>_k<pool>_s<spare %>[_lo]`: `model` is `add` (additive), `route`, `band`, `drift`, `noise`, `sort`, `match` or `all` (all departures together); `pool` is the number of buses in a driver's pool (1 = own-bus rostering); `spare` is the share of trips on spare buses in percent; `_lo` marks 60,000 trips a month. The saved reference scenarios are `add_k1_s00`, `add_k1_s05`, `add_k3_s02`, `add_k6_s05`, `match_k3_s02` and `all_k3_s02`.

## Tables

* `trips`: one row per trip: `veh`, `drv`, `cell_key` (peer-group cell: model × line × direction × time band × day type), `line`, `tband`, `day`, `y` (log fuel intensity, L/km), `km`.
* `vehicles`: `veh`, `model`, `group` (depot), `eff` (true vehicle effect, log scale).
* `drivers`: `drv`, `group` (depot), `eff` (true driver effect, log scale).

## Reproducing the data

```
pip install -r requirements.txt
python generate_data.py            # regenerates all 1,920 replications and prints PASS or FAIL
```

Every random number is drawn from `numpy.random.SeedSequence([20261224, scenario_id, replication, stream])`. With the library versions of `requirements.txt` (Python 3.13, NumPy 2.3.3, pandas 2.3.3, PyArrow 21.0.0) the data are identical bit for bit on any machine; the number of worker processes does not matter.

## License

Code: MIT. Data: CC BY 4.0.
