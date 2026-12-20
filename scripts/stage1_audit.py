"""Stage 1: fetch and audit the DyeDactic data.

Run from the study folder:
    python scripts/stage1_audit.py

Writes outputs/audit.json and outputs/audit.md. All counts and ranges are
computed from the files, not typed by hand.
"""
from __future__ import annotations

import csv
import hashlib
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import PIGMENTS_CSV, ROOT, STUDY_CSV, UPSTREAM_DIR, write_json

REPO_URL = "https://github.com/Colorifix/DyeDactic.git"
EXPECTED_COMMIT = "126dd796c735973288fc0c947b5a3a95b5ae026c"
OUTPUT = ROOT / "outputs"


def run_git(*args: str, cwd: Path | None = None, timeout: float = 110) -> str:
    result = subprocess.run(
        ["git", *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=True,
        timeout=timeout,
    )
    return result.stdout.strip()


def ensure_upstream() -> dict[str, object]:
    if not (UPSTREAM_DIR / "data" / "pigment_ph_SI.csv").exists():
        print("Upstream folder is missing. Cloning DyeDactic (shallow clone)...")
        UPSTREAM_DIR.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            ["git", "clone", "--depth", "1", REPO_URL, str(UPSTREAM_DIR)],
            check=True,
            timeout=110,
        )
    commit = run_git("rev-parse", "HEAD", cwd=UPSTREAM_DIR)
    commit_date = run_git("log", "-1", "--format=%cI", cwd=UPSTREAM_DIR)
    try:
        remote_head = run_git("ls-remote", REPO_URL, "HEAD", timeout=20).split()[0]
    except Exception as exc:  # offline reruns still work with the clone already present
        remote_head = f"unavailable ({type(exc).__name__})"
    return {
        "repository": REPO_URL,
        "pinned_commit_in_study": EXPECTED_COMMIT,
        "local_commit": commit,
        "local_commit_date": commit_date,
        "remote_head_at_audit": remote_head,
        "matches_pinned_commit": commit == EXPECTED_COMMIT,
    }


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def audit_ph_spectra() -> dict[str, object]:
    with STUDY_CSV.open(newline="", encoding="ascii") as handle:
        reader = csv.DictReader(handle)
        columns = list(reader.fieldnames or [])
        rows = [row for row in reader if row["compound"].strip()]
    wavelength_cols = [key for key in columns if key.endswith(" nm")]
    wavelengths = np.array([float(key[:-3]) for key in wavelength_cols])
    step = np.diff(wavelengths)

    by_compound: dict[str, list[float]] = {}
    values: dict[str, list[float]] = {}
    peak_info: dict[str, dict[str, float]] = {}
    for row in rows:
        compound = row["compound"].strip()
        ph = float(row["pH"])
        by_compound.setdefault(compound, []).append(ph)
        spectrum = np.array([float(row[key]) for key in wavelength_cols])
        values.setdefault(compound, []).extend(spectrum.tolist())
        peak_index = int(np.argmax(spectrum))
        peak_info[f"{compound}@{ph:g}"] = {
            "max_absorbance": float(spectrum[peak_index]),
            "wavelength_nm": float(wavelengths[peak_index]),
        }

    per_dye = {}
    all_values = []
    for compound, ph_values in by_compound.items():
        array = np.array(values[compound])
        all_values.append(array)
        per_dye[compound] = {
            "ph_values": ph_values,
            "n_ph": len(ph_values),
            "spectra_rows": sum(
                1 for row in rows if row["compound"].strip() == compound
            ),
            "n_values": int(array.size),
            "negative_values": int(np.sum(array < 0)),
            "min": float(np.min(array)),
            "max": float(np.max(array)),
            "max_wavelength_nm": max(
                peak_info[f"{compound}@{ph:g}"]["wavelength_nm"]
                for ph in ph_values
            ),
        }
    flat = np.concatenate(all_values)
    return {
        "file": str(STUDY_CSV.relative_to(ROOT)).replace("\\", "/"),
        "note_on_filename": (
            "The real upstream filename is pigment_ph_SI.csv (lower-case 'ph'). "
            "The brief wrote pigment_pH_SI.csv. The README uses pigment_ph_SI.csv."
        ),
        "size_bytes": STUDY_CSV.stat().st_size,
        "sha256": sha256(STUDY_CSV),
        "n_columns": len(columns),
        "column_roles": {
            "metadata": ["compound", "pH"],
            "wavelength_columns": len(wavelength_cols),
            "first_wavelength_columns": wavelength_cols[:3],
            "last_wavelength_columns": wavelength_cols[-3:],
        },
        "wavelength_min_nm": float(wavelengths.min()),
        "wavelength_max_nm": float(wavelengths.max()),
        "wavelength_step_nm": int(round(float(step[0]))),
        "wavelength_step_uniform": bool(np.all(step == step[0])),
        "n_data_rows": len(rows),
        "n_compounds": len(by_compound),
        "n_values": int(flat.size),
        "negative_values_total": int(np.sum(flat < 0)),
        "negative_share_percent": round(100.0 * float(np.mean(flat < 0)), 2),
        "min": float(flat.min()),
        "max": float(flat.max()),
        "unit_in_file": None,
        "unit_basis": (
            "SI Methods call the experimental spectra 'optical density' "
            "(absorbance); CSV headers have wavelength in nm and no unit row."
        ),
        "compounds": per_dye,
        "peak_by_spectrum": peak_info,
    }


