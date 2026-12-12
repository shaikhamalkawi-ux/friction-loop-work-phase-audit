# Quantitative mesh refinement and missing-coordinate controls (EP26)

The main theoretical contribution of *Work and Shape Certification of Friction-Loop Records: Mesh-Induced Curvature Growth* is the fixed-polygon, affine-nuisance-minimized energy law and its sharp asymptotic shifted-grid envelope. The classical periodic cubic-spline energy identity and circulant inverse are the mathematical foundation, not new general recovery or spline theory.

For native jump vectors `jx=L Δ²x`, `jf=L Δ²f`, set `C=min_b ||jf-b jx||²`. Exact aligned subdivision preserves the signed polygonal work. For aligned N=mL, the exact minimum bending energy divided by N is `sqrt(3) min_b uᵀ C_m u` with `u=jf-b jx`, `a_m=(sqrt(3)-2)^m`, and circulant eigenvalues `(1-a_m²)/(1-2 a_m cos(2πk/L)+a_m²)`. It tends to `sqrt(3) C`. For arbitrary maximum gap h<1/(4L), `E≥C/(4h)`; sharpness of 1/4 is not claimed. On shifted uniform grids the sharp asymptotic envelope of `E/(sqrt(3) N C)` for C>0 is `[(sqrt(3)-1)/2,1]`. Exact imposition of samples of a fixed polygon, not approximate smoothing or new physical measurements, is essential. Zero work need not imply C=0.

The native precision matrix `A=K⁻¹-K⁻¹X(XᵀK⁻¹X)⁻¹XᵀK⁻¹` has kernel span{1,x} for the positive definite Green matrix K and rank-two X. If the retained seed includes two distinct displacement values, each omitted coordinate has positive A[j,j]. Its unrestricted perturbation grows the full minimum energy quadratically without changing the observations; a finite radius cannot be justified from that seed alone.

## Executable evidence

`proof_audit.py` and `check_missing_coordinates.py` are the preserved J9/J10 mathematical controls, not new measurements. Run from a copy of this directory:

```sh
python -m pip install -r requirements.txt
python proof_audit.py
python check_missing_coordinates.py
```

Expected archived outputs: 60 exact uniform energy checks, 12 exact irregular checks, 546 exact periodized inverse entries, 120 numerical phase checks, 60 exact perturbation checks; 1,256 rank-two missing-coordinate checks, 24 rank-loss boundary cases, and the constructed W=0, C=256 example. Compare the supplied JSON/CSV files; the floating diagnostics may be platform-dependent. These checks are synthetic algebraic evidence, not independent human proof review, proof of worldwide priority, a calibrated radius, or a new empirical result. See also `../s3-r45/` and `../../research/ep20-e2/`.
