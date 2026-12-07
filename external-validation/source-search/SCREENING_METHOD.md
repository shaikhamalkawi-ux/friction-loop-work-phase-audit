# 56H2B — What new public experimental data can establish

Date: 7 December 2026. Read-only methodological review; frozen EP20 is unchanged.

## القرار العملي

يمكن استخدام بيانات مختبرية منشورة لم تُحلّل سابقًا في المشروع لإضافة **اختبار خارجي على قياسات حقيقية**. هذا مخرج علمي مفيد، لكنه لا يُسمّى تجربة جديدة نفّذناها، ولا يثبت تلقائيًا حدًا فيزيائيًا مستقلًا لمعامل الانحناء. الأفضل أولًا اختبار الإجراءات الحالية على المصدر الجديد دون تعديل أنصاف الأقطار أو اختيار الحالات بحسب نجاح الشهادات.

بيانات القوة والإزاحة للصلب المرشحة من UCSD توسّع اختبار الهدف العددي إلى هسترة ميكانيكية في مادة وجهاز مختلفين. لا ينبغي تقديمها بوصفها تحققًا خاصًا بالاحتكاك أو إثباتًا لنموذج Jenkins/Iwan. بيانات النسيج المحبوك مرشح آخر لاختبار سجل ميكانيكي منشور، مع بقاء متطلبات المعايرة منفصلة.

## 1. Decision by evidence type

| Evidence obtained | Can establish | Cannot establish on its own |
|---|---|---|
| Previously unused public force/displacement measurements, with source identities and an outcome-independent evaluation protocol | External retrospective evaluation of the fixed numerical target; performance/failures on another measured programme; broader empirical applicability | A new experiment conducted by this project; instrument traceability; physical dissipation accuracy; deterministic validity on every future record |
| Device metadata, calibration certificate, transfer-function characterization | The specific documented quantities, conditions, uncertainties and model inputs; potentially some prerequisites for a derived envelope | A curvature radius merely because a sensor was calibrated; a hard error box from a standard uncertainty or 95% coverage interval; a force-input energy bound from load-cell capacity alone |
| An empirical radius trained on separate complete records and then frozen | Honest out-of-sample membership and certificate-performance evidence; a statistical coverage statement only under its declared assumptions | A distribution-free deterministic bound for all unseen records; independence created by splitting masks or cycles from one specimen |
| Complete native record available at issuance | Exact work and direct verification of a reduced access copy against that record | Sparse-only guarantees or unseen physical-waveform guarantees |

