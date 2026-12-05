# MyHR

[Website](https://ibrahimify.github.io/MyHR/) | [Web app](https://project-lw3ef.vercel.app/login) | [Windows download](https://github.com/ibrahimify/MyHR/releases/download/v1.0.2/MyHR-setup.exe)

Employee records, hierarchy, performance and progression for Windows and the web.

This branch contains the public landing page in `landing/`. It uses static HTML,
CSS and JavaScript, local fonts and free icons. GitHub Actions checks responsive
layouts and interactions, then deploys to GitHub Pages. Assets are versioned to
prevent stale browser caches from breaking the layout.

```powershell
python landing/tools/build.py
python -m http.server 4173 --directory dist
```

Preview: http://localhost:4173/landing/

Application code: `src/` (PySide6/SQLite), `frontend/` (Next.js), `backend/`
(FastAPI/PostgreSQL). Desktop and web databases are separate.

[Landing details](landing/README.md) | [Contributing](CONTRIBUTING.md) | [MIT License](LICENSE)
