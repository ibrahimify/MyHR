# Web engineering records

- [Acceptance matrix](../WEB_PARITY_ACCEPTANCE_2026-12-03.md)
- [Release record](../WEB_RELEASE_READINESS_2026-12-04.md)
- [Visual review](../WEB_POPULATED_VISUAL_REVIEW_2026-12-04.md)
- [Control audit](../THESIS_WEB_CONTROL_AUDIT_2026-12-04.md)
- [Service review](../WEB_DOCUMENTATION_REVIEW_2026-12-05.md)
- [Recording provenance and checksums](../media/web/myhr-web-demo.provenance.json)

Administrator and HR workflows have recorded acceptance evidence. Registration,
email delivery, platform-operator access and production availability require
separate verification. See the release record for tested scope and limits.

## Verification

See the [documentation and public-service review](../WEB_DOCUMENTATION_REVIEW_2026-12-05.md)
for the latest availability checks and their limits.

The [CI workflow](../../.github/workflows/web-ci.yml) defines required checks.
In an activated Python environment:

```powershell
# Repository root
python -m pip install -r requirements.txt -r requirements-research.txt -r backend/requirements.txt
python -m pytest tests -q
python scripts/export_web_desktop_messages.py --check

Set-Location backend
python -m pytest -q

Set-Location ../frontend
npm ci
npm audit --omit=dev
node --test scripts/verify-preview.test.mjs
npm run lint
npm run build
npm run test:e2e
npx playwright test --config playwright.welcome-auth.config.ts
```

Install Chromium with `npx playwright install chromium` before the first browser
run. Browser tests start their own frontend/API and disposable database. On
headless Linux, set `QT_QPA_PLATFORM=offscreen` for Qt tests. Installing research
dependencies for shared tests does not authorize research experiments.
Local checks alone are not hosted acceptance.

