# 10 — Mathematical Optimization Model

| Field | Value |
|---|---|
| Document | `docs/MATHEMATICAL_OPTIMIZATION_MODEL.md` (10 of 34) |
| Status | Draft v0.2 — specification with an implementation record: P-DET, P-SCN, P-BOX, P-BUD, P-FAIR and P-ELASTIC since M1; P-POLY since M2 (§5.2.1). P-MP is not implemented |
| Last updated | 2026-12-01 |
| Owner (role) | Optimization engineer; reviewed by hydrogeology advisor |
| Depends on | [HYDRAULIC_RESPONSE_MODEL.md](HYDRAULIC_RESPONSE_MODEL.md), [DATA_DICTIONARY_AND_PROVENANCE.md](DATA_DICTIONARY_AND_PROVENANCE.md) |
| Used by | [API_SPECIFICATION.md](API_SPECIFICATION.md), [PHASE3_VOI_AND_DECISION_INTELLIGENCE.md](PHASE3_VOI_AND_DECISION_INTELLIGENCE.md), [VALIDATION_AND_TEST_STRATEGY.md](VALIDATION_AND_TEST_STRATEGY.md) |

Source tags follow [EVIDENCE_AND_SOURCE_REGISTER.md](EVIDENCE_AND_SOURCE_REGISTER.md): `[D1 p.N]` original KUAN dossier, `[CALC-01]` the synthetic worked example computed for this document (Section 13).

---

## 1. Purpose and scope

This document is the single authoritative statement of KUAN's allocation mathematics. It formalises and tightens the formulation in [D1 p.7–8], resolves notation conflicts, fixes units, and specifies every formulation the engine must eventually support:

| ID | Formulation | Phase | Status |
|---|---|---|---|
| P-DET | Deterministic LP with nominal response coefficients | 1 | **Implemented** (local, M1) |
| P-SCN | Finite-scenario robust LP over a documented ensemble | 1 | **Implemented** (local, M1; primary robust mode) |
| P-POLY | Polyhedral robust LP with LP-duality reformulation | 1 | **Implemented** (local, M2; §5.2.1) |
| P-BOX | Interval (box) robust LP — special case of P-POLY | 1 | **Implemented** (local, M1) |
| P-BUD | Budgeted (Bertsimas–Sim) robust LP | 1 (extension) | **Implemented** (local, M1), with the documented caution |
| P-FAIR | Min–max normalized shortage and ε-constraint fairness frontier | 1 → 3 | **Implemented** for one period (local, M1: F2/F3 and the frontier) |
| P-MP | Multi-period LP with time-response kernels, rolling horizon | 3 | Specified; **not implemented** |
| P-ELASTIC | Infeasibility diagnosis by elastic relaxation (diagnostic only) | 1 | **Implemented** (local, M1) |

Implementation status and test evidence: [PROJECT_STATUS_AND_ACCEPTANCE_GATES.md](PROJECT_STATUS_AND_ACCEPTANCE_GATES.md) §2, §9 and §10. The engine plans one weekly period ($|T| = 1$); the period index $t$ below is kept for the multi-period form.

Out of scope here: how response coefficients are *produced* (see [HYDRAULIC_RESPONSE_MODEL.md](HYDRAULIC_RESPONSE_MODEL.md)) and how investigations are valued (see [PHASE3_VOI_AND_DECISION_INTELLIGENCE.md](PHASE3_VOI_AND_DECISION_INTELLIGENCE.md)).

**Non-negotiable interpretation rule** [D1 p.7]: every robustness statement is conditional on (a) the true response lying inside the declared uncertainty set or ensemble, (b) the linear response approximation being adequate over the planning period and operating range, and (c) the protected thresholds being valid and correctly measured. KUAN never presents a robust schedule as a guarantee of field safety.

## 2. Notation and units (canonical)

The dossiers use `s[i,t]` for unmet demand and `s0`, `S`, `Smax` for drawdown [D1 p.7]. To remove the symbol collision, **unmet demand is renamed `u`** (decision R5 in [EVIDENCE_AND_SOURCE_REGISTER.md](EVIDENCE_AND_SOURCE_REGISTER.md)). All other symbols keep the dossier meaning.

