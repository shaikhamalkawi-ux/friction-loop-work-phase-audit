# UCSD external recorded-work archival validation

This separate extension applies the **unchanged S20 full-record archive tool** to a public structural-steel dataset that was not part of the frozen EP20 evaluation. All **178 registered paired-ramp windows from 18 specimens** received an exact numerical archive verification. **94 windows produced a smaller archive; 84 used full retention.** The total archive size, including the unsigned receipts in both alternatives, was **1,489,328 bytes versus 3,741,438 bytes** for full retention, a **60.19% reduction**.

The target is the numerical closed polygon formed by the stored rows and its explicit last-to-first edge. **None of these windows returns exactly to its initial displacement and force.** This is an external numerical archival test, not a new laboratory experiment, a validation of physical cycle dissipation, or an independent calibration of a curvature radius. EP20 and its original results remain unchanged.

## Data and attribution

Machel Morrison and Lucas Wilson, UC San Diego, **Cyclic Behavior and Constitutive Modeling of Cold-Formed Structural Steel Used in Hollow Structural Sections — Experimental Dataset** (2026), [Zenodo record 22087404](https://zenodo.org/records/22087404), [DOI 10.5281/zenodo.22087404](https://doi.org/10.5281/zenodo.22087404). The provider releases the data under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The source README describes the associated journal article as forthcoming; this extension does not change that publication status.

The downloaded ZIP was checked against the provider's MD5 and pinned independently by SHA-256:

| Property | Frozen value |
|---|---|
| Source archive | `archive.zip`, 11,959,958 bytes |
| Provider MD5 | `0208d14ad7266a0826ddda590a44352d` |
| SHA-256 | `087fb4647344d07833f542475c71cb0c4d64b1f62b59cb44435cc1ad5cc99d46` |
| Source licence | CC BY 4.0 |
| Original units | Displacement in inches; force in kips |
| Series order | Original provider CSV order; native index |

The provider supplies 55 specimen files. There are 23 force–displacement files containing 357,171 rows and 32 stress–strain files. The primary target excludes all 32 stress–strain files, because converting their target requires extra geometry assumptions. Five force–displacement files contain only ramp `r=0`; they cannot supply the registered two-ramp traversal. The remaining 18 specimens contain 340,563 rows before window selection. The public payload contains scripts, file hashes, selection indices, and derived audit information. It does not redistribute source coordinate arrays or the retained-pair archive payloads. `fetch_source.py` obtains the original public source directly from Zenodo.

## Frozen selection

[PROTOCOL.json](PROTOCOL.json) and the three CSV registers were frozen before the first work or compression outcome was computed. This was a documented project freeze, not an external preregistration. Its SHA-256 is `c3898366959a0441a204e81b1e08cf6bbf1632002bf735c51fd7af24f1317204`.

The source README defines `r` as the loading-ramp index, incremented at each reversal. The rule removes the initial ramp `r=0`, pairs `(1,2)`, `(3,4)`, and so on, and requires the first row of the following ramp as the recorded end boundary. Both boundary rows are retained in a window. Terminal rows without the next required boundary are excluded by this rule and logged. No window is selected or removed based on curvature, visual appearance, numerical work, closure gap, certificate success, or storage saving.

Each window contains the original displacement–force rows, in their original order. There is no smoothing, resampling, unit conversion, force-zero adjustment, or imposed periodic interpolation. The only conversion is parsing the supplied decimal numbers as binary64, which is the declared input representation of the unchanged archive tool. A separate hash binds each exact parsed window.

| Specimen type | Specimens | Registered paired-ramp windows | Input pairs, including repeated boundaries |
|---|---:|---:|---:|
| Buckling braces (BB) | 4 | 119 | 198,320 |
| Circumferentially notched specimens (CNS) | 10 | 43 | 48,883 |
| Groove plates (GP) | 4 | 16 | 15,606 |
| **Total** | **18** | **178** | **262,809** |

There are **262,649 unique selected source rows**. The difference is the 160 boundaries shared by adjacent windows. Window lengths range from 140 to 14,396 pairs. Windows within a specimen are dependent; the table does not represent 178 independent experiments. BB and CNS do not supply an explicit time column, so the method uses native row index rather than an inferred physical sampling interval. GP time columns are preserved in the provider file but are not the phase variable of this test.

The exact specimens, row intervals, column choices, and hashes are in [SPECIMEN_REGISTER.csv](SPECIMEN_REGISTER.csv) and [WINDOW_REGISTER.csv](WINDOW_REGISTER.csv). [EXCLUSIONS.csv](EXCLUSIONS.csv) accounts for excluded whole files, startup rows, and terminal rows. Row numbers in those files are explicit: zero-based data rows and, in the window register, one-based CSV lines including the header offset.

## Method and measured results

The implementation is the existing `ep11-demo/archive-tool/archive69.py` with its unchanged `solver.py`. The protocol pins both file hashes. The profile is **extended**, the work policy is **reference**, and the frozen tolerances are:

- At most **1%** of the absolute original closed-polygon work for the sum of absolute terminal segment defects and for the conservative accumulated prefix-work bound.
- At most **5%** of each original coordinate range for displacement and force reconstruction in native-index phase.
- Exact retention of index zero and the earliest original minimum and maximum of each coordinate.
- Exact integer/rational admission against the full original binary64 record. A candidate that does not pass admission or does not reduce serialized size falls back to the full record.

The reference policy stores the original work scalar explicitly. The candidate search and its settings are unchanged: 152 windows used the dense extended proposal, and 26 used the bounded-edge proposal for records longer than 3,000 rows. No new radius, sparse reconstruction model, algorithm, tolerance sweep, or codec comparison was introduced.

| Type | Exactly verified | Reduced archives | Full-retention fallbacks | Issued bytes including receipts | Full baseline bytes including receipts | Aggregate saving |
|---|---:|---:|---:|---:|---:|---:|
| BB | 119/119 | 35 | 84 | 1,314,740 | 2,724,487 | 51.74% |
| CNS | 43/43 | 43 | 0 | 147,904 | 769,816 | 80.79% |
| GP | 16/16 | 16 | 0 | 26,684 | 247,135 | 89.20% |
| **Total** | **178/178** | **94** | **84** | **1,489,328** | **3,741,438** | **60.19%** |

All 84 full-retention cases used the existing `full-smaller-or-equal` size decision. There were **zero unissued cases** and no removed failures. All cases remain in the denominator. The method retained 84,975 pairs in total, including every pair in each full fallback. The 178/178 verification count therefore includes exact full-record storage; it is not a claim that all 178 windows compressed successfully. Aggregate byte saving is a ratio of summed bytes, not the mean of per-window saving percentages.

Both alternatives use the same canonical gzip level 6 archive envelope, including context, hashes, retained indices where needed, work scalar, metrics, and retained pairs. Both charge the complete unsigned receipt. Ancillary distribution ZIPs, CSV file syntax, software, and common source acquisition are outside this comparison. Receipts are not signed attestations and do not establish measurement truth.

The largest observed exact admitted errors, reported as percentages, were 1.92061% of displacement range, 4.57233% of force range, 0.999906% for the conservative prefix bound, 0.990531% for actual prefix error, and 0.974601% for terminal work error. They satisfy the frozen 5% coordinate and 1% work/prefix contracts. The ledger stores their exact rational forms.

## Closing-edge interpretation

The fixed selection rule produces paired-ramp windows under variable-amplitude loading, not demonstrably completed physical cycles. A numerical straight edge joins each last pair to its first pair, exactly as declared by the existing archive target. No return tolerance was introduced after seeing the data.

The per-window ledger gives the open-path work, closing-edge contribution, closed-polygon work, and displacement/force endpoint gaps. **Zero windows close exactly in both coordinates.** The median ratio `abs(closing-edge work) / abs(closed-polygon work)` is **0.046235**; the maximum is **100.52644 times** (about 10,052.6%). In **17 of 178 windows**, the magnitude of the closing contribution exceeds the magnitude of the signed closed-polygon work; one window exceeds it by more than ten times. In 88 windows the ratio exceeds 5%. The largest absolute endpoint displacement gap is **0.77238 inch**, and the largest force gap is **38.67004 kip**. Large closing contributions or cancellation make a physical cycle-energy interpretation inappropriate. These windows were kept because the study question concerns fidelity of the explicitly defined numerical polygon, not whether each window is a closed laboratory cycle.

The reported success establishes preservation of this stored numerical target on an additional measured mechanical programme. It does not establish a continuous-trajectory energy error, sensor uncertainty, a physical smoothness radius, friction-rig transfer, or general compressibility of future steel experiments. The mixed outcome—particularly 84 full fallbacks—should remain visible in any manuscript summary.

## Reproduce and verify

Run these commands from the repository root, using Python 3.12. The tested package versions are pinned in `requirements.txt`. The unchanged S20 files are already in `ep11-demo/archive-tool`.

```bash
python -m pip install -r external-validation/ucsd-2026/requirements.txt
python external-validation/ucsd-2026/fetch_source.py local-ucsd-source
python external-validation/ucsd-2026/verify_results.py \
  --source-dir local-ucsd-source/source \
  --tool-dir ep11-demo/archive-tool
```

This verification reconstructs all 178 issued archives from the provider rows and the retained indices in the public ledger, recomputes exact admission, and matches archive hashes, byte counts, receipts, full baselines, and closing diagnostics. It does not rerun the floating-point candidate search. The original-data replay completed with **178/178 checks passing**, recorded in [results/VERIFICATION.json](results/VERIFICATION.json). A separate implementation, [audit_ucsd_readonly.py](audit_ucsd_readonly.py), checks the source/register boundaries, exclusions, exact original and retained work, extrema membership, rational inequalities, receipt accounting, and reaggregated totals without importing the study or archive implementations. Its [audit receipt](results/UCSD_INDEPENDENT_AUDIT.json) reports `PASS_WITH_DECLARED_SCOPE`. Run it with the same `--source-dir` and `--tool-dir` arguments. The published copy only replaces workspace-specific paths with command-line arguments; its independent checks are unchanged.

For a complete new proposal and issuance run, use an empty output directory:

```bash
python external-validation/ucsd-2026/run_ucsd_validation.py \
  --source-dir local-ucsd-source/source \
  --tool-dir ep11-demo/archive-tool \
  --output local-ucsd-rerun \
  --private-archives local-ucsd-archives
python external-validation/ucsd-2026/verify_results.py \
  --source-dir local-ucsd-source/source \
  --tool-dir ep11-demo/archive-tool \
  --results local-ucsd-rerun
```

The optional `--private-archives` directory contains retained measured pairs and should remain outside a public-code publication unless deliberately redistributed with provider attribution. Omitting that argument still produces the full derived ledger and all byte/hash measurements. Original full-record files are required for verification; unsigned receipts alone are insufficient.

For the limited audit available without the source download:

```bash
python external-validation/ucsd-2026/verify_results.py
```

This checks membership, rational inequalities, receipt accounting, and summary consistency only. It explicitly reports zero original-data verifications. To reconstruct the selection register itself in a new directory, use `register_ucsd.py` with the pinned ZIP, extracted source, unchanged tool directory, and an explicit new `--freeze-time-utc`; this is a replay of the published rule, not a replacement for the original recorded freeze.

## Files and assistance disclosure

The protocol, selection registers, runner, downloader, replay verifier, exact derived ledger, compact results, environment record, and hash manifest are included here. The provider's source ZIP and the actual retained-pair archives are intentionally outside this public payload; both can be reconstructed through the commands above. No Drive location or private download token is embedded.

AI assistants helped with source inspection, code implementation, execution, and review. A separate AI reviewer checked the selection and derived results. This is not independent human peer review, a new experiment conducted by the project, or laboratory calibration.
