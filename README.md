# MyHR - Policy-aware anomaly detection

TDK research on policy-aware anomaly detection for workforce progression records, with a desktop demonstration. The frozen synthetic evaluation supports human review only; it does not establish transfer to real employee data.

[Website](https://ibrahimify.github.io/MyHR/) | [Web app](https://project-lw3ef.vercel.app/login) | [Windows download](https://github.com/ibrahimify/MyHR/releases/download/v1.0.2/MyHR-setup.exe)

```powershell
python -m pip install -r requirements.txt -r requirements-research.txt
python main.py
```

Use an existing synthetic demonstration database. Seeding replaces local data; see the research guide before running it.

## Documentation

[Research guide](docs/RESEARCH.md) | [Results](docs/results/TDK_HOLDOUT_RESULTS.md) | [Documentation](docs/README.md) | [Licensing](docs/LICENSING_AND_IP.md)

## Branches

| Branch | Contents |
| --- | --- |
| [master](https://github.com/ibrahimify/MyHR/tree/master) | Preserved Project Lab submission |
| [thesis](https://github.com/ibrahimify/MyHR/tree/thesis) | Windows desktop application |
| [research](https://github.com/ibrahimify/MyHR/tree/research) | TDK research and desktop demonstration |
| [web](https://github.com/ibrahimify/MyHR/tree/web) | Next.js frontend and FastAPI backend |
| [feat/landing-page](https://github.com/ibrahimify/MyHR/tree/feat/landing-page) | Static website published with GitHub Pages |