| Symbol | Meaning | Unit | Notes / source |
|---|---|---|---|
| $i \in I$ | Participating pumping well | – | [D1 p.7] |
| $j \in J$ | Protected receptor (domestic-water point, observation well) | – | May coincide with a well [D1 p.7] |
| $t \in T$ | Planning period | – | Phase 1: exactly one 7-day period [D1 p.8] |
| $\omega \in \Omega$ | Response scenario in a documented ensemble | – | – |
| $q_{i,t}$ | **Pumped volume** from well $i$ in period $t$ (decision) | m³/week | Volume over the period, *not* a rate |
| $u_{i,t}$ | Unmet usable irrigation demand (decision) | m³/week | Renamed from `s[i,t]` |
| $d_{i,t}$ | Usable irrigation requirement assigned to well $i$ | m³/week | – |
| $\eta_i$ | Delivery factor, pumped → usable volume | – | $0 < \eta_i \le 1$, sourced |
| $\dot q^{\max}_i$ | Measured/rated pump discharge | m³/h | Stored as a rate |
| $H_{i,t}$ | Allowed pumping hours in the period | h/week | Power-supply or agreed hours (assumption A-O02) |
| $Q^{\max}_{i,t}$ | Pumping volume cap $= \dot q^{\max}_i \cdot H_{i,t}$ | m³/week | Resolves the source dossiers' `m3_week` vs `m3_day` conflict (R4) |
| $w_{i,t}$ | Shortfall weight (stakeholder priority) | – | Visible, sensitivity-tested [D1 p.7] |
| $c_{i,t}$ | Operating cost per unit pumped (optional) | ₹/m³ | Only if supplied by users |
| $\lambda$ | Cost–shortfall trade-off | m³/₹ | Makes the objective unit m³-equivalent |
| $s^{0}_{j,t}$ | Baseline drawdown before the decision | m | Measured or modelled; missing ⇒ constraint unavailable [D1 p.9] |
| $s^{\max}_{j,t}$ | Allowed modelled drawdown at receptor $j$ | m | Locally agreed/validated [D1 p.7] |
| $\alpha_{j,i}$ | Weekly response coefficient: drawdown at $j$ per unit weekly volume at $i$ | m per (m³/week) |; definition in [HYDRAULIC_RESPONSE_MODEL.md](HYDRAULIC_RESPONSE_MODEL.md) §3 |
| $U_j$ | Uncertainty set of plausible response vectors $\alpha_j$ | – | Non-empty and bounded [D1 p.7] |
| $D_j,\ g_j$ | Polyhedron data $U_j = \{\alpha_j \ge 0 : D_j \alpha_j \le g_j\}$ | rows × \|I\| | Row units must match $g_j$ |
| $\pi_{j,t}$ | Dual vector for the robust constraint | – | $\pi \ge 0$ |
| $\bar\alpha,\ \hat\alpha,\ \Gamma_j$ | Nominal coefficient, deviation, budget (P-BUD) | –, –, – | $0 \le \Gamma_j \le \lvert I\rvert$ |
| $h_{j,i}(n)$ | Pulse-response kernel at lag $n$ weeks (Phase 3) | m per (m³/week) | $h_{j,i}(0) = \alpha_{j,i}$ (§10) |
| $\nu_{i,t} = u_{i,t}/d_{i,t}$ | Normalized shortage | – | Defined only when $d_{i,t} > 0$ |
| $\tau$ | Maximum normalized shortage (fairness variable) | – | $0 \le \tau \le 1$ |

Dimensional check: $\alpha_{j,i}\,[\text{m}/(\text{m}^3/\text{week})] \times q_{i,t}\,[\text{m}^3/\text{week}] = [\text{m}]$, consistent with $s^0$ and $s^{\max}$. The engine must reject any coefficient whose declared unit differs from `m_per_m3_per_week` (see [DATA_DICTIONARY_AND_PROVENANCE.md](DATA_DICTIONARY_AND_PROVENANCE.md)).

## 3. The Phase 1 planning boundary

* One planning period of exactly seven days; $q_{i,t}$ is the **total volume** pumped in those seven days [D1 p.8].
* $\alpha_{j,i}$ maps that weekly volume to **one declared drawdown measure** at receptor $j$. The default measure is *end-of-week drawdown under an equivalent continuous pumping rate $q/7$ m³/day* (alternatives and their consequences: [HYDRAULIC_RESPONSE_MODEL.md](HYDRAULIC_RESPONSE_MODEL.md) §3).
* The single-period model does **not** represent delayed drawdown, recovery or carry-over from earlier weeks except through the measured or modelled baseline $s^0_{j,t}$ [D1 p.8]. Phase 3 replaces it with kernels (§10). The UI and every exported report must state this boundary on any Phase 1 result.

## 4. Deterministic LP (P-DET)

### 4.1 Objective

Primary objective (equal-unit, stakeholder-weighted shortfall plus optional cost) [D1 p.7]:

$$
\min_{q,u}\ \sum_{i,t} w_{i,t}\,u_{i,t} \;+\; \lambda \sum_{i,t} c_{i,t}\,q_{i,t}
$$

$\lambda$ carries units m³/₹ so both terms are m³-equivalent. When cost data are absent, $\lambda = 0$ and KUAN adds an explicit tie-breaking upper bound (below) rather than a hidden arbitrary penalty. *As implemented (M2)*: an optional tie-breaker with relative costs $c_i$ (default 1) and $\lambda \ge 0$ (default 0); see §5.2.1. Large arbitrary weights are not a substitute for stakeholder agreement [D1 p.7].

### 4.2 Constraints

