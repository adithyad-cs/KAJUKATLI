"""KUAN synthetic VOI example [CALC-02] (scratchpad research computation; NOT project code).
Preposterior Monte Carlo EVSI for two candidate pumping tests on the CALC-01 synthetic ensemble.
Decision rule (KUAN's operational rule): scenario-robust LP over the posterior-credible scenario subset.
Loss: unmet usable demand (m3/week) + rho * protected-limit exceedance (m) in the TRUE scenario.
Usage: python3 -I voi_example.py OUT.json"""
import json, math, sys, itertools
import numpy as np

wells = {"W1": (0.0, 0.0), "W2": (420.0, 150.0), "W3": (160.0, 500.0), "W4": (700.0, 460.0), "W5": (600.0, -220.0)}
receptors = {"R1": (260.0, 260.0), "R2": (640.0, 140.0)}
W, R = list(wells), list(receptors)
cap0 = np.array([10.0, 12.0, 8.0, 11.0, 9.0]) * 49.0
demand = np.array([400.0, 460.0, 300.0, 430.0, 340.0]); eta = np.full(5, 0.85)
ub = np.minimum(cap0, demand / eta)
s0 = np.array([0.10, 0.05]); smax = np.array([0.55, 0.45])
T_set, S_set, conn = [15.0, 30.0, 60.0], [0.002, 0.005, 0.01], {"H1": 1.0, "H2": 1.8}
RHO = 10000.0          # illustrative stakeholder penalty: m3-equivalent per metre of protected-limit exceedance
SIGMA = 0.02           # observation error (m) for a logged drawdown reading (assumed)
LR_KEEP = 1.0 / 20.0   # credible subset: keep scenarios with likelihood >= 1/20 of the max likelihood
N_NOISE = 200
rng = np.random.default_rng(20261129)


def E1(u):
    if u < 1.0:
        g = 0.5772156649015329; s = -g - math.log(u); term = 1.0; k = 1
        while True:
            term *= -u / k; add = -term / k; s += add; k += 1
            if abs(add) < 1e-16 or k > 200: return s
    b = u + 1.0; c = 1e300; d = 1.0 / b; h = d
    for i in range(1, 300):
        a = -i * i; b += 2.0; d = 1.0 / (a * d + b); c = b + a / c; de = c * d; h *= de
        if abs(de - 1.0) < 1e-15: break
    return h * math.exp(-u)


def dist(p, q): return math.hypot(p[0] - q[0], p[1] - q[1])


def alpha(T, S, hyp):
    A = np.zeros((2, 5))
    for j, rj in enumerate(R):
        for i, wi in enumerate(W):
            r = dist(receptors[rj], wells[wi]); u = r * r * S / (4 * T * 7.0)
            A[j, i] = E1(u) / (4 * math.pi * T * 7.0)
    if hyp == "H2": A[1, 1] *= conn["H2"]
    return A


scen = [(T, S, h, alpha(T, S, h)) for T in T_set for S in S_set for h in conn]
M = len(scen); prior = np.full(M, 1.0 / M)


def test_prediction(T, S, hyp, wi, rj, Q0=100.0, t=1.0):
    r = dist(receptors[rj], wells[wi]); u = r * r * S / (4 * T * t)
    s = Q0 * E1(u) / (4 * math.pi * T)
    if hyp == "H2" and wi == "W2" and rj == "R2": s *= conn["H2"]
    return s


def solve_lp(G, h):
    n = 5; Gf = np.vstack([G, np.eye(n), -np.eye(n)]); hf = np.concatenate([h, ub, np.zeros(n)])
    best, bx = -np.inf, None
    combos = np.array(list(itertools.combinations(range(Gf.shape[0]), n)))
    for k in range(0, len(combos), 100000):
        cb = combos[k:k + 100000]; Mx = Gf[cb]; rhs = hf[cb]
        det = np.linalg.det(Mx); ok = np.abs(det) > 1e-12
        if not ok.any(): continue
        X = np.linalg.solve(Mx[ok], rhs[ok][..., None])[..., 0]
        feas = np.all(X @ Gf.T <= hf + 1e-9, axis=1)
        if not feas.any(): continue
        Xf = X[feas]; val = Xf @ eta; m = int(np.argmax(val))
        if val[m] > best + 1e-12: best, bx = val[m], Xf[m]
    return bx


cache = {}


def plan_for(subset):
    key = tuple(sorted(subset))
    if key not in cache:
        G = np.vstack([scen[m][3] for m in key]); h = np.tile(smax - s0, len(key))
        cache[key] = solve_lp(G, h)
    return cache[key]


def loss(q, m_true):
    unmet = np.maximum(demand - eta * q, 0).sum()
    dd = s0 + scen[m_true][3] @ q
    exceed = np.maximum(dd - smax, 0).sum()
    return unmet + RHO * exceed, unmet, exceed


# prior decision (no new information): robust over all scenarios
q0 = plan_for(range(M))
V0 = float(np.mean([loss(q0, m)[0] for m in range(M)]))
# EVPI bound: know the true scenario exactly, plan for it alone
V_pi = float(np.mean([loss(plan_for([m]), m)[0] for m in range(M)]))

actions = {"A1_test_W2_obs_R2_24h": ("W2", "R2"), "A2_test_W1_obs_R1_24h": ("W1", "R1")}
res = {"V0_expected_loss_m3eq": round(V0, 2), "EVPI_m3eq_per_week": round(V0 - V_pi, 2), "actions": {}}
for name, (wi, rj) in actions.items():
    pred = np.array([test_prediction(T, S, h, wi, rj) for (T, S, h, _) in scen])
    losses = []; kept_sizes = []
    for m_true in range(M):
        for _ in range(N_NOISE):
            y = pred[m_true] + rng.normal(0.0, SIGMA)
            like = np.exp(-0.5 * ((y - pred) / SIGMA) ** 2)
            keep = [m for m in range(M) if like[m] >= LR_KEEP * like.max()]
            kept_sizes.append(len(keep))
            losses.append(loss(plan_for(keep), m_true)[0])
    Va = float(np.mean(losses))
    res["actions"][name] = {"expected_loss_after_m3eq": round(Va, 2), "EVSI_m3eq_per_week": round(V0 - Va, 2),
                            "mean_credible_subset_size": round(float(np.mean(kept_sizes)), 2),
                            "predicted_test_drawdown_range_m": [round(float(pred.min()), 4), round(float(pred.max()), 4)]}
res["settings"] = {"rho_m3eq_per_m": RHO, "sigma_m": SIGMA, "lr_keep": LR_KEEP, "n_noise": N_NOISE, "test_rate_m3_per_day": 100.0,
                   "test_duration_days": 1.0, "prior": "equal weights over 18 synthetic scenarios (assumption)", "distinct_plans_solved": len(cache)}
json.dump(res, open(sys.argv[1], "w"), indent=1); print(json.dumps(res, indent=1))
