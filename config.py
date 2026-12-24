"""Seeds, design grid and fleet parameters of the rotation study (data package).

Question of the study: how much vehicle-driver rotation does an operator need before the two-way
fixed-effects attribution of excess fuel to vehicles and drivers becomes reliable, and how does the
answer change when the data violate the additive model (vehicle-driver interaction, effects that vary
with route or time of day, drift within the month, heavy-tailed and heteroskedastic noise, sorting)?

Every random number is drawn from numpy.random.SeedSequence([MASTER_SEED, scenario_id, rep, stream]);
stream 0 = data generation, stream 1 = analysis (split halves, random projections).
Scenario ids are part of the seed: never renumber an existing scenario.
"""
MASTER_SEED = 20261224
N_REPS = 12            # replications per scenario
N_PROBES = 50          # random projections (JLA) for leverages and B_ii of the leave-out estimator
TOP_Q = 0.10           # flag the top 10% of units
QC_LOG = 1.0           # quality control: |log fuel intensity - peer-group median| <= 1 (factor e)
MIN_TRIPS = 20         # minimum trips for a unit to be ranked / flagged
EF_KG_PER_L = 2.6765   # diesel CO2, IPCC (2006) default, tank-to-wheel
ROUND = 10

# Reliability targets used to read off the minimum rotation (stated before the runs).
TARGET_R = 0.80        # correlation of the shrunken estimates with the true effects
TARGET_PREC = 0.60     # share of flagged units that are truly in the top 10%
TARGET_VAR = 0.10      # |relative bias| of the variance-share estimate

# Generic mid-sized urban fleet (round numbers, not calibrated to any operator), one month of trips.
DEFAULTS = dict(V=500, D=1800, n_groups=8, lines_per_group=12, n_models=6, trips=120_000,
                k_pool=3, prim=0.0, p_spare=0.02, p_cross=0.01,
                sd_v=0.07, sd_d=0.07, sd_e=0.20, sd_cell=0.25, mean_ltkm=0.45,
                # departures from the additive model (0 = off)
                sd_match=0.0,      # SD of a vehicle x driver match effect
                veh_route=0.0,     # vehicle effect x (1 + veh_route * line gradient z-score)
                drv_band=0.0,      # driver effect x (1 + drv_band * peak-band multiplier)
                drift=0.0,         # SD of the within-month linear drift of each vehicle effect
                tails=0,           # 1 = Student-t(3) trip noise
                hetero=0.0,        # log-normal heteroskedasticity by driver and cell
                sort=0.0)          # positive sorting of drivers to vehicle pools

# Rotation is set by three levers that an operator controls:
#   k_pool  - number of buses in a driver's regular pool (1 = own-bus rostering)
#   p_spare - share of trips on a random spare bus of the depot
#   p_cross - share of trips on a bus of another depot (kept at 1% so that depots stay connected)
K_GRID = (1, 2, 3, 4, 6, 8)
SPARE_GRID = (0.0, 0.02, 0.05, 0.10, 0.20)
VOLUME = {'': 120_000, '_lo': 60_000}

MISSPEC = {
    'add':    dict(),
    'match':  dict(sd_match=0.05),
    'route':  dict(veh_route=0.5),
    'band':   dict(drv_band=0.5),
    'drift':  dict(drift=0.07),
    'noise':  dict(tails=1, hetero=0.5),
    'sort':   dict(sort=1.0),
    'all':    dict(sd_match=0.05, veh_route=0.5, drv_band=0.5, drift=0.07, tails=1, hetero=0.5, sort=1.0),
}
MISSPEC_ID = {'add': 0, 'match': 1, 'route': 2, 'band': 3, 'drift': 4, 'noise': 5, 'sort': 6, 'all': 7}
# The full rotation grid is run for the additive model, the match effect and all departures together;
# the single departures are run on a reduced grid.
FULL_GRID = ('add', 'match', 'all')
# replication 0 of these scenarios is stored as Parquet; all others are regenerated from their seeds
SAVE = ('add_k1_s00', 'add_k1_s05', 'add_k3_s02', 'add_k6_s05', 'match_k3_s02', 'all_k3_s02')
SUB_K = (1, 2, 3, 6)
SUB_SPARE = (0.0, 0.05)


def _sid(ms, k, spare, vol):
    return 100000 * (MISSPEC_ID[ms] + 1) + 1000 * k + int(round(spare * 100)) * 10 + (1 if vol else 0)


def _build():
    sc = {}
    for ms in MISSPEC:
        ks, sps = (K_GRID, SPARE_GRID) if ms in FULL_GRID else (SUB_K, SUB_SPARE)
        vols = VOLUME if ms == 'add' else {'': VOLUME['']}
        for k in ks:
            for s in sps:
                for vtag, n in vols.items():
                    name = f'{ms}_k{k}_s{int(round(s * 100)):02d}{vtag}'
                    sc[name] = dict(id=_sid(ms, k, s, vtag), misspec=ms, k_pool=k, p_spare=s, trips=n,
                                    **MISSPEC[ms])
    return sc


SCENARIOS = _build()


def params(name):
    p = dict(DEFAULTS)
    p.update({k: v for k, v in SCENARIOS[name].items() if k not in ('id', 'misspec')})
    return p
