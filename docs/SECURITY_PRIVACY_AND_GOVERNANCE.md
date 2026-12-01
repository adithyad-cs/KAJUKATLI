# 22 — Security, Privacy and Governance

| Field | Value |
|---|---|
| Document | `docs/SECURITY_PRIVACY_AND_GOVERNANCE.md` (22 of 34) |
| Status | Draft v0.1 — policy and control design; not legal advice. Only basic controls exist locally (input validation, RFC 9457 errors, in-memory rate limiting, `nosniff`); **no authentication, roles or consent records**. Q-G02 confidential-source boundary notes updated 2026-12-01 (§10, §12) |
| Last updated | 2026-12-01 |
| Owner (role) | QA/data steward with backend lead; product lead for governance |

## 1. Principles

1. **Voluntary decision support.** KUAN proposes; people decide [D1 p.6]. No compulsory quotas, no pump control, no legal allocation authority [D1 p.5].
2. **Privacy by design.** Collect the minimum; separate identity from technical data; share only with consent [D1 p.14].
3. **Evidence and accountability.** Every input has a source; every decision, override and model change is audited.
4. **Honest outputs.** Synthetic, conceptual and modelled content is labelled; claims are limited to what evidence supports [D1 p.15].
5. **Render-only, minimal attack surface.** No third-party runtime scripts; private networking for data services.

## 2. Assets and threats

| Asset | Sensitivity | Main threats |
|---|---|---|
| Participant PII (name, phone, village) | High | Disclosure, misuse |
| Exact private well locations | High (economic and social sensitivity) | Disclosure to other participants or the public |
| Pumping, demand and water-level records | Medium–high | Inference about farm operations; disputes |
| Consent records | High (legal basis) | Tampering |
| Model outputs and recommendations | Medium | Misrepresentation as orders; tampering |
| Credentials and secrets | Critical | Account takeover |
| Evidence files (logs, test data) | Medium | Unauthorised access; malicious uploads |

Threat actors: external attackers; curious or adversarial participants; mis-scoped roles; insiders; automated scanners (the repository is public).

STRIDE highlights and mitigations:

| Threat | Mitigation |
|---|---|
| Spoofing | Strong password hashing (argon2id), rate-limited login, session hardening, optional TOTP for admin and hydrogeologist roles (Phase 2) |
| Tampering | Server-side validation, immutable runs and manifests, audit triggers, ETag concurrency control |
| Repudiation | Append-only audit events with actor and request IDs |
| Information disclosure | RBAC + consent scopes, PII schema separation, coordinate generalisation, no PII in logs |
| Denial of service | Rate limits, upload limits, job quotas per cluster, synchronous time budget |
| Elevation of privilege | Least-privilege roles, server-side checks on every route, admin actions audited |

## 3. Roles and permissions

| Capability | public_viewer | participant | facilitator | hydrogeologist | auditor | admin |
|---|---|---|---|---|---|---|
| View synthetic demo | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| View own well and plan | – | ✓ | ✓ | ✓ | ✓ | ✓ |
| View other participants' exact data | – | Only with their `share_with_group` consent | ✓ (cluster) | ✓ (cluster) | ✓ (read) | ✓ |
| Create or edit wells, demand, receptors | – | Propose own (declared) | ✓ | – | – | ✓ |
| Approve demand | – | – | ✓ | – | – | ✓ |
| Edit interpretations, units, rules | – | – | – | ✓ | – | ✓ |
| Approve spatial models, response sets, receptor thresholds | – | – | – | ✓ | – | – |
| Create planning scenarios, run optimizations | Demo only (rate-limited) | – | ✓ | ✓ | – | ✓ |
| Approve recommendations / record overrides | – | – | ✓ (group decision) | ✓ (scientific) | – | – |
| VOI analyses and approval | – | – | Run | Run + approve | – | – |
| Read audit log | – | – | Own cluster summary | – | ✓ | ✓ |
| Manage users and roles | – | – | Invite participants | – | – | ✓ |

Every API route declares its required capability. Tests enforce the matrix ([VALIDATION_AND_TEST_STRATEGY.md](VALIDATION_AND_TEST_STRATEGY.md) §7).

## 4. Authentication and sessions

