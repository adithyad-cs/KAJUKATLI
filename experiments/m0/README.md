# M0 experiments (preserved from the documentation phase)

These are **research experiments**, not production code. They were run outside the repository during M0 and copied
here at the start of M1 so they are not lost when the session scratchpad is reclaimed (open question Q-G03).

| Folder | Content | Results used in |
|---|---|---|
| `worked-examples/` | `worked_example.py` (CALC-01, exact vertex enumeration) and `voi_example.py` (CALC-02, EVSI) with their JSON outputs | `docs/MATHEMATICAL_OPTIMIZATION_MODEL.md` §13, `docs/PHASE3_VOI_AND_DECISION_INTELLIGENCE.md` |
| `renderer-bench/` | three.js r187 vs VTK.js 38.1.0 benchmark pages, Playwright driver and raw JSON results (CPU software rendering) | `docs/BENCHMARKS_AND_EXPERIMENTS.md` §2 |

All data in these experiments is **synthetic**. The M1 engine (`engine/kuan_engine`) re-implements CALC-01 independently
with SciPy-HiGHS; the golden test `engine/tests/test_golden_calc01.py` compares it against the documented values, not
against these scripts.

The benchmark pages expect the three.js and VTK.js packages to be served locally next to them (they were loaded from
npm tarballs during M0); see `run_bench.js`.
