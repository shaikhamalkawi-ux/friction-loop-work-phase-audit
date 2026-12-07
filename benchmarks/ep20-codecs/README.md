# EP20 codec pilot: measured results under a common decoded-polygon target

This is a new exploratory research extension, separate from the R76 scientific baseline and the EP20 editorial relocation. The frozen panel is all 31 admitted archived processed PoliTO loops from three test groups (11 AF10, 10 AF19, 10 AF36), each containing 571 stored coordinate pairs. These are related historical records, not 31 independent experiments or new laboratory measurements.

## Finding

| Method | Full comparator bytes | Selected bytes | Pooled saving | Full fallbacks |
|---|---:|---:|---:|---:|
| Extended native-pair retention | 215,555 | 79,091 | 63.31% | 0 |
| ZFP, anchor patches only (control) | 215,555 | 124,698 | 42.15% | 11 |
| SZ3, anchor patches only (control) | 215,555 | 127,269 | 40.96% | 15 |
| ZFP + deterministic extrema repair | 215,555 | 55,292 | 74.35% | 0 |
| SZ3 + deterministic extrema repair | 215,555 | 31,593 | 85.34% | 0 |

With a simple deterministic extrema repair, both modern codec wrappers produced smaller pooled archives than native-pair retention under the common strict decoded-polygon target on this panel. The anchor-only controls show why merely preserving selected original extrema rows is insufficient: another decoded point can overshoot a bound or tie an extremum earlier. This is a result about these measured wrappers and this panel, not a universal compression ranking.

The extrema-repair variants were added after the anchor-only diagnostic and independent fairness review. They clip each decoded coordinate to the exact minimum/maximum already stored in the counted patches, move premature boundary ties inward by one representable step with `nextafter`, reapply the exact patches, and refuse any remaining global-extremum/earliest-index inconsistency. They use no unrecorded original values. All other task errors are rechecked exactly after repair. `results/PROTOCOL.json` records this post-diagnostic amendment; no prior registration is claimed.

All 155 selected outputs passed the complete common checks. There were 1,674 total candidates (31 full, 31 retention, and 403 for each of four codec wrappers), zero backend errors, and 876 rejected candidates. Fallback sizes are counted in the totals. Candidate and selection CSVs retain all failures, settings and archive digests.

These results do not replace the historical 281-polygon matched lossless-codec comparison or its reported 72.38% XZ saving: the source panel, representations, framing and comparison question differ. They also do not establish the performance of QPET or other dedicated QoI-preserving compressors.

## What was matched

Every method receives both complete original binary64 coordinate arrays. Both coordinates are compressed; full displacement is not a free side channel. All outputs decode to the same 571 native row positions with the same cyclic closing edge. Exact rational arithmetic on the original and decoded binary64 values checks:

- Closed polygon-work error at most 1% of the magnitude of original work.
- Maximum error of each coordinate at most 5% of its original full-record range.
- Maximum native-prefix work error at most 1% of the magnitude of original closed work.
- Bit-identical original coordinate pairs at index zero and at the earliest native minimum and maximum of each coordinate; global minimum and maximum values and their earliest indices must also remain exactly equal after decoding. This excludes new overshoots and earlier tied extrema.

All representations use the same canonical envelope schema and outer gzip level 6, with fixed timestamp zero. Counted bytes include the envelope, decoder metadata, stream headers/lengths, retained indices where applicable, exact reference-work scalar, source/reference hashes, and exact extrema-pair patches. ZFP/SZ3 compress the two coordinates as separate one-dimensional streams. All methods receive the same full-envelope fallback; the reported selection minimizes stored bytes among the admitted candidates and that fallback.

Each ZFP and SZ3 wrapper uses the same declared 13-setting grid `0.05 / 2**i`, for i=0,...,12, times each coordinate's own range. Tuning uses the complete record after acquisition, as does retention selection. Every candidate is decompressed and checked; the requested pointwise codec tolerance alone is never treated as a work/prefix certificate. The common wrapper, optional explicitly named repair and exact post-check are additions to the stock codecs. The repair rule is encoded by the method identifier in the counted envelope, with its deterministic decoder defined by this format version. This is not a benchmark of QPET or another dedicated QoI-preserving compressor.

## Material difference that remains

The original S20 retention selector and its stronger conservative sum-of-shortcut-prefix-maxima admission remain unchanged. It stores an original native subsequence. ZFP/SZ3 store reconstructed coordinates plus exact designated pairs; they are checked against the common actual native-prefix target, not the retention-specific conservative shortcut budget. Therefore this is a fair comparison of the stated decoded numerical targets and counted storage, but not an assertion that all methods preserve identical data semantics or use identical feasible candidate sets. A retained native measurement and a reconstructed point are distinguished in the format description.

The codec study does not measure physical dissipation, calibration transfer, acquisition savings, cold-start throughput, or a universal compression ranking. Single-run elapsed time in QA is operational evidence only. No third-party coordinate arrays or compressed measurement payloads are redistributed here.

## Reproduce

Use Python 3.12 with the versions in `requirements.txt`, clone the repository, and obtain the authorized archived source volume with the SHA-256 listed in `SOURCE_MANIFEST.csv`/the protocol. The official source is [Fantetti et al., Mendeley Data version 1](https://doi.org/10.17632/gy587m7gx7.1). The project archive is a historical recovery container, not a fresh provider download. Member and canonical array hashes are checked independently.

```sh
python -m pip install -r benchmarks/ep20-codecs/requirements.txt
python benchmarks/ep20-codecs/run_benchmark.py \
  --volume /path/to/56H2B_MEASUREMENT_FILES_037.zip \
  --out /path/to/new-pilot-output
python benchmarks/ep20-codecs/verify_results.py
```

The full representation stores interleaved original pairs, whereas ZFP/SZ3 store separate coordinate streams. Extrema patches are charged to full and retention representations as well. Thirteen tolerance candidates per codec wrapper and one frozen retention proposal do not imply equal optimization effort or optimal codec tuning.

The input arrays remain in memory; only derived ledgers and QA are saved. A new output directory is required. The source selector is read from `ep11-demo/archive-tool/`; its two file hashes are pinned in `results/QA.json`.

Primary implementation documentation: [ZFP modes](https://zfp.readthedocs.io/en/latest/modes.html), [ZFP Python API](https://zfp.readthedocs.io/en/latest/python.html), [SZ3 and its Python binding](https://github.com/szcompressor/SZ3/tree/master/tools/pysz), and [QPET paper artifact](https://github.com/JLiu-1/QPET-Artifact). Executed backends: zfpy 1.0.1.post0; pysz 1.1.0 (SZ3 3.4.0 according to the official binding documentation).

## Release boundary

This directory contains author-generated code, source identities and derived results only. It does not confer a new licence on provider measurements or on inherited research code. The manuscript's scientific baseline is unchanged; integration of this exploratory result into scientific claims requires an explicit research-version update.

## AI assistance

AI assistants helped implement the EP20 additions, execute data checks and cross-review the code and evidence. Reviews by separate AI agents are not independent human peer review. No new laboratory experiment was performed. Scientific interpretation and final author approval remain the authors' responsibility.
