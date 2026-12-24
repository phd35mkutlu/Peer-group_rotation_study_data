"""Generate the synthetic data of the rotation study.

Every replication of every scenario in config.py (160 scenarios x 12 replications, one month of trips
each) is generated and a SHA-256 hash of each of its tables is computed. Replication 0 of the scenarios
listed in config.SAVE is written to data/<scenario>/rep_000_{trips,vehicles,drivers}.parquet.

Default mode (data/MANIFEST.csv exists): the data are regenerated and every hash is compared with the
reference manifest. The script prints PASS (identical data, bit for bit) or FAIL; on FAIL the new hashes
are written to data/MANIFEST_regenerated.csv and the exit code is 1.
If data/MANIFEST.csv does not exist, or with --new-manifest, a new manifest is written instead.

Usage: python generate_data.py [--workers 4] [--new-manifest]
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'generator'))

import determinism as det  # noqa: E402  (must be imported first: pins threads)
import argparse  # noqa: E402
from concurrent.futures import ProcessPoolExecutor  # noqa: E402

import pandas as pd  # noqa: E402

import config  # noqa: E402
from dgp2 import simulate  # noqa: E402

DATA = ROOT / 'data'
TABLES = ('trips', 'vehicles', 'drivers')


def one(task):
    scenario, rep = task
    tabs = dict(zip(TABLES, simulate(config.params(scenario), det.rng_for(scenario, rep, 0))))
    row = {'scenario': scenario, 'rep': rep, 'saved': rep == 0 and scenario in config.SAVE}
    for name, df in tabs.items():
        row[f'sha256_{name}'] = det.hash_frame(df)
        row[f'rows_{name}'] = len(df)
    if row['saved']:
        out = DATA / scenario
        out.mkdir(parents=True, exist_ok=True)
        for name, df in tabs.items():
            df.to_parquet(out / f'rep_{rep:03d}_{name}.parquet', index=False)
    return row


def main():
    ap = argparse.ArgumentParser(description='Generate the synthetic data of the rotation study.')
    ap.add_argument('--workers', type=int, default=4, help='number of worker processes (results do not depend on it)')
    ap.add_argument('--new-manifest', action='store_true', help='write a new MANIFEST.csv instead of checking')
    a = ap.parse_args()
    det.check_versions()
    ref_path = DATA / 'MANIFEST.csv'
    check = ref_path.exists() and not a.new_manifest
    ref = pd.read_csv(ref_path) if check else None
    tasks = [(s, r) for s in config.SCENARIOS for r in range(config.N_REPS)]
    print(f'Generating {len(tasks)} replications ({len(config.SCENARIOS)} scenarios x {config.N_REPS}) ...')
    DATA.mkdir(exist_ok=True)
    with ProcessPoolExecutor(a.workers) as ex:
        rows = list(ex.map(one, tasks))
    order = {k: v['id'] for k, v in config.SCENARIOS.items()}
    man = pd.DataFrame(rows).sort_values(['scenario', 'rep'],
                                         key=lambda s: s.map(order) if s.name == 'scenario' else s)
    saved = int(man.saved.sum())
    if not check:
        man.to_csv(ref_path, index=False)
        print(f'Done: {len(man)} replications hashed, {saved} saved as Parquet in {DATA}; MANIFEST.csv written.')
        return 0
    cols = [c for c in ref.columns if c.startswith(('sha256_', 'rows_'))]
    new = man.set_index(['scenario', 'rep'])[cols].sort_index()
    old = ref.set_index(['scenario', 'rep'])[cols].sort_index()
    if len(new) == len(old) and new.equals(old):
        print(f'PASS: {len(man)} replications regenerated; every table hash matches MANIFEST.csv '
              f'({saved} replications saved as Parquet in {DATA}).')
        return 0
    man.to_csv(DATA / 'MANIFEST_regenerated.csv', index=False)
    print('FAIL: the regenerated data differ from MANIFEST.csv; new hashes in MANIFEST_regenerated.csv. '
          'Check that the library versions match requirements.txt.')
    return 1


if __name__ == '__main__':
    sys.exit(main())
