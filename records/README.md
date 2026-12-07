# Records

What the site and the demo are built from. Nothing here was produced after the hackathon; nothing is re-run.

| File | What it is | Where it comes from |
|---|---|---|
| `team-readme-2026-12-05.md` | The team's README with the held-out backtest tables and two run summaries | Verbatim copy of `README.md` at commit `60e4902` of [Udhayakumar-Velou/fenetre](https://github.com/Udhayakumar-Velou/fenetre) (5 Dec 2026, 15:54 +0100) |
| `runs-2026-12-05.json` | Two agent runs | Transcribed by hand on 7 Dec 2026 from the screenshots in `docs/screenshots/`; each run names its screenshots |

Limits: the backtest numbers are the ones the team reported on the day; the run that produced them was not saved as a
file, so they cannot be re-derived from this repository without the services. The hourly curves exist only as images.
`python -m website.build` reads the tables from these files; the pages add labels and layout only.
