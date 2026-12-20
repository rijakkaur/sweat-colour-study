"""Stage 5: build the self-contained interactive page.

Run from the study folder after stage 3:
    python scripts/stage5_page.py

Writes index.html. All colours and delta-E values are computed here from the
DyeDactic spectra every time the script runs. The page uses no network files.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (
    DATA_NAMES,
    DISPLAY_NAMES,
    OUTPUTS,
    ROOT,
    SWEAT_HIGH,
    SWEAT_LOW,
    absorbance_to_colour,
    ciede2000,
    read_ph_data,
    round_list,
    spectrum_at,
)

PAGE_PATH = ROOT / "index.html"
PH_GRID = [round(1.0 + 0.1 * index, 1) for index in range(121)]

DYE_NOTES = {
    "Quinalizarin": (
        "Large shift in the sweat window. The paper warns that the acidic form "
        "has low solubility and scatters light."
    ),
    "Alpha-hydroxyorcein": (
        "One component used to model orcein. Orcein is a variable mixture, so "
        "treat this as a proxy, not as whole orcein."
    ),
    "Emodin": (
        "Shift from orange toward red. The paper reports fast oxidation-driven "
        "fading of dilute emodin at high pH."
    ),
    "Biliverdin": (
        "Small colour change across the whole measured range. The paper "
        "describes a flexible molecule with green shades."
    ),
}

SOURCES = [
    (
        "DyeDactic data and code (Colorifix)",
        "https://github.com/Colorifix/DyeDactic (AGPL-3.0)",
    ),
    (
        "Karlov et al., Communications Chemistry (2026)",
        "https://doi.org/10.1038/s42004-025-01881-9",
    ),
    (
        "Sweat pH 4.5-6.5 range (Polymers 2021, 13(6), 894)",
        "https://doi.org/10.3390/polym13060894",
    ),
]


def build_payload() -> dict[str, object]:
    wavelengths, spectra = read_ph_data()
    sweat_path = OUTPUTS / "sweat_window.json"
    if not sweat_path.exists():
        raise SystemExit(
            "outputs/sweat_window.json is missing. Run scripts/stage3_sweat.py first."
        )
    sweat = json.loads(sweat_path.read_text(encoding="utf-8"))
    window_by_compound = {row["compound"]: row for row in sweat["rows"]}

    dyes = []
    for compound in DATA_NAMES:
        low_spec, _ = spectrum_at(spectra[compound], SWEAT_LOW)
        high_spec, _ = spectrum_at(spectra[compound], SWEAT_HIGH)
        low_colour = absorbance_to_colour(wavelengths, low_spec)
        high_colour = absorbance_to_colour(wavelengths, high_spec)

        points = []
        for ph in PH_GRID:
            spectrum, meta = spectrum_at(spectra[compound], ph)
            colour = absorbance_to_colour(wavelengths, spectrum)
            points.append(
                {
                    "pH": ph,
                    "hex": colour["hex"],
                    "lab": round_list(colour["lab"], 2),
                    "status": meta["status"],
                    "lower": meta.get("lower_ph"),
                    "upper": meta.get("upper_ph"),
                    "weight_upper": round(float(meta.get("weight_upper", 0.0)), 3),
                    "edge": meta.get("edge_ph"),
                    "de_low": round(ciede2000(colour["lab"], low_colour["lab"]), 2),
                    "de_high": round(ciede2000(colour["lab"], high_colour["lab"]), 2),
                }
            )
        window = window_by_compound[compound]
        dyes.append(
            {
                "compound": compound,
                "name": DISPLAY_NAMES[compound],
                "note": DYE_NOTES[compound],
                "hex_low": low_colour["hex"],
                "hex_high": high_colour["hex"],
                "window_delta_e00": round(float(window["delta_e00"]), 2),
                "window_delta_e76": round(float(window["delta_e76"]), 2),
                "bracket_min": round(float(window["bracket_min"]), 2),
                "bracket_max": round(float(window["bracket_max"]), 2),
                "points": points,
            }
        )

    ranking = []
    for row in sweat["rows"]:
        ranking.append(
            {
                "rank": row["rank"],
                "name": DISPLAY_NAMES[row["compound"]],
                "compound": row["compound"],
                "hex_low": row["hex_low"],
                "hex_high": row["hex_high"],
                "delta_e00": round(float(row["delta_e00"]), 2),
                "bracket_min": round(float(row["bracket_min"]), 2),
                "bracket_max": round(float(row["bracket_max"]), 2),
            }
        )

    # Show dyes in ranking order so the default view is the top-ranked dye.
    rank_order = [row["compound"] for row in ranking]
    dyes.sort(key=lambda dye: rank_order.index(dye["compound"]))

    overlapping = []
    for first in ranking:
        for second in ranking:
            if first["rank"] >= second["rank"]:
                continue
            if (
                first["bracket_min"] <= second["bracket_max"]
                and second["bracket_min"] <= first["bracket_max"]
            ):
                overlapping.append((first["name"], second["name"]))
    overlap_note = (
        "The measured-neighbour brackets overlap for these pairs: "
        + ", ".join(f"{a} and {b}" for a, b in overlapping)
        + ". Their order is not secure."
        if overlapping
        else "The measured-neighbour brackets do not overlap."
    )

    return {
        "window": {"low": SWEAT_LOW, "high": SWEAT_HIGH},
        "ph_min": PH_GRID[0],
        "ph_max": PH_GRID[-1],
        "measured_ph": sorted(int(value) for value in spectra[DATA_NAMES[0]]),
        "dyes": dyes,
        "ranking": ranking,
        "overlap_note": overlap_note,
        "sources": [{"label": label, "url": url} for label, url in SOURCES],
    }


TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Sweat tells the colour</title>
<style>
  :root {
    --cream: #f5efe0;
    --paper: #fffdf7;
    --ink: #14302a;
    --muted: #5b6b64;
    --line: #dcd4bf;
    --accent: #1f6f54;
    --accent-soft: rgba(31, 111, 84, 0.14);
    --gold: #a86b16;
    --shadow: 0 18px 40px -28px rgba(20, 48, 42, 0.55);
  }
  * { box-sizing: border-box; }
  html { scroll-behavior: smooth; }
  body {
    margin: 0;
    background: var(--cream);
    color: var(--ink);
    font-family: "Segoe UI", "Helvetica Neue", Arial, sans-serif;
    font-size: 16px;
    line-height: 1.55;
  }
  .wrap { max-width: 1080px; margin: 0 auto; padding: 0 24px; }
  header.hero { padding: 56px 0 28px; }
  .eyebrow {
    text-transform: uppercase;
    letter-spacing: 0.16em;
    font-size: 12px;
    font-weight: 700;
    color: var(--accent);
    margin: 0 0 18px;
  }
  h1 {
    font-family: Georgia, "Times New Roman", serif;
    font-size: clamp(3rem, 9.5vw, 6.6rem);
    line-height: 0.95;
    letter-spacing: -0.02em;
    font-weight: 700;
    margin: 0 0 22px;
    color: var(--ink);
  }
  .lede { max-width: 62ch; font-size: 1.08rem; color: #33473f; margin: 0 0 22px; }
  .byline {
    display: flex; flex-wrap: wrap; gap: 8px 18px; align-items: center;
    font-size: 0.9rem; color: var(--muted);
    border-top: 1px solid var(--line); padding-top: 16px;
  }
  .byline strong { color: var(--ink); }
  section { padding: 34px 0; }
  .section-head { display: flex; align-items: baseline; gap: 14px; margin-bottom: 18px; }
  .section-num {
    font-family: Georgia, serif; font-size: 1.05rem; color: var(--gold); font-weight: 700;
  }
  h2 {
    font-family: Georgia, "Times New Roman", serif;
    font-size: clamp(1.6rem, 3.4vw, 2.2rem);
    margin: 0; letter-spacing: -0.01em;
  }
  .hint { color: var(--muted); font-size: 0.93rem; margin: 0 0 16px; max-width: 70ch; }

  .dye-buttons { display: flex; flex-wrap: wrap; gap: 10px; margin-bottom: 18px; }
  .dye-btn {
    font: inherit; font-weight: 600; cursor: pointer;
    border: 1px solid var(--line); background: var(--paper); color: var(--ink);
    border-radius: 999px; padding: 9px 18px;
    transition: background 0.15s, border-color 0.15s, transform 0.15s;
  }
  .dye-btn:hover { border-color: var(--accent); }
  .dye-btn[aria-pressed="true"] {
    background: var(--ink); color: #fffdf7; border-color: var(--ink);
  }
  .dye-btn:focus-visible, input[type="range"]:focus-visible, .view-btn:focus-visible, a:focus-visible {
    outline: 3px solid var(--accent); outline-offset: 2px;
  }

  .lab {
    display: grid; grid-template-columns: 1.05fr 0.95fr; gap: 18px;
    background: var(--paper); border: 1px solid var(--line);
    border-radius: 22px; padding: 18px; box-shadow: var(--shadow);
  }
  .swatch {
    border-radius: 16px; min-height: 340px; padding: 20px;
    display: flex; flex-direction: column; justify-content: space-between;
    transition: background-color 0.18s ease;
    position: relative; overflow: hidden;
  }
  .swatch-top { display: flex; justify-content: space-between; align-items: baseline; font-weight: 700; }
  .swatch-ph { font-family: Georgia, serif; font-size: 1.5rem; }
  .swatch-name { font-size: 0.82rem; text-transform: uppercase; letter-spacing: 0.12em; opacity: 0.85; }
  .swatch-hex { font-family: Consolas, "Courier New", monospace; font-size: 1.05rem; font-weight: 700; }
  .swatch-tag { font-size: 0.78rem; text-transform: uppercase; letter-spacing: 0.12em; opacity: 0.85; }

  .details { display: flex; flex-direction: column; gap: 12px; padding: 4px 4px 4px 2px; }
  .status {
    background: var(--accent-soft); border-radius: 12px; padding: 10px 14px;
    font-size: 0.92rem; min-height: 44px; color: #1c3a32;
  }
  .dye-note { font-size: 0.9rem; color: var(--muted); margin: 0; }
  .stats { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
  .stat {
    border: 1px solid var(--line); border-radius: 14px; padding: 10px 12px;
    background: #fffefb;
  }
  .stat.wide { grid-column: 1 / -1; }
  .stat-label { font-size: 0.75rem; text-transform: uppercase; letter-spacing: 0.09em; color: var(--muted); margin-bottom: 3px; }
  .stat-value { font-family: Georgia, serif; font-size: 1.45rem; font-weight: 700; line-height: 1.15; }
  .stat-value small { font-family: "Segoe UI", Arial, sans-serif; font-size: 0.8rem; font-weight: 400; color: var(--muted); }
  .stat-sub { font-size: 0.78rem; color: var(--muted); margin-top: 3px; }
  .edge-row { display: flex; align-items: center; gap: 10px; font-size: 0.82rem; color: var(--muted); }
  .edge-swatch {
    width: 42px; height: 28px; border-radius: 7px; border: 1px solid rgba(20,48,42,0.18);
    flex: none;
  }
  .edge-row b { color: var(--ink); font-family: Consolas, monospace; font-size: 0.8rem; }

  .slider-block { margin-top: 22px; background: var(--paper); border: 1px solid var(--line); border-radius: 18px; padding: 16px 20px 12px; }
  .slider-label { display: flex; justify-content: space-between; align-items: baseline; font-size: 0.86rem; color: var(--muted); margin-bottom: 8px; }
  .slider-label strong { color: var(--ink); font-size: 0.95rem; }
  .track-wrap { position: relative; height: 54px; }
  .rail {
    position: absolute; left: 0; right: 0; top: 25px; height: 6px; border-radius: 99px;
    background: #e5ddc8;
  }
  .band {
    position: absolute; top: 17px; height: 22px; border-radius: 8px;
    background: var(--accent-soft); border: 1px solid rgba(31, 111, 84, 0.5);
    display: flex; align-items: center; justify-content: center;
    font-size: 10px; font-weight: 700; letter-spacing: 0.08em; text-transform: uppercase;
    color: #1d5a46; white-space: nowrap; pointer-events: none;
  }
  .ticks { position: absolute; left: 0; right: 0; top: 34px; height: 16px; pointer-events: none; }
  .tick { position: absolute; width: 1px; height: 7px; background: #b9b09a; transform: translateX(-0.5px); }
  .tick span { position: absolute; top: 9px; left: 50%; transform: translateX(-50%); font-size: 10px; color: var(--muted); }
  input[type="range"] {
    position: absolute; left: 0; right: 0; top: 8px; width: 100%; height: 40px; margin: 0;
    -webkit-appearance: none; appearance: none; background: transparent; cursor: pointer;
  }
  input[type="range"]::-webkit-slider-runnable-track { height: 6px; background: transparent; }
  input[type="range"]::-moz-range-track { height: 6px; background: transparent; }
  input[type="range"]::-webkit-slider-thumb {
    -webkit-appearance: none; appearance: none; width: 26px; height: 26px; border-radius: 50%;
    background: var(--ink); border: 4px solid var(--paper);
    box-shadow: 0 0 0 1px var(--ink), 0 4px 10px rgba(20, 48, 42, 0.35); margin-top: -10px;
  }
  input[type="range"]::-moz-range-thumb {
    width: 26px; height: 26px; border-radius: 50%; background: var(--ink);
    border: 4px solid var(--paper); box-shadow: 0 0 0 1px var(--ink), 0 4px 10px rgba(20, 48, 42, 0.35);
  }
  .slider-ends { display: flex; justify-content: space-between; font-size: 0.78rem; color: var(--muted); margin-top: 2px; }
  .slider-legend { display: flex; flex-wrap: wrap; gap: 6px 16px; font-size: 0.78rem; color: var(--muted); margin-top: 8px; }
  .dot { display: inline-block; width: 8px; height: 8px; border-radius: 50%; margin-right: 5px; vertical-align: middle; }

  .strip-block { margin-top: 20px; }
  .strip-title { font-size: 0.86rem; font-weight: 700; margin: 0 0 8px; }
  .strip-shell { position: relative; border-radius: 14px; overflow: hidden; border: 1px solid var(--line); }
  .strip { height: 54px; width: 100%; }
  .strip-window {
    position: absolute; top: 0; bottom: 0; border-left: 2px solid var(--ink); border-right: 2px solid var(--ink);
    background: rgba(255, 253, 247, 0.12); pointer-events: none;
  }
  .strip-window span {
    position: absolute; top: 4px; left: 50%; transform: translateX(-50%);
    background: var(--paper); color: var(--ink); font-size: 10px; font-weight: 700;
    padding: 1px 6px; border-radius: 99px; white-space: nowrap; border: 1px solid var(--line);
  }
  .strip-scale { display: flex; justify-content: space-between; font-size: 0.76rem; color: var(--muted); margin-top: 4px; }
  .strip-caption { font-size: 0.8rem; color: var(--muted); margin: 6px 0 0; }

  .table-wrap { overflow-x: auto; border: 1px solid var(--line); border-radius: 18px; background: var(--paper); box-shadow: var(--shadow); }
  table { width: 100%; border-collapse: collapse; min-width: 720px; }
  th, td { text-align: left; padding: 12px 14px; border-bottom: 1px solid var(--line); vertical-align: middle; }
  th { font-size: 0.74rem; text-transform: uppercase; letter-spacing: 0.09em; color: var(--muted); background: #faf6ea; }
  tr:last-child td { border-bottom: none; }
  td.rank { font-family: Georgia, serif; font-size: 1.2rem; font-weight: 700; color: var(--gold); width: 52px; }
  td.dye-cell strong { display: block; }
  td.dye-cell span { font-size: 0.8rem; color: var(--muted); }
  .chip { display: inline-flex; align-items: center; gap: 8px; font-family: Consolas, "Courier New", monospace; font-size: 0.8rem; }
  .chip i { width: 38px; height: 30px; border-radius: 8px; border: 1px solid rgba(20, 48, 42, 0.18); display: inline-block; flex: none; }
  .de-cell { font-family: Georgia, serif; font-size: 1.25rem; font-weight: 700; white-space: nowrap; }
  .bracket { white-space: nowrap; font-size: 0.9rem; }
  .view-btn {
    font: inherit; font-size: 0.82rem; font-weight: 600; cursor: pointer;
    border: 1px solid var(--line); background: var(--paper); color: var(--ink);
    border-radius: 999px; padding: 6px 14px;
  }
  .view-btn:hover { border-color: var(--accent); background: var(--accent-soft); }
  .table-note { font-size: 0.84rem; color: var(--muted); margin-top: 10px; max-width: 82ch; }

  .cards { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
  .card { background: var(--paper); border: 1px solid var(--line); border-radius: 18px; padding: 18px 20px; }
  .card h3 { font-family: Georgia, serif; font-size: 1.12rem; margin: 0 0 8px; }
  .card p { margin: 0 0 8px; font-size: 0.92rem; color: #33473f; }
  .card p:last-child { margin-bottom: 0; }
  ol.steps { margin: 8px 0 0; padding-left: 20px; font-size: 0.9rem; color: #33473f; }
  ol.steps li { margin-bottom: 5px; }
  ul.limits { margin: 6px 0 0; padding-left: 20px; font-size: 0.92rem; color: #33473f; }
  ul.limits li { margin-bottom: 6px; }
  .sources { list-style: none; padding: 0; margin: 0; display: grid; gap: 8px; }
  .sources li { font-size: 0.9rem; }
  .sources a { color: var(--accent); word-break: break-word; }
  footer {
    border-top: 1px solid var(--line); margin-top: 20px; padding: 24px 0 48px;
    font-size: 0.84rem; color: var(--muted);
  }
  footer p { margin: 0 0 6px; max-width: 84ch; }
  @media (max-width: 860px) {
    .lab { grid-template-columns: 1fr; }
    .swatch { min-height: 260px; }
    .cards { grid-template-columns: 1fr; }
    .stats { grid-template-columns: 1fr 1fr; }
  }
</style>
</head>
<body>
<div class="wrap">
  <header class="hero">
    <p class="eyebrow">Public-data study · Natural dyes · Summer 2027 R&amp;D outreach</p>
    <h1>Sweat tells the colour</h1>
    <p class="lede">Healthy human sweat sits between pH 4.5 and 6.5. This study asks which natural dyes
      change colour across that small window, using public DyeDactic absorption spectra and a
      transparent colour model. Move the slider to see the calculated colour at any pH.</p>
    <div class="byline">
      <span><strong>Rijak Kaur Sarla</strong></span>
      <span>Chemical Engineering, IIPE Visakhapatnam</span>
      <span>Data: Colorifix DyeDactic (AGPL-3.0)</span>
    </div>
  </header>

  <main>
    <section id="explore" aria-labelledby="explore-title">
      <div class="section-head"><span class="section-num">01</span><h2 id="explore-title">Explore a dye</h2></div>
      <p class="hint">Pick a dye, then slide the pH from 1 to 13. The highlighted band is the sweat window.
        Colours come from measured spectra at pH 2 to 12. The two ends of the sweat window are blends of
        the nearest measured spectra, because no spectrum was measured at pH 4.5 or 6.5.</p>

      <div class="dye-buttons" id="dye-buttons" role="group" aria-label="Choose a dye"></div>

      <div class="lab">
        <div class="swatch" id="swatch" aria-live="polite">
          <div class="swatch-top">
            <span class="swatch-ph" id="swatch-ph">pH 4.5</span>
            <span class="swatch-name" id="swatch-name">Quinalizarin</span>
          </div>
          <div>
            <div class="swatch-tag" id="swatch-tag">Calculated solution colour</div>
            <div class="swatch-hex" id="swatch-hex">#ffa376</div>
          </div>
        </div>
        <div class="details">
          <div class="status" id="status" aria-live="polite"></div>
          <p class="dye-note" id="dye-note"></p>
          <div class="stats">
            <div class="stat">
              <div class="stat-label">ΔE00 from pH 4.5</div>
              <div class="stat-value" id="de-low">0.00</div>
              <div class="stat-sub">colour difference</div>
            </div>
            <div class="stat">
              <div class="stat-label">ΔE00 from pH 6.5</div>
              <div class="stat-value" id="de-high">0.00</div>
              <div class="stat-sub">colour difference</div>
            </div>
            <div class="stat wide">
              <div class="stat-label">Across the full sweat window · pH 4.5 → 6.5</div>
              <div class="stat-value"><span id="de-window">0.00</span> <small>ΔE00</small></div>
              <div class="stat-sub" id="de-bracket"></div>
            </div>
          </div>
          <div class="edge-row">
            <span class="edge-swatch" id="edge-low"></span>
            <span>pH 4.5 <b id="edge-low-hex"></b></span>
            <span style="color:#b9b09a">→</span>
            <span class="edge-swatch" id="edge-high"></span>
            <span>pH 6.5 <b id="edge-high-hex"></b></span>
          </div>
          <div class="edge-row">
            <span>Lab at this pH:</span>
            <span id="lab-values" style="font-family:Consolas,monospace;font-size:0.8rem;color:var(--ink)"></span>
          </div>
        </div>
      </div>

      <div class="slider-block">
        <div class="slider-label">
          <strong>pH <span id="ph-readout">4.5</span></strong>
          <span>Slide to change the pH</span>
        </div>
        <div class="track-wrap">
          <div class="rail"></div>
          <div class="band" id="sweat-band"><span>Sweat window</span></div>
          <div class="ticks" id="ticks"></div>
          <input id="ph" type="range" min="1" max="13" step="0.1" value="4.5" aria-label="pH value from 1 to 13">
        </div>
        <div class="slider-ends"><span>pH 1</span><span>pH 13</span></div>
        <div class="slider-legend">
          <span><i class="dot" style="background:#b9b09a"></i>Measured pH: <span id="measured-list"></span></span>
          <span><i class="dot" style="background:#1f6f54"></i>Sweat window: pH 4.5 to 6.5</span>
          <span><i class="dot" style="background:#c9c0a9"></i>No data outside pH 2 to 12</span>
        </div>
      </div>

      <div class="strip-block">
        <p class="strip-title" id="strip-title">Calculated colour across pH 1 to 13</p>
        <div class="strip-shell">
          <div class="strip" id="strip"></div>
          <div class="strip-window" id="strip-window"><span>Sweat window</span></div>
        </div>
        <div class="strip-scale"><span>pH 1</span><span>pH 4</span><span>pH 7</span><span>pH 10</span><span>pH 13</span></div>
        <p class="strip-caption">Each step uses the measured spectra or a linear blend of the two nearest
          measured spectra. Below pH 2 and above pH 12, the nearest measured colour is held fixed.</p>
      </div>
    </section>

    <section id="ranking" aria-labelledby="ranking-title">
      <div class="section-head"><span class="section-num">02</span><h2 id="ranking-title">Ranking for the sweat window</h2></div>
      <p class="hint">This table ranks the size of the calculated colour change from pH 4.5 to pH 6.5.
        It ranks solution colour change only. It is not a wearable-readiness score.</p>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th scope="col">Rank</th>
              <th scope="col">Dye</th>
              <th scope="col">Colour at pH 4.5</th>
              <th scope="col">Colour at pH 6.5</th>
              <th scope="col">ΔE00 across window</th>
              <th scope="col">Measured-neighbour bracket</th>
              <th scope="col"><span style="position:absolute;left:-9999px">Explore</span></th>
            </tr>
          </thead>
          <tbody id="ranking-body"></tbody>
        </table>
      </div>
      <p class="table-note" id="table-note"></p>
    </section>

    <section id="method" aria-labelledby="method-title">
      <div class="section-head"><span class="section-num">03</span><h2 id="method-title">How the numbers are made</h2></div>
      <div class="cards">
        <div class="card">
          <h3>From spectrum to colour</h3>
          <ol class="steps">
            <li>Clip negative absorbance to zero and convert to absorptance: 1 − 10<sup>−A</sup>.</li>
            <li>Divide by the strongest band. This removes concentration and path length.</li>
            <li>Transmittance is 1 minus normalised absorptance.</li>
            <li>Multiply by D65 daylight and the CIE 1931 colour matching functions, then integrate over 380–780 nm.</li>
            <li>Convert XYZ to standard sRGB, move out-of-gamut colours toward white, and encode with the sRGB curve.</li>
            <li>Convert sRGB to CIELAB (D65). ΔE00 is the CIEDE2000 colour difference between CIELAB colours.</li>
          </ol>
        </div>
        <div class="card">
          <h3>What the model does not do</h3>
          <ul class="limits">
            <li>It uses solution spectra, not reflectance from dyed cloth.</li>
            <li>No spectrum was measured at pH 4.5 or 6.5. Both window ends are 50/50 blends of the nearest measured spectra.</li>
            <li>The bracket is the range of ΔE00 from measured neighbours: pH 4 or 5 versus pH 6 or 7. It shows how much the missing points matter.</li>
            <li>Peak normalisation removes concentration, so the colours are a hue and saturation model, not a recipe for a dye load.</li>
            <li>Orcein is a variable mixture. The data cover only alpha-hydroxyorcein, so it is a proxy.</li>
            <li>Stability, washing, light fading, leaching, skin contact and fabric binding are not measured.</li>
          </ul>
        </div>
      </div>
    </section>

    <section id="sources" aria-labelledby="sources-title">
      <div class="section-head"><span class="section-num">04</span><h2 id="sources-title">Data and sources</h2></div>
      <div class="card">
        <ul class="sources" id="source-list"></ul>
      </div>
    </section>
  </main>

  <footer>
    <p><strong>Study model, not a product claim.</strong> Built by Rijak Kaur Sarla, Chemical Engineering,
      IIPE Visakhapatnam, for summer 2027 R&amp;D internship outreach.</p>
    <p>Spectra and colour model adapted from Colorifix DyeDactic (AGPL-3.0-or-later). This page and its
      derived data are shared under the same licence. Paper statements are kept separate from numbers
      computed here.</p>
  </footer>
</div>

<script>
const DATA = __PAYLOAD__;

const state = { dyeIndex: 0, ph: 4.5 };
const $ = (id) => document.getElementById(id);

function textColour(hex) {
  const r = parseInt(hex.slice(1, 3), 16) / 255;
  const g = parseInt(hex.slice(3, 5), 16) / 255;
  const b = parseInt(hex.slice(5, 7), 16) / 255;
  const lin = (v) => v <= 0.04045 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4);
  const lum = 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b);
  return lum > 0.38 ? "#10231d" : "#ffffff";
}

function pct(ph) {
  return (ph - DATA.ph_min) / (DATA.ph_max - DATA.ph_min) * 100;
}

function pointAt(dye, ph) {
  const index = Math.round((ph - DATA.ph_min) * 10);
  return dye.points[Math.max(0, Math.min(dye.points.length - 1, index))];
}

function buildStatic() {
  const buttons = $("dye-buttons");
  DATA.dyes.forEach((dye, index) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "dye-btn";
    btn.textContent = dye.name;
    btn.setAttribute("aria-pressed", index === state.dyeIndex ? "true" : "false");
    btn.addEventListener("click", () => { state.dyeIndex = index; render(); });
    buttons.appendChild(btn);
  });

  const ticks = $("ticks");
  DATA.measured_ph.forEach((ph) => {
    const tick = document.createElement("div");
    tick.className = "tick";
    tick.style.left = pct(ph) + "%";
    const label = document.createElement("span");
    label.textContent = ph;
    if (ph % 2 === 0) tick.appendChild(label);
    ticks.appendChild(tick);
  });
  $("measured-list").textContent = DATA.measured_ph[0] + " to " + DATA.measured_ph[DATA.measured_ph.length - 1];

  const band = $("sweat-band");
  band.style.left = pct(DATA.window.low) + "%";
  band.style.width = (pct(DATA.window.high) - pct(DATA.window.low)) + "%";

  const stripWindow = $("strip-window");
  stripWindow.style.left = pct(DATA.window.low) + "%";
  stripWindow.style.width = (pct(DATA.window.high) - pct(DATA.window.low)) + "%";

  // Ranking table.
  const body = $("ranking-body");
  DATA.ranking.forEach((row) => {
    const tr = document.createElement("tr");
    tr.innerHTML =
      '<td class="rank">#' + row.rank + '</td>' +
      '<td class="dye-cell"><strong>' + row.name + '</strong></td>' +
      '<td><span class="chip"><i style="background:' + row.hex_low + '"></i>' + row.hex_low + '</span></td>' +
      '<td><span class="chip"><i style="background:' + row.hex_high + '"></i>' + row.hex_high + '</span></td>' +
      '<td class="de-cell">' + row.delta_e00.toFixed(2) + '</td>' +
      '<td class="bracket">' + row.bracket_min.toFixed(2) + ' to ' + row.bracket_max.toFixed(2) + '</td>' +
      '<td><button type="button" class="view-btn">View</button></td>';
    tr.querySelector(".view-btn").addEventListener("click", () => {
      state.dyeIndex = DATA.dyes.findIndex((d) => d.compound === row.compound);
      state.ph = DATA.window.low;
      $("ph").value = String(state.ph);
      render();
      $("explore").scrollIntoView({ behavior: "smooth", block: "start" });
    });
    body.appendChild(tr);
  });
  $("table-note").textContent = DATA.overlap_note +
    " Bracket = range of ΔE00 for measured neighbours (pH 4 or 5 versus pH 6 or 7), without interpolation.";

  const list = $("source-list");
  DATA.sources.forEach((source) => {
    const li = document.createElement("li");
    li.innerHTML = '<a href="' + source.url + '" target="_blank" rel="noopener">' +
      source.label + '</a>';
    list.appendChild(li);
  });

  $("ph").addEventListener("input", (event) => {
    state.ph = Math.round(parseFloat(event.target.value) * 10) / 10;
    render();
  });
}

function render() {
  const dye = DATA.dyes[state.dyeIndex];
  const point = pointAt(dye, state.ph);
  const phText = state.ph.toFixed(1);

  document.querySelectorAll(".dye-btn").forEach((btn, index) => {
    btn.setAttribute("aria-pressed", index === state.dyeIndex ? "true" : "false");
  });

  const swatch = $("swatch");
  swatch.style.backgroundColor = point.hex;
  swatch.style.color = textColour(point.hex);
  $("swatch-ph").textContent = "pH " + phText;
  $("swatch-name").textContent = dye.name;
  $("swatch-hex").textContent = point.hex;
  $("swatch-tag").textContent = point.status === "measured"
    ? "Measured spectrum"
    : point.status === "interpolated"
      ? "Interpolated spectrum"
      : "No data · nearest measured colour held";
  $("ph-readout").textContent = phText;

  let status = "";
  if (point.status === "measured") {
    status = "Measured spectrum at pH " + phText + ".";
  } else if (point.status === "interpolated") {
    const total = point.upper - point.lower;
    const shareUpper = Math.round(point.weight_upper * 100);
    const shareLower = 100 - shareUpper;
    status = "Interpolated between pH " + point.lower + " and pH " + point.upper +
      ": " + shareLower + "% of the pH " + point.lower + " spectrum + " + shareUpper +
      "% of the pH " + point.upper + " spectrum. Colour is recomputed from the blend.";
  } else if (point.status === "outside_low") {
    status = "No measured data below pH 2. Shown: the measured pH " + point.edge +
      " colour, held fixed.";
  } else {
    status = "No measured data above pH 12. Shown: the measured pH " + point.edge +
      " colour, held fixed.";
  }
  $("status").textContent = status;
  $("dye-note").textContent = dye.note;
  $("de-low").textContent = point.de_low.toFixed(2);
  $("de-high").textContent = point.de_high.toFixed(2);
  $("de-window").textContent = dye.window_delta_e00.toFixed(2);
  $("de-bracket").textContent = "Measured-neighbour bracket: " + dye.bracket_min.toFixed(2) +
    " to " + dye.bracket_max.toFixed(2) + " · CIE76 ΔE: " + dye.window_delta_e76.toFixed(2);
  $("edge-low").style.backgroundColor = dye.hex_low;
  $("edge-high").style.backgroundColor = dye.hex_high;
  $("edge-low-hex").textContent = dye.hex_low;
  $("edge-high-hex").textContent = dye.hex_high;
  $("lab-values").textContent = "L* " + point.lab[0].toFixed(1) + "  a* " + point.lab[1].toFixed(1) +
    "  b* " + point.lab[2].toFixed(1);

  // Full-scale strip: one stop per 0.1 pH step from the current dye.
  const stops = dye.points.map((p, index) => {
    const share = index / (dye.points.length - 1) * 100;
    return p.hex + " " + share.toFixed(3) + "%";
  });
  $("strip").style.background = "linear-gradient(90deg, " + stops.join(", ") + ")";
  $("strip-title").textContent = "Calculated colour across pH 1 to 13 · " + dye.name;
}

buildStatic();
render();
</script>
</body>
</html>
"""


def main() -> None:
    payload = build_payload()
    encoded = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    if "</script" in encoded.lower():
        raise ValueError("Payload contains a closing script tag.")
    html = TEMPLATE.replace("__PAYLOAD__", encoded)
    PAGE_PATH.write_text(html, encoding="utf-8")
    size_kb = PAGE_PATH.stat().st_size / 1024.0
    print("Stage 5 - interactive page")
    print(f"  dyes: {len(payload['dyes'])}, pH points per dye: {len(PH_GRID)}")
    print(f"  ranking: " + ", ".join(
        f"#{row['rank']} {row['name']} dE00 {row['delta_e00']:.2f}"
        for row in payload["ranking"]
    ))
    print(f"  overlap note: {payload['overlap_note']}")
    print(f"  wrote {PAGE_PATH.relative_to(ROOT)} ({size_kb:.1f} KB, self-contained)")


if __name__ == "__main__":
    main()
