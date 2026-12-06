# Local browser QA

Chromium was run headless using Playwright's `set_content` with the exact generated HTML bytes (local file navigation is blocked by environment policy). Desktop viewport 1440×1000 and mobile viewport 390×844.

Passed: default example and all three presets/reset; JSON exact values; 108-row sensitivity CSV; local CSV example and assumption acknowledgement; exact engine parity between guided and custom input; negative radius and insufficient observations rejected; result invalidation on input change; local file upload and complete-record direct work; eight evidence rows; mobile guided and custom view without horizontal page overflow; no page errors or external network requests during tested interactions. Desktop/mobile screenshots inspected. PDF export invokes standard browser print; physical printing and all browser families are not independently tested. Hosted deployment is a separate verification step.
