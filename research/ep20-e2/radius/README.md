# 56H2B Committee 1: independent-radius work

The real-device physical calibration gap remains open. This extension contains primary-source screening, a finite recorded-channel radius and raw-work transfer derivation, a frozen exact negative comparison, and a receipt-completeness gate. It does not modify EP20 scientific results or claim mathematical world priority.

Read `C1_INDEPENDENT_RADIUS_REPORT.md` for proofs and boundaries, or `C1_FINDINGS_AR.md` for Arabic findings. The manuscript clarification is maintained separately in the private editorial source.

## Reproduce

Requires Python 3 and SymPy 1.14.0.

```bash
python run_exact_controls.py
python operational_gate.py
```

The 18 exact algebraic cases remain fixed in `PROTOCOL.json`. Radius-only five-percent decisions: 0/18; direct bounded-input decisions: 1/18, in a constructed unique-input boundary case. These are not empirical performance rates.

The receipt checker only tests structural completeness and declared evidence identifiers. Its positive constructed example does not establish a physical calibration or issue a work certificate. The real-device template must remain HOLD until independently reviewed evidence exists. Comparator availability is this study's review policy, not a necessary mathematical premise for every valid radius certificate.

The source register contains public primary sources and internal project-reference labels. It contains no raw third-party measurements or private author correspondence.
