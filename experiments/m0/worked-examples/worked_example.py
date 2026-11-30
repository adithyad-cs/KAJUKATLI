"""KUAN synthetic worked example (scratchpad research computation; NOT project code).
All inputs SYNTHETIC. Response generator: Theis (equivalent-continuous-rate, t = 7 d) — an uncalibrated EPM approximation.
LPs solved exactly by vectorised vertex enumeration (n = 5 decision variables), verified by feasibility checks.
Usage: python3 -I worked_example.py OUT.json"""
import json, math, sys, itertools
import numpy as np

# ---------------- synthetic inputs ----------------
wells = {"W1": (0.0, 0.0), "W2": (420.0, 150.0), "W3": (160.0, 500.0), "W4": (700.0, 460.0), "W5": (600.0, -220.0)}
receptors = {"R1": (260.0, 260.0), "R2": (640.0, 140.0)}
q_max_m3_per_h = np.array([10.0, 12.0, 8.0, 11.0, 9.0])
hours_per_week = 49.0                       # assumed allowed pumping hours/week (synthetic)
cap = q_max_m3_per_h * hours_per_week       # m3/week
demand = np.array([400.0, 460.0, 300.0, 430.0, 340.0])   # usable irrigation m3/week
eta = np.array([0.85] * 5)                  # delivery factor (dimensionless)
s0 = np.array([0.10, 0.05])                 # baseline drawdown (m)
smax = np.array([0.55, 0.45])               # protected limit (m)
T_set = [15.0, 30.0, 60.0]                  # m2/day
S_set = [0.002, 0.005, 0.01]                # storativity (-)
conn = {"H1": 1.0, "H2": 1.8}               # H2: expert-assumed preferential connection W2->R2 multiplier
t_days = 7.0
W, R = list(wells), list(receptors)


def E1(u):
    """Exponential integral E1 (Theis well function W(u))."""
    if u <= 0: raise ValueError
    if u < 1.0:
        g = 0.5772156649015329; s = -g - math.log(u); term = 1.0; k = 1
        while True:
            term *= -u / k; add = -term / k; s += add; k += 1
            if abs(add) < 1e-16 or k > 200: return s
    # continued fraction (Lentz)
    b = u + 1.0; c = 1e300; d = 1.0 / b; h = d
    for i in range(1, 300):
        a = -i * i; b += 2.0; d = 1.0 / (a * d + b); c = b + a / c; de = c * d; h *= de
        if abs(de - 1.0) < 1e-15: break
    return h * math.exp(-u)


def alpha_matrix(T, S, hyp):
    A = np.zeros((len(R), len(W)))
    for j, rj in enumerate(R):
        for i, wi in enumerate(W):
            dx = receptors[rj][0] - wells[wi][0]; dy = receptors[rj][1] - wells[wi][1]; r = math.hypot(dx, dy)
            u = r * r * S / (4.0 * T * t_days)
            A[j, i] = E1(u) / (4.0 * math.pi * T * t_days)   # m per (m3/week): Q[m3/d] = x/7
    if hyp == "H2": A[1, 1] *= conn["H2"]
    return A


scen = []
for T in T_set:
    for S in S_set:
        for h in conn:
            scen.append({"id": f"T{int(T)}_S{S}_{h}", "T": T, "S": S, "hyp": h, "A": alpha_matrix(T, S, h)})
nominal = next(s for s in scen if s["T"] == 30.0 and s["S"] == 0.005 and s["hyp"] == "H1")
Abar = nominal["A"]
Astack = np.array([s["A"] for s in scen])            # (M, J, I)
Amax = Astack.max(axis=0); Amin = Astack.min(axis=0)