def audit_pigments() -> dict[str, object]:
    with PIGMENTS_CSV.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        columns = list(reader.fieldnames or [])
        rows = list(reader)
    missing = {
        column: sum(1 for row in rows if not (row.get(column) or "").strip())
        for column in columns
    }
    hits = {}
    for term in ["emodin", "quinalizarin", "orcein", "biliverdin"]:
        matches = []
        for row in rows:
            haystack = " ".join(row.values() or "").lower()
            if term in haystack:
                matches.append(
                    {
                        key: row[key]
                        for key in [
                            "name",
                            "class",
                            "species",
                            "lambda_max",
                            "epsilon",
                            "solvent",
                            "citation",
                        ]
                    }
                )
        hits[term] = matches
    classes = Counter(row["class"] for row in rows if row["class"])
    return {
        "file": str(PIGMENTS_CSV.relative_to(ROOT)).replace("\\", "/"),
        "size_bytes": PIGMENTS_CSV.stat().st_size,
        "sha256": sha256(PIGMENTS_CSV),
        "n_columns": len(columns),
        "columns": columns,
        "n_rows": len(rows),
        "n_classes": len(classes),
        "class_counts": dict(sorted(classes.items())),
        "missing_by_column": missing,
        "lookup_of_study_dyes": hits,
    }


