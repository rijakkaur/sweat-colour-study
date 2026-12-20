"""Stage 4: stability and reality check.

Run from the study folder:
    python scripts/stage4_stability.py

This stage does not measure stability. It records what the paper and cited
sources say, and marks what is unknown. Writes outputs/stability.json and
outputs/stability.md.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import OUTPUTS, write_json

SOURCES = {
    "paper": {
        "citation": (
            "Karlov, D. S., Marques, R., Wheatley, R. J. & Hirst, J. D. "
            "DyeDactic workflow to predict halochromism of biosynthetic "
            "colourants. Communications Chemistry (2026)."
        ),
        "doi": "10.1038/s42004-025-01881-9",
        "url": "https://www.nature.com/articles/s42004-025-01881-9",
    },
    "si": {
        "citation": "Karlov et al. (2026), Supplementary Information.",
        "url": (
            "https://static-content.springer.com/esm/art%3A10.1038%2F"
            "s42004-025-01881-9/MediaObjects/42004_2025_1881_MOESM1_ESM.pdf"
        ),
        "file_used": "sources/karlov_2026_SI.pdf",
    },
    "sweat_range": {
        "citation": (
            "Textile Chemical Sensors Based on Conductive Polymers for the "
            "Analysis of Sweat. Polymers 2021, 13(6), 894; "
            "doi:10.3390/polym13060894."
        ),
        "url": "https://doi.org/10.3390/polym13060894",
        "note": (
            "Section 4.1 states that sweat pH of a healthy person is 4.5-6.5, "
            "with alkalinisation in some conditions. Used only to support the "
            "brief's chosen window, not as a measurement in this study."
        ),
    },
    "matrix": {
        "citation": (
            "De Clerck, K., Geltmeyer, J., Steyaert, I. & Van der Schueren, L. "
            "Halochromic textile materials as innovative pH-sensors (2013)."
        ),
        "url": "https://www.ifatcc.org/wp-content/uploads/2018/01/O06.pdf",
        "note": (
            "Reports that halochromic behaviour can change when a dye is put in "
            "a textile matrix compared with the dye in solution, and that "
            "response depends on fabric structure and application method."
        ),
    },
    "photostability": {
        "citation": (
            "Padfield, T. & Landi, S. The light fastness of the natural dyes. "
            "Studies in Conservation 11 (1966), 181-196."
        ),
        "url": "https://www.conservationphysics.org/fading/fade.pdf",
        "note": (
            "Finds that nearly all tested natural dyes have low light-fastness "
            "and fade under strong light. A general warning, not a test of "
            "these four dyes on cotton."
        ),
    },
}

COMMON_UNKNOWNS = [
    "Colour on cotton, polyester or any fabric after dyeing or printing.",
    "Colour after washing, rubbing, stretching and repeated sweat wet/dry cycles.",
    "Reversibility and hysteresis on fabric after repeated pH changes.",
    "Leaching of dye into sweat and transfer to skin.",
    "Response time when dry, when wet, and at body temperature.",
    "Effect of sweat salts, urea, lactate, proteins and sebum on the dye.",
    "Light fastness under sunlight or artificial light.",
    "Skin safety, allergenicity and regulatory status for prolonged skin contact.",
    "Storage stability and shelf life.",
    "A measured point at pH 4.5 or 6.5 (none exists in the public data).",
]

DYES = [
    {
        "compound": "Emodin",
        "label": "Emodin",
        "data_role": "Direct: measured pH series for emodin.",
        "paper_evidence": [
            "pH changes are described as reversible deprotonation of hydroxyl groups attached to the chromophore, with a shift in absorption.",
            "The paper says colour fading by oxidation happens quickly at high pH for dilute, fully deprotonated emodin. This is a high-pH warning, not a measurement at pH 4.5-6.5.",
            "The paper reports light scattering from colloidal dye particles at acidic pH, adding a background signal to the experimental spectra.",
        ],
        "reversibility_solution": "Proton transfer is described as reversible; cycling was not tested on cloth.",
        "oxidation_risk": "Reported at high pH. No rate or shelf-life number is given for the sweat window.",
        "light_fading": "Not measured for this dye in the paper. General natural-dye concern only.",
        "matrix_effect": "Not measured. Scattering and dye-fibre binding can alter the colour.",
        "status": "Unknown on fabric; high-pH oxidation warning.",
    },
    {
        "compound": "Quinalizarin",
        "label": "Quinalizarin",
        "data_role": "Direct: measured pH series for quinalizarin.",
        "paper_evidence": [
            "The acidic, fully protonated form has low solubility in the water/methanol measurement medium; scattering from pigment particles affects the acidic colour.",
            "The paper says the basic-pH experimental colour is closer to prediction than the acidic colour.",
            "The general experimental protocol says photos were taken immediately before alkaline solutions could oxidise. This is a method warning, not a dye-specific rate.",
        ],
        "reversibility_solution": "Not tested as cycling; protonation/deprotonation is the assumed mechanism.",
        "oxidation_risk": "General alkaline-solution warning in the protocol; no sweat-window rate is given.",
        "light_fading": "Not measured for this dye in the paper. General natural-dye concern only.",
        "matrix_effect": "Not measured. Low-solubility dye may behave differently inside a fibre.",
        "status": "Unknown on fabric; acidic scattering and alkaline oxidation warnings.",
    },
    {
        "compound": "Alpha-hydroxyorcein",
        "label": "Orcein (alpha-hydroxyorcein)",
        "data_role": (
            "Proxy: the CSV has only alpha-hydroxyorcein. Orcein is a mixture "
            "of unknown composition; the paper models two components."
        ),
        "paper_evidence": [
            "The paper calls orcein a mixture of compounds with unknown composition and models alpha-hydroxyorcein and alpha-aminoorcein separately.",
            "The public CSV contains an alpha-hydroxyorcein pH series but no aminoorcein or whole-orcein pH series.",
            "The measured colours come from a buffered solution, not from a dye-fibre system.",
        ],
        "reversibility_solution": "Not tested as cycling. The mixture composition may change the response.",
        "oxidation_risk": "No dye-specific rate found in the paper.",
        "light_fading": "Not measured for this dye in the paper. General natural-dye concern only.",
        "matrix_effect": "Not measured. A mixture can separate or bind unevenly on cloth.",
        "status": "Proxy only: one component of a variable mixture; all fabric data unknown.",
    },
    {
        "compound": "Biliverdin",
        "label": "Biliverdin",
        "data_role": "Direct: measured pH series for biliverdin.",
        "paper_evidence": [
            "The paper describes biliverdin as flexible. Predicted colour depends on molecular conformation, so a single conformation was not enough at acidic pH.",
            "The paper says NMR work cited in it shows no conformational change at pH 10.5; some highly deprotonated forms may not be real, so pKa accuracy matters.",
            "The paper's experimental series shows only a small change between pH 2 and 12; predicted spectra are described as different shades of green.",
        ],
        "reversibility_solution": "Proton transfer is the assumed mechanism; conformation and cycling were not tested for fabric use.",
        "oxidation_risk": "No dye-specific rate found in the paper.",
        "light_fading": "Not measured for this dye in the paper. Light sensitivity is a general concern for natural colourants.",
        "matrix_effect": "Not measured. A flexible molecule can change conformation when bound to a fibre.",
        "status": "Unknown on fabric; conformation and pKa sensitivity are explicit limits.",
    },
]


def build_markdown(payload: dict[str, object]) -> str:
    lines = [
        "# Stage 4 - stability and reality check",
        "",
        "This is a record of evidence and gaps. **No stability test was run.**",
        "A dash or 'not measured' below means the study has no data for that item.",
        "",
        "## General limits that apply to all four dyes",
        "",
        "- **Solution, not cloth.** The spectra are background-subtracted absorption",
        "  measurements in buffered solutions with organic co-solvent. They are not",
        "  reflectance spectra of dyed fabric.",
        "- **Fabric changes dye behaviour.** A halochromic dye can change its pH",
        "  response when held in a fibre or coating [matrix source].",
        "- **Natural dyes often fade in light.** The paper names photoinstability as",
        "  a general problem for natural colourants. A classic review found low",
        "  light-fastness for nearly all natural dyes tested [photostability source].",
        "- **Reversible chemistry is not the same as a reusable sensor.** A textile",
        "  must also resist wash, rub, leaching and hysteresis.",
        "- **The two window ends are missing.** Both pH 4.5 and pH 6.5 are",
        "  interpolated. See the brackets in Stage 3.",
        "",
        "## Per-dye evidence and unknowns",
        "",
    ]
    for dye in payload["dyes"]:
        assert isinstance(dye, dict)
        lines += [
            f"### {dye['label']}",
            "",
            f"**Data role:** {dye['data_role']}",
            "",
            "**What the paper reports:**",
            "",
        ]
        lines += [f"- {item}" for item in dye["paper_evidence"]]
        lines += [
            "",
            f"- **Proton transfer / reversibility in solution:** {dye['reversibility_solution']}",
            f"- **Oxidation risk:** {dye['oxidation_risk']}",
            f"- **Light fading:** {dye['light_fading']}",
            f"- **Solution versus fabric:** {dye['matrix_effect']}",
            "",
            f"**Honest status:** {dye['status']}",
            "",
        ]
    lines += [
        "## Still unknown for every dye",
        "",
    ]
    lines += [f"- {item}" for item in payload["common_unknowns"]]
    lines += [
        "",
        "## What would be needed before a wearable claim",
        "",
        "1. Dye cotton or another fabric with a stated recipe and dye load.",
        "2. Measure reflectance at controlled pH values including 4.5 and 6.5.",
        "3. Use a sweat-like fluid, not only a simple buffer.",
        "4. Measure colour after drying, rewetting, washing and rubbing.",
        "5. Test light exposure and storage.",
        "6. Show repeatable cycling and give an uncertainty range.",
        "",
        "## Sources",
        "",
    ]
    for key, source in payload["sources"].items():
        lines.append(f"- **{key}:** {source['citation']} {source.get('url', '')}".strip())
    lines += [
        "",
        "Source PDFs are not part of this study's AGPL dataset. Quotes are short",
        "evidence notes. See `THIRD_PARTY.md`.",
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    OUTPUTS.mkdir(parents=True, exist_ok=True)
    payload = {
        "measured_in_this_stage": False,
        "sources": SOURCES,
        "dyes": DYES,
        "common_unknowns": COMMON_UNKNOWNS,
    }
    write_json(OUTPUTS / "stability.json", payload)
    markdown = build_markdown(payload)
    (OUTPUTS / "stability.md").write_text(markdown, encoding="utf-8")
    print("Stage 4 - stability and reality check")
    print("  no stability tests were run; evidence and unknowns recorded")
    for dye in DYES:
        print(f"  {dye['label']}: {dye['status']}")
    print("  wrote outputs/stability.json and outputs/stability.md")


if __name__ == "__main__":
    main()
