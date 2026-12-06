# FrictionLab App 2.0 — browser research companion

[Open the hosted application](https://shaikhamalkawi-ux.github.io/friction-loop-work-phase-audit/). The same standalone HTML file is in `docs/index.html`; no Python, installation, login, analytics or external libraries are required to use it.

## Three views

1. **Guided example.** The unchanged synthetic twelve-point polygon and the exact precomputed rational sections from EP11. Change the number of retained readings and tolerance; optional offset and retrospective radius controls. The default 8-reading case is HOLD (5.352470544435187%); 10 readings at the same radius, offset and 5% tolerance are CERTIFY (1.670843776106934%). Neither is new measured data. The app shows the work midpoint, relative minimax estimate, phase-linear work, conditional interval, energy compatibility, all-offset sensitivity and aligned refinement results. Different masks at different budgets need not be nested.
2. **Your data.** Exact rational BigInt port of the original Python section calculation. Use `x,f` CSV with 3–32 native rows in original sequence, complete displacement, at least three distinct retained forces, blank unknown forces, nonconstant displacement among retained forces, no repeated closure row. Inputs use finite decimals or integer fractions, bounded precision and magnitude. Supply independently justified R² (not calibrated by the app) and relative tolerance. The solver works locally and refuses incompatible observations, zero-crossing relative intervals and degenerate sparse work Gram cases. Full records also expose the exact direct numerical work. JSON and CSV exports and browser print are provided; exported square roots/interval endpoints are rounded, not outward-rounded interval arithmetic.
3. **Research evidence.** Existing IC2 and Hannover summaries and the eight frozen common-radius panel floor/ceiling comparisons from `verification/ep12r1-tables/aggregates/S07_panel_summary.csv`, pinned at commit `79ac0567e91c3a793e7b2542acf38d34095e9427`. No new scientific result or raw data.

## Verification

From the repository root, run `python verification/browser-app-v2/verify_browser.py` with Python 3.10+ and Node.js 18+. It independently recomputes the rational sections using the unchanged Python reference and compares the actual JavaScript engine; it also compares all 83,700 interactive decision combinations to a Python Fraction oracle. `NUMERIC_QA.json` records the local run. `BROWSER_QA.md` records local Chromium tests. The app has a 113-check startup regression test. These checks are finite software controls, not proof of a theorem or validation of physical experiments.

## Scope and history

The original public companion remains at commit `f8b77c132bff7ab6f76b16a0501d4bf225f06913`. Its original SHA256SUMS applies at that commit; `docs/legacy-v1.html` is byte-identical to its original app. The current app has its own manifest; the original scientific code and evidence are untouched. The repository and source-specific attribution remain as previously documented. This release does not establish a general software/data reuse licence, physical metrology certificate, shape certificate, independent physical validation or full empirical reproduction. The manuscript stays R76–EP12R1 and its application URL is unchanged.