def solve_lp(c, G, h, lb=None):
    """max c.x s.t. G x <= h, lb <= x <= cap (exact vertex enumeration, n=5)."""
    n = len(c); lb = np.zeros(n) if lb is None else lb
    Gf = np.vstack([G, np.eye(n), -np.eye(n)]); hf = np.concatenate([h, cap, -lb])
    best, bx = -np.inf, None
    rows = range(Gf.shape[0]); combos = np.array(list(itertools.combinations(rows, n)))
    for k in range(0, len(combos), 50000):
        cb = combos[k:k + 50000]; M = Gf[cb]; rhs = hf[cb]
        det = np.linalg.det(M); ok = np.abs(det) > 1e-12
        if not ok.any(): continue
        X = np.linalg.solve(M[ok], rhs[ok][..., None])[..., 0]
        feas = np.all(X @ Gf.T <= hf + 1e-9, axis=1)
        if not feas.any(): continue
        Xf = X[feas]; val = Xf @ c; m = int(np.argmax(val))
        if val[m] > best + 1e-12: best, bx = val[m], Xf[m]
    return bx


def report(name, x):
    usable = eta * x; unmet = np.maximum(demand - usable, 0.0)
    dd = s0[None, :] + np.einsum("mji,i->mj", Astack, x)       # drawdown per scenario, receptor
    margin = smax[None, :] - dd
    viol = int((margin < -1e-6).any(axis=1).sum())
    x = np.where(np.abs(x) < 1e-9, 0.0, x)
    nom = s0 + Abar @ x
    return {"plan": name, "x_m3_per_week": [round(v, 1) for v in x], "total_pumping_m3": round(float(x.sum()), 1),
            "unmet_m3": [round(v, 1) for v in unmet], "total_unmet_m3": round(float(unmet.sum()), 1),
            "fulfilment_pct": round(100 * (1 - unmet.sum() / demand.sum()), 2),
            "max_normalized_shortage": round(float((unmet / demand).max()), 4),
            "nominal_drawdown_m": [round(v, 4) for v in nom],
            "worst_drawdown_m": [round(v, 4) for v in dd.max(axis=0)],
            "worst_margin_m": [round(v, 4) for v in margin.min(axis=0)],
            "scenarios_violated": viol, "scenarios_total": len(scen)}


c = eta.copy()   # max usable supply  <=> min total unmet (equal weights, d fixed); x capped at d/eta via upper bound
ub = np.minimum(cap, demand / eta)
cap_backup = cap.copy(); cap = ub                         # pumping beyond demand has no value; cap at min(capacity, d/eta)
out = {"inputs": {"wells": wells, "receptors": receptors, "cap_m3_per_week": list(cap_backup), "ub_used_m3_per_week": [round(v, 2) for v in ub],
                  "demand_m3_per_week": list(demand), "eta": list(eta), "s0_m": list(s0), "smax_m": list(smax),
                  "T_set_m2_per_day": T_set, "S_set": S_set, "connectivity": conn, "t_days": t_days,
                  "distances_m": {rj: {wi: round(math.hypot(receptors[rj][0] - wells[wi][0], receptors[rj][1] - wells[wi][1]), 1) for wi in W} for rj in R}},
       "alpha_nominal_m_per_m3wk": Abar.round(8).tolist(), "alpha_min": Amin.round(8).tolist(), "alpha_max": Amax.round(8).tolist(),
       "scenario_ids": [s["id"] for s in scen], "plans": []}

# 1 deterministic (nominal)
x_det = solve_lp(c, Abar, smax - s0); out["plans"].append(report("deterministic_nominal", x_det))
# shadow prices by finite difference (+0.01 m on each receptor limit)
sp = []
for j in range(len(R)):
    h2 = smax - s0; h2 = h2.copy(); h2[j] += 0.01
    x2 = solve_lp(c, Abar, h2); sp.append(round(float((eta @ x2 - eta @ x_det) / 0.01), 1))