$$
\begin{aligned}
&\eta_i\,q_{i,t} + u_{i,t} \ \ge\ d_{i,t} && \forall i,t && \text{(demand balance, [D1 p.7])}\\
&0 \le q_{i,t} \le \bar Q_{i,t},\quad \bar Q_{i,t} = \min\!\big(Q^{\max}_{i,t},\ d_{i,t}/\eta_i\big) && \forall i,t && \text{(capacity; no pumping beyond usable demand)}\\
&u_{i,t} \ge 0 && \forall i,t\\
&s^0_{j,t} + \sum_i \bar\alpha_{j,i}\,q_{i,t} \ \le\ s^{\max}_{j,t} && \forall j \in J_{\text{checkable}},\ t && \text{(protected drawdown, nominal)}\\
&\textstyle\sum_i q_{i,t} \le B_t && \text{optional} && \text{(group-agreed budget only, never derived from a district category [D1 p.7])}
\end{aligned}
$$

* The cap at $d_{i,t}/\eta_i$ encodes the policy "do not pump water that has no stated use". Without it, the LP is free to pump extra water when $\lambda = 0$, which raises drawdown for no benefit. The policy is configurable (`allow_surplus_pumping = false` by default).
* $J_{\text{checkable}}$ excludes receptors whose baseline or limit is missing; those receptors are reported as **unchecked**, never silently dropped (missing-data policy [D1 p.9]).
* Domestic-water protection is a **hard** constraint [D1 p.8]. It is never moved into the objective as a soft penalty.

### 4.3 Matrix form used by the engine

Variables $x = [q;\ u] \in \mathbb{R}^{2|I|}$ (Phase 1). The engine builds `c`, `A_ub`, `b_ub`, `bounds` explicitly, attaching **row metadata** to every constraint (`kind`, `receptor_id`, `well_id`, `scenario_id`, `source_refs`). Row metadata powers the explanation layer (§12) and infeasibility diagnostics (§8). Equality is avoided so that duals of the demand rows remain interpretable.

## 5. Robust formulations

### 5.1 Finite-scenario robust LP (P-SCN) — primary robust mode

Given a documented ensemble $\{(\alpha^{(\omega)}, s^{0,(\omega)})\}_{\omega \in \Omega}$ produced by the hydraulic-response bridge:

$$
s^{0,(\omega)}_{j,t} + \sum_i \alpha^{(\omega)}_{j,i}\,q_{i,t} \ \le\ s^{\max}_{j,t}\qquad \forall j, t,\ \forall \omega \in \Omega
$$

Interpretation is **scenario-robust over the documented ensemble**, not a universal guarantee. Because $q \ge 0$ and the constraint is linear in $\alpha$, enforcing every scenario is exactly equivalent to robustness over the convex hull $\operatorname{conv}\{\alpha^{(\omega)}\}$; adding interior points cannot change the solution. This is why P-SCN is preferred for auditability: each binding row names a concrete scenario a reviewer can inspect.

Size: $|J|\,|T|\,|\Omega|$ drawdown rows. With 5 wells, 2 receptors and 18 scenarios ([CALC-01]) this is 36 rows; with 200 spatial realizations and 10 receptors it is 2,000 rows, trivial for HiGHS. Dominated scenario rows (componentwise ≤ another row with equal right-hand side) may be pruned before solving; pruning is logged.

### 5.2 Polyhedral robust LP with LP dualization (P-POLY)

For $U_j = \{\alpha_j \ge 0: D_j\alpha_j \le g_j\}$ the robust requirement [D1 p.7], is

$$
s^0_{j,t} + \max_{\alpha_j \in U_j} \alpha_j^{\top} q_t \ \le\ s^{\max}_{j,t}.
$$

The inner problem is the LP $\max\{q_t^{\top}\alpha: D_j\alpha \le g_j,\ \alpha \ge 0\}$, whose dual is $\min\{g_j^{\top}\pi: D_j^{\top}\pi \ge q_t,\ \pi \ge 0\}$. By weak duality any dual-feasible $\pi$ upper-bounds the inner maximum. By strong duality (inner LP feasible and bounded) the bound is tight. The robust counterpart is therefore the linear system [D1 p.8]:

$$
\begin{aligned}
D_j^{\top}\,\pi_{j,t} &\ \ge\ q_t && (\pi_{j,t} \in \mathbb{R}^{m_j}_{\ge 0},\ m_j = \text{rows of } D_j)\\
s^0_{j,t} + g_j^{\top}\,\pi_{j,t} &\ \le\ s^{\max}_{j,t}
\end{aligned}
$$

Dimension check: $D_j \in \mathbb{R}^{m_j \times |I|}$, $g_j \in \mathbb{R}^{m_j}$, $\pi_{j,t} \in \mathbb{R}^{m_j}$, $D_j^{\top}\pi_{j,t} \in \mathbb{R}^{|I|}$ matches $q_t$. Units: if row $r$ of $D_j$ is dimensionless, $g_{j,r}$ has the units of $\alpha$; then $\pi$ has units m³/week, and $g^{\top}\pi$ is in metres.

**Mandatory pre-solve checks** (a schedule may only be labelled *robust* if all pass):

