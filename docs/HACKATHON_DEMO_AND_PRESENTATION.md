# 28 — Hackathon Demo and Presentation

| Field | Value |
|---|---|
| Document | `docs/HACKATHON_DEMO_AND_PRESENTATION.md` (28 of 34) |
| Status | Draft v0.1. Slide recommendations only; **the deck has not been edited** |
| Last updated | 2026-12-01 |
| Owner (role) | Research/presentation lead (WS-6) with the team leader |
| Related | [JURY_QUESTIONS_AND_ANSWERS.md](JURY_QUESTIONS_AND_ANSWERS.md) · [RENDER_DEPLOYMENT_RUNBOOK.md](RENDER_DEPLOYMENT_RUNBOOK.md) §10–§11 |

## 1. Competition facts used

Full list and verification status: [PROJECT_CHARTER.md](PROJECT_CHARTER.md) §9.

| Fact | Status |
|---|---|
| IDEATION 2026, Anveshan Club, BIET Davangere; 1–2 December 2026; 24-hour offline; Agri Tech track | User-provided [USR] |
| Judging: Innovation & Originality, Technical Complexity & Execution, Practical Feasibility & Impact, Presentation & Live Demo Quality (25% each) | User-provided |
| Seven-slide deck | User-provided; matches [P1] |
| Five-minute demo | Planned in the team dossier [D1 p.11–12] and the deck [P1 s.6]. **The official slot length and the pitch/demo/Q&A split are unverified (Q-C02)** |
| Submission checklist | Observed in the template material (§2). **Not independently verified as official rules** |

## 2. Submission checklist (from the template material)

