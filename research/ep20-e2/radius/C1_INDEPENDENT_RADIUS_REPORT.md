# Committee 1 — Independent operating radius

**Project:** 56H2B n. **Date:** 8 December 2026. **Reference manuscript:** R76–EP20.

## Decision

**The physical operating-calibration gap remains OPEN.** The recovered sources do not supply an independently justified radius for the existing empirical force records. The work completed here sharpens what can be justified, makes the operating prerequisites checkable, and proves a constructive finite-record alternative. It does not turn a sensor specification, an empirical maximum, a new dataset, or an algebraic control into physical calibration.

The distinction is decisive: EP20 asks whether a **finite vector of stored forces has some admissible Sobolev interpolant**. It does not require the actual force between observations to be that interpolant. A finite recorded-value envelope and a known finite acquisition operator can therefore justify a radius independently of hidden target values. This is a legitimate numerical route. Its usefulness, and its relation to physical force, require separate checks.

The exact controls below show that existence of an independent radius is insufficient for useful sparse certification. Even the smallest uniform scalar quotient radius for each declared finite input box produces **0/18** five-percent decisions. A direct method retaining the full input-box and operator information produces **1/18**, in a constructed case where the observations and box uniquely determine the input. These are algebraic controls, not experimental performance rates.

## 1. Documentary search and admissibility finding

The committee read the exact EP20 source, its C1/C3 report, and the recovered R79 derivation. R78 already supplies a conditional positive Jenkins/Iwan route; R79 already supplies a conditional cyclic two-stage filter route. Their real-device premises remain unavailable. Repeating those derivations would not establish new evidence.

New primary-source checks establish the following narrower findings:

| Source checked | Evidence obtained | What it does not establish |
|---|---|---|
| Fantetti et al., Data in Brief 54 (2024), 110374, DOI 10.1016/j.dib.2024.110374 | Explicit stored-data structure, 60 kHz Imperial sampling with 600 points/cycle, and 100 kHz PoliTO sampling with 571 points/cycle | Neither sampling rate alone nor the data description supplies the input envelope, exact channel operator, boundary condition and error budget required for R79 |
| Fantetti et al., Tribology International 191 (2024), 109158, DOI 10.1016/j.triboint.2023.109158; full 24-page primary article | Contact stiffness depends on operating and contact conditions; the stated repeatability uncertainty differs substantially between the two rigs | A fitted slope or repeatability distribution is not a deterministic cap on total positive-slider stiffness, nor a bound on normalized-index curvature |
| NI PXI-1042/1042Q official manual | PXI-1042 identifies a chassis | A chassis identifier does not identify the installed analog input module, transfer function, anti-alias filter or acquisition configuration |
| Official HBK/Dytran 1051V product listing | A nominal 1051V3 range and sensitivity are listed | Nominal range is not proof that every hidden target value obeys a deterministic force cap, and does not provide the archived test's calibration or processing configuration |
| JCGM GUM-6:2020, especially clauses 6, 11.4 and 12 | Measurement-model specification, calibration-function uncertainty and adequacy assessment are distinct obligations | A numerical interpolant radius does not itself supply a complete measurement model or GUM conformity |

The searchable text of the full round-robin article and data article did not yield the missing filter/calibration specification. This is a bounded search finding, not a claim that no laboratory records exist. The privately recovered correspondence and earlier search register remain private; no author correspondence is incorporated in the public materials.

Primary URLs and retrieval identifiers are in `SOURCES.json`. The mathematical derivations below are self-contained consequences of the stated finite model. They are not asserted as globally original mathematics.

## 2. Which impossibility matters?

There are two different questions.

**Underlying continuous force.** Finitely many observations do not bound the second-derivative norm of every smooth function agreeing with them. Smooth perturbations supported in an unsampled interval preserve those values while their second-derivative norms grow without bound. An amplitude cap alone does not prevent increasingly rapid oscillations. This observation concerns the unobserved continuation.

**Finite stored vector.** Every finite vector has a periodic cubic interpolant of finite energy. Consequently the preceding observation does not prove that the finite-vector class lacks a justified radius. If an independent bound constrains all native stored values, a finite-dimensional radius follows.