The VIM defines calibration through relations between reference quantity values, indications and their uncertainties; it is not synonymous with fitting a model envelope. GUM-6 distinguishes checking implementation from establishing adequacy of a measurement model for its intended use. [VIM, 2.39](https://www.bipm.org/documents/20126/2071204/JCGM_200_2012.pdf); [GUM-6, clauses 12–13](https://www.bipm.org/documents/20126/2071204/JCGM_GUM_6_2020.pdf).

## 2. Why finitely many measurements do not supply an unrestricted deterministic radius

There are two distinct targets.

**Unobserved native coordinates.** The manuscript's finite-record minimum energy has the positive-semidefinite quadratic form `J_x(f)=fᵀAf`. If a non-seed coordinate has `A_jj>0`, then

`J_x(f+t e_j)=J_x(f)+2t(Af)_j+t²A_jj`.

The seed and known displacement stay unchanged while this energy grows without bound. A finite rule based only on that seed cannot cover every unrestricted completion. This is already the manuscript's S13 argument, not an additional simulation.

**The continuous physical force between sampled times.** Even a complete finite set of point measurements cannot by itself bound continuous second-derivative energy. A smooth bump supported between sampled times leaves all samples unchanged. Shrinking its support while retaining fixed amplitude makes its squared second-derivative norm arbitrarily large. Thus finite native interpolation energy and physical continuous-path curvature are different quantities.

Likewise, a finite collection of independent calibration records does not bound every unseen record without an additional restriction. A population with a small probability of an arbitrarily large curvature score can produce exactly the observed benign calibration sample. Independence does not remove that unobserved-tail possibility.

There are valid exceptions, but the extra information must be explicit:

- A proved constitutive or acquisition model with externally justified parameter and mismatch bounds can imply a deterministic finite-record radius.
- A genuine hard bound on every stored force value, at fixed finite native count, also gives a deterministic but usually conservative finite-record radius. For example, a bound `|f_j-a|≤M` and the inherited spline spectral inequality imply `J_x(f)≤48 L⁴ M²`. This follows from the declared amplitude support, not from a finite observed maximum. An instrument's nominal measurement range is not automatically such a hard support bound for latent physical force.
- Enumerating a fully known finite population can bound that finite population; it says nothing about unobserved future populations.

If a hard coordinate range is the useful independent information, also compare a direct coordinate-box work bound. Compressing richer information into one Sobolev radius may add conservatism, as R78/R79 already demonstrate.

## 3. R78 and R79 cannot be imported by resemblance

### R78: constitutive envelope

The sharp hull requires the specified stabilized positive parallel Jenkins/Iwan class, a separately justified total stiffness cap `K`, the appropriate native path conditions, and bounded mismatch if measurements depart from the exact class. The two-stroke hull is narrower than the broad slope-centered bound. An elastic modulus or nominal stiffness alone does not prove cyclic constitutive membership. Fitting a slider mixture to the same validation force record cannot supply independent membership evidence for that record.

R78 denotes the project’s separate conditional constitutive-envelope extension, not an adopted physical calibration. A steel cyclic-plasticity dataset should not be declared a member solely because its force/displacement plot is hysteretic. The candidate's model and apparatus must satisfy the actual hypotheses.

### R79: acquisition envelope

The inherited formula requires a known two-cascade first-order cyclic filter family, an independent input RMS cap, periodic steady-state treatment, and the separately admitted affine-displacement decomposition. It bounds a finite filtered stored target. A cutoff-frequency label without filter order, implementation, initial-state handling and input cap does not meet these conditions. Applying a chosen digital filter ourselves creates a specified filtered numerical target; it does not calibrate the original apparatus or establish the unfiltered physical force.

R79 denotes the project’s separate conditional acquisition-envelope extension, not an adopted physical calibration. Both routes remain legitimate conditional mathematics. Public metadata can close individual prerequisites only when its actual contents support them.

## 4. Screening rules for public external records

The accompanying checklist records the evidence gates. The minimum recorded-target gate requires a primary archive/version, raw-member and canonical-array hashes, paired ordered force/displacement samples, documented units/channel meanings, and an explicit native-index/closure convention. Instrument uncertainty is not required merely to test a stored numerical polygon; it is required for a physical uncertainty claim.

The present source registry already contains Imperial and PoliTO round-robin records, EUCENTRE felt, Hannover, ARTS and the rubber–metal bushing data. New windows or another representation from those sources do not make a previously unused experimental programme. Check author, rig, acquisition session, source members and specimens, not only DOI strings.

For the UCSD candidate [Zenodo 22087404](https://zenodo.org/records/22087404), use the force/displacement branch if its downloaded data meet the gates. Stress/strain coupons have a different target and should be excluded from that primary branch unless an independently documented conversion is deliberately specified. If analyzed separately, label their target as stress/strain work density rather than silently treating them as force/displacement loops. The knitted-fabric source [Zenodo 17075127](https://zenodo.org/records/17075127) describes force/position measurements associated with its published experiments; its actual channel and cycle structure must still be screened.

Selection must not depend on computed curvature, certificate success, codec savings, smoothness or a desired sign. Retain failed source admission, unsupported records, zero-target cases and numerical holds in an explicit disposition ledger. Retain source limitations such as provider processing, missing synchronization or absent calibration.

## 5. Recommended first study: fixed-method external evaluation

Use the whole metadata-admissible new programme as an external test of the frozen methods. No within-dataset random split is necessary when no parameters are fitted to this dataset.

Before computing scientific outcomes, lock the exact member IDs, provider cycle/ramp selection, index slicing, channel order, units, phase, closing edge, software versions, tolerances and output schema. Provider-defined complete cycles or loading-ramp labels are preferable to choosing attractive loops by eye. Do not choose a closing point to minimize energy or maximize certificate success. If closure is imposed by a chord, disclose it and report its work contribution; do not equate that quantity with measured dissipation.

For the primary full-record route, keep the original compact/extended tolerances, exact verification, exact work metadata and matched-size fallback. Use the actual native rows. If a record exceeds the implementation's fixed resource domain, record the hold rather than silently resampling it or changing its target. This is the most direct external test because it needs no curvature calibration.

For a sparse-transfer diagnostic, retain the existing radius rule and declared budgets/masks without retuning on new full forces. Keep model admission separate from conditional precision and measured error. Complete native forces are evaluation truth only. If all tested transfers fail, that is an informative external result. An oracle radius computed from the complete evaluation record may be shown separately as a diagnostic, never as the operational calibration.

Report at specimen/recording/batch level as well as by loop. Cycles, masks and repeated windows are dependent. A genuinely new data source helps externality but does not by itself create an i.i.d. sample or validate transfer to all friction rigs. Hashing a protocol before computation establishes a local analysis freeze, not preregistration before the original data were acquired.

## 6. Optional later empirical calibration, as a separate research branch

If an empirical envelope is developed, use three roles: development to choose its form, calibration to set its numerical threshold, and an untouched final test. Assign entire specimens and, where relevant, entire acquisition batches/material lots/rigs to one role. Never divide windows, masks, cycles or Raw/Processed views of one unit across roles. If the available groups cannot support these roles credibly, retain an exploratory descriptive label rather than claiming independent calibration.

A possible score is the largest `sqrt(J_F)/s(x,seed)` over a prespecified set of cases within each independent group. The positive scale function, case set and handling of zero scales must be fixed on development data. Score the calibration groups once and freeze the threshold. No test force may affect it. A zero scale with positive required energy has infinite score, not an exclusion.

Under exchangeability of complete calibration and future groups, a conformal order statistic can provide a **marginal probabilistic membership** guarantee. With `n` calibration scores, use order `ceil((n+1)(1-alpha))`; if that rank exceeds `n`, the threshold is infinite. A finite 95% rule therefore requires at least 19 calibration units in this elementary construction. That is not a 95%-confidence statement that 95% of every future population is covered, and is not a guarantee for each accepted case. Standard conformal coverage depends on exchangeability and averages over calibration and future draws. [Angelopoulos and Bates, author manuscript](https://arxiv.org/pdf/2107.07511).

The programme/material differences in the current public candidates make exchangeability a substantive assumption, not a consequence of random splitting. In the current task I recommend the fixed-method external evaluation first; do not introduce probabilistic guarantees merely to relabel the missing deterministic physical radius.

## Final disposition

An admitted unused public dataset can materially strengthen the external empirical evidence. A useful report may legitimately say: “evaluated on an additional independently acquired public measurement programme.” It should continue to say that the project did not acquire new laboratory measurements. The independent physical-radius gap closes only if documented model/parameter/error evidence actually supports a stated envelope, or if the claim is deliberately changed to a statistically calibrated guarantee with its assumptions and a separate validation study. EP20 remains frozen throughout this exploratory search and evaluation.
