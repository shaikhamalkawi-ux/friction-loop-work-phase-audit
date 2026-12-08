# Independent mathematical review of the two 56H2B committees

Date: 8 December 2026. Baseline read: recovered EP20 source, including the statements in preview.tex and proofs in supplement.tex S2, S3 and S25. This is an AI-assisted cross-review, not independent human peer review. It does not authorize replacing EP20 or establish worldwide priority.

## 1. Decision

The inspected mesh arguments are internally consistent and the independent computational checks below found no contradiction. Their underlying spline tools and the isolated-corner phase factor are classical or direct deductions from classical tools. The defensible contribution is a specialized collection of explicit formulas and uniform estimates for a fixed periodic polygon after quotienting the displacement nuisance, together with their work-information consequences. Describing this as a new general theory of spline energy or optimal recovery would exceed the evidence.

For radius construction, distinguish physical continuation from admission of a finite stored vector. A deterministic finite-vector radius can be obtained from a predeclared numerical amplitude envelope and a specified grid/operator. Its existence alone does not establish useful sparse certificates, physical calibration, reduced raw acquisition, or superiority over a direct bounded-input calculation.

## 2. What I checked in the EP20 proofs

### Aligned subdivision

The periodic minimum-energy cubic-spline formula is
E(v)=6 N^3 (Delta^2 v)^T A_N^{-1}(Delta^2 v),
where A_N=4I+T+T^T. For an aligned subdivision, the second differences vanish away from native corners and equal j/N at native corners, with j=L Delta^2(f-bx). Restricting the periodized inverse kernel to every m-th node gives the stated finite circulant form. Bounds on its eigenvalues are uniform in b, so minimization before the limit is valid.

This is a relatively short specialized deduction from established spline energy and inverse-filter formulas. It is not a new inverse-matrix theorem.

### Arbitrary mesh

When h<1/(4L), the two nearest strictly preceding and two nearest strictly succeeding samples around each native knot lie on its adjacent segments. The mean value theorem identifies two derivative values equal to the adjoining slopes. Their separation is at most 4h. Cauchy–Schwarz yields the squared jump bounded by 4h times the energy in that neighborhood. Neighborhoods of successive native knots are disjoint because their radii are at most 2h and native separation is 1/L. The resulting bound survives minimization over b.

No quasi-uniformity assumption is silently needed. The constant 1/4 is sufficient, not claimed sharp.

### Shifted uniform grids and phase

A corner at fractional phase theta splits its second-difference contribution over two adjacent nodes with weights (1-theta,theta). For the known inverse kernel rho^|i-j|, rho=sqrt(3)-2, its isolated self-contribution is

q(theta)=(1-theta)^2+theta^2+2rho theta(1-theta)
        =1-2(3-sqrt(3))theta(1-theta).

Its minimum is q(1/2)=(sqrt(3)-1)/2. The constant follows immediately from the two-node quadratic form once the inverse kernel is known. The manuscript's additional work is the finite cyclic expression, separation of cross-corner interactions, uniform control under nuisance minimization, and arbitrary phase/remainder sequences. Those details matter; they do not justify calling the underlying scalar constant a newly invented spline principle.

### Work defect

Replacing the two polygon edges around an unsampled corner by their chord changes signed area/work by the oriented triangle determinant. Summation yields the stated formula and the h^2 bound. This is classical local geometry coupled to the particular energy contract.

## 3. Independent checks and a scope counterexample

The script check_mesh_and_bounds.py imports no project scientific implementation. It uses SciPy's periodic CubicSpline, integrates products of its linear second derivatives directly, minimizes the resulting two-variable quadratic in b, and compares with the manuscript's matrix identity.

- 36 shifted uniform cases, including nonmultiple sizes: maximum relative energy discrepancy 5.859352941246115e-15.
- Six irregular cases: smallest energy/lower-bound ratio 7.132806363895397.
- 42 work-defect identities: maximum absolute discrepancy 3.469446951953614e-15.
- Three amplitude-bound extremizers, L=8,16,32: ratios to 48 L^4 all exactly 1 in the performed floating calculations.

These are floating-point consistency checks; the proofs carry the mathematical claim.

The asymptotic phase bound must never be promoted to a finite-grid lower bound. An exact rational example is

L=3, x=(0,0,0), f=(1,-1/2,-1/2), N=9, tau=1/2.

It gives C=243/2 and E=45927/68, hence

E/(sqrt(3) N C)=7 sqrt(3)/34 ≈0.3565986956759453,

