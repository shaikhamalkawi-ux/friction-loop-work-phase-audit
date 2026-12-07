# Physical radius and blind laboratory validation protocol

Protocol ID: `56H2B-C1-C3-PROTOCOL-20261207-v1`.

Status: **designed, not executed; not externally preregistered**. There are no new experimental observations in this package. The protocol must be completed with actual equipment, specimen and operating-envelope details and frozen before evaluation acquisition or before an independent custodian releases existing untouched evaluation data.

## 1. Question and fixed target

Primary question: does a radius justified without the withheld forces admit the complete finite native record and permit useful work decisions at the declared tolerance on independent recording groups?

Primary target is the signed cyclic polygon work

`W = 1/2 sum_j (f_j + f_(j+1))(x_(j+1)-x_j)`

on the exact stored input rows. All displacement is available to sparse inference; only the declared retained forces are available. State units, orientation, force zero, closing edge, native count and phase convention. The primary target is not the continuous physical dissipation. Any physical-work comparison is a separate endpoint with a documented measurement model, integration/closure uncertainty and acquisition-chain treatment.

Keep the complete native record unchanged. Additional smooth/interpolated/resampled versions may be inspected as named secondary representations, never silently substituted for the native target.

## 2. Operational roles and data split

These are roles for the actual project team, not people already assigned by this review.

| Role | Access and output |
|---|---|
| Acquisition lead | Selects real equipment and safe operating settings; records calibration and acquisition provenance; saves complete raw and processed files |
| Calibration/model lead | Receives development groups and independent instrument characterization; specifies the envelope, assumptions and parameter bounds |
| Evaluation custodian | Holds complete evaluation forces and grouping keys; computes hashes before revealing evaluation data; provides all displacement plus only permitted forces to inference |
| Sparse analyst | Receives frozen model, input contract and retained observations; records intervals, decisions and query requests without hidden-force access |
| Verification analyst | After predictions are sealed, computes full-reference membership and errors, inspects all failures, aggregates by independent group |

One person may perform multiple operational roles when necessary, but the access and timing records must still enforce the split. An AI agent cannot supply missing operator attestations.

Define the grouping level before splitting: specimen, test session, recording, rig or a hierarchy. Place every cycle, time window, mask and paired raw/processed view from the same declared group in one partition. Reserve all target-rig data if the claim is cross-rig transfer. A split of masks from the same force history is not an independent calibration/evaluation split.

Development groups may be used to propose the envelope. Calibration characterization used to justify instrument parameters must be identified separately from the evaluated force records. Evaluation groups remain hidden until the radius rule, masks, tolerances, failure rules, and analysis scripts are frozen. Any revision following an evaluation failure creates a new protocol version and requires new untouched evaluation groups for a prospective claim.

## 3. Specify the real operating envelope before acquisition

Record actual ranges and units for displacement amplitude, cycling rate or velocity, normal load, specimen state, temperature and any other known driver of the selected contact or damper. Specify which variables are controlled, measured or outside the intended claim. The current protocol contains no invented numerical ranges.

Include the intended domain extremes and an intermediate setting, and conditions near changes in the model's assumptions. Relevant controls may include reversals, dwell, stick/slip transitions, an approximately elastic or near-zero-work cycle, and deliberate out-of-domain conditions. Out-of-domain tests must be labeled before analysis and reported; they are not removed merely because a bound fails.

Specify repeat acquisition and stabilization rules using actual rig repeatability. Adjacent cycles can characterize repeatability but must not be counted as independent rigs or specimens. Determine the number of independent groups before acquisition from the desired inference, feasible population, expected variation and required uncertainty/precision; the many masks per record do not provide a replacement sample size. If the available groups only support a pilot, label the outcome a pilot.

## 4. Minimum instrumentation and processing evidence

The equipment record must identify the force and displacement instruments and acquisition system, their ranges, calibration files/dates, gain/offset conventions, units and shared timing. Include timestamp precision, sampling intervals, missing/drop/reordered samples, saturation and clipping indicators, anti-alias and digital filters, quantization, smoothing, cycle extraction, detrending and resampling. Retain both provider/instrument files and the exact analysis arrays with hashes and the extraction script.

A bound in physical time must be transformed to the analysis phase only under its actual time map. For truly uniform time `tau=T t`, the second-derivative norm scales by `T^(3/2)`. If index phase does not equal normalized time, preserve the index target and derive the matching finite-record bound rather than relabeling a time-domain calibration.

Record uncertainty type explicitly. A standard uncertainty, an interval with stated coverage and a deterministic maximum error have different meanings. Do not insert one as another in a worst-case certificate. Document correlations and synchronization errors if they enter the selected output. For the finite recorded numerical target, coordinate values may be treated as exact stored numbers; that convention does not make the sensors exact.

## 5. Choose and freeze one justified radius route

### A. Model-derived finite envelope

For the R78 route, document the independently justified stiffness upper bound, stabilized constitutive class, permitted stroke pattern and model-mismatch error. Supply a derivation covering the actual finite grid and its force/displacement uncertainty treatment. Do not infer the stiffness cap from evaluation loops and then call those loops independent validation.

For the R79 route, document the actual filter family/order/pole bounds, periodic-state assumptions, independently justified input cap and allowed affine baseline. Include a model adequacy check on separate characterization data. If the recorded apparatus uses a different filter or has transients, use a separately proved matching envelope or report the route as inapplicable.