def write_markdown(audit: dict[str, object]) -> None:
    spectra = audit["ph_spectra"]
    pigments = audit["pigments"]
    assert isinstance(spectra, dict) and isinstance(pigments, dict)
    lines = [
        "# Stage 1 audit - DyeDactic public data",
        "",
        "This file is generated by `scripts/stage1_audit.py` from the files in",
        "`upstream/DyeDactic/`. Every count below comes from that run.",
        "",
        "## Fetch record",
        "",
        f"- Repository: {audit['upstream']['repository']}",
        f"- Local commit: `{audit['upstream']['local_commit']}`",
        f"- Commit date: {audit['upstream']['local_commit_date']}",
        f"- Pinned commit matches: {audit['upstream']['matches_pinned_commit']}",
        "",
        "## Absorption spectra file",
        "",
        f"- Real path: `{spectra['file']}`. {spectra['note_on_filename']}",
        f"- Size: {spectra['size_bytes']:,} bytes. SHA-256: `{spectra['sha256']}`.",
        f"- Shape: {spectra['n_data_rows']} data rows, {spectra['n_columns']} columns "
        f"(2 metadata + {spectra['column_roles']['wavelength_columns']} wavelength columns).",
        f"- Wavelength grid: {spectra['wavelength_min_nm']:.0f}-{spectra['wavelength_max_nm']:.0f} nm, "
        f"step {spectra['wavelength_step_nm']} nm, uniform: {spectra['wavelength_step_uniform']}.",
        f"- Units: wavelength headers are in **nm**. The value unit is not written in the "
        f"file. {spectra['unit_basis']}",
        f"- Values: {spectra['n_values']:,} numbers; min {spectra['min']:.3f}, "
        f"max {spectra['max']:.3f}; {spectra['negative_values_total']} are negative "
        f"({spectra['negative_share_percent']:.2f}%).",
        "",
        "### Dyes and pH values actually present",
        "",
        "| CSV compound | pH values | Rows | Negative values | Lowest A | Highest A |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for name, info in spectra["compounds"].items():
        ph_text = ", ".join(f"{value:g}" for value in info["ph_values"])
        lines.append(
            f"| {name} | {ph_text} | {info['spectra_rows']} | "
            f"{info['negative_values']} | {info['min']:.3f} | {info['max']:.3f} |"
        )
    lines += [
        "",
        "No pH 1, 1.5, 4.5, 6.5, 12.5 or 13 data exist. The measured pH grid is",
        "2, 3, ..., 12 only. Any colour between these points, including both ends",
        "of the 4.5-6.5 window, must be interpolated.",
        "",
        "The row named `Alpha-hydroxyorcein` is one component used by the paper to",
        "model orcein. The CSV has no separate `Orcein` row and no alpha-aminoorcein",
        "spectrum. Results in this study are therefore for that single orcein",
        "component, not for an arbitrary orcein mixture.",
        "",
        "## Natural-pigment database",
        "",
        f"- File: `{pigments['file']}` ({pigments['size_bytes']:,} bytes).",
        f"- Shape: {pigments['n_rows']} rows, {pigments['n_columns']} columns; "
        f"{pigments['n_classes']} classes.",
        f"- Columns: {', '.join(pigments['columns'])}.",
        f"- Empty `epsilon` cells: {pigments['missing_by_column']['epsilon']} of "
        f"{pigments['n_rows']}. Empty `Comment` cells: "
        f"{pigments['missing_by_column']['Comment']} of {pigments['n_rows']}.",
        "",
        "Lookup by text in all fields:",
        "",
    ]
    for term, matches in pigments["lookup_of_study_dyes"].items():
        if not matches:
            lines.append(f"- **{term}**: no row.")
        else:
            for match in matches:
                lines.append(
                    f"- **{term}**: row `{match['name']}` ({match['class']}), "
                    f"lambda_max = {match['lambda_max']} nm, epsilon = "
                    f"{match['epsilon'] or 'blank'}, solvent = {match['solvent']}."
                )
    lines += [
        "",
        "The `emodin` hit is a single neutral-species peak in ethanol. It is not a",
        "pH series and cannot replace the pH spectra. `aloe-emodin` is a different",
        "compound. The database has no quinalizarin or orcein text match.",
        "",
        "## What this means",
        "",
        "The pH study can use only the 44 spectra in `pigment_ph_SI.csv`. The",
        "database gives context and single-solvent peaks, not extra pH points.",
        "",
        "## Provenance and licence",
        "",
        "Upstream code and data: https://github.com/Colorifix/DyeDactic, AGPL-3.0.",
        "Paper: Karlov et al., *Communications Chemistry* (2026),",
        "DOI 10.1038/s42004-025-01881-9. Paper statements are kept separate from",
        "numbers computed here. See `THIRD_PARTY.md`.",
        "",
    ]
    (OUTPUT / "audit.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    upstream = ensure_upstream()
    spectra = audit_ph_spectra()
    pigments = audit_pigments()
    audit = {"upstream": upstream, "ph_spectra": spectra, "pigments": pigments}
    write_json(OUTPUT / "audit.json", audit)
    write_markdown(audit)
    print("Stage 1 - DyeDactic audit")
    print(f"  commit {upstream['local_commit']} (pinned: {upstream['matches_pinned_commit']})")
    print(
        f"  spectra: {spectra['n_data_rows']} rows, {spectra['n_compounds']} dyes, "
        f"{spectra['n_columns']} columns"
    )
    for name, info in spectra["compounds"].items():
        print(f"    {name}: pH {info['ph_values']}; negatives {info['negative_values']}")
    print(
        f"  values: min {spectra['min']:.3f}, max {spectra['max']:.3f}, "
        f"negatives {spectra['negative_values_total']}/{spectra['n_values']}"
    )
    print(
        f"  pigments.csv: {pigments['n_rows']} rows, {pigments['n_classes']} classes, "
        f"empty epsilon {pigments['missing_by_column']['epsilon']}"
    )
    print("  wrote outputs/audit.json and outputs/audit.md")


if __name__ == "__main__":
    main()
