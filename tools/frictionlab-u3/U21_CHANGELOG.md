# U2.1 — replay packaging fix only

The exact U2 archive was recovered and verified. Its standalone `test_easy.py --ucsd <E1 outer ZIP>` failed at `provider-source/archive.zip` because the original E1 has a nested UCSD package. The new shared loader accepts only the registered outer or inner SHA-256, verifies ZIP integrity and the original provider archive digest, and is used by both regression scripts. README updated.

Executed: 26/26 engine checks including both historical records; 66/66 browser/API checks using the real Chromium DOM plus the explicit transport adapter to the HTTP server; five independently reverified result archives. Browser scenario and QA JSONs are byte-identical to U2. The two package forms agree and a modified package is refused. Production app, wrapper, backend, HTML, JS, CSS and training CSV are unchanged. No new human or physical experiment and no live-network browser/CSP verification. No third-party raw measurements in this package.