* **Passwords**: argon2id (`argon2-cffi` 25.1.0) with the library's recommended parameters; minimum 12 characters; breached-password check offline (k-anonymity API not used, Render-only rule; a local top-common list instead).
* **Login protection**: 5 failures per 15 minutes per account and IP, then exponential delay. Generic error messages.
* **Sessions** (cookie mode): opaque 256-bit IDs stored hashed in `ops.session`; cookie `HttpOnly; Secure; SameSite=Lax; Path=/`; idle timeout 60 min (participants 7 days on their own devices, opt-in); absolute timeout 12 h for staff roles; rotation on login and privilege change.
* **CSRF** (cookie mode): double-submit token (`X-CSRF-Token`) plus `Origin` header check on unsafe methods.
* **Bearer fallback** (ADR-014 option 3): access token 15 min, held in memory; refresh token rotated and bound to the device; revocation list.
* **Transport**: HTTPS only (Render-managed TLS; HTTP redirected).
* **Public demo**: synthetic cluster only; read access plus rate-limited demo runs. No PII exists in the demo.

## 5. Privacy and data minimisation

| Rule | Implementation |
|---|---|
| Separate identity from technical data | `pii` schema; participants referenced by alias (`display_alias`) elsewhere |
| Generalise locations | Roles without consent see private wells snapped to a 250 m grid; receptors that are community sources may be shown exactly if the authority agrees |
| Do not expose individual well data to other participants without permission [D1 p.14] | Consent scope `share_with_group` gates detailed views; aggregates (cluster totals) are shown to all participants |
| Purpose limitation | Data used only for the cluster's planning and evaluation; research use requires the separate scope `research` |
| Minimum collection | No Aadhaar or other identity numbers; no financial details; phone optional |
| Logs | Structured logs contain IDs and roles only; no names, phones or coordinates |
| Exports | Participant exports include only their own data; facilitator exports respect consent scopes; CSV-injection-safe formatting |
| Retention | Schedule in §9; deletion on withdrawal |

Applicable law: India's **Digital Personal Data Protection Act, 2023** is expected to govern personal data processing for real pilots: consent, purpose limitation, data-principal rights and breach handling. The obligations and current rules must be confirmed with a qualified advisor before any real data is collected (open question Q-G01). This document is not legal advice.

## 6. Consent

* **Plain-language consent** (English and Kannada, reviewed by a native speaker) explains what is collected, why, who can see what, and how to withdraw.
* **Scopes**: `registry`, `water_levels`, `pump_data`, `share_with_group`, `research` (each separately optional except `registry` for participation).
* Consent capture records the scope, timestamp, method (signed form uploaded as evidence, or recorded verbal consent by the facilitator with witness) and the recorder.
* **Withdrawal**: the participant can withdraw any scope at any time. The system stops using the data in new runs, deletes PII, and anonymises or deletes linked evidence per scope. Past run manifests keep anonymised references for reproducibility, and this is disclosed in the consent text.
* Participation is voluntary. No benefit is conditioned on consent beyond the planning service itself.

## 7. Secure file uploads

| Control | Rule |
|---|---|
| Type allow-list | CSV, TSV, XLSX (data only, macros never executed), JSON, PDF, PNG/JPEG (field sheets), plain text logs; AGS4 later (question Q-D03) |
| Size limits | 50 MB per file (configurable); count limits per cluster per day |
| Content checks | Magic-byte sniffing against the declared type; reject executables and archives with nested executables; ZIP bombs rejected by size and ratio limits |
| Storage | Stored as immutable artifacts with SHA-256; never served inline as HTML; `Content-Disposition: attachment` for downloads |
| Parsing | In the worker with resource limits; CSV parsing with strict dialect detection; XLSX via a read-only parser |
| Malware scanning | Not in the MVP (single-team, synthetic data); a scanning step (e.g. a ClamAV private service on Render) is required before real external uploads (gate G-SEC-2) |

## 8. Audit

Audited events (append-only `audit.audit_event`): login, logout, failed login; role changes; consent changes; imports and uploads; record creation, versioning and review; interpretation changes; spatial model fits and approvals; response set builds and approvals; uncertainty set builds; planning scenario validation; optimization runs; diagnostics; VOI analyses; review decisions and overrides (with reason); exports; admin actions. Each event records actor, role, cluster, object type and ID, action, request ID, timestamp and a minimal before/after diff (no PII values). Auditors can filter and export.

## 9. Retention and deletion

