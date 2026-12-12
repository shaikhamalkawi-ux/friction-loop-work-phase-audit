# Engineering walkthrough: retaining a useful, verified copy of a recorded force–displacement loop

## Purpose

An engineer has a completed record and needs a smaller access copy for review or transfer. The workflow is not a method for choosing fewer physical measurements in advance. The engineer retains the original; no knowledge of the spline derivations or curvature radius is required for this route.

**Inputs:** one complete, ordered force–displacement CSV; an identifier; actual force/displacement units; confirmation that numerical last-to-first closure is the intended target. **Outputs:** a decision, the original and selected signed numerical polygon work, selected native coordinates, fidelity metrics, plot, same-format byte comparison, and an unsigned receipt when admitted. The output archive can be checked against the original. If no smaller verified archive is selected, the full record is returned. Invalid or incomplete inputs do not receive a certificate.

## A. Complete worked training example (constructed, not measured)

The supplied `training_example_600.csv` contains 600 native points sampled along the four straight edges of a parallelogram with vertices (x,f) = (0,0), (3,2), (3,5), (0,3), in mm and N. The end-to-start edge is part of the numerical polygon. The input is generated in binary64; exact checks refer to those parsed coordinates, not to ideal real-valued vertices between measurements. The original and selected signed work both display as −9 N·mm. The very small nonzero errors come from finite representation; the exact fractions are in `evidence/training_result.zip`.

| Step | Engineer action | Executed outcome |
|---|---|---|
| 1 | Load training file, use units mm and N | 600 complete native pairs |
| 2 | Preview; review closure and units | signed work −9 N·mm; closing-edge work 0 N·mm |
| 3 | Confirm and verify access copy | 4 retained original pairs; earliest extrema and initial row retained |
| 4 | Examine terminal and cumulative bounds | 3.6943e−16% and 1.7692e−14%; both below 1% |
| 5 | Examine coordinate range errors | 8.2897e−15% and 1.2790e−14%; both below 5% |
| 6 | Compare size and download | 4,000 → 1,147 bytes; 71.325% saving in same archive-plus-receipt envelope |

The displayed error text is “<0.0001%”, not zero. The selected points are original native rows, not four newly measured points. The input already contained all 600. The signed work is not automatically a physical energy loss. Figure evidence: `evidence/training_screen.png` (actual offline browser test), `evidence/training_result.zip` (plot, exact metrics, retained rows and receipt).

## B. Historical measured-record example: an already recorded UCSD loading window

Provider: Morrison and Wilson, dataset DOI [10.5281/zenodo.22087404](https://doi.org/10.5281/zenodo.22087404), retained E1 external-validation package. The selected historical record is `UCSD-GP-5x5x38-NHT-GP-NHT06-r007-008`, the last window in the frozen E1 register. It is a paired-ramp numerical polygon, not a claim of an exactly closed physical cycle. The originally registered provider archive, member bytes and parsed coordinate matrix were verified. Actual file upload was exercised through the browser test harness. Units: inch and kip. The original and reduced work below are signed numerical quantities in kip·inch. No raw provider coordinates are redistributed in U2.

| Measure | Original/full or threshold | Selected/result |
|---|---:|---:|
| Native coordinate pairs | 2,668 | 17 |
| Archive + unsigned receipt | 37,815 B | 1,640 B |
| Signed polygon work | 0.2591308414 | 0.2570598863 |
| Terminal conservative bound (%) | 1 | 0.7991928434 |
| Conservative cumulative bound (%) | 1 | 0.8869345503 |
| Native-index displacement range error (%) | 5 | 0.0657701898 |
| Native-index force range error (%) | 5 | 1.5991786771 |
| Closing-edge magnitude / signed work magnitude (%) | diagnostic only | 0.01082310015 |
| Initial row and earliest extrema | required | retained |

**Decision:** verified smaller access copy. Same-envelope byte saving 95.66309665%; retain the source original for later re-verification. The exact original known work is separately stored metadata; the selected polygon itself differs by about 0.7992%. This distinction matters if the selected polygon is used for recomputation rather than reading its known scalar metadata. Neither the percentage saving nor the number of selected points establishes prospective acquisition savings or a universal optimum.

## C. Scenarios in which the engineer should not use a smaller copy

| Scenario | What the engineer sees | Correct action |
|---|---|---|
| Small constructed four-point record | 4 → 4, 940 → 940 B | Keep full verified record; no benefit from selection |
| Historical UCSD BB record (`UCSD-BB-4x4x14-NHT-spec03-r001-002`) | 218 → 218, 4,427 → 4,427 B; closing contribution 43.81% | Keep full; review whether the numerical polygon is appropriate |
| Missing force in CSV | Refused before issuance | Recover the missing measurement or choose a different validated analysis; do not fill it with a guessed force |
| Nonclosed path with large closing contribution | Visible warning in preview | If numerical closure is inappropriate, stop; no certificate or archive is issued |
| Zero signed work | Relative profile undefined | Retain source; use a separately specified absolute-error contract if needed |
| Change units after preview | Preview invalidated | Check units and preview again; confirmation cannot carry across changed input |
| Sparse IC2 example from EP23 (reported separately; not calculated by U2) | 128 of 600 forces: observed midpoint error 0.0053%, conditional best worst-case bound 5.0482% | No 5% guarantee under the audited conditions; additional data or a justified model are required |

The 5% **closing-edge warning** is a user-interface screening choice, not a mathematical or physical acceptance threshold. The tool does not decide whether a recorded path is a physical cycle. Shape percentages are normalized native-index coordinate-range errors, not an unrestricted curve-distance or physical accuracy guarantee.

## Candidate paragraph for the manuscript (not yet integrated)

For a complete recorded force–displacement sequence, the practitioner selects the extended fidelity contract and supplies the native coordinate pairs and their units. The archive procedure compares a candidate subset against the complete sequence and returns a reduced access copy only if the exact work, native-index coordinate and extrema checks pass and the encoded archive is smaller; otherwise, it retains the full sequence. This route requires no curvature radius. In a constructed 600-point training polygon, the procedure retains four original pairs under the fixed 1% work and 5% coordinate-range limits. A downloadable worked example and the complete-record workflow can be provided as practitioner instructions with the reproducibility materials. This paragraph is a proposed usability clarification, not a change to the mathematical claims. The historical UCSD extension remains separate until the author approves scientific integration and source rights; no user-study effectiveness is asserted.