If only an empirical envelope is available, freeze the mapping on development groups, report evaluation coverage and scope, and label the resulting evidence empirical. A universal deterministic guarantee is not the output of that experiment.

### B. Machine-readable lock

Complete `CALIBRATION_RECEIPT.template.json`, resolve every required null field, and save the actual receipt under a new name. Include hashes of the calibration inputs, derivation/script, split manifest and planned evaluation specification. Record the time at which the rule was frozen. A hash protects identity; it does not by itself prove that the contents preceded acquisition or that the model is physically valid. Keep an independent acquisition/unblinding receipt when timing matters.

The radius may depend on complete displacement, justified instrument metadata and declared retained observations if that dependence is part of the frozen rule. It may not depend on omitted evaluation forces. If additional forces are queried adaptively, hold the initially chosen radius fixed as in the manuscript. Radius retuning during evaluation is an explicitly separate exploratory analysis.

## 6. Seal predictions before revealing full references

Use the manuscript's frozen seed/mask generator and selected budgets where compatible with the new native counts; specify exact offsets and tie conventions in the lock. All comparators receive identical observations and information. Declare the primary tolerance (for a direct comparison with the manuscript, 5% relative work is the inherited scenario) and rules for zero or near-zero work. Keep absolute-error endpoints for near-zero targets as secondary outcomes if their tolerance has been fixed in advance.

The sparse analyst records, per case: observation indices, actual fixed radius, feasible/empty/numerical-hold status, work interval, chosen estimate, conditional relative bound, requested queries and issued decision. Include wall-clock computation and retained payload only if the study intends to claim a practical benefit. Retained-sample fractions alone do not measure reduced instrument acquisition cost.

For a richer constitutive/filter information class, compare the radius method with a direct method that receives the same model information. Distinguish an extra-information diagnostic from a matched comparator. An optimal-recovery bound being valid does not establish it as the most informative use of a richer model.

Write the prediction ledger and its SHA-256 digest before the custodian releases complete force data. Store the unblinding timestamp and the full-reference digest separately.

## 7. Assessment after unblinding

For every registered record and mask, evaluate:

1. Full-reference membership `J_F <= R^2` using the locked native-target definition.
2. Containment of `W_ref` in the issued work section, with numerical uncertainty handled by the chosen rigorous or guarded solver.
3. Conditional eligibility and issuance/abstention reasons, including empty and zero-crossing sections.
4. Error of each issued estimate against `W_ref`; report wrong certificates among issued certificates with the denominator.
5. Shape outcomes if they are part of the preregistered endpoint; work accuracy alone does not establish shape fidelity.
6. Missing or invalid records and reasons; maintain the original denominator and disposition ledger.

Separate theorem implementation failures, violated modeling assumptions, radius failures, numerical holds, and ordinary abstentions. An abstaining method with no wrong certificates has not demonstrated useful successful certification. Report coverage and issuance jointly. Give results by specimen/session/rig and operating condition, with masks/windows clearly nested within their parent groups. Apply statistical uncertainty only at a justified sampling/grouping level; deterministic design counts are descriptive.

Physical validation is a second assessment: compare the chosen measurement model with independent reference evidence, including its uncertainty and operating range. A complete archived polygon is a reference for numerical retention, not automatically an independently calibrated physical truth.

## 8. Evidence needed for closure

**C1 can advance from OPEN** only when the completed receipt has real calibration inputs, justified model and domain, a derivation valid for the stored target, independent bounds or a clearly labeled empirical coverage design, and a sealed evaluation with all outcomes. Finite validation provides scoped evidence; it does not prove unrestricted membership of all future records.

**C3 can advance from NOT EXECUTED** only after actual new apparatus records with provenance are acquired and analyzed under the frozen protocol. Existing archives or external simulations may strengthen context but cannot be described as that new acquisition.

Save the completed study as a separate scientific extension and seek adoption on the basis of its findings, including negative findings. EP20 remains an editorial reorganization of R76 unless the new scientific extension is explicitly adopted.

## 9. Templates in this package

- `LAB_RECORD_MANIFEST.template.csv`: one row per actual acquired record; captures independent grouping, phase, processing, calibration references and hashes.
- `NATIVE_SIGNALS.template.csv`: long-form native samples, with timestamps and stored values; the raw instrument file remains authoritative.
- `BLIND_VALIDATION_RESULTS.template.csv`: one row per evaluated mask after unblinding; outcomes and denominator fields.
- `FIELD_DICTIONARY.csv`: the data dictionary and rules for each field.
- `CALIBRATION_RECEIPT.template.json`: the model, domain, lock and evidence receipt; null values are explicit unfilled requirements, not observed facts.

The CSVs are intentionally header-only. No sample row represents a fabricated experiment. This protocol is a project design, not a claim that a laboratory has accepted or executed it.

## Reference

JCGM GUM-6:2020, *Developing and using measurement models*, clauses 5, 8.4.3, 12 and 13.2, official document https://www.bipm.org/documents/20126/2071204/JCGM_GUM_6_2020.pdf . The source supports measurement-model development and assessment of adequacy; the split, ledgers and research design above are project-specific proposed procedures.