| Data | Retention |
|---|---|
| PII | While the participant is active; deleted within 30 days of withdrawal or cluster closure |
| Evidence files with PII | Same as PII |
| Technical records (anonymised) | Cluster lifetime + 2 years (reproducibility), unless deletion is requested and lawful |
| Run manifests and outputs | Cluster lifetime (anonymised after PII deletion) |
| Audit events | 3 years (non-PII content) |
| Logs (Render) | Platform retention (7 days Hobby / 14 days Pro) |
| Backups | Per Render retention; offline export copies rotated (8 weeks) and destroyed securely |

## 10. Governance gates before real-world use

Adopted from the team's earlier governance planning. Organisation-specific framing in that source material is excluded (boundary note: the confidential dossier D2 was prepared with a Heloavy / HIVE Hub framing, which does not apply to KUAN; provenance register R1); the generic intent is retained:

| Gate | Condition |
|---|---|
| G-GOV-1 Ownership and contributions | A written agreement among team members (and any institutional partner later) on ownership of code, data, model artifacts and contributions before collecting private records |
| G-GOV-2 Consent and data agreement | Consent forms reviewed; data-use agreement with the participating group |
| G-SCI-1 Expert review | A hydrogeologist with hard-rock and pumping-test experience reviews the conceptual model ([HYDROGEOLOGY_MODEL.md](HYDROGEOLOGY_MODEL.md) §10) |
| G-SEC-1 Security baseline | All controls in §3–§8 implemented and tested; secrets rotated from development |
| G-SEC-2 Upload scanning | Malware scanning active for external uploads |
| G-OPS-1 Stop authority | A named person can pause recommendations; incident response defined |
| G-PIL-1 Pilot | Voluntary small pilot with monitoring and independent review |

## 11. Scientific and decision governance

* **Human approval** is required for receptor thresholds, interpretations, spatial models, response sets, uncertainty sets used for recommendations, and VOI recommendations.
* **Labels**: SYNTHETIC banners and watermarks; data-class badges; "conditional on the declared uncertainty set" wording on robust results.
* **Claims policy** — KUAN never states [D1 p.15]:
  * "first AI groundwater platform";
  * "no other software optimises pumping";
  * "predicts fracture connectivity";
  * "guarantees sustainable groundwater";
  * a fixed percentage of water saved without a measured comparison;
  * "protects every borewell".
* **Fairness rules** are agreed by participants, recorded with the run, and visible in explanations [D1 p.8].
* **Overrides**: allowed, logged with reasons, never silently altering protected constraints.
* **Infeasibility** is reported honestly; protected constraints are never relaxed to manufacture a plan [D1 p.8].

## 12. Public repository safety (current state)

The GitHub repository `adithyad-cs/KAJUKATLI` is public.

* Never commit the uploaded dossiers, the PPTX or any confidential material. They stay outside the repository.
* Documentation may cite the team dossier by page (`[D1 p.N]`). **Boundary note (Q-G02, audited 2026-12-01):** the confidential technical dossier D2 is never cited by page, quoted or used for ownership framing in public documents; it is named only in boundary notes of the provenance and governance registers. New passages derived from it need the team leader's review before any commit.
* No secrets, no real participant data, no real coordinates. Synthetic data only.
* All GitHub operations (commit, push, branch, merge, visibility changes) require explicit approval from the team leader.

## 13. Incident response

1. **Detect**: alerts, audit anomalies, reports.
2. **Contain**: rotate secrets, suspend affected sessions or services, block accounts.
3. **Assess**: what data, which participants, which time window, using the audit log and backups.
4. **Notify**: affected participants and the group facilitator promptly. Regulatory notification as required by applicable law (to be confirmed, Q-G01).
5. **Recover**: restore from PITR or snapshots if needed.
6. **Review**: post-incident report with actions; update this document.

## Related documents

[API_SPECIFICATION.md](API_SPECIFICATION.md) · [DATABASE_AND_STORAGE_DESIGN.md](DATABASE_AND_STORAGE_DESIGN.md) · [RENDER_DEPLOYMENT_ARCHITECTURE.md](RENDER_DEPLOYMENT_ARCHITECTURE.md) · [PERSONAS_AND_USER_JOURNEYS.md](PERSONAS_AND_USER_JOURNEYS.md) · [RISK_REGISTER.md](RISK_REGISTER.md) · [ASSUMPTIONS_AND_OPEN_QUESTIONS.md](ASSUMPTIONS_AND_OPEN_QUESTIONS.md)
