# MyHR public landing page

An isolated static site for GitHub Pages. It does not import, replace or change
the Next.js application, API or Windows desktop application. Runtime dependencies:
none. All fonts, screenshots and scripts are local. No paid components, premium
animation libraries, commercial assets requiring payment, subscription services,
tracking scripts or external font requests are permitted.

## Build and preview

```powershell
python landing/tools/build.py
python -m http.server 4173 --directory dist
```

Open `http://localhost:4173/landing/`. Relative asset paths work under `/MyHR/`
on project Pages and under a custom domain. The build stages an explicit public
allowlist; environment files, databases and application sources are excluded.

`.github/workflows/landing-pages.yml` validates and publishes pushes to
`feat/landing-page`; pull requests build without deploying. Pages must use
GitHub Actions as its publishing source. The repository's default application
branch and its deployment remain unchanged.

## Visual provenance

Primary reference: [Figma Desktop](https://www.figma.com/design/tn6KKONIkYl9F1MNo4LGEV/Untitled?node-id=1-29),
Tablet `1:185`, Mobile `1:341`. All three design contexts and screenshots were
retrieved. The Desktop motion context returned an empty animated-node inventory.
Headings use Crimson Text; body/navigation use DM Sans; captions use Roboto Mono.
The original 1280px composition uses 40px gutters, a 1200px content width, 160px
display type, 60px section headings, 20px column gaps, 30px image corners and
80–120px section padding. Mobile uses 16px gutters and a stacked composition.

Intentional adaptations: MyHR palette and wordmark; actual app screenshots;
download/web calls to action; verified capabilities instead of placeholder claims;
edition architecture instead of fictional competitor comparison; documentation
instead of testimonials; the requested developer/contact links. No customer logos,
testimonials, numerical product claims or invented endorsements are retained.
Screenshots are application content, not rasterized website sections.

Screenshot sources from existing completed public demo work:

- `dashboard.png`, `hierarchy.png`: the English 1920x1080 dark dashboard and light
  hierarchy in `.scratch/parity-2026-12-04/web-populated/` in the existing web worktree.
- `performance.png`: `.scratch/parity-2026-12-04/web-populated/en-dark-1920x1080-performance-full.png`.
  This is the owner-authorized Peter Ahmed work-data capture with private/contact
  and source credential fields excluded, as documented by the existing audit.

The screenshots show real application states; their numbers are not marketing
statistics. The reference's landscape photography, customer marks, testimonial
and device imagery are replaced as requested. Font files come from Google Fonts'
`ofl/crimsontext`, `ofl/dmsans` and `ofl/robotomono` directories; each bundled
OFL license accompanies its font. CSS motion uses transforms/opacity with a
`prefers-reduced-motion` fallback; content remains visible with JavaScript off.

## Architecture evidence

The diagram summarizes existing implementations, not proposed infrastructure:

- `main.py`, `src/ui/main_window.py`, `src/database/connection.py`: Qt desktop
  and local SQLAlchemy/SQLite; `packaging/windows_launcher.py`: installed data path.
- `frontend/src/lib/api.ts`: browser-to-FastAPI requests with bearer token.
- `frontend/src/lib/supabase.ts`: browser Supabase sign-in/session.
- `backend/app/context.py` and authentication dependencies: verified identity,
  organization/role lookup and authorized sessions.
- `backend/app/db.py`: SQLAlchemy sessions and transaction-scoped PostgreSQL RLS.
- `backend/app/routers/progression.py`: shared `src.services` progression services.
- `docs/WEB_PREVIEW_DEPLOYMENT.md`: Vercel frontend, Render API and Supabase hosting.

No desktop/web synchronization is implied. Local SQLite maintenance is not a
hosted web capability. The landing site never contacts these services itself;
the web button opens the existing authorized-login page.

## Browser checks and release verification

Run `node landing/tools/verify.cjs` with the existing frontend Playwright installed
and the local preview server running. For another installation, set
`PLAYWRIGHT_MODULE` to the absolute path of its `playwright` module. `LANDING_URL`
can target the deployed page. Results and screenshots go to ignored
`.scratch/landing-review/`.

Local verification on December 5, 2026 passed at 320, 375, 768, 1280 and 1920px:
no document overflow, failed requests, browser errors, missing images or font
failures; mobile menu open/link/Escape behavior, reduced motion and content
with JavaScript disabled also passed. Desktop and mobile renders were visually
compared to the Figma screenshots. The headline was shortened to restore the
single-line desktop composition and 160px type; populated captures replaced
the initially selected empty application states.

The four 24px feature SVG icons are downloaded from the reference design and
retain their original dimensions and four-column slots. The website is live
HTML/CSS; reference screenshots are never shipped as website sections.

The existing thesis suite was independently rerun: 50 tests passed. Local
Windows installer SHA-256 matches the v1.0.2 GitHub asset digest:
`fdffeed8f81885db78f4e8b901c6edfdabe92227689829e8ef9ed9404d32e899`.
Its signature status is `NotSigned`. This does not establish a fresh clean-VM
installation or repeat 1.0.2 uninstall preservation; the existing desktop
release documentation retains those limitations. No installed data was changed.
