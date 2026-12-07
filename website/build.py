"""Build the project site into website/_site from the repository's own records. No model, no network.

    python -m website.build              # write website/_site
    python -m website.build --out DIR    # write somewhere else

Every number on the site is read from a file under records/ (see records/README.md); the pages add labels and layout
only. The demo replays two recorded runs of 5 Dec 2026; nothing in it is live.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import shutil
from pathlib import Path
from typing import Any, Dict, List

from website import pages

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "website" / "_site"
RECORDS = ROOT / "records"
TEAM_README = RECORDS / "team-readme-2026-12-05.md"
RUNS = RECORDS / "runs-2026-12-05.json"
SCREENSHOTS = ROOT / "docs" / "screenshots"
STATIC = ROOT / "website" / "static"
MARKER = ".fenetre-site"  # written by every build: only a directory holding it is ever deleted

FORECAST_COLS = ("mean_pinball", "pinball_q10", "pinball_q50", "pinball_q90", "mae_mw", "coverage_pct")
DECISION_COLS = ("mean_realized_peak_mw", "regret_vs_oracle_mw", "tightest_decile_mwh")


def _name(cell: str) -> str:
    """A table's first cell as plain text: emphasis marks, code ticks and the italic remark dropped."""
    cell = re.sub(r"\*\(.*?\)\*", "", cell)
    return re.sub(r"[*`]", "", cell).replace("−", "-").strip()


def _number(cell: str) -> float:
    """The first number of a cell such as '**176.5** *(+45.3% vs Cal-8w)*' or '2,771.7'."""
    m = re.search(r"-?\d[\d,]*(?:\.\d+)?", cell.replace("**", ""))
    if not m:
        raise ValueError(f"no number in table cell {cell!r}")
    return float(m.group(0).replace(",", ""))


def table_after(md: str, heading: str, cols: tuple) -> List[Dict[str, Any]]:
    """The rows of the first Markdown table after the heading that starts with `heading`."""
    start = md.index(heading)
    rows = []
    for line in md[start:].splitlines()[1:]:
        if not line.startswith("|"):
            if rows:
                break
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if set(cells[0]) <= set("-: ") or len(cells) != len(cols) + 1 or not re.search(r"\d", cells[1]):
            continue  # the header and the rule under it
        rows.append({"name": _name(cells[0]), **{k: _number(c) for k, c in zip(cols, cells[1:])}})
    if not rows:
        raise ValueError(f"no table rows under {heading!r}")
    return rows


def _one(rows: List[Dict[str, Any]], starts: str) -> Dict[str, Any]:
    hits = [r for r in rows if r["name"].startswith(starts)]
    if len(hits) != 1:
        raise ValueError(f"expected one row starting with {starts!r}, found {len(hits)}")
    return hits[0]


def load() -> Dict[str, Any]:
    """Everything the pages show, read from records/. Raises if the tables and their own headline claims disagree."""
    md = TEAM_README.read_text(encoding="utf-8")
    forecast = table_after(md, "### Forecast Skill", FORECAST_COLS)
    decision = table_after(md, "### 6-Policy Decision Replay", DECISION_COLS)
    ts, cal8 = _one(forecast, "Timestral-209M"), _one(forecast, "Calendar 8-Week")
    ours, habit = _one(decision, "Timestral-209M q90"), _one(decision, "Calendar 8-Week")
    gain = round((1 - ts["mean_pinball"] / cal8["mean_pinball"]) * 100, 1)
    saved = round(habit["regret_vs_oracle_mw"] - ours["regret_vs_oracle_mw"], 1)
    # The README states both figures next to the tables: the site must not show a number the record contradicts.
    for claim in (f"+{gain}% vs Cal-8w", f"−{saved} MW vs Cal-8w"):
        if claim not in md:
            raise ValueError(f"the record does not state {claim!r}; tables and text disagree")
    m = re.search(r"`(\d+)` rolling origins across `(\S+) → (\S+)`, `(\d+) h` horizon, `(\d+) h` / `(\d+) MW` job", md)
    if not m:
        raise ValueError("the record's protocol line was not found")
    protocol = {"origins": int(m[1]), "first_origin": m[2], "last_origin": m[3], "horizon_h": int(m[4]),
                "job_h": int(m[5]), "job_mw": int(m[6])}
    return {"forecast": forecast, "decision": decision, "protocol": protocol,
            "headline": {"pinball_gain_pct": gain, "regret_saved_mw": saved, "coverage_pct": ts["coverage_pct"],
                         "cal8_coverage_pct": cal8["coverage_pct"]},
            "runs": json.loads(RUNS.read_text(encoding="utf-8"))["runs"],
            "sources": {"backtest": "records/team-readme-2026-12-05.md", "runs": "records/runs-2026-12-05.json"}}


def build(out: Path = OUT) -> List[str]:
    data = load()
    if out.exists():
        if not (out / MARKER).is_file():
            raise SystemExit(f"{out} exists and was not written by this build; refusing to delete it")
        shutil.rmtree(out)
    out.mkdir(parents=True)
    (out / MARKER).write_text("written by python -m website.build\n", encoding="utf-8")
    (out / ".nojekyll").write_text("", encoding="utf-8")
    shutil.copytree(STATIC, out / "static")
    shutil.copytree(SCREENSHOTS, out / "screenshots")
    written = []
    for name, title, body in pages.all_pages(data):
        blob = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
        (out / name).write_text(pages.shell(name, title, body, blob), encoding="utf-8")
        written.append(name)
    return written


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--out", type=Path, default=OUT)
    a = p.parse_args()
    names = build(a.out)
    print(f"wrote {len(names)} pages to {a.out}: {', '.join(html.escape(n) for n in names)}")


if __name__ == "__main__":
    main()
