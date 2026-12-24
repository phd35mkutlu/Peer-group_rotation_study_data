"""Import this module FIRST: pins numeric libraries to one thread, so that floating-point results are
identical on every machine, and provides the seed streams and the table hash."""
import os

for _v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMEXPR_NUM_THREADS',
           'VECLIB_MAXIMUM_THREADS', 'BLIS_NUM_THREADS'):
    os.environ[_v] = '1'
os.environ['PYTHONHASHSEED'] = '0'

import hashlib  # noqa: E402

import numpy as np  # noqa: E402

import config  # noqa: E402


def rng_for(scenario, rep, stream=0):
    """Random generator of one replication; stream 0 is the data stream."""
    sid = config.SCENARIOS[scenario]['id']
    return np.random.Generator(np.random.PCG64(np.random.SeedSequence([config.MASTER_SEED, sid, rep, stream])))


def hash_frame(df):
    """SHA-256 of the column names, dtypes and raw little-endian bytes of a DataFrame."""
    h = hashlib.sha256()
    for c in df.columns:
        a = np.ascontiguousarray(df[c].to_numpy())
        h.update(f'{c}:{a.dtype.str}:{a.size};'.encode())
        h.update(a.astype(a.dtype.newbyteorder('<'), copy=False).tobytes())
    return h.hexdigest()


def check_versions():
    """Warn if the installed library versions differ from requirements.txt."""
    import pandas
    want = {}
    with open(os.path.join(os.path.dirname(config.__file__), 'requirements.txt')) as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith('#'):
                k, v = line.split('==')
                want[k] = v
    have = {'numpy': np.__version__, 'pandas': pandas.__version__}
    bad = {k: (have[k], want[k]) for k in have if have[k] != want.get(k)}
    if bad:
        print('WARNING: library versions differ from requirements.txt (have, want):', bad)
        print('         the data may differ and the hash check may fail.')
    return not bad