Without such a bound, an omitted native coordinate can itself defeat a seed-based rule: fix the observed values and replace an unobserved force by `f + t e_j`. If the observed displacement contains two distinct values, `e_j` is not in the affine nuisance span. Its quotient-energy quadratic coefficient is positive, so its required energy grows as `t²`. If `c_j != 0`, the native work also grows without bound. This is the finite-coordinate mechanism already discussed in EP20 S13, not a new result introduced by this committee.

## 3. Finite recorded-channel radius

Let `L >= 3`, `t_j=j/L`, and let `S` be the cyclic backward shift. Put

\[
D=S+S^T-2I,\qquad A_L=4I+S+S^T,\qquad
M=6L^3D^TA_L^{-1}D.
\]

EP20 S2 proves that the periodic cubic spline interpolating a vector `v` has minimum bending energy `v^T M v`. Constants are in the nullspace. If the known displacement `x` is nonconstant, define

\[
M_x=M-\frac{(Mx)(Mx)^T}{x^TMx}.
\]

Then

\[
J_x(v)=\min_b(v-bx)^TM(v-bx)=v^TM_xv.
\]

This minimization is over a finite stored-value contract. An affine offset is absorbed without altering work because `c^T1=c^Tx=0`.

### 3.1 Independent amplitude envelope

The nonzero eigenvalues of `M` are

\[
\mu_k=\frac{48L^3\sin^4(\pi k/L)}{2+\cos(2\pi k/L)}
\le48L^3.
\]

Thus an independently justified native-value bound `|u_j| <= A` yields

\[
J_x(u)\le u^TMu\le48L^4A^2.
\]

For even `L`, the unprojected bound is attained by the alternating vector `A(-1)^j`. Whether the quotient retains equality depends on the displacement. This bound is already implicit in the preceding R78/R79 work; it is not a new physical calibration or an innovation claim.

### 3.2 Known finite operator, including boundary state

Let the declared recorded channel satisfy

\[
y=Hu+Gs+e,
\]

where `H` is an explicitly specified real `L x L` matrix, `G` is the initial-state map, `|u_j|<=A`, `||s||_2<=S_0`, and `|e_j|<=epsilon`. The error bound must include any modeled quantization, implementation arithmetic and operator mismatch; unbounded unknown errors are not covered.

For a positive semidefinite square root of `M_x`, the triangle inequality gives

\[
\sqrt{J_x(y)}\le
A\sqrt L\,\|M_x^{1/2}H\|_2
+S_0\,\|M_x^{1/2}G\|_2
+\sqrt{48}L^2\epsilon.
\tag{C1.1}
\]

No hidden force value occurs on the right. With `p` input coordinates instead of `L`, the first factor is `A sqrt(p)`. The finite matrix must encode the **actual boundary convention**. A cyclic matrix cannot substitute for a causal zero-state matrix, or vice versa. A known state can instead be subtracted and its known work contribution restored; unknown state cannot be assumed away.

An exact rational upper bound can avoid floating-point eigenvalue claims. For `P=H^T M_x H`, the largest eigenvalue is no greater than `max_i sum_j |P_ij|`. Multiplying this bound by `LA²` gives a sufficient squared radius. The demonstration also records a slightly looser row-sum bound using `M` instead of `M_x`.

### 3.3 The best scalar quotient radius for a finite input box

In the error-free, known-boundary case, the smallest uniform scalar radius is

\[
R_{\rm box}^2=
A^2\max_{\sigma\in\{-1,1\}^L}
\sigma^TH^TM_xH\sigma.
\tag{C1.2}
\]

Proof: the quadratic is positive semidefinite and therefore convex in each coordinate. Holding the other coordinates fixed, a maximum on each closed interval can be attained at an endpoint. Iterating establishes a box vertex maximizer. Conversely each vertex is an allowed input, so the maximum is necessary for a uniform scalar radius. Enumeration is exponential and is used only for `L=8` algebraic controls. No large-record efficiency claim is made.

### 3.4 Force range, filtering and calibration are different contracts

An enforced digital encoding range can independently constrain **encoded stored values**. It does not guarantee that the unclipped physical force lies in that range. Clipping changes the target and must be reported. A manufacturer's nominal range is not evidence that the archived settings or every missing value meet the required cap.