out["shadow_price_m3_usable_per_m_limit_nominal"] = sp
# 2 finite-scenario robust
Gs = Astack.reshape(-1, len(W)); hs = np.tile(smax - s0, len(scen))
x_sc = solve_lp(c, Gs, hs); out["plans"].append(report("scenario_robust_18", x_sc))
# 3 box (Soyster) with coefficient-wise max over scenarios
x_box = solve_lp(c, Amax, smax - s0); out["plans"].append(report("box_robust_coefwise_max", x_box))
# 4 budgeted (Bertsimas-Sim) Gamma = 2 around nominal with ahat = max upward deviation
ahat = Amax - Abar; G_b, h_b = [], []
for j in range(len(R)):
    for Sset in itertools.combinations(range(len(W)), 2):
        row = Abar[j].copy(); row[list(Sset)] += ahat[j, list(Sset)]; G_b.append(row); h_b.append(smax[j] - s0[j])
x_bud = solve_lp(c, np.array(G_b), np.array(h_b)); out["plans"].append(report("budgeted_gamma2", x_bud))
# 5 fairness: min max normalized shortage under scenario-robust constraints (bisection; A>=0), then max supply
lo, hi = 0.0, 1.0
for _ in range(60):
    mid = 0.5 * (lo + hi); L = np.maximum(0.0, (1 - mid) * demand / eta)
    feas = np.all(L <= cap + 1e-9) and np.all(Gs @ L <= hs + 1e-9)
    hi, lo = (mid, lo) if feas else (hi, mid)
tau = hi; L = np.maximum(0.0, (1 - tau) * demand / eta)
x_fair = solve_lp(c, Gs, hs, lb=L); out["fairness_tau_star"] = round(tau, 4); out["plans"].append(report("scenario_robust_fair_lexicographic", x_fair))
# 6 fairness-efficiency frontier: max usable supply s.t. scenario-robust constraints and normalized shortage <= tau_cap
front = []
for tc in [1.0, 0.9, 0.8, 0.7, round(tau, 4)]:
    Lc = np.maximum(0.0, (1 - tc) * demand / eta)
    if not (np.all(Gs @ Lc <= hs + 1e-9)): front.append({"tau_cap": tc, "feasible": False}); continue
    xf = solve_lp(c, Gs, hs, lb=Lc); rp = report(f"frontier_tau_{tc}", xf)
    front.append({"tau_cap": tc, "feasible": True, "fulfilment_pct": rp["fulfilment_pct"], "total_unmet_m3": rp["total_unmet_m3"], "max_normalized_shortage": rp["max_normalized_shortage"], "x_m3_per_week": rp["x_m3_per_week"]})
out["fairness_frontier"] = front
# 7 shadow prices of the scenario-robust plan (finite difference +0.01 m on each receptor limit)
spr = []
for j in range(len(R)):
    hh = np.tile(smax - s0, len(scen)).reshape(len(scen), len(R)); hh[:, j] += 0.01
    x2 = solve_lp(c, Gs, hh.reshape(-1)); spr.append(round(float((eta @ x2 - eta @ x_sc) / 0.01), 1))
out["shadow_price_m3_usable_per_m_limit_scenario_robust"] = spr
out["price_of_robustness_pct"] = round(100 * (eta @ x_det - eta @ x_sc) / (eta @ x_det), 2)
assert abs(E1(0.1) - 1.8229239584) < 1e-8 and abs(E1(1.0) - 0.2193839344) < 1e-8 and abs(E1(2.0) - 0.0489005107) < 1e-8
out["E1_selfcheck"] = "passed (0.1, 1.0, 2.0 vs tabulated values, tol 1e-8)"
json.dump(out, open(sys.argv[1], "w"), indent=1)
print("frontier:", json.dumps(front)); print("robust shadow prices:", spr, "| price of robustness %:", out["price_of_robustness_pct"])
for p in out["plans"]: print(json.dumps(p))
print("shadow prices (usable m3 per +1 m limit, nominal):", sp, "| tau* =", out["fairness_tau_star"])
print("alpha nominal (1e-4 m per m3/wk):", (Abar * 1e4).round(3).tolist())
print("alpha range R1:", (Amin[0] * 1e4).round(3).tolist(), (Amax[0] * 1e4).round(3).tolist())
print("alpha range R2:", (Amin[1] * 1e4).round(3).tolist(), (Amax[1] * 1e4).round(3).tolist())
