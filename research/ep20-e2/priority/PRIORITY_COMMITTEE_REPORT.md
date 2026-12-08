# 56H2B — Committee 2: mathematical priority and defensible contribution

**Audit date:** 8 December 2026. **Baseline:** EP20. **Disposition:** strengthen the evidence and precise contribution statement; historical worldwide priority remains unestablished.

This is an AI-assisted technical workstream with a separate skeptical mathematical cross-review. It is not a report from an independently appointed human peer-review panel. The assessment is based on the recovered EP20 LaTeX, its S2–S3/S25 proofs, 39 logged web-search queries, targeted primary-text inspection and an additional source identified by the independent reviewer. No scientific baseline was edited by this committee.

## 1. What this work changes

The previous audit treated periodic spline theory largely through a publisher abstract. This audit reads the relevant statements in the original Dubeau–Savoie paper, connects the exact cubic inverse kernel to an explicit earlier signal-processing formula, adds the literature on growth of kernel-interpolant norms for rough targets, and compares the treatment of derivative jumps and position within a cell with a recent singularity-correction paper. The result is a more demanding comparison than a statement that the general tools are familiar.

The strongest defensible description is:

> The paper develops a quantitative fixed-polygon analysis that couples exact or convergent recorded work to the energy required by exact smooth-residual interpolation, including finite aligned grids, arbitrary sufficiently fine meshes and sharp asymptotic phase bounds after affine displacement nuisance removal.

This is a claim about a specified mathematical result. It is not a claim to the first demonstration that smoothing or interpolation can encounter singularities, that a kernel norm can increase, that cubic splines minimize bending energy, or that circulant matrices admit explicit inverses.

**Recommendation:** use the supplied two compact main-text replacements and three additional references. Their net increase is six whitespace-delimited units in the main prose/table, before the three bibliography entries. Put the detailed comparison matrix and search log in the research addendum. The original theorem statements, equations and empirical findings need no change from this priority work.

## 2. Evidence that materially affects originality

The exact source and retrieval level are in `PRIMARY_SOURCE_MATRIX.csv`; no abstract-only record is described as a full-text exclusion of prior art.

| Prior result inspected | Consequence for the manuscript |
|---|---|
| Dubeau–Savoie (1987), cubic example on printed p.51 and Theorems 7 and 11 | Periodic spline circulants and their inverse machinery are established. The finite formula needs positioning as a particular use of that machinery. [P03] |
| Aldroubi–Unser–Eden (1992), Table 1, and Unser–Aldroubi–Eden (1993), Eq. (2.5) | The specific pole `sqrt(3)-2` and explicit cubic inverse filter are prior formulas. The presence of this constant is not evidence of independent mathematical novelty. [P04–P05] |
| Karvonen et al. (2020), Eq. (3.4), Proposition 4.5 and Theorem 4.9 | Growth of the norm of a smooth-kernel interpolant to a rough target has substantive prior analysis. Its hypotheses do not automatically include every periodic piecewise-linear polygon, so neither direct equivalence nor complete disjointness is justified. [P07] |
| Amat et al. (2023), Eq. (24) and Theorem 2 | Derivative jumps and their location inside a cell already enter explicit spline analysis. The manuscript's distinction concerns its energy objective and complete fixed-polygon statement. [P06] |
| DeVore et al. (2019) and Foucart–Liao (2023) | Model-conditioned optimal recovery, projection geometry and exact-data center constructions are established foundations. [P01–P02] |

These findings narrow the novelty claim. They do not invalidate a correctly derived special result, nor do they establish that the exact collection of manuscript conclusions already occurs in one earlier publication.

## 3. Derivation audit: what follows quickly from known ingredients

This section is the committee's mathematical analysis of the EP20 formulas. It separates logical derivation from historical priority.

### 3.1 The aligned formula

Let `A_N=4I+T+T^T` for a periodic grid of spacing `1/N`. The standard cubic-spline energy identity used in S2 is

\[
E_N(v)=6N^3(\Delta^2v)^T A_N^{-1}(\Delta^2v).
\]

For a fixed polygon sampled by aligned linear subdivision, `Delta^2 v` vanishes except at its original corners. At a corner its value is the original slope jump divided by `N`. Therefore substitution gives

\[
E_N(v)=6N\,j^T\left(A_N^{-1}\right)_{\text{corner,corner}}j.
\]

The infinite-lattice inverse kernel is

\[
(A_\infty^{-1})_{ij}=\frac{\rho^{|i-j|}}{2\sqrt3},\qquad \rho=\sqrt3-2.
\]

Periodize this kernel, restrict it to every `m`-th node, and use the geometric-series Fourier multiplier. This yields the manuscript's finite circulant `C_m`. Replacing `j` by `j_f-bj_x` and minimizing over the single nuisance coefficient gives Theorem 2.

The chain is short and natural once the relevant variables are chosen. The useful result is an explicit finite-grid diagnostic for the fixed polygon. It should not be promoted to a new general inverse theorem or a new variational characterization of splines. A referee can reasonably regard it as a specialized derivation while still finding its application and exact expression useful.

### 3.2 The isolated-corner phase coefficient

An off-grid corner contributes its jump to two neighboring second differences with weights `1-theta` and `theta`. The normalized self-interaction in the classical inverse is the two-by-two quadratic form

\[
q(\theta)=
\begin{bmatrix}1-\theta&\theta\end{bmatrix}
\begin{bmatrix}1&\rho\\\rho&1\end{bmatrix}
\begin{bmatrix}1-\theta\\\theta\end{bmatrix}
=1-2(3-\sqrt3)\theta(1-\theta).
\]

Its maximum is one and its minimum is

\[
q_*=(\sqrt3-1)/2
\]