1. *Non-emptiness*: solve $\max\{0 : D_j\alpha \le g_j, \alpha \ge 0\}$. Infeasible ⇒ reject $U_j$ with diagnostic `UNCERTAINTY_SET_EMPTY`.
2. *Boundedness in every direction that can increase drawdown*: since $q \ge 0$, it suffices that $\max\{\mathbf{1}^{\top}\alpha : \alpha \in U_j\} < \infty$. Unbounded ⇒ `UNCERTAINTY_SET_UNBOUNDED` and the robust run is rejected [D1 p.8].
3. *Dual feasibility at the returned solution*: recompute $\max_{\alpha \in U_j}\alpha^{\top}q^\star$ directly by solving the inner LP. It must match $g_j^{\top}\pi^\star$ within tolerance $10^{-7}$ (relative), otherwise `DUALITY_CHECK_FAILED`.
4. *Containment report*: list which documented scenarios $\alpha^{(\omega)}$ lie inside $U_j$. A set that excludes documented scenarios is flagged.

#### 5.2.1 As implemented (engine `kuan_engine/optimization/polyhedral.py`, M2)

* **Rows**: for each checkable receptor $j$ the engine adds dual variables $\pi_j \ge 0$ (one per row of $D_j$), the rows `poly_dual` $q_i - \sum_k D_{j,ki}\,\pi_{j,k} \le 0$ (that is, $D_j^{\top}\pi_j \ge q$) and one protected row `poly_drawdown` $g_j^{\top}\pi_j \le s^{\max}_j - s^0_j$. With one period, $\pi_{j,t} = \pi_j$. Columns of $D_j$ are matched to wells by ID, not by position.
* **Pre-solve gate (mandatory; no LP is built if any set fails)**, reported as structured validation issues:

  | Rule | Check |
  |---|---|
  | V-POLY-01 | Malformed set: $g$ not in `m_per_m3_per_week`; shape mismatch; duplicate, missing or unknown well IDs; non-finite entries; unknown receptor; more than one set for a receptor; no set for a checkable receptor |
  | V-POLY-02 | Empty set: the phase-one LP $\min\{0 : D_j\alpha \le g_j,\ \alpha \ge 0\}$ is infeasible |
  | V-POLY-03 | Unbounded set: $\max\{\mathbf{1}^{\top}\alpha : \alpha \in U_j\}$ is unbounded (the message names wells with no bounding row) |
  | V-POLY-04 | Numerical failure of either check |

* **Default set** when the request gives none: the coefficient-wise ensemble box $\alpha_i \le \max_\omega \alpha_i^{(\omega)}$ plus a **pairwise coupling cap** for every pair of wells, $\alpha_a + \alpha_b \le \max_\omega(\alpha_a^{(\omega)} + \alpha_b^{(\omega)})$. Every documented scenario lies inside this $U_j$ and $U_j$ is never larger than the box, so the plan lies between P-SCN and P-BOX. The resolved sets are stored in the run manifest, so re-runs use the same sets.
* **Post-solve checks**: (a) the worst case $\max_{\alpha \in U_j}\alpha^{\top}q^\star$ is recomputed from the primal side and must satisfy $s^0_j + \text{worst} \le s^{\max}_j + 10^{-6}\max(1, |s^{\max}_j|)$, otherwise the run is reported as `numerical_issue` and no plan is shown; the effective limits include any what-if offsets. (b) **Extreme-vertex verification**: every vertex of $U_j$ is enumerated (all sets of $|I|$ active constraints, up to 500 000 candidate sets) and $s^0_j + \alpha_v^{\top}q^\star$ is compared with the limit. The run record reports vertices checked and vertices above the limit.
* **Cost tie-breaker**: the objective may add $\lambda\sum_i c_i q_i$ with $\lambda \ge 0$ (default 0) and relative costs $c_i \ge 0$ (default 1), validated on every solve and also applied in P-FAIR stage 2. With $\lambda = 0$ every documented result, including [CALC-01], is unchanged. The reported objective stays the weighted unmet demand in m³/week; the tie-breaker term is not mixed into it.
* **Demo result** (synthetic, in-sample): the default set gives 72.26 % fulfilment against 73.59 % for P-SCN and 69.01 % for P-BOX; 84 (R1) and 98 (R2) vertices are checked and none exceeds its limit.
* **Tests** (`engine/tests/test_polyhedral.py`): box rows $I\alpha \le \bar\alpha$ reproduce P-BOX (objective and $q$ within $10^{-8}$); pairwise caps are less conservative than P-BOX and safe at every vertex; a hand-checked two-well coupled cap; empty, unbounded and malformed sets are rejected before solving; P-POLY limit offsets and finite-difference shadow prices; λ = 0 leaves [CALC-01] unchanged.
* **Not implemented**: a containment report for user-supplied sets, and the comparison P-SCN versus P-POLY over $\operatorname{conv}\{\alpha^{(\omega)}\}$ (§14).

### 5.3 Interval (box) robust LP (P-BOX)

With $U_j = \{\alpha^{-}_j \le \alpha_j \le \alpha^{+}_j\}$ and $q \ge 0$, the worst case is attained at the upper bounds (Soyster-type), giving

$$
s^0_{j,t} + \sum_i \alpha^{+}_{j,i}\,q_{i,t} \ \le\ s^{\max}_{j,t}.
$$

