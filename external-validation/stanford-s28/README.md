# Stanford Phase 2 recorded-loop transfer (EP26 / Supplement S28)

Complete-record Route A. All 377 registered cycles from 57 files / 54 test groups reduce and satisfy the declared extended numerical work, native-prefix, shape and extrema contract. The 694,423 native pairs reduce to 148,597. Matched gzip-6 frame + unsigned receipt bytes: 8,194,213 → 2,606,736 (68.1881% pooled saving). All 54 groups save bytes; median group saving 57.9189%. Eleven cycles above 40,000 pairs were handled only by the separate research cap of 50,000. The original public tool and FrictionLab U3 remain limited to 40,000. Dependent cycles are not independent trials; no physical dissipation, prospective acquisition or calibrated sparse-force claim. See [source attribution](SOURCE.md).

## Run reproducibility

`derived_ledgers.zip` contains the original E7/E8 result rows and the S28 expected outputs, with public-subset manifests. Extract it into `ledgers/` (do not extract untrusted archives). The archived E7/E8 results were checked on their original environment; a separate independent exact-work and ledger aggregation check covers all 377 target cycles. The public package has only source-loader extraction and manifest/loader-ID adaptations to the integration script.

```sh
python -m pip install -r requirements.txt
python -m zipfile -e derived_ledgers.zip ledgers
python verify_stanford_integration.py --source '/path/to/Steel-Polymer Friction Tests.zip' --h2a ledgers/shared --e7 ledgers/e7 --e8 ledgers/e8 --out fresh
```

The `--h2a` argument names the extracted shared source reader, not another paper's recovery results. Check the three output CSVs against `ledgers/expected/`. The QA manifest counts/keys differ because private mixed bundles were replaced by public curated subsets; the scientific fields and CSVs are unchanged. Missing or different input hash fails.

To reproduce archive generation (potentially expensive) using the original and research engines:

```sh
python run_stanford_h2b.py --source '/path/to/Steel-Polymer Friction Tests.zip' --h2a ledgers/shared --tool original_40000 --out fresh_e7
python research_50000/run_e8.py --source '/path/to/Steel-Polymer Friction Tests.zip' --h2a ledgers/shared --old-tool original_40000 --e7 fresh_e7 --out fresh_e8
```

E7 verifies every issued archive against the complete input; E8 checks the cap-only change and all eleven original length holds, plus the three earlier eligible material controls. Compare archived scientific results. The independent integration check re-evaluates exact work and saved result aggregation, not the full proposal search. No new optimizer results are implied by publication of these existing artifacts.
