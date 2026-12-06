# EP11 companion — interactive numerical certification and archive demonstration

**Paper under author review:** *Mathematical Certification of Friction-Loop Work and Shape: Optimal Recovery and Mesh-Induced Curvature Growth*.

[Open the public interactive notebook in Google Colab](https://colab.research.google.com/github/shaikhamalkawi-ux/friction-loop-work-phase-audit/blob/main/ep11-demo/friction_demo.ipynb). Choose **Runtime → Run all**. Sign-in may be needed to execute; viewing and source are public. The notebook is self-contained, with optional CSV input (3–64 native rows), and no private Drive or credentials.

A standalone browser application is available as [`docs/index.html`](../docs/index.html): download the raw file and open locally in a modern browser; it has no external JavaScript dependency or network calls. GitHub Pages deployment is a separate repository setting; do not treat a prospective Pages URL as live before activation. The application allows adjusting the retained force budget, offset, retrospective radius multiplier and tolerance, and illustrates aligned mesh refinement. Decision comparisons are exact rational; displayed square roots are rounded. The default synthetic case uses 8/12 readings, 5% tolerance, full-reference radius and yields HOLD (5.3524705444% conditional bound). The native recorded synthetic work is 22. This is a new pedagogical example, not one of the paper's recorded experiments.

## Reproduce the examples

- `python friction_demo.py` checks 108 sampling masks, eight refinement factors, affine displacement invariance, radius monotonicity and native curvature energy. It uses the Python standard library.
- `browser_data.json` contains the exact-rational precomputed synthetic sections and mesh energies used by the browser app; `build_browser_data.py` regenerates it.
- [`archive-tool/`](archive-tool/) includes the unchanged S20 archive implementation, pinned environment, synthetic issue/verify/compare/decoder demo and 62 conformance controls. The archive-tool is the complete-record route, not the sparse-force certification route.
- [`SOURCES.md`](SOURCES.md) links official source datasets; no third-party raw files are redistributed.

## Scope and rights

The demonstration uses a known complete synthetic reference to illustrate the radius trade-off; an independently justified radius is required for real sparse inputs. This public subset does not reproduce the paper's full 18,550-case empirical audit or establish physical dissipation, instrument calibration, prospective acquisition savings, or new independent external validation. Original measurement files and private author/reviewer materials remain excluded. The existing legacy public release remains intact; it is not the full EP11 reproducibility archive. Public accessibility does not establish a blanket reuse licence or a permanent DOI.