This is simple and auditable but often **over-conservative**, because no single physical state attains every upper bound at once. In [CALC-01], the coefficient-wise maximum over 18 scenarios gives 69.01% fulfilment against 73.59% for P-SCN on the same ensemble (Section 13). The independent-bounds weakness is noted in [D1 p.9].

### 5.4 Budgeted robust LP (P-BUD, Bertsimas–Sim)

$U_j(\Gamma_j) = \{\alpha_j : \alpha_{j,i} = \bar\alpha_{j,i} + \hat\alpha_{j,i}\,\zeta_i,\ 0 \le \zeta_i \le 1,\ \sum_i \zeta_i \le \Gamma_j\}$ (upward deviations only, since only increases in $\alpha$ worsen drawdown when $q \ge 0$). The robust counterpart via LP duality:

$$
\begin{aligned}
s^0_{j,t} + \sum_i \bar\alpha_{j,i}\,q_{i,t} + \Gamma_j\,z_{j,t} + \sum_i p_{j,i,t} &\ \le\ s^{\max}_{j,t}\\
z_{j,t} + p_{j,i,t} &\ \ge\ \hat\alpha_{j,i}\,q_{i,t} \quad \forall i\\
z_{j,t} \ge 0,\ p_{j,i,t} &\ \ge 0
\end{aligned}
$$

For integer $\Gamma_j$ this is equivalent to enforcing the nominal row plus the $\Gamma_j$ largest deviation terms, i.e. all $\binom{|I|}{\Gamma_j}$ subset rows. The engine uses that equivalence in tests.

**Caution ([CALC-01]):** with $\Gamma = 2$ built from the same 18-scenario ensemble, P-BUD reaches 79.94% fulfilment but **violates 5 of the 18 documented scenarios**. Low-T scenarios raise every coefficient simultaneously, which a budget of 2 does not cover. Rule: a budgeted set may only be used after the scenario evaluator confirms zero violations on the documented ensemble, or the UI must display the violation count prominently. $\Gamma$ is never presented as a probability level.

### 5.5 Choosing the representation

| Situation | Use |
|---|---|
| Calibrated or spatial ensemble of response matrices available | P-SCN (default) |
| Only per-coefficient bounds from tests or expert review | P-BOX, with the conservatism disclosed |
| Joint, evidence-supported constraints between coefficients | P-POLY [D1 p.9] |
| Exploring less conservative plans | P-BUD, only with the ensemble violation check |

## 6. Fairness (P-FAIR)

Unconstrained LPs push shortage to the cheapest corner. In [CALC-01] the scenario-robust plan shuts well W2 entirely (normalized shortage 1.0 for one participant) because W2 has the largest coefficients at both receptors. KUAN therefore always reports the distribution of $\nu_{i,t}$ [D1 p.13] and offers explicit, agreed fairness rules [D1 p.8]:

* **F1 Report-only**: show each participant's $\nu_{i,t}$ (always on).
* **F2 Min–max normalized shortage**: $\min \tau$ s.t. $u_{i,t} \le \tau\,d_{i,t}\ \forall i,t$ plus all constraints.
* **F3 Lexicographic**: solve F2 for $\tau^\star$, then minimise the §4.1 objective subject to $u_{i,t} \le (\tau^\star + \epsilon)\,d_{i,t}$.
* **F4 ε-constraint frontier**: for a participant-agreed cap $\tau_{\text{cap}}$, minimise the objective subject to $u_{i,t} \le \tau_{\text{cap}}\,d_{i,t}$. Sweeping $\tau_{\text{cap}}$ produces the fairness–efficiency frontier shown in the Optimization screen ([APPLICATION_UX_SPECIFICATION.md](APPLICATION_UX_SPECIFICATION.md) §9).

[CALC-01] frontier (scenario-robust constraints): $\tau_{\text{cap}}$ = 1.0 / 0.9 / 0.8 / 0.7 / 0.6657 gives fulfilment 73.59% / 68.11% / 60.97% / 50.65% / 33.46%. Strict equality (F2/F3 at $\tau^\star = 0.6657$) costs 40 percentage points of fulfilment. The rule must therefore be a stakeholder choice, recorded with the run [D1 p.8], and KUAN never applies one silently.

When all drawdown coefficients are non-negative (the normal case), feasibility of F2 at a given $\tau$ can be checked by setting $q_i = (1-\tau)\,d_i/\eta_i$ and testing the drawdown rows. Bisection on $\tau$ is then exact and cheap. The engine uses this to pre-check the LP solution in tests.

## 7. Solver strategy

| Option | Assessment | Decision |
|---|---|---|
| SciPy `linprog(method="highs")` (SciPy 1.18.1) | HiGHS dual simplex / IPM; returns `ineqlin.marginals` (dual values), status codes; already a scientific dependency | **Primary** backend (`SciPyHighsBackend`) |
| `highspy` 1.16.0 (direct HiGHS, MIT) | Basis access, ranging, warm starts; richer diagnostics | Secondary backend (`HighsPyBackend`) for ranging and diagnostics; also a **cross-check** backend in tests |
| Pyomo 6.11.0 (BSD-3) + HiGHS | Algebraic modelling, readable; the dossiers' proposed stack [D1 p.10] | Optional research adapter. Not on the runtime path, to reduce dependency surface and cold-start time ([ARCHITECTURE_DECISIONS.md](ARCHITECTURE_DECISIONS.md) ADR-011) |

