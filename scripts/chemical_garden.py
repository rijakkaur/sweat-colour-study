import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from matplotlib.patches import Polygon, Rectangle
from pathlib import Path

from common import absorbance_to_colour


# Load the experimental dataset

ROOT = Path(__file__).resolve().parents[1]

df = pd.read_csv(
    ROOT / "upstream" / "DyeDactic" / "data" / "pigment_ph_SI.csv"
)

wavelengths = (
    df.columns[2:]
    .str.replace(" nm", "")
    .astype(float)
    .to_numpy()
)


# Create a folder for the artworks

output = ROOT / "artwork"

output.mkdir(exist_ok=True)


# Generate a colour palette for every dye

palettes = {}

for dye in df["compound"].unique():

    data = df[df["compound"] == dye].sort_values("pH")

    ph_values = data["pH"].to_numpy()

    spectra = data.iloc[:, 2:].to_numpy(dtype=float)

    colours = []

    for spectrum in spectra:

        result = absorbance_to_colour(wavelengths, spectrum)

        colours.append(result["hex"])

    palettes[dye] = (ph_values, colours)


# -----------------------------------
# ARTWORK 1: THE CHEMICAL GARDEN
# -----------------------------------

background = "#F8F5ED"

fig, ax = plt.subplots(figsize=(10, 10))

fig.patch.set_facecolor(background)

ax.set_facecolor(background)

positions = [
    (-1.35, 1.4),
    (1.35, 1.4),
    (-1.35, -1.2),
    (1.35, -1.2)
]

for (dye, palette), (cx, cy) in zip(
    palettes.items(), positions
):

    ph_values, colours = palette

    n_petals = len(colours)

    for i, colour in enumerate(colours):

        angle = np.pi / 2 - (2 * np.pi * i / n_petals)

        t = np.linspace(0, 2 * np.pi, 200)

        # Petal geometry
        x = 0.55 + 0.45 * np.cos(t)
        y = 0.13 * np.sin(t)

        # Rotate the petal
        X = cx + x * np.cos(angle) - y * np.sin(angle)
        Y = cy + x * np.sin(angle) + y * np.cos(angle)

        petal = Polygon(
            np.column_stack([X, Y]),
            closed=True,
            facecolor=colour,
            edgecolor="none"
        )

        ax.add_patch(petal)

    centre = plt.Circle(
        (cx, cy),
        0.15,
        color=colours[len(colours) // 2]
    )

    ax.add_patch(centre)

    ax.text(
        cx,
        cy - 1.2,
        dye,
        ha="center",
        fontsize=12,
        fontfamily="serif"
    )

ax.set_xlim(-2.65, 2.65)
ax.set_ylim(-2.7, 2.55)
ax.set_aspect("equal")
ax.axis("off")

plt.savefig(
    output / "chemical_garden.png",
    dpi=300,
    bbox_inches="tight",
    facecolor=background
)

plt.show()


# -----------------------------------
# ARTWORK 2: THE COLOUR ATLAS
# -----------------------------------

fig, ax = plt.subplots(figsize=(12, 5))

fig.patch.set_facecolor(background)

for row, (dye, palette) in enumerate(palettes.items()):

    ph_values, colours = palette

    for col, colour in enumerate(colours):

        rectangle = Rectangle(
            (col, -row),
            0.95,
            0.8,
            facecolor=colour,
            edgecolor="none"
        )

        ax.add_patch(rectangle)

    ax.text(
        -0.2,
        -row + 0.4,
        dye,
        ha="right",
        va="center",
        fontsize=11
    )

for col, ph in enumerate(ph_values):

    ax.text(
        col + 0.475,
        1,
        f"{ph:g}",
        ha="center",
        fontsize=10
    )

ax.set_xlim(-3, 11)
ax.set_ylim(-3.3, 1.5)
ax.set_title("A Chemical Colour Atlas", fontsize=18)
ax.axis("off")

plt.savefig(
    output / "chemical_colour_atlas.png",
    dpi=300,
    bbox_inches="tight",
    facecolor=background
)

plt.show()

print("Artworks saved in:", output)