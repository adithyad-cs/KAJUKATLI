# 11 — Phase 3: Value of Information and Decision Intelligence

| Field | Value |
|---|---|
| Document | `docs/PHASE3_VOI_AND_DECISION_INTELLIGENCE.md` (11 of 34) |
| Status | Draft v0.2 — specification. A **preview** of the EVSI layer is implemented locally (`kuan_engine/voi.py`, API, Evidence screen; §13) and reproduces [CALC-02] exactly. The rest of Phase 3, including multi-period transient response, is **not implemented** |
| Last updated | 2026-12-01 |
| Owner (role) | Optimization engineer + hydrogeology advisor |
| Depends on | [MATHEMATICAL_OPTIMIZATION_MODEL.md](MATHEMATICAL_OPTIMIZATION_MODEL.md), [HYDRAULIC_RESPONSE_MODEL.md](HYDRAULIC_RESPONSE_MODEL.md), [SPATIAL_UNCERTAINTY_MODEL.md](SPATIAL_UNCERTAINTY_MODEL.md) |

## 1. The question Phase 3 answers

> **What should we investigate next to improve groundwater allocation decisions, and why is that investigation valuable?**

The best next action is not always a new borehole. It may be a controlled pumping test, recovery monitoring, an additional observation period, a temporary logger, a borehole investigation or a geophysical survey. KUAN ranks candidate investigations by their **expected improvement of the allocation decision**, compares that improvement with cost and feasibility, explains the ranking, and requires human review.

Phase 3 also contains the multi-period planner (P-MP), fairness optimization and decision records. Their mathematics is specified in [MATHEMATICAL_OPTIMIZATION_MODEL.md](MATHEMATICAL_OPTIMIZATION_MODEL.md) §6 and §10. This document covers the information-planning layer and how all Phase 3 outputs are presented.

## 2. Three quantities KUAN keeps separate

| Quantity | Meaning | Unit | Called "economic value"? |
|---|---|---|---|
| Information gain | Reduction of uncertainty (entropy, variance, credible-set size) | bits, –, count | **No** |
| Decision value (EVSI) | Expected reduction of *decision loss* under KUAN's decision rule | m³-equivalent per week (× decision horizon) | No — unless a stakeholder-agreed conversion to money exists |
| Net economic value | EVSI converted to money minus investigation cost | ₹ | Only with an explicit, recorded conversion factor and cost source |

A common working formula, $\text{VOI}(a) = \mathbb{E}[\text{value after } a] - \text{current value} - \text{cost}(a)$ mixes units unless value and cost share a currency. KUAN therefore computes EVSI in decision-loss units and reports cost **beside it** in its own unit. A net value is computed only when the conversion is supplied (decision R7 in [EVIDENCE_AND_SOURCE_REGISTER.md](EVIDENCE_AND_SOURCE_REGISTER.md)).

## 3. Formal decision problem

* **States**: the documented scenario ensemble $\Omega$ (response scenarios from [HYDRAULIC_RESPONSE_MODEL.md](HYDRAULIC_RESPONSE_MODEL.md)), each with prior weight $p(\omega)$.
  * Conditional-simulation realizations are equiprobable draws *under the fitted model*, so equal weights are justified relative to that model.
  * Expert scenarios need expert-elicited weights with rationale.
  * If no defensible weights exist, formal EVSI is **not computed** and KUAN falls back to the heuristic score (§8).