at `theta=1/2`. Computing this local coefficient is an elementary consequence of the classical inverse. The complete theorem additionally requires control of all other corner interactions, uniformity with respect to grid phase and the nuisance parameter, and attainment of the outer limits.

S3 supplies the needed uniform estimate. With `g=floor(N/L)`, `r_0=abs(rho)` and `D=diag(q(theta_k))`,

\[
\|G_N-D\|_2\le\eta_g,
\qquad \eta_g=\frac{2r_0^{g-1}}{1-r_0^g}.
\]

The bound is uniform over vectors before minimization. Because `D` is bounded below by `q_*I`, the quadratic forms can be compared before taking the minimum over `b`. This avoids an unjustified exchange of minimization and a nonuniform limit. That complete assembly is more specific than merely writing down the pole or the local phase coefficient.

The constants in Theorem 3 are **asymptotic outer bounds**. They do not imply a lower bound by `q_*` on every finite grid. The independent reviewer supplied an exact finite-grid counterexample to that stronger claim; the existing EP20 wording already has the correct scope. The theorem also does not assert a common limit for all changing phases and remainders.

### 3.3 The arbitrary-grid bound

The estimate

\[
E(S)\ge\frac{C}{4h_S},\qquad
C=\min_b\|j_f-bj_x\|_2^2,
\qquad h_S<1/(4L),
\]

uses disjoint neighborhoods around the fixed native corners. On either side of a corner, exact point constraints force the interpolant derivative to take the corresponding secant slope at some intermediate point. Cauchy–Schwarz controls the squared difference between these slopes by local second-derivative energy times an interval length. Summing and minimizing gives the bound.

The argument is elementary but the statement is useful: it does not require a lower separation bound or a bounded mesh ratio. This is a concrete difference from quasi-uniform-grid results. The `1/4` factor is a proved sufficient constant, not a claimed sharp constant. The obstruction concerns exact imposition of values of a fixed polygon. It is not a theorem that acquiring more actual physical measurements worsens the information available about a signal.

### 3.4 Work and nuisance terms

The native signed work annihilates a constant force and a force proportional to displacement. Its invariance under aligned linear subdivision is ordinary polygonal integration. The skipped-corner defect is a signed triangle area. The work-based energy bound and work ceiling in S3 then follow from ordinary or weighted Cauchy–Schwarz applied to the specialized mesh formulas.

Affine nuisance removal is important to the problem definition and to avoiding an incorrect coefficient, but its optimization is a scalar weighted least-squares minimization. It does not turn each classical ingredient into a distinct foundational theorem. The mathematical contribution is clearest when these pieces are presented as one quantitative decision analysis, followed by the recorded-data findings.

## 4. What is and is not established about priority

### Established by this review

1. Several central ingredients have explicit published antecedents, including the particular cubic pole and inverse filter.
2. Broad norm growth under smoothness mismatch is a prior theoretical subject, not an unoccupied topic.
3. The inspected primary statements do not establish a direct predecessor containing the same finite fixed-polygon quotient-energy formula, arbitrary-gap bound, sharp asymptotic phase envelope and work coupling as one result.
4. The difference between the manuscript and these sources can be stated in terms of assumptions, target and conclusion, without a world-first assertion.
5. The existing EP20 scope restrictions are substantively necessary and should remain.

### Not established

The review does not prove that no equivalent formula exists elsewhere, that a differently notated result could not imply this one, or that a journal will consider the incremental mathematical contribution sufficient. In particular, the scope is a two-engine primary-source search, not a complete MathSciNet/Zentralblatt/Crossref/full-text corpus review. Search-result absence is not evidence of a theorem's absence from an unread paper.

Two specific access gaps matter more than another broad round of keyword searches:

- **Lucas (1982), DOI 10.1137/0719076.** The publisher abstract and reference chain were inspected; the full article was not accessible in this workstream.
- **Dubeau–Savoie (1989), DOI 10.1137/0726027.** The abstract directly concerns shifted uniform interpolation nodes; the full article was not accessible. This source is especially relevant to a stronger historical claim about phase effects.

Zhang–Martin (1997) was also screened only through the publisher abstract. Its subject is a jump in the function itself rather than the continuous polygon's slope jumps. This is a distinction in the stated problem, not a full-text novelty clearance.

The appropriate status is **documented and narrowed contribution; historical-priority hold remains for any unqualified first-ever claim**. The paper can present proved results without claiming universal historical precedence. Its contribution should be judged on the result's specificity, significance and engineering use, with the nearest antecedents explicitly credited.


## Editorial integration

The separate private editorial source adds three nearest-result references and a compact contribution statement. No theorem, equation or empirical result is replaced. These public files contain the technical comparison and search record; manuscript replacement anchors are not distributed.

## Primary links

[P01] https://people.tamu.edu/~gpetrova/167_preprint.pdf  
[P02] https://foucart.github.io/publi/ORHilbert_Reg2.pdf  
[P03] https://doi.org/10.1017/S0004972700026290  
[P04] https://bigwww.epfl.ch/publications/aldroubi9201.pdf  
[P05] https://bigwww.epfl.ch/publications/unser9302.pdf  
[P06] https://link.springer.com/article/10.1007/s10915-023-02191-9  
[P07] https://tskarvone.github.io/pdf/JUQ-2020.pdf  
[P08] https://www.colorado.edu/amath/sites/default/files/attached-files/ffgibbs.pdf  
[P09] https://arxiv.org/html/2512.07262v1  
[P10] https://epubs.siam.org/doi/abs/10.1137/0719076  
[P11] https://epubs.siam.org/doi/10.1137/0726027  
[P12] https://www.sciencedirect.com/science/article/pii/S0377042797001994
