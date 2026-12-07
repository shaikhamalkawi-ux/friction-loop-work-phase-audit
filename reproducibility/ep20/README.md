# EP20 reviewer entry point

This release makes the primary arithmetic certificate check and a bounded source-input replay inspectable. It distinguishes three verification levels. It is not yet a complete raw-source reproduction of every empirical result in the paper.

| Evidence level | Included | Execution in this audit |
|---|---|---|
| Primary endpoint-ledger certificate | All 18,550 masks, 55,650 classifications, eight panels and 130 group deletions | Original rational verifier PASS; compact outward-rounded verifier PASS |
| Archived source-input replay | 31 processed PoliTO records, 496 masks, 3,584 paired-offset decisions | Original strict R75 driver rerun; all three result files byte-identical |
| Every empirical analysis from provider inputs | Source volume locks and an explicit remaining-work register | Not completed; no full-reproduction claim |

## 1. Complete primary arithmetic certificate (standard library only)

```sh
python reproducibility/ep20/verify_package.py
python reproducibility/ep20/verify_compact_certificate.py
```

The compact ledger contains every primary mask, including negative classifications. It is generated from the original exact endpoint ledger by outward rounding to denominator 10^12, with exact integer division. Define j=J/R², ell=JF/R² and v=|m|²/(delta² R²). The observation predicate is j≤1, full membership is ell≤1, and the conditional 5% predicate is j+v/400≥1 when observation consistency holds. All interval endpoints are rounded outward; no borderline state is forced to pass.

For each panel, the largest lower bound on ell exceeds the largest upper bound on j+v/400. The same strict inequality holds after each of the 130 registered single-group deletions. The verifier also checks the published strict floors, using (L-j_upper)/v_upper and integer cross multiplication. The floors exceed 12.05% for intact panels and 11.51% for the registered deletions.

This verifies inequalities of the saved certificates. Their link to source measurements depends on the original source replay. `build_compact_certificate.py` recreates the compact ledger from the complete original `strict_masks.csv`; `NORMALIZED_CERTIFICATES.json` pins both digests. The original 61 MB rational ledger and original verifier remain preserved in the private reviewer package, with no replaced rows.

## 2. Source-input replay for the archived PoliTO subset

The `polito/` directory supplies the unchanged exact R75 checker, a sanitized admission register, required historical comparison fields, the freshly reproduced output summary, and exact result digests. No original coordinate arrays, third-party MAT files, or private access URLs are included.

After obtaining the authorized historical `56H2B_MEASUREMENT_FILES_037.zip`, whose SHA-256 is `54a499b675a26ec57c8fa586b1e98668299394cf72ac9302b3bdee0b86c2205e`, run:

```sh
python -m pip install -r reproducibility/ep20/polito/requirements.txt
python reproducibility/ep20/polito/strict75.py \
  --root /path/to/volumes \
  --src reproducibility/ep20/polito/source \
  --old reproducibility/ep20/polito/comparisons \
  --out /path/to/new-polito-replay
```

The official underlying dataset is [Fantetti et al., Mendeley Data V1](https://doi.org/10.17632/gy587m7gx7.1). This replay uses preserved historical members. It is not an independent new publisher download or a new experiment. Native row order, selected cycles, member hashes, canonical binary64 array hashes and exact work values are checked. The public sanitized register retains only fields needed for this replay, not private Drive identifiers.

## 3. What remains open for complete empirical reproducibility

`SOURCE_VOLUME_LOCKS.csv` lists 16 private recovery containers (487,411,645 bytes in total) required by the focused primary Table 1 driver. Container names refer to the project's recovery packaging; they are not provider filenames. Their hashes alone do not give a reviewer access. The private package includes the original driver, full ledger, source locations and historical frozen dependencies.

Before describing the entire empirical package as reproduced, a reviewer needs authorized access to the exact required measurement members or an independently documented provider retrieval map, an executable claim-to-output route for every analysis, a clean-environment replay, and a durable versioned deposit. Historical display checks, synthetic demonstrations and a source subset are insufficient substitutes. No permanent DOI or editor access is asserted here.

Original providers include [Imperial/PoliTO](https://doi.org/10.17632/gy587m7gx7.1), [EUCENTRE/BED](https://doi.org/10.60756/euc-ubsy26g318), [Hannover](https://doi.org/10.25835/66r5bbkq), [ARTS](https://github.com/ARTS-Laboratory/Dataset-Friction-Damper-with-Backlash), and [bushing data](https://doi.org/10.5281/zenodo.14851317). Provider licensing applies independently.

The separate [modern-codec pilot](../../benchmarks/ep20-codecs/README.md) reports actual ZFP/SZ3 executions under a common decoded-polygon target. It is a new exploratory extension and does not alter R76 results.

## Scope and attribution

The public package contains author-generated code, hashes and derived audit records. It excludes original measurements and private manuscript/approval documents. Existing source attribution and licensing boundaries remain in force. The work certifies specified recorded numerical targets; it does not validate instrument calibration, physical dissipation, a transferable curvature radius or independence of related records.

## AI assistance

AI assistants helped implement the EP20 additions, execute data checks and cross-review the code and evidence. Reviews by separate AI agents are not independent human peer review. No new laboratory experiment was performed. Scientific interpretation and final author approval remain the authors' responsibility.