All backends receive the same canonical `LPProblem` object (`c`, `A_ub`, `b_ub`, `bounds`, `row_meta`, `col_meta`, `units`). Status mapping to KUAN's taxonomy: `optimal`, `feasible`, `infeasible`, `unbounded`, `time_limit`, `numerical_issue`, `error`. A separate run outcome `not_assessable` is used when validation blocks the run for insufficient evidence. Messages distinguish "no solution found", "infeasible under current constraints" and "not enough evidence to assess".

Tolerances: primal and dual feasibility $10^{-7}$. Coefficient magnitudes ($\alpha \sim 10^{-5}$–$10^{-3}$ m per m³/week, $q \sim 10^2$–$10^3$ m³/week) give drawdown terms of order $10^{-2}$–$10^0$ m, which is well scaled. Rows are scaled to metres. The engine logs the condition indicators HiGHS reports.

## 8. Infeasibility (P-ELASTIC)

Infeasibility arises when, for example, $s^0_{j,t} > s^{\max}_{j,t}$ (the receptor is already beyond its limit), when minimum-supply or fairness floors conflict with drawdown limits, or when a group budget conflicts with mandatory floors. Policy [D1 p.8–9]:

1. Report `infeasible` honestly and **never** relax a protected constraint to manufacture a plan.
2. Run a separate **diagnostic** elastic LP: add $\sigma_r \ge 0$ to each candidate row $r$ (protected rows included, but *only in the diagnostic*) and minimise $\sum_r \kappa_r\sigma_r$, with $\kappa_r$ larger for protected rows. Report each row with $\sigma_r > 0$ as "the smallest change to this constraint that would make the model feasible", with its unit (e.g. "R1 limit would need +0.07 m").
3. Where the solver exposes an Irreducible Infeasible Subsystem (IIS), report it as well (availability through highspy to be confirmed during implementation; marked NV).
4. The diagnostic output is labelled **"Diagnostic — not a recommendation"** and cannot be exported as a schedule.

## 9. Sensitivity and explainability