The uploaded deck contains an unlisted slide part (`slide8.xml`, not in the presentation's slide list) with a "BEFORE YOU SUBMIT (delete this slide)" checklist [P1 slide 8 XML]:

| Checklist item | Current deck | Action |
|---|---|---|
| Slides 1 to 7 only | 7 listed slides; the checklist slide part is not shown | Confirm that the exported file shows exactly 7 slides |
| No [brackets] or guide lines left | None found in the extracted text | Re-check after edits |
| A diagram or picture on slides 3 and 4 | Slide 3 "one idea in one picture"; slide 4 pipeline diagram [P1 s.3–4] | Keep; replace with KUAN visuals (§4) |
| AI tools, libraries and sources declared | Slide 7: references and "AI assistance: ChatGPT" [P1 s.7] | Add Claude Code (used for this documentation), any AI tools used in implementation, and the libraries actually used |
| File name `Teamleadername_TeamName` | The upload is named `ADITHYAD_KAJUKATLI_1.pptx` | Final file `ADITHYAD_KAJUKATLI.pptx` or `.pdf`; confirm the accepted format and whether a suffix is allowed (Q-C03) |
| Upload on the IDEATION website before the deadline | Deadline not recorded | Confirm the deadline (Q-C04) |

## 3. Slide-by-slide alignment

The current deck reflects Phase 1 framing from D1. Recommendations bring it in line with the integrated product **only to the extent implemented at presentation time** (§5).

| Slide | Current content [P1] | One main message [D1 p.16] | Recommended update | Visual (§4) |
|---|---|---|---|---|
| 1 Cover | "KUAN — Robust weekly pumping plans for uncertain aquifers"; problem statement; Agri Tech | KUAN makes shared pumping plans under uncertain aquifer response | Keep the template fields. Add the tagline "From subsurface uncertainty to explainable groundwater decisions." if the template allows a subtitle | Wordmark only |
| 2 Problem | Fracture-controlled aquifers; CGWB 2025 Davanagere 85.65%, Semi-Critical; objectives | Hard-rock aquifers are heterogeneous; interaction is uncertain | Keep. Add "regional indicator, not well-level evidence" next to the CGWB figure [D1 p.3]. Add "proximity ≠ connectivity" [D1 p.4] | V1 conceptual cross-section |
| 3 Solution | Input → bound uncertainty → optimize → explain; conditional-robustness principle | KUAN turns bounded interaction uncertainty into a weekly allocation workflow | Show the full chain (evidence → hydrogeology → spatial uncertainty → hydraulic response → robust allocation → VOI), with implemented steps solid and specified steps outlined | V2 workflow chain |
| 4 Technical approach | Robust constraint; 4-step demo; stack "Python • Pyomo • HiGHS • FastAPI • React" | A robust LP checks worst-case drawdown; nominal and robust plans are compared | Update the stack to the decided one: Python, SciPy + HiGHS (Pyomo optional, ADR-011), FastAPI, PostgreSQL/PostGIS, React, VTK.js, three.js/R3F, Render. Keep the formula. Demo steps from §7 | V3 deterministic versus robust |
| 5 Feasibility & risks | Feasibility, beneficiaries, risks, scale; positioning; prior-art note | Prototype feasible; field readiness depends on calibration and consent | Add the three-phase roadmap and the gates (expert review, consent, pilot). Keep the honest positioning | V4 fairness frontier (optional) |
| 6 Demo plan | 24-hour sprint windows; "what judges will see" | Judges can change assumptions and see a re-solve | Replace with the actual demo path (J1). State what was pre-built versus built at the event, if the rules require it (Q-C01) | V5 3D difference view (screenshot from the product) |
| 7 Architecture | Inputs → data prep → optimizer → validation → application; refs; AI declaration | Inputs flow through uncertainty, optimization, validation and an explainable dashboard | Update to the integrated architecture and Render topology; refresh references and the AI and library declaration | V6 architecture diagram |

## 4. KUAN visuals inside slides

The deck uses the organiser-style template: a dark circuit-board background with neon outlines [P1 s.1–7]. Slide frames follow the template. **Figures that KUAN produces inside slides use the product palette** ("Mineral & Water", [DESIGN_SYSTEM.md](DESIGN_SYSTEM.md) §2): basalt or mineral grounds, aquifer teal as the single accent, amber and red only for warnings and violations. Rules:

1. Every chart is labelled SYNTHETIC, carries units and cites its source in the caption (run ID once the engine exists).
2. Before implementation, [CALC-01] values may be shown only as "worked example computed with SciPy-HiGHS during design (M0)". After M1 they come from engine runs (T-MATH-11).
3. Conceptual figures are captioned as conceptual (the V1 cross-section follows [D1 p.4] Fig. 1).
4. No stock imagery, no AI-generated "aquifer" art, no fake dashboards.
5. Projector check: contrast of chart colours on the dark template verified on the venue projector or a similar screen at T−2 h.

| ID | Visual | Content | Source |
|---|---|---|---|
| V1 | Conceptual hard-rock cross-section | Saprolite, fissured layer, basement; wells; "possible connection — measure, do not assume" | [D1 p.4] Fig. 1 (redrawn) |
| V2 | Workflow chain | Seven-step chain with implementation status | KUAN workflow (redrawn from the status document) |
| V3 | Deterministic versus robust | Fulfilment 100.00% versus 73.59%; violations 9/18 versus 0/18 (in-sample); price of robustness 26.41% | [CALC-01] |
| V4 | Fairness frontier | τ_cap 1.0 / 0.9 / 0.8 / 0.7 / 0.6657 → 73.59 / 68.11 / 60.97 / 50.65 / 33.46% | [CALC-01] |
| V5 | 3D drawdown difference | Screenshot of Aquifer 3D: plan A − plan B, receptor rings, SYNTHETIC watermark, "depth-averaged, analytical" | Product (M1) |
| V6 | Architecture | Render topology (static site, API, worker, Postgres) and the engine modules | [RENDER_DEPLOYMENT_ARCHITECTURE.md](RENDER_DEPLOYMENT_ARCHITECTURE.md) §5 |
| V7 | Next-investigation ranking (preview shipped locally, 2026-12-01) | Evidence & next measurement screen: documented W2→R2 test EVSI 74.25 ± 4.04 m³-eq/week, W1→R1 0.00; generated logger readings rank higher (within-model estimates); N = 5 of 30 boreholes, interpolation blocked | [CALC-02]; product (`8cba17a`) |

## 5. Claims discipline

At T−2 h, the presenter generates the "what is implemented" statement from [PROJECT_STATUS_AND_ACCEPTANCE_GATES.md](PROJECT_STATUS_AND_ACCEPTANCE_GATES.md) §2. Nothing beyond that list is claimed [D1 p.18].

| Claim | Allowed? | Condition |
|---|---|---|
| "On the documented 18-scenario set, the deterministic plan violates a protected limit in 9 scenarios; the robust plan in none (in-sample)" | Yes | Engine reproduces [CALC-01]; say "in-sample" |
| "The robust plan guarantees the protected wells stay safe" | **No** | The guarantee is conditional on the declared set, the response approximation and valid thresholds |
| "Robust plans cost 26% of usable supply in this example" | Yes | Say "in this synthetic example" |
| "KUAN ranks the W2→R2 pumping test first" | **No** (not true of the default ranking) | Say: "Of the two documented tests, KUAN values the W2→R2 test at 74.25 m³-eq/week and the W1→R1 test at zero; a one-week logger reading under the current plan ranks higher, as a within-model estimate" |
| "KUAN tells you what to measure next" | Yes, with conditions | "On this synthetic ensemble with equal prior weights (an assumption); recommendations await a hydrogeologist's review" |
| "The polyhedral plan is safe at every vertex of its uncertainty set" | Yes, with conditions | Say "in-sample: the set is built from the documented scenarios" |
| "3D digital twin", "calibrated aquifer model" | **No** | Not built; excluded in [D1 p.12] |
| "MODFLOW-integrated" | **No** before M4 | "MODFLOW 6 integration is planned as an optional engine" |
| "Saves water", "increases yields", "protects wells" | **No** | No valid comparison exists [D1 p.15] |
| "First robust groundwater optimizer" | **No** | Prior art exists [D1 p.14–15] |
| "Field-ready" | **No** | Requires gates G-SCI-1, G-GOV-1/2 and a pilot |
| "Deployed on Render" | Only if deployed and the smoke suite is green | Otherwise "runs locally; Render deployment designed" |

## 6. Fallback and rehearsal

### 6.1 Demo modes (in order of preference)

| Mode | What runs | Switch criterion | What the presenter says |
|---|---|---|---|
| Live | Production on Render | – | – |
| Local | `docker compose` stack on the demo laptop | Production health fails, or two consecutive actions take > 3 s | "Switching to our local deployment" |
| Snapshot | Static build with precomputed artifacts; banner "Offline snapshot — computed {timestamp} by run {run_id}" | Local stack fails | "This is an offline snapshot of real engine runs from {time}" |
| Recording | Screen recording of J1 made at T−24 h | All above fail | "A recording of the live system" (never presented as live) |

### 6.2 Rehearsal plan

| When | Rehearsal | Pass criterion |
|---|---|---|
| T−36 h (or as soon as J1 works) | Full live run, timed | Completes in ≤ 5:00 with no errors |
| T−24 h | Fallback run with Wi-Fi disabled (local, then snapshot); record the backup video | Both modes complete |
| T−4 h | Final timed run on the presentation laptop and display settings | ≤ 5:00; synthetic labels visible on the projector |
| T−15 min | Golden run once (CALC-01 values visible); tabs pre-opened | Matches the expected values |

The fallback operator ([TEAM_WORKSTREAMS.md](TEAM_WORKSTREAMS.md) §6) rehearses the switch at least twice.

## 7. Demo script (5:00), aligned with J1

Adapted from [D1 p.11–12]. Uses only P0 features. Stretch items appear only if shipped.

| Time | Action | Message |
|---|---|---|
| 0:00–0:30 | Landing hero → ENTER KUAN | "A conceptual picture of hard-rock aquifers; now the real system." |
| 0:30–1:05 | Overview: synthetic five-well cluster, demands, receptors, data classes | "A controlled software scenario, not field data." [D1 p.11] |
| 1:05–1:45 | Scenario Builder: 18 documented response scenarios (T, S, connection hypothesis) | "We make the uncertainty explicit instead of assuming one aquifer." |
| 1:45–2:40 | Run deterministic and robust plans → Compare: 9/18 versus 0/18 violations, 100.00% versus 73.59% fulfilment | "A plan can look feasible under one assumed response and fail under others." |
| 2:40–3:20 | Switch to the more conservative box set and re-solve (69.01%); show the fairness frontier | "More conservative assumptions cost supply; fairness is a visible choice." |
| 3:20–4:15 | Aquifer 3D: plan difference surface, receptor rings, provenance inspector | "The 3D shows what the plan does to modelled drawdown, with its provenance." |
| 4:15–5:00 | Evidence & next measurement: the N < 30 gate and the VOI ranking (shipped as a preview); human approval | "KUAN supports decisions; it is not a simulator, a legal allocation or a safety guarantee." |

## 8. Questions and answers

Prepared answers: [JURY_QUESTIONS_AND_ANSWERS.md](JURY_QUESTIONS_AND_ANSWERS.md). The science Q&A lead and the technical Q&A lead are assigned in [TEAM_WORKSTREAMS.md](TEAM_WORKSTREAMS.md) §6.

## 9. Day-of checklist

Two charged laptops with the local stack and snapshot · display adapters (HDMI, USB-C) · power strip · mobile hotspot · browser profile with notifications off, zoom at 100%, display at 1920×1080 · fonts self-hosted (no network needed) · tabs pre-opened (landing, workspace, health) · deck exported as PDF on both laptops and a USB drive · recording of J1 · printed one-page fact sheet with [CALC-01] values and limits.

## Related documents

[JURY_QUESTIONS_AND_ANSWERS.md](JURY_QUESTIONS_AND_ANSWERS.md) · [IMPLEMENTATION_ROADMAP.md](IMPLEMENTATION_ROADMAP.md) · [RENDER_DEPLOYMENT_RUNBOOK.md](RENDER_DEPLOYMENT_RUNBOOK.md) · [PERSONAS_AND_USER_JOURNEYS.md](PERSONAS_AND_USER_JOURNEYS.md) · [PROJECT_STATUS_AND_ACCEPTANCE_GATES.md](PROJECT_STATUS_AND_ACCEPTANCE_GATES.md)
