# EP20-E2: independent radius and mathematical positioning

8 December 2026. A separate AI-assisted research dossier and cross-review for 56H2B. It does not change the R76 empirical baseline or the application.

## Findings

- **Physical operating calibration remains open.** The inspected documents do not identify an independently justified curvature radius for the existing empirical programme.
- A known finite channel, independently bounded input, specified boundary state and bounded errors give a numerical stored-vector radius. A separate work-distortion allowance is required to transfer a filtered-work interval to the original recorded-work target.
- The fixed exact eight-point controls use the best uniform scalar quotient radius over each complete prior input box. Radius-only and radius-plus-raw-work-bridge decisions at 5% are both **0/18**. Direct bounded-input methods give **1/18** for each target, in a constructed unique-input boundary case. These are algebraic controls, not empirical rates.
- The radius interface loses affine-direction bounds and detailed box/operator information. The comparator does not isolate a pure sphere-versus-box effect.
- Mathematical positioning credits explicit cubic inverse-filter, rough-target norm-growth and singularity precedents. **Worldwide historical priority is not established.** The strongest bounded contribution is the complete fixed-polygon energy/mesh/work analysis after affine nuisance removal.
- The phase constants are asymptotic. An exact small finite-grid counterexample is included to guard against a stronger future claim.

## Read

- [Independent-radius derivations and evidence](radius/C1_INDEPENDENT_RADIUS_REPORT.md)
- [Arabic radius findings](radius/C1_FINDINGS_AR.md)
- [Mathematical priority review](priority/PRIORITY_COMMITTEE_REPORT.md)
- [Twelve-source comparison](priority/PRIMARY_SOURCE_MATRIX.csv)
- [Twelve-claim comparison](priority/CLAIM_BY_CLAIM_MATRIX.csv)
- [Thirty-nine-query committee search log](priority/SEARCH_LOG.json)
- [Independent mathematical cross-review](independent_review/INDEPENDENT_REVIEW.md)
- [Clean replay and nine-file byte parity](CLEAN_REPLAY.json)

## Reproduce

Python 3.12.16 was used. Install the recorded dependency versions in requirements.txt, then run from this directory:

~~~bash
python radius/run_exact_controls.py
python radius/operational_gate.py
python independent_review/check_radius_independently.py
python independent_review/check_mesh_and_bounds.py
python independent_review/check_exact_phase_scope.py
~~~

The exact control protocol was fixed before outputs; its SHA-256 is recorded in radius/PROTOCOL.sha256. No tuning was performed to obtain a positive radius result. A separate implementation uses spline coefficient integration, native precision elimination and HiGHS to check all 18 exact controls. The mesh checker evaluates 36 uniform/shifted grids and six irregular grids; those floating checks supplement the proofs.

The receipt gate checks completeness and declared evidence identifiers only. Its single positive control is explicitly constructed; fourteen invalid controls hold. It never issues a work certificate, verifies external evidence bytes, establishes physical calibration, or authenticates the truth of a measurement model. The real-device template intentionally remains incomplete.

Only original code, small declared rational arrays, derived outputs and source-linked notes are included. Third-party measurement arrays, private correspondence, unpublished manuscript files and third-party article PDFs are not redistributed in this directory. The main article's essential proofs remain in its ordinary supplement.