Likewise a prescribed digital filter makes (C1.1) available for its output. Applying it after reading a complete native cycle can reduce downstream transmission or access size; it does not demonstrate fewer raw force measurements. A circular filter normally needs a complete cycle or an equivalently justified periodic implementation. The present controls make no prospective acquisition-cost claim.

Physical time also requires care. If `r(t)=F(Tt)` for physical time `s in [0,T]`, then

\[
\|r''\|_{L^2(0,1)}=T^{3/2}\|F''\|_{L^2(0,T)}
=T^2\operatorname{RMS}_{[0,T]}(F'').
\]

A nonuniform time-to-index map introduces further terms; a sampling frequency alone does not justify a normalized-index bound.

## 4. Preserving the original recorded-work target

Filtering may change the quantity whose work is being certified. Define `W_u=c^T u` and `W_y=c^T y`, using the same original displacement and cyclic closing edge. For the preceding bounded channel,

\[
|W_u-W_y|\le
A\|(I-H)^Tc\|_1
+S_0\|G^Tc\|_2
+\epsilon\|c\|_1=:B.
\tag{C1.3}
\]

The proof is the support function of the input box, Cauchy–Schwarz for the state ball, and the coordinate-error box. The first term is sharp over its input box before observation constraints; signs of `(I-H)^T c` attain it. A known offset/state can be treated by an exact center correction instead of this bound.

If a valid output-work interval is `[m-h,m+h]`, the original recorded work is in `[m-h-B,m+h+B]`. This is an enclosing interval, not generally the sharp attainable raw-work set. For a relative tolerance `0<eta<1`, this outer interval meets the usual relative minimax rule exactly when

\[
h+B\le\eta|m|.
\]

For `delta>0` and `h=delta sqrt(R²-J)`, the same gate is

\[
\eta|m|-B\ge0,\qquad
J\le R^2\le J+\frac{(\eta|m|-B)^2}{\delta^2}.
\tag{C1.4}
\]

This compares a previously justified radius with the observed information. It does not permit fitting the radius from the desired decision or from hidden forces. If `m=0`, no sign-definite relative certificate is issued.

When the input box and operator are available, directly minimizing and maximizing `c^T u` subject to `|u_j|<=A` and the observed `OHu` gives a linear program in the error-free case. With bounded observation errors, corresponding inequalities give the direct robust formulation. Its attainable interval lies inside any valid radius-plus-distortion enclosure. This is class inclusion, not a claim that the scalar radius is the best interface for richer available information.

## 5. Frozen exact controls and independent review

The internal protocol was written and SHA-256 locked before outcomes:

`f339a68e7d2ead9226d250b6449d2a63f3d0cc89312d2790b034449cb8d0c565`.

The controls use a prescribed rational eight-point displacement, three fixed input vectors, two native masks, and three operators: identity, cyclic two-stage recursion with pole `1/2`, and the same two-stage recursion with enforced zero initial state. All inputs satisfy the predeclared dimensionless cap `A=1`. No external measurements, fitted settings or rejected cases enter the controls.

For each operator, all 256 prior input-box vertices determine (C1.2) **before** any test driver's observation is used. The exact bounded-input comparator enumerates all feasible vertices under the same revealed filtered values and computes both raw and filtered work extrema. Arithmetic uses SymPy rational numbers; square roots are avoided in interval containment and decision tests.

| Operator | Exact squared quotient radius | Radius, rounded for display | Independent raw-work distortion budget |
|---|---:|---:|---:|
| Identity | 196608 | 443.4050 | 0 |
| Cyclic two-stage, pole `1/2` | 65536/27 | 49.2672 | 2034/289 ≈ 7.0381 |
| Zero-state two-stage, pole `1/2` | 250431327/58240 | 65.5743 | 1747/256 ≈ 6.8242 |

The different cyclic and zero-state radii demonstrate that boundary treatment affects the finite recorded contract.