* **Shadow prices** (duals of the drawdown rows): the marginal gain in usable supply (m³/week) per +1 m of protected limit. [CALC-01] scenario-robust plan: R1 ≈ 1,288.8 and R2 ≈ 105.5 m³ per m (finite difference, +0.01 m). The nominal deterministic plan has zero shadow prices because its limits are slack. UI copy states that a shadow price is a model sensitivity, **not** a recommendation to relax a protected limit.
* **Bound-width sensitivity** (the dossier's "sensitivity slider" [D1 p.6]): a multiplier $\kappa \ge 0$ scales deviations around the nominal coefficients, $\alpha^{\pm}(\kappa) = \bar\alpha \pm \kappa(\alpha^{\pm} - \bar\alpha)$, followed by a re-solve. The slider is labelled "uncertainty width ×κ" and never as a confidence level [D1 p.9].
* **Price of robustness**: $\text{PoR} = (V_{\text{DET}} - V_{\text{ROB}})/V_{\text{DET}}$ in usable supply. [CALC-01]: 26.41% for P-SCN against P-DET.
* **Parametric sweeps**: over $s^{\max}_j$, $\Gamma_j$ and $\tau_{\text{cap}}$, executed as background jobs when more than 20 re-solves are required ([SYSTEM_ARCHITECTURE.md](SYSTEM_ARCHITECTURE.md) §6).

## 10. Multi-period model (P-MP, Phase 3)

The static $\alpha_{j,i}$ is replaced by kernels in which pumping in week $\tau$ affects drawdown in a later week $t$ [D1 p.8]. Under time-invariant linear response, the dossier notation $h[j,i,t,\tau]$ reduces to $h_{j,i}(t-\tau)$:

$$
s_{j,t} = s^{0}_{j,t} + \sum_{i}\ \sum_{\tau = t_0}^{t} h_{j,i}(t-\tau)\,q_{i,\tau} \;+\; s^{\text{hist}}_{j,t},
$$

where $s^{\text{hist}}_{j,t}$ is the residual effect of pumping recorded before the horizon (computed from logged history with the same kernels) and $s^0_{j,t}$ is a time-varying background trajectory (seasonal or recharge-driven) supplied as a scenario input. By construction $h_{j,i}(0) = \alpha_{j,i}$ under the Phase 1 definition ([HYDRAULIC_RESPONSE_MODEL.md](HYDRAULIC_RESPONSE_MODEL.md) §8), so Phase 1 is the $|T| = 1$ special case and the models agree.

Constraints per period: demand balance and capacity for each $t$, protected limits for each $(j,t)$ and each scenario kernel set $h^{(\omega)}$. Recovery emerges naturally: if $q_{i,\tau} = 0$ after week $\tau_0$, the remaining drawdown is the decaying tail $\sum h(t-\tau)q_\tau$.

**Rolling horizon (model-predictive control)**: plan over $T_h$ weeks (default 4), commit only week 1, then ingest new observations, update baselines, kernels or scenario weights, and re-plan. Each committed week is stored as an immutable run with its manifest ([DATABASE_AND_STORAGE_DESIGN.md](DATABASE_AND_STORAGE_DESIGN.md) §4).

**Multi-period fairness**: cumulative normalized shortage $\sum_t u_{i,t}/\sum_t d_{i,t}$, optionally with per-week caps, as agreed by the group.

Size: $2|I||T_h|$ variables and $|J||T_h||\Omega|$ drawdown rows (for example, 5 wells × 4 weeks × 2 receptors × 50 scenarios = 400 rows).

## 11. Evaluation metrics

Definitions follow [D1 p.13]; all are computed by the scenario evaluator, never estimated by the frontend.

| Metric | Definition | Unit |
|---|---|---|
| Demand fulfilment | $1 - \sum u / \sum d$ when $\sum d > 0$ | % |
| Total planned pumping | $\sum q$ | m³/week |
| Worst-case modelled drawdown | $\max_{j,\omega}\ s^{0,(\omega)}_{j} + \sum_i \alpha^{(\omega)}_{j,i} q_i$ over the evaluation set | m |
| Constraint margin | $s^{\max}_j$ − worst-case drawdown (negative = violation) | m |
| Violation count | Number of evaluation scenarios with any protected violation | count |
| Normalized shortage distribution | $\{\nu_i\}$, plus max and spread | – |
| Solver time and stability | Wall time and status across repeated runs | s |
| Data completeness | Share of required fields backed by measurement or explicit assumption | % |

**Fair comparison rule**: P-DET and robust plans use identical wells, demand, capacities and receptors. Every plan is evaluated on the same evaluation set, which includes **hold-out** scenarios not used to build the plan and **out-of-set** stress cases.

## 12. Explanation mapping

Each binding row's metadata is turned into a plain-language explanation (examples):

| Binding row kind | Generated explanation (template) |
|---|---|
| `drawdown_limit` (scenario $\omega$) | "Pumping at W2 is limited because, in scenario T15/S0.002 (expert-assumed connection H2), R2's modelled drawdown would exceed its 0.45 m protected limit." |
| `capacity` | "W4 is pumping at its stated limit of 539 m³/week (11 m³/h × 49 h)." |
| `fairness_cap` | "No participant may receive less than (1 − 0.8) of their demand under the agreed fairness rule." |
| `unchecked_receptor` | "R3 could not be checked: no baseline water level. KUAN does not treat this receptor as protected." |

Explanations always cite the evidence and calibration status of the coefficients involved ( contract fields).

## 13. Worked example [CALC-01] (synthetic)

**Everything in this section is SYNTHETIC.** It was computed in an isolated scratchpad (not in the repository) with exact vertex enumeration of each LP and a Theis-based, uncalibrated response generator. It demonstrates the mathematics and behaviour; it is not field evidence. Inputs and results are reproducible from the JSON recorded in [BENCHMARKS_AND_EXPERIMENTS.md](BENCHMARKS_AND_EXPERIMENTS.md) §5.

### 13.1 Inputs

| Item | W1 | W2 | W3 | W4 | W5 |
|---|---|---|---|---|---|
| Local position (m) | (0, 0) | (420, 150) | (160, 500) | (700, 460) | (600, −220) |
| Pump discharge $\dot q^{\max}$ (m³/h) | 10 | 12 | 8 | 11 | 9 |
| $Q^{\max}$ at 49 h/week (m³/week) | 490 | 588 | 392 | 539 | 441 |
| Usable demand $d$ (m³/week) | 400 | 460 | 300 | 430 | 340 |
| $\bar Q = \min(Q^{\max}, d/\eta)$, $\eta = 0.85$ | 470.6 | 541.2 | 352.9 | 505.9 | 400.0 |

Receptors: R1 at (260, 260), $s^0 = 0.10$ m, $s^{\max} = 0.55$ m; R2 at (640, 140), $s^0 = 0.05$ m, $s^{\max} = 0.45$ m.

Ensemble (18 scenarios): $T \in \{15, 30, 60\}$ m²/day × $S \in \{0.002, 0.005, 0.01\}$ × connectivity hypothesis {H1: none; H2: *expert-assumed* preferential path W2→R2, coefficient ×1.8}. Nominal: $T = 30$, $S = 0.005$, H1. Coefficients use the Theis generator with $t = 7$ days and an equivalent continuous rate ([HYDRAULIC_RESPONSE_MODEL.md](HYDRAULIC_RESPONSE_MODEL.md) §5).

Nominal $\bar\alpha$ (×10⁻⁴ m per m³/week): R1 = [1.167, 4.280, 2.647, 0.447, 0.171]; R2 = [0.088, 3.540, 0.152, 1.619, 1.218].

### 13.2 Results

| Plan | q (m³/week) W1–W5 | Fulfilment | Total unmet (m³) | Max ν | Nominal drawdown R1/R2 (m) | Worst drawdown R1/R2 (m) | Violations (of 18) |
|---|---|---|---|---|---|---|---|
| P-DET (nominal) | 470.6, 541.2, 352.9, 505.9, 400.0 | 100.00% | 0.0 | 0.000 | 0.509 / 0.382 | 1.109 / 1.246 ¹ | **9** |
| P-SCN (18 scenarios) | 470.6, 0.0, 296.4, 504.0, 400.0 | 73.59% | 509.7 | **1.000** | 0.263 / 0.189 | 0.550 / 0.450 | 0 |
| P-BOX (coefficient-wise max) | 470.6, 0.0, 250.2, 446.2, 400.0 | 69.01% | 598.1 | 1.000 | 0.248 / 0.179 | 0.515 / 0.422 | 0 |
| P-BUD (Γ = 2) | 470.6, 85.7, 352.9, 505.9, 400.0 | 79.94% | 387.2 | 0.842 | 0.314 / 0.220 ¹ | 0.656 ¹ / 0.559 | **5** |
| P-FAIR lexicographic (τ* = 0.6657) | 157.3, 180.9, 118.0, 169.1, 133.7 | 33.43% | 1,284.8 | 0.666 | 0.237 / 0.161 | 0.437 ¹ / 0.450 | 0 |

¹ Corrected during M1 (2026-11-30). The M0 table rounded these values twice: first to four decimals in the worked-example JSON (1.2465, 0.2205, 0.6565, 0.4375), then to three. Single rounding of the exact values (1.24646, 0.22047, 0.65649, 0.43747 m) gives the figures shown. The independent M1 engine (SciPy-HiGHS) reproduces the exact values; the original M0 output is preserved in `experiments/m0/worked-examples/worked_example.json`. No headline result (violations, fulfilment, price of robustness) changed.

### 13.3 What the example demonstrates (demo narrative)

1. A plan can look perfectly safe under one assumed response (P-DET meets all demand, nominal margins 0.041 m and 0.068 m) and still violate protected limits in half of the plausible scenarios.
2. The robust plan protects every documented scenario but reallocates shortage. The cost (price of robustness, 26.41%) is visible, not hidden.
3. Interval bounds are more conservative than the ensemble they summarise (69.01% vs 73.59%).
4. A budgeted set can quietly fail the documented ensemble (5 violations), so ensemble checks are mandatory.
5. Efficient robust plans can be unfair (W2 fully curtailed); fairness is an explicit, agreed policy with a measurable cost.

## 14. Required mathematical tests (summary)

Full test plan: [VALIDATION_AND_TEST_STRATEGY.md](VALIDATION_AND_TEST_STRATEGY.md) §3.

* Analytic toy LPs (1–2 wells) with hand-derived optima, including degenerate and tie cases.
* Strong duality: primal objective equals the dual objective within $10^{-7}$.
* P-POLY versus explicit vertex enumeration of small polytopes: identical robust feasibility (**implemented**, `test_polyhedral.py`; also P-POLY with box rows versus P-BOX).
* P-BUD with integer Γ versus subset enumeration: identical solutions.
* P-SCN versus P-POLY with $U = \operatorname{conv}\{\alpha^{(\omega)}\}$: identical feasibility (not implemented yet).
* Hypothesis property tests: widening uncertainty never increases fulfilment; tightening $s^{\max}$ never increases fulfilment; permuting well order permutes the solution; scaling all units consistently leaves decisions invariant.
* Backend cross-check: SciPy-HiGHS and highspy objectives agree within tolerance.
* Reproducibility: identical manifest gives identical output within solver tolerance [D1 p.13].
* [CALC-01] golden regression: the five plans in §13.2 reproduced to ±0.1 m³/week and ±0.01 percentage points.

## 15. Limitations

* Linear superposition can fail under dewatering, large drawdown relative to saturated thickness, or turbulent fracture flow [D1 p.4]. Phase 1 restricts claims to the tested operating range.
* Recharge, demand and pump-rate uncertainties are acknowledged but not robustified in Phase 1 [D1 p.17]. Phase 3 can add them as scenario dimensions when evidence supports them.
* A robust plan is only as good as its uncertainty representation. Out-of-set stress tests demonstrate the conditional nature of the guarantee [D1 p.13].

## Related documents

[HYDROGEOLOGY_MODEL.md](HYDROGEOLOGY_MODEL.md) · [HYDRAULIC_RESPONSE_MODEL.md](HYDRAULIC_RESPONSE_MODEL.md) · [SPATIAL_UNCERTAINTY_MODEL.md](SPATIAL_UNCERTAINTY_MODEL.md) · [PHASE3_VOI_AND_DECISION_INTELLIGENCE.md](PHASE3_VOI_AND_DECISION_INTELLIGENCE.md) · [API_SPECIFICATION.md](API_SPECIFICATION.md) · [VALIDATION_AND_TEST_STRATEGY.md](VALIDATION_AND_TEST_STRATEGY.md) · [BENCHMARKS_AND_EXPERIMENTS.md](BENCHMARKS_AND_EXPERIMENTS.md) · [GLOSSARY.md](GLOSSARY.md)
