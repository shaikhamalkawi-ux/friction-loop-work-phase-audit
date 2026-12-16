# Supplement S29 — separate-grid work integration

Companion to *Work and Shape Certification of Friction-Loop Records: Mesh-Induced Curvature Growth*. This public subset reproduces the single reported recorded-channel example, including the mathematical identity, local and prefix defects, storage comparison, eight force-query controls, and Figure S6. It does not distribute original coordinates, the manuscript, or private research files.

## Source and identity

Hinze and Zeh (2022), *Identification data for plant and friction identification*, DaRUS V1, DOI [10.18419/DARUS-3003](https://doi.org/10.18419/DARUS-3003), CC BY 4.0 as recorded by the provider. Obtain `F_mot_sine_F200_0_1Hz.mat` (file ID 135497) through the provider. See [SOURCE_LOCK.json](SOURCE_LOCK.json) for archived publisher MD5 and local SHA-256. The preserved source matched the archived publisher checksum; fresh retrieval from the provider could not be independently verified during this audit. No third-party raw data are included.

## Reproduce

Use Python 3.13.5 and the pinned dependencies. Place the exact MAT member in a local directory. The primary script refuses different source bytes.

```sh
python -m pip install -r requirements.txt
python verify_package.py
OPENBLAS_NUM_THREADS=1 python run_multirate_v2.py --source /path/to/data --out fresh
python verify_independent.py --source /path/to/data --results fresh --out fresh/independent_verification.json
python verify_package.py --results fresh
python make_figure.py --source /path/to/data/F_mot_sine_F200_0_1Hz.mat --out fresh/multirate_moment.pdf
```

`expected/record_results.csv` is the one admitted example from the manuscript's original analysis ledger. The replay compares source identity, counts, numerical work/defect summaries, eight query checks and gzip frame sizes; machine-specific timings are excluded. Exact integer byte comparisons apply to the pinned environment; different gzip implementations may change compressed sizes. The independent numerical verifier uses a separate cell-wise integration implementation, not an independent human or physical experiment.

## Scope and access

All complete force intervals within displacement support are used. `F_nut_sum` and `x_meas_table` are recorded channels; they are not established as an isolated friction force and conjugate displacement. The identity applies to the declared piecewise-linear interpolants; it does not certify physical work, calibration of R, latency or waveform fidelity. Further unverified archival members are excluded from this public subset. The earlier S1–S28 evidence and the existing application are unchanged. No blanket software or dataset reuse license is granted by repository visibility; original data remain subject to provider terms.