| Check | Result |
|---|---:|
| Prior-box energy evaluations | 768/768 satisfy their exact radius |
| Sparse sections | 18/18 feasible |
| Direct filtered intervals inside the radius interval | 18/18 |
| Direct original-work intervals inside the radius-plus-distortion interval | 18/18 |
| Recorded-reference containment checks | 72/72 |
| Error-box corner checks at `epsilon=1/256` | 768/768 evaluations; 256 distinct error corners repeated for the three operators |
| Radius-only filtered-work five-percent decisions | 0/18 |
| Radius-plus-distortion original-work five-percent decisions | 0/18 |
| Direct bounded-input filtered-work five-percent decisions | 1/18 |
| Direct bounded-input original-work five-percent decisions | 1/18 |

**Comparator qualification.** The declared input-output channel is `y=Hu` with the full input bounded. It does not add an arbitrary unbounded affine background. Its scalar quotient-radius enclosure admits extra `a+bx` components and discards bounds in those directions as well as the detailed operator/box shape. The comparison therefore measures the combined information lost by this quotient-radius interface. It does not isolate a pure sphere-versus-box effect with otherwise identical nuisance classes. Both methods receive the same observations and declared channel, but the scalar interface uses a relaxation of that information.

The sole direct admission has a single feasible input under its six observations and box constraints. It is not evidence of typical friction performance or an experimentally useful acquisition budget. No tuning was performed to improve the zero radius-only admissions.

An independent agent reconstructed spline precision by integration of SciPy cubic-spline basis functions, recomputed sections by native-precision elimination, and compared the direct endpoints using HiGHS linear programming. It did not import the control generator. All 18 cases agreed, with reported discrepancies at numerical roundoff scale. That floating-point cross-check supports implementation review; the rational checks provide the exact finite-control assertions. This is independent AI implementation review, not independent human or laboratory validation.

## 6. Operating evidence gate

`operational_gate.py` supplies a fail-closed **receipt-completeness** check for this finite-channel extension. It requires a declared native target, normalized index grid, an independent deterministic input-envelope basis, operator and boundary evidence, separate quantization/arithmetic/mismatch bounds, a radius derivation, and a same-information comparator. The comparator requirement is this study's review policy, not a mathematical necessity for every valid radius-based certificate. An original-work request additionally needs a reviewed work-distortion argument. Physical-work claims are held for a separate validated measurement model.

Fifteen structural controls pass: one explicitly constructed exact-rational receipt is ready for a numerical check; fourteen missing or invalid premise cases return `HOLD`. No result from this gate issues a work certificate or establishes physical calibration. The checker compares declared hash identifiers against a reviewed allow-list; reviewers must separately verify evidence bytes, the truth of the evidence, and agreement of numerical bounds with it. `REAL_DEVICE_RECEIPT_TEMPLATE.json` intentionally remains incomplete and must hold.

The gate rejects historical maxima presented as deterministic bounds, hidden-force radius tuning, unknown boundary or operator, missing quantization/arithmetic/mismatch allowance, absent raw-work transfer evidence, and unsupported conversion from index phase to elapsed time.

## 7. Manuscript disposition and next evidence that would change it

Keep the physical-radius weakness open. The incomplete-record route remains conditional; the full-record archival route remains operational without a radius. The concise admission clarification is maintained separately in the private editorial source. Keep the finite-channel derivation, exact controls and operating receipt outside the dense main manuscript in this separately identified extension.

Evidence that could change the operating disposition would identify an actual admitted instrument chain and configuration, justify a deterministic input/class envelope without the hidden target forces, specify the finite boundary and phase map, bound relevant errors, and pass a frozen check on separate recording groups. A calibration sensitivity number alone would not establish all these premises. A valid external recorded-channel contract could close numerical-radius justification without establishing physical dissipation; those are distinct outcomes.

This committee has completed the feasible analytic, documentary and implementation work. It has not manufactured the absent physical evidence, modified EP20's results, or claimed mathematical world priority for the extension.

## Reproduction

Requires Python 3 and SymPy 1.14.0. From this directory:

```bash
python run_exact_controls.py
python operational_gate.py
```

The first command reads the frozen protocol and regenerates `outputs/OPERATOR_BOUNDS.json`, `outputs/EXACT_CONTROLS.csv` and `outputs/SUMMARY.json`. The second regenerates structural gate controls and the constructed/blank receipt examples. The independent cross-check is delivered separately by the independent review workstream. An initial output-summary type error involving SymPy booleans was corrected by an explicit Python `bool` conversion; the protocol, mathematical calculations and decision criteria were unchanged.