which is below (sqrt(3)-1)/2≈0.3660254037844386. The difference is 5sqrt(3)/17-1/2>0. EP20 already has the correct asymptotic qualification. This example is a regression guard against a stronger future wording, not an error in EP20.

## 4. Radius checks and failure modes

### Finite samples versus physical continuation

Arbitrarily narrow smooth bumps between finitely many samples can have arbitrarily large H^2 seminorm while leaving every sample unchanged. Thus data alone cannot upper-bound the curvature of an unspecified continuous physical history. This does not refute EP20's finite-vector existential model: one only needs an admitted interpolant through the stored values.

For |f_j|<=A at L uniform native sites, the spline precision has largest eigenvalue at most 48 L^3. Therefore

min_{a,b,r} ||r''||_2^2 <= 48 L^4 A^2.

For even L, an alternating force vector attains the no-nuisance bound; the extremizer can also be chosen orthogonal in energy to a sinusoidal displacement nuisance. Hence no universal smaller-order bound follows from the amplitude envelope alone. This bound was already identified in the prior project review and is not a newly discovered physical calibration.

### Known finite linear operator

For y=Hu with H in R^{L by L}, |u_j|<=A, and periodic spline precision M, a sufficient independent numerical radius is

R=A sqrt(L) ||M^{1/2}H||_2.

It is valid for the declared stored target y, with constants removed through M and with the optional displacement nuisance only reducing the minimum. If every output coordinate has a declared quantization error |e_j|<=epsilon, the target y=Hu+e is admitted by

R_total <= A sqrt(L)||M^{1/2}H||_2 + sqrt(48)L^2 epsilon.

A computed floating spectral norm is not automatically an outward-certified bound. The implementation should state whether it is exploratory or use an analytic/rational upper bound.

### Returning to raw recorded work

The deterministic bridge

|c^T u-c^T Hu| <= A ||(I-H)^T c||_1

is correct. Quantized y=Hu+e additionally requires epsilon||c||_1 in the work bridge, not just the curvature radius. A filtered-work interval enlarged by this bridge encloses raw recorded work under the declared finite-input assumptions.

A filter selected using withheld evaluation forces would contaminate the proposed prospective protocol. A filter fixed from known displacement/geometry can be independent of force values, but its observation and computational costs must be stated. A circular filter typically needs the entire cycle or an equivalent known periodic state. It can reduce downstream storage/transmission without reducing the raw force acquisition needed to form its outputs.

### Essential comparator

Under the same prior box and observations OHu=z, the exact raw-work endpoints solve two linear programs:

min/max c^T u, subject to -A<=u<=A, OHu=z.

Quantized observations use the corresponding inequalities. Every valid radius-plus-bias interval contains this feasible work set, so it cannot improve on the exact same-information LP's sharp range. A numerical benchmark claiming otherwise indicates a mismatch of targets, assumptions or numerical certification. The radius route may remain useful for an existing implementation, a reusable model-class interface or computational reasons; these need evidence and should not be assumed.

### Physical calibration remains distinct

A nominal sensor range, source data maximum, smoothing cutoff, or ADC code range does not by itself establish a deterministic curvature bound on true physical force. Converting normalized phase t=s/T to physical time requires the correct scaling:

||r''_t||_{L2(0,1)} = T^{3/2} ||F''_s||_{L2(0,T)},

or T^2 times physical-time RMS of the second derivative. If normalized index is not affine in physical time, this conversion is unavailable without an independently known timing/phase map.

## 5. Orthogonal literature search

Searches covered spline interpolation of absolute-value/kink functions, bending energy near corners, rough-data native-space norm growth, and shifted inverse-filter phase behavior. No equivalent complete periodic fixed-polygon/nuisance-quotient phase theorem was located in this bounded search. This is evidence about the consulted sources, not a proof that no equivalent theorem exists.

Primary sources read:

