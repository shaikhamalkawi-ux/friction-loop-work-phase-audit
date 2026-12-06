# Exact-rational finite checks for Supplement S3

Companion to *Mathematical Certification of Friction-Loop Work and Shape: Optimal Recovery and Mesh-Induced Curvature Growth*.

This is the original, unmodified R45 synthetic verification program recovered from the hash-locked historical research archive. All 53 entries of the R45 archive manifest were verified before the program was extracted. The supplied expected JSON is the original historical output. A clean execution on 6 December 2026 using SymPy 1.14.0 reproduced it byte-for-byte.

## Run

From this directory, in a Python environment:

```sh
python -m pip install -r requirements.txt
python verify_core_exact.py reproduced.json
python -c "from pathlib import Path; assert Path('reproduced.json').read_bytes()==Path('CORE_EXACT_QA.json').read_bytes(); print('PASS: identical historical output')"
```

The script exercises three artificial polygons, 27 shifted uniform energy identities, 30 work-defect identities, six aligned work-invariance controls, three irregular-grid lower bounds, and ten affine zero-energy controls (76 assertions counted by the original program across overlapping categories). These are finite synthetic arithmetic controls, not a new experimental dataset, an independent human proof review, a full empirical replay, or a proof of the asymptotic theorem.

- Original code SHA-256: `707fcd308877538a44a862a522e1107679444336c68f9b21536f0fccc08fc794`
- Expected output SHA-256: `77759d1b74bce3faab9d7f55645c81f01a7a3a6c3ee495bcdc1b6bece21a7443`
- Recovered R45 archive SHA-256: `f965258eafbb38a491af5395578e743e1f542309d114a2e87a0fdb50b9328fa4`

[Open the interactive HTML illustration](https://shaikhamalkawi-ux.github.io/friction-loop-work-phase-audit/). The Python program is only needed to reproduce the exact arithmetic independently; the application needs no Python. No third-party measurements or private manuscript materials are distributed here. Public accessibility does not assert a blanket reuse license.
