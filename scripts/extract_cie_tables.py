"""Copy the CIE 1931 2-degree CMF and D65 tables from the pinned upstream source.

Run once from the study folder:
    python scripts/extract_cie_tables.py

Source: upstream/DyeDactic/src/convert_spectrum_to_colour.py
Upstream: https://github.com/Colorifix/DyeDactic (AGPL-3.0)
"""
from __future__ import annotations

import ast
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "upstream" / "DyeDactic" / "src" / "convert_spectrum_to_colour.py"
TARGET = ROOT / "scripts" / "cie_tables.py"


def main() -> None:
    text = SOURCE.read_text(encoding="utf-8")
    cmf = ast.literal_eval(
        re.search(r"cmf = np\.array\((\[\[.*?\]\])\)", text, re.S).group(1)
    )
    d65 = ast.literal_eval(
        re.search(r"d65 = np\.array\((\[.*?\])\)", text, re.S).group(1)
    )
    if len(cmf) != 81 or any(len(row) != 3 for row in cmf) or len(d65) != 81:
        raise ValueError("Unexpected CIE table shape in the upstream source.")
    lines = [
        '"""CIE 1931 2-degree CMF and D65 at 5 nm, 380-780 nm.',
        "",
        "Copied without change from Colorifix DyeDactic",
        "src/convert_spectrum_to_colour.py at the pinned commit.",
        "Upstream licence: AGPL-3.0. See THIRD_PARTY.md.",
        '"""',
        "",
        "CMF = " + repr([tuple(row) for row in cmf]),
        "",
        "D65 = " + repr(tuple(d65)),
        "",
    ]
    TARGET.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {TARGET.relative_to(ROOT)}: {len(cmf)} CMF rows, {len(d65)} D65 values")


if __name__ == "__main__":
    main()