1. Unser, Aldroubi and Eden (1993), B-Spline Signal Processing: Part II—Efficient Design and Applications, author PDF https://bigwww.epfl.ch/publications/unser9302.pdf . The inverse cubic-spline impulse response and rho=sqrt(3)-2 are established. Committee 2 supplies exact equation/page tracking.
2. Amat, Li, Ruiz-Alvarez, Solano and Trillo (2023), Adapting Cubic Hermite Splines to the Presence of Singularities Through Correction Terms, DOI10.1007/s10915-023-02191-9, https://link.springer.com/article/10.1007/s10915-023-02191-9 . Lemma1/Eq24 track local jump and fractional-position terms; Theorem2 concerns derivative accuracy and correction. This is close methodological context, not the same energy target.
3. Karvonen, Wynne, Tronarp, Oates and Särkkä (2020), Maximum Likelihood Estimation and Uncertainty Quantification for Gaussian Process Approximation of Deterministic Functions, DOI10.1137/20M1315968, https://tskarvone.github.io/pdf/JUQ-2020.pdf . Eq3.4 identifies the interpolant native norm divided by sqrt(N) with the scale estimator; Proposition4.5 and Theorem4.9 describe rough-data norm growth under Sobolev, spectral and support assumptions. This shows that the general phenomenon of growing interpolation norm for rough targets predates the present paper. Its theorem cannot be applied automatically to every periodic polygon: the spectral lower assumptions, periodic seminorm and affine nuisance require separate treatment.
4. Ehring, Vogel and Haasdonk, Escaping the native space of Sobolev kernels by interpolation, arXiv2512.07262, https://arxiv.org/html/2512.07262v1 . Retrieved as a preprint, not asserted peer reviewed. Theorem5.6 gives supremum-norm convergence under its own quasi-uniform/nested conditions. It reinforces that function-value convergence and a bounded stronger native norm are different issues; it supplies neither EP20's exact energy constant nor its work identity.

Primary-source links are recorded for reproducibility. Search results from generic teaching sites, third-party aggregators and unrelated mechanical kink models were not used as proof of priority.

## 6. Recommended editorial disposition

- Retain mathematical results and their precise scopes.
- Attribute spline optimality, inverse kernels and broad rough-data norm growth explicitly.
- State the contribution as a specialized exact finite-grid and mesh-phase analysis for the declared recorded-work problem.
- Prefer “we derive” to “we are the first to prove”.
- Use a theorem-level comparison table to separate established ingredients, direct derived specializations and the particular combined result.
- Treat deterministic digital-channel radius construction as a separate research supplement unless its operational assumptions and benchmark are fully stated.
- Do not mark the physical-radius risk closed from a synthetic filtering calculation, and do not assign a global-priority guarantee from unsuccessful searches.

## 7. Completed cross-review

Committee 2's separately maintained private editorial patch was reviewed and approved as a narrowly scoped editorial positioning change. It adds explicit inverse-filter, rough-target norm-growth and singularity references, retains the asymptotic phase qualification, and does not alter equations, theorems or empirical results. Its proposed main-text increment is six whitespace-separated units. This approval is an AI-assisted editorial cross-check, not a journal decision or worldwide-priority certificate.

Committee 1's exact rational controls were read at code and formula level. The affine-quotient precision, Green-kernel section, all-corner prior radius, raw-work bridge and direct bounded-input polytope enumeration are consistent. The maximum of the positive-semidefinite energy quadratic over the prior box is attained at a box vertex. Enumerating every vertex therefore gives a prior radius independently of the test driver, including after the nuisance quotient.

The registered finite experiment contains three operators, three exact rational drivers and two masks: 18 cases. Across the operators it checks 768 input-box corners, obtains 36 exact direct work intervals, and verifies all 18 filtered-interval and all 18 raw-bridge nesting relations. At the declared 5% threshold, the radius-only and radius-plus-bridge routes each pass 0/18; the direct bounded-input routes each pass 1/18. Those negative radius outcomes must be retained. They are not evidence of a physical operating calibration. The quotient-radius interface drops bounds in its affine nuisance directions as well as detailed box/operator structure, so this is a comparison of information retained by two interfaces, not a pure sphere-versus-box comparison with identical nuisance classes.

The separate script check_radius_independently.py imports no Committee 1 production code. It reconstructs the precision from direct SciPy spline-basis integration, obtains each conditional section by eliminating unobserved native coordinates in the quotient precision, and solves the matched endpoint problems with HiGHS rather than vertex enumeration. All 18 cases agree with the exact committee outputs. Maximum relative radius-squared error is 1.1241e-15, center error 1.5544e-15, relative halfwidth-squared error 3.5912e-15, and LP endpoint error 8.8818e-16. Minimum-energy cancellation causes an absolute/normalized discrepancy up to 1.0005e-11, without changing any result. These floating cross-checks supplement the committee's exact rational checks.

Final decision: the operational physical-radius gap remains OPEN. The new constructive derivation is mathematically usable under a declared finite-input and operator contract, but the exact small controls do not demonstrate useful radius-only 5% operation. The mathematical-priority issue is reduced to a documented, defensible scope of contribution and a bounded comparison with known results; it is not declared globally closed.