* **Decisions**: a pumping plan $q$ from KUAN's *actual* decision rule $\delta$:
  * $\delta_{\text{rob}}(\Omega')$: the scenario-robust LP (P-SCN) over a scenario subset $\Omega'$ (KUAN's operational rule), or
  * $\delta_{\text{exp}}(p)$: minimise expected loss under weights $p$ (offered for comparison only).
* **Loss** of plan $q$ if scenario $\omega$ is true:

$$
L(q,\omega) = \sum_i w_i\,u_i(q) \;+\; \rho \sum_j \max\!\big(0,\ s^{(\omega)}_j(q) - s^{\max}_j\big)
$$

$\rho$ (m³-equivalent per metre of exceedance) encodes how unacceptable a protected-limit exceedance is. It is a **stakeholder parameter**, shown in the UI and sensitivity-tested. The two components (shortage and exceedance) are always reported separately as well.

## 4. Observation models (per action type)

Each candidate action $a$ has an observation model $p(y \mid \omega, a)$: what the investigation would measure under each scenario, and with what error.

| Action type | Predicted observable $\hat y_a(\omega)$ | Error model | Notes |
|---|---|---|---|
| Controlled pumping test (well $i$, observed at $j$, rate $Q_0$, duration $D$) | Drawdown at $j$ at time $D$ from the scenario's step response | Gaussian; $\sigma$ = instrument + model error (default 0.02 m, assumption A-V01) | Most direct test of $\alpha_{j,i}$ |
| Recovery monitoring | Residual drawdown curve features after shut-off | Gaussian per reading | Informs kernels and storage |
| Additional observation period / temporary logger | Time-series response to scheduled pumping | Gaussian with autocorrelation (AR(1)) | Informs $h(n)$ (Phase 3) |
| Borehole investigation at location $x$ | Unit thicknesses at $x$ in each realization | Gaussian logging error | Re-weights realizations (importance weights); full re-conditioning in a later run |
| Geophysical survey (profile) | Proxy of weathered thickness along the profile | Large, petrophysics-dependent error; expert-provided relation | Phase 3 research; weak likelihood |
| Water-level campaign | Baseline $s^0_j$ | Gaussian | Reduces baseline uncertainty |

Each action also carries **feasibility attributes**: consent required, equipment, duration, season window, disruption (a pumping test may require other pumps to stop), safe test rate, access, and a **user-entered cost**. KUAN does not invent prices. Demo data use relative cost units (`CU`) clearly labelled as such.

## 5. EVSI by preposterior analysis

With prior decision value $V_0 = \mathbb{E}_{\omega \sim p}\,L(\delta(\Omega), \omega)$:

1. For $\omega^{\text{true}} \sim p$ and noise draws, simulate $y \sim p(y \mid \omega^{\text{true}}, a)$.
2. Update $p(\omega \mid y) \propto p(y \mid \omega)\,p(\omega)$.
3. Decide with KUAN's rule. For $\delta_{\text{rob}}$, use the **credible subset** $\Omega'(y) = \{\omega : p(y \mid \omega) \ge \kappa \max_{\omega'} p(y \mid \omega')\}$ (default $\kappa = 1/20$, a likelihood-ratio bound; assumption A-V02), then re-solve P-SCN.
4. Score $L(q^\star(y), \omega^{\text{true}})$.

$$
\text{EVSI}(a) = V_0 - \mathbb{E}_{\omega^{\text{true}},\,y}\big[L(q^\star(y), \omega^{\text{true}})\big],\qquad
\text{EVPI} = V_0 - \mathbb{E}_{\omega}\big[L(\delta(\{\omega\}), \omega)\big] \ \ (\text{upper bound}).
$$

For the Bayesian rule $\delta_{\text{exp}}$, EVSI ≥ 0 by construction. For the robust credible-set rule it is usually non-negative but **not guaranteed**: a narrowed set can exclude the true scenario, and the exceedance penalty captures that risk. KUAN reports negative values honestly.

**Decision horizon**: EVSI is per planning week. The value over a season multiplies by the number of planning weeks the information remains valid (`decision_horizon_weeks`, user-set). It is never presented as a perpetual benefit.

**Computation**: $|A| \times |\Omega| \times N_{\text{noise}}$ posterior decisions. Caching by credible-subset signature makes this cheap: in [CALC-02], 2 actions × 18 scenarios × 200 noise draws needed only 47 distinct LP solves. Large ensembles run as background jobs, with fan-out as a future option ([SYSTEM_ARCHITECTURE.md](SYSTEM_ARCHITECTURE.md) §6).

## 6. Worked example [CALC-02] (synthetic)

**Synthetic, uncalibrated.** First computed by an M0 script (now kept in `experiments/m0/worked-examples/voi_example.py`); since `8cba17a` the engine reproduces every value exactly (§6.1). It reuses the 18-scenario ensemble of [MATHEMATICAL_OPTIMIZATION_MODEL.md](MATHEMATICAL_OPTIMIZATION_MODEL.md) §13 with equal prior weights.

Settings: $\rho$ = 10,000 m³-equivalent per metre (illustrative), $\sigma$ = 0.02 m, $\kappa = 1/20$, 200 noise draws per true scenario, and tests pumping 100 m³/day for 24 h.

| Candidate | Predicted test drawdown across scenarios | Mean credible subset size (of 18) | Expected loss after (m³-eq/week) | **EVSI (m³-eq/week)** |
|---|---|---|---|---|
| Current information (P-SCN over all 18) | – | 18 | 509.70 | – |
| A1: pumping test at W2, observe R2 | 0.000–0.166 m | 10.13 | 435.45 | **74.25** |
| A2: pumping test at W1, observe R1 | 0.000–0.024 m | 17.92 | 509.70 | **0.00** |
| Perfect information (bound) | – | 1 | – | EVPI = 342.27 |

Interpretation shown to users:

* **A1 is valuable** because it discriminates between scenarios that drive the binding constraint. W2's influence on R2 and the expert-assumed H2 connection decide how much W2 may pump. The test's predicted signal far exceeds measurement error, so plausible outcomes change the plan.
* **A2 has zero decision value**, even though it is a real measurement. Its predicted signal is at the noise level, and W1→R1 is not what limits the plan. "A test is not valuable merely because it collects data."
* Even the best single test recovers only about 22% of EVPI, so further investigations (for example recovery monitoring at R2, or a second observation point) may be worth ranking next.

### 6.1 Engine reproduction (T-VOI-03)

`kuan_engine/voi.py` recomputes [CALC-02] with its own planner (SciPy-HiGHS P-SCN over each credible subset), the same seed and the same noise stream: $V_0$ = 509.70, EVPI = 342.27, **EVSI(A1) = 74.25 ± 4.04** m³-eq/week (± one Monte Carlo standard error, stratified by true scenario), EVSI(A2) = 0.00, mean credible subsets 10.13 and 17.92 of 18, and 47 distinct LP solves. All values are synthetic and computed from equal prior weights, which are an assumption.

## 7. Candidate generation

Candidates are generated from the model, then edited by people:

1. **Binding-constraint analysis**: receptors with positive shadow prices and the scenario rows that bind ([MATHEMATICAL_OPTIMIZATION_MODEL.md](MATHEMATICAL_OPTIMIZATION_MODEL.md) §9).
2. **Uncertainty attribution**: well–receptor pairs whose coefficient range most changes the plan (finite-difference sensitivity of the plan value to each pair's range).
3. **Spatial attribution** (Phase 2 data): locations where realization disagreement correlates most with the binding coefficients. These become borehole or geophysics candidates.
4. **Human additions**: actions proposed by the facilitator or hydrogeologist, entered with the same attributes.

Infeasible candidates (no consent, unsafe rate, season closed) are kept in the list, marked **not feasible** with the reason, and not ranked.

## 8. Heuristic priority score (when probabilities are unsupported)

When defensible prior weights do not exist, KUAN computes and labels a **heuristic investigation-priority score**, never called VOI:

$$
\text{HPS}(a) = \frac{\sum_j \text{SP}_j \cdot \Delta R_{j}(a)}{\text{cost}(a)}
$$

* $\text{SP}_j$ is the shadow price at receptor $j$ (m³ per m).
* $\Delta R_j(a)$ is the expected reduction of the worst-case drawdown range at $j$ if the action discriminates scenarios. Discriminability is computed as $\operatorname{Var}_\omega[\hat y_a(\omega)]/\sigma_a^2$, capped.
* The cost is in the user's unit.

The UI shows the label "Heuristic priority score — ranks investigations by decision relevance; not an economic value", plus the inputs.

## 9. Ranking output and explanation

Each ranked investigation card shows:

* the action, location, type and feasibility status;
* the uncertainty it addresses (coefficients, kernels or geology);
* EVSI per week and over the decision horizon, or HPS with its label;
* cost (user-entered unit), and EVSI per unit cost when units allow;
* the method (preposterior EVSI with rule $\delta_{\text{rob}}$, $\kappa$, $\sigma$, $\rho$, N) with a link to the run manifest;
* **what would change**: "If the W2→R2 test shows a weak connection, W2 could pump up to X m³/week more within the protected limits";
* limitations, for example "equal prior weights assumed; geophysics likelihood expert-specified".

Recommendations require hydrogeologist approval before they are presented as KUAN's next-investigation plan. Approval and any override are logged with reasons.

## 10. Other Phase 3 decision-intelligence features

| Feature | Specification | Where |
|---|---|---|
| Multi-period response, delayed drawdown, recovery, cumulative pumping | Kernel convolution P-MP | [MATHEMATICAL_OPTIMIZATION_MODEL.md](MATHEMATICAL_OPTIMIZATION_MODEL.md) §10 |
| Rolling planning horizon | Commit week 1, re-plan weekly | same §10 |
| Additional uncertainty sources (recharge, demand, pump rate) | New scenario dimensions only when evidence supports them | [HYDRAULIC_RESPONSE_MODEL.md](HYDRAULIC_RESPONSE_MODEL.md) §11 |
| Fairness optimization / max-normalized-shortage constraints | F2–F4 with agreed policy | [MATHEMATICAL_OPTIMIZATION_MODEL.md](MATHEMATICAL_OPTIMIZATION_MODEL.md) §6 |
| Decision-loss comparison | Plans compared on $L(q,\omega)$ distributions across the full ensemble | Scenario Comparison screen ([APPLICATION_UX_SPECIFICATION.md](APPLICATION_UX_SPECIFICATION.md) §10) |
| Updated scenario evaluation | After new evidence: re-weight or rebuild the ensemble, re-run plans, show what changed | Reports & History |
| Human-reviewed recommendations | `review_decision` records with override reason | [DATABASE_AND_STORAGE_DESIGN.md](DATABASE_AND_STORAGE_DESIGN.md) |

## 11. Validation of the VOI layer

* **Sanity tests**: EVSI(a) ≤ EVPI. An action whose predicted observable is identical across scenarios has EVSI = 0. Doubling $\sigma$ never increases EVSI for the Bayesian rule.
* **Golden test**: the [CALC-02] values reproduced within Monte Carlo tolerance (fixed seed 20261129, so exact).
* **Convergence**: EVSI standard error reported. Ranking stability is checked by bootstrapping noise draws.
* **Review**: the advisor checks the observation models and costs before any field use.

## 12. Limitations

VOI is only as good as the prior weights, observation models and loss parameters. Equal weights over expert scenarios are an assumption, not a fact. Geophysical observation models are uncertain. The decision horizon is a user judgement. KUAN shows all of these as editable, visible inputs, and labels the output accordingly.

## 13. Implementation record (preview, local, 2026-12-01)

**Implemented** (`8cba17a`; evidence in [PROJECT_STATUS_AND_ACCEPTANCE_GATES.md](PROJECT_STATUS_AND_ACCEPTANCE_GATES.md) §10):

| Item | As built |
|---|---|
| Engine | `kuan_engine/voi.py`: preposterior EVSI with the rule $\delta_{\text{rob}}$ (P-SCN over the likelihood-ratio credible subset, κ = 1/20), loss = weighted unmet demand + ρ × exceedance (shortage and exceedance also reported separately), Monte Carlo stratified by true scenario with one seeded stream in candidate order, standard errors, EVPI, decision horizon |
| Observation models | **Controlled pumping test** (well $i$, observed at $j$, rate, duration): Theis T0 drawdown from each scenario's T and S, with the scenario's connection hypothesis; **observation period** (logger at $j$): one end-of-week reading $s^0_j + \alpha^{(\omega)}_j q$ under a stated pumping pattern, by default the current robust plan. Gaussian error, σ default 0.02 m (A-V01) |
| Candidates | The two documented [CALC-02] tests on the demo cluster; binding-constraint generation (for each binding receptor, a pumping test on the well with the largest coefficient range × upper bound, and an observation period); user-supplied candidates (≤ 12) with cost, unit and feasibility |
| Output | Ranked actions with EVSI ± standard error, share of EVPI, expected shortage reduction (m³/week) and fulfilment gain (percentage points), expected exceedance and the share of simulated outcomes that exceed a limit (under the assumed prior), credible-subset size, signal ÷ σ, "what would change", an explanation, and a recommendation labelled **pending hydrogeologist review**. Cost is shown in its own unit; a net value only with a stated conversion in the same unit (R7) |
| Provenance | Every result is labelled `provenance: derived`, with the data class of its inputs (`synthetic` on the demo); method, settings, assumptions and limitations travel with it |
| API and UI | `POST /optimization-runs/{run_id}/voi` ([API_SPECIFICATION.md](API_SPECIFICATION.md) §3.12); the "What to measure next" table on the Evidence & next measurement screen; the default analysis is part of the offline snapshot |
| Tests | T-VOI-01 (EVSI ≤ EVPI for the credible-set rule, with standard errors), T-VOI-02 (an identical observable has EVSI 0), T-VOI-03 (golden), reproducibility, negative EVSI reported as computed, validation; B-VOI-01 executed (status document §10.2) |

**Demo ranking** with the generated candidates: the one-week logger readings at R1 and R2 rank above the documented pumping tests (EVSI about 305 and 299 m³-eq/week against 74 for A1). These readings observe the constrained drawdown through the same response model as the plan, so their value is a **within-model** estimate and the most optimistic kind; model-structure error beyond σ is not represented.

**Not implemented** (still Phase 3 work, M5): the Bayesian rule $\delta_{\text{exp}}$; the heuristic priority score (§8); observation models for recovery monitoring, borehole investigation, geophysics, water-level campaigns and packer tests; uncertainty and spatial attribution in candidate generation; stored analyses, review decisions and overrides; ranking-stability bootstrap in the product. The **multi-period transient model** — kernels $h_{j,i}(n)$ with pumping in week τ affecting drawdown in week $t$ ($h_{j,i,t,\tau}$), delayed drawdown, recovery and the rolling horizon (P-MP, [MATHEMATICAL_OPTIMIZATION_MODEL.md](MATHEMATICAL_OPTIMIZATION_MODEL.md) §10) — is not implemented: the VOI preview values information for **one weekly decision** under the steady weekly response α.

## Related documents

[MATHEMATICAL_OPTIMIZATION_MODEL.md](MATHEMATICAL_OPTIMIZATION_MODEL.md) · [HYDRAULIC_RESPONSE_MODEL.md](HYDRAULIC_RESPONSE_MODEL.md) · [SPATIAL_UNCERTAINTY_MODEL.md](SPATIAL_UNCERTAINTY_MODEL.md) · [APPLICATION_UX_SPECIFICATION.md](APPLICATION_UX_SPECIFICATION.md) · [BENCHMARKS_AND_EXPERIMENTS.md](BENCHMARKS_AND_EXPERIMENTS.md) · [JURY_QUESTIONS_AND_ANSWERS.md](JURY_QUESTIONS_AND_ANSWERS.md)
