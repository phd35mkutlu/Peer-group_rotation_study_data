"""Data-generating process of the rotation study: one month of trips of a synthetic bus fleet.

Additive core (the model that the estimator assumes):
  log(L/km)_t = log(mean) + cell_c(t) + vehicle_v(t) + driver_d(t) + e_t
  cell = model x line x direction x time band x day type (peer group)

Departures from the additive model (all off by default, see config.MISSPEC):
  sd_match   vehicle x driver match effect eta_vd ~ N(0, sd_match), fixed for each pair
  veh_route  the vehicle effect is scaled by (1 + veh_route * g_line), g_line a standardised route
             gradient, so that a weak engine loses more on hilly lines
  drv_band   the driver effect is scaled by (1 + drv_band * b_band), b = (+1, -0.5, +1, -1) for the
             morning peak, midday, evening peak and night bands (b has mean 0 over trips)
  drift      each vehicle effect drifts linearly within the month with slope ~ N(0, drift)
             (wear between services); the true effect is the monthly mean
  tails      Student-t(3) trip noise scaled to SD sd_e
  hetero     noise SD varies log-normally by driver and by cell
  sort       drivers' pools are drawn with weights exp(sort * z_v * z_d) (assortative rostering)
The targets of estimation are the structural effects vehicle_v and driver_d.

Rotation (who drives which bus) is set by three operator levers:
  k_pool   regular pool of buses of the driver's depot (1 = own-bus rostering)
  p_spare  share of trips on a random bus of the driver's depot (spares, replacements)
  p_cross  share of trips on a random bus of the fleet; such a trip runs on the lines of the driver's
           or the bus's depot (50/50)

simulate(p, rng) is a pure function of its arguments.
"""
import numpy as np
import pandas as pd

BAND_P = np.array([0.2, 0.45, 0.2, 0.15])
BAND_B = np.array([1.0, -0.5, 1.0, -1.0])
BAND_B = BAND_B - BAND_P @ BAND_B          # mean zero over trips


def simulate(p, rng):
    V, D = p['V'], p['D']
    G, L = p['n_groups'], p['lines_per_group']
    sd_v, sd_d, sd_e = p['sd_v'], p['sd_d'], p['sd_e']
    k_pool, trips = p['k_pool'], p['trips']
    h, kappa = p['hetero'], p['sort']

    veh_group = rng.integers(0, G, V)
    veh_model = rng.integers(0, p['n_models'], V)
    drv_group = rng.integers(0, G, D)
    veff = rng.normal(0, sd_v, V)
    deff = rng.normal(0, sd_d, D)
    zv = veff / sd_v if sd_v > 0 else np.zeros(V)
    zd = deff / sd_d if sd_d > 0 else np.zeros(D)
    slope = rng.normal(0, p['drift'], V) if p['drift'] > 0 else np.zeros(V)
    grad = rng.normal(0, 1, G * L)
    grad = (grad - grad.mean()) / grad.std()

    group_veh = [np.flatnonzero(veh_group == g) for g in range(G)]
    pool_mat = np.full((D, k_pool), -1, dtype=np.int64)
    pool_len = np.zeros(D, dtype=np.int64)
    for d in range(D):
        cand = group_veh[drv_group[d]]
        w = None
        if kappa > 0:
            w = np.exp(kappa * zv[cand] * zd[d])
            w /= w.sum()
        pool = rng.choice(cand, size=min(k_pool, len(cand)), replace=False, p=w)
        pool_mat[d, :len(pool)] = pool
        pool_len[d] = len(pool)
    activity = rng.gamma(2.0, 1.0, D)
    activity /= activity.sum()
    line_p = rng.gamma(0.8, 1.0, L)
    line_p /= line_p.sum()
    drv_noise = np.exp(h * rng.normal(0, 1, D) - h ** 2) if h > 0 else np.ones(D)

    drv = rng.choice(D, size=trips, p=activity)
    u = rng.random(trips)
    spare = u < p['p_spare']
    cross = (u >= p['p_spare']) & (u < p['p_spare'] + p['p_cross'])
    veh = pool_mat[drv, rng.integers(0, k_pool, trips) % pool_len[drv]]
    gsz = np.array([len(x) for x in group_veh])
    g = drv_group[drv[spare]]
    pick = (rng.random(int(spare.sum())) * gsz[g]).astype(np.int64)
    veh[spare] = np.array([group_veh[a][b] for a, b in zip(g.tolist(), pick.tolist())], dtype=np.int64)
    veh[cross] = rng.integers(0, V, int(cross.sum()))
    lg = drv_group[drv].copy()
    own = cross & (rng.random(trips) < 0.5)
    lg[own] = veh_group[veh[own]]
    line = lg * L + rng.choice(L, size=trips, p=line_p)
    direc = rng.integers(0, 2, trips)
    tband = rng.choice(4, size=trips, p=BAND_P)
    dtype = rng.choice(3, size=trips, p=[0.7, 0.15, 0.15])
    day = rng.random(trips)
    key = (((veh_model[veh] * (G * L) + line) * 2 + direc) * 4 + tband) * 3 + dtype
    uk, cell = np.unique(key, return_inverse=True)
    ceff = rng.normal(0, p['sd_cell'], len(uk))

    v_t = veff[veh] * (1 + p['veh_route'] * grad[line]) + slope[veh] * (day - 0.5)
    d_t = deff[drv] * (1 + p['drv_band'] * BAND_B[tband])
    if p['sd_match'] > 0:
        pair, pidx = np.unique(veh * D + drv, return_inverse=True)
        m_t = rng.normal(0, p['sd_match'], len(pair))[pidx]
    else:
        m_t = 0.0
    if p['tails']:
        e = rng.standard_t(3, trips) / np.sqrt(3.0)
    else:
        e = rng.normal(0, 1, trips)
    if h > 0:
        cn = np.exp(h * rng.normal(0, 1, len(uk)) - h ** 2)
        e = e * np.sqrt(cn[cell] * drv_noise[drv])
    y = np.log(p['mean_ltkm']) + ceff[cell] + v_t + d_t + m_t + sd_e * e
    km = rng.uniform(8, 25, trips)

    trips_df = pd.DataFrame({'veh': veh.astype(np.int64), 'drv': drv.astype(np.int64),
                             'cell_key': key.astype(np.int64), 'line': line.astype(np.int64),
                             'tband': tband.astype(np.int64), 'day': day, 'y': y, 'km': km})
    vehicles = pd.DataFrame({'veh': np.arange(V, dtype=np.int64), 'model': veh_model.astype(np.int64),
                             'group': veh_group.astype(np.int64), 'eff': veff})
    drivers = pd.DataFrame({'drv': np.arange(D, dtype=np.int64), 'group': drv_group.astype(np.int64),
                            'eff': deff})
    return trips_df, vehicles, drivers
