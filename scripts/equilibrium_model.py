import numpy as np
import matplotlib.pyplot as plt

ph = np.linspace(2, 12, 200)

pka = 5.5

deprotonated = 1 / (1 + 10 ** (pka - ph))

protonated = 1 - deprotonated

plt.plot(ph, protonated, label="Protonated")
plt.plot(ph, deprotonated, label="Deprotonated")

plt.axvspan(4.5, 6.5, color="orange", alpha=0.15,
            label="Sweat pH range")

plt.axvline(pka, linestyle="--", color="black",
            label="pKa")

plt.xlabel("pH")
plt.ylabel("Fraction of dye")
plt.title("Acid–Base Equilibrium")
plt.legend()
plt.show()
import pandas as pd

df = pd.read_csv(
    r"C:\Users\sarla\OneDrive\Documents\ChatGPT\Personal content\sweat-colour-study\upstream\DyeDactic\data\pigment_ph_SI.csv"
)

q = df[df["compound"] == "Quinalizarin"]

q = q.sort_values("pH")

ph_exp = q["pH"].to_numpy()

A_exp = q["560 nm"].to_numpy()


plt.plot(ph_exp, A_exp, "o-", label="Experimental data")

plt.xlabel("pH")
plt.ylabel("Absorbance at 560 nm")
plt.title("Quinalizarin: Absorbance vs pH")
plt.grid(alpha=0.2)
plt.legend()
plt.show()
from scipy.optimize import curve_fit

def equilibrium(ph, A_protonated, A_deprotonated, pka):
    fraction = 1 / (1 + 10 ** (pka - ph))

    return A_protonated + (
        A_deprotonated - A_protonated
    ) * fraction


parameters, covariance = curve_fit(
    equilibrium,
    ph_exp,
    A_exp,
    p0=[0.05, 0.85, 6.5]
)

print(parameters)

A_protonated, A_deprotonated, pka = parameters

print("Apparent pKa:", pka)
A_pred = equilibrium(ph_exp, *parameters)

rmse = np.sqrt(np.mean((A_exp - A_pred) ** 2))

print("RMSE:", rmse)

ph_model = np.linspace(2, 12, 200)

A_model = equilibrium(ph_model, *parameters)

plt.scatter(ph_exp, A_exp, label="Experimental")
plt.plot(ph_model, A_model, color="red", label="Fitted model")
plt.axvline(pka, linestyle="--", label="Apparent pKa")

plt.xlabel("pH")
plt.ylabel("Absorbance at 560 nm")
plt.legend()
plt.show()
def two_transition(ph, A0, A1, A2, pka1, pka2):

    r1 = 10 ** (ph - pka1)
    r2 = 10 ** (ph - pka2)

    denominator = 1 + r1 + r1 * r2

    f0 = 1 / denominator
    f1 = r1 / denominator
    f2 = r1 * r2 / denominator

    return A0*f0 + A1*f1 + A2*f2
parameters2, covariance2 = curve_fit(
    two_transition,
    ph_exp,
    A_exp,
    p0=[0.05, 0.60, 0.85, 6.5, 10.5],
    bounds=(
        [0, 0, 0, 4, 9],
        [np.inf, np.inf, np.inf, 9, 13]
    )
)

A0, A1, A2, pka1, pka2 = parameters2

print("First apparent pKa:", pka1)
print("Second apparent pKa:", pka2)
A_model2 = two_transition(ph_model, *parameters2)

plt.scatter(ph_exp, A_exp, label="Experimental")

plt.plot(ph_model, A_model,
         color="red", label="Single transition")

plt.plot(ph_model, A_model2,
         color="green", label="Two transitions")

plt.xlabel("pH")
plt.ylabel("Absorbance at 560 nm")
plt.title("Comparison of Equilibrium Models")
plt.legend()
plt.show()
pred1 = equilibrium(ph_exp, *parameters)
pred2 = two_transition(ph_exp, *parameters2)

rmse1 = np.sqrt(np.mean((A_exp - pred1)**2))
rmse2 = np.sqrt(np.mean((A_exp - pred2)**2))

print("Single-transition RMSE:", rmse1)
print("Two-transition RMSE:", rmse2)
errors_linear = []
errors_single = []
errors_double = []

for i in range(1, len(ph_exp) - 1):

    ph_test = ph_exp[i]
    A_test = A_exp[i]

    ph_train = np.delete(ph_exp, i)
    A_train = np.delete(A_exp, i)

    # Linear interpolation
    pred_linear = np.interp(
        ph_test, ph_train, A_train
    )

    # Fit single-transition model
    p1, _ = curve_fit(
        equilibrium,
        ph_train,
        A_train,
        p0=[0.05, 0.85, 6.5],
        maxfev=10000
    )

    pred_single = equilibrium(ph_test, *p1)

    # Fit two-transition model
    p2, _ = curve_fit(
        two_transition,
        ph_train,
        A_train,
        p0=[0.05, 0.60, 0.85, 6.5, 10.5],
        bounds=(
            [0, 0, 0, 4, 9],
            [np.inf, np.inf, np.inf, 9, 13]
        ),
        maxfev=10000
    )

    pred_double = two_transition(ph_test, *p2)

    errors_linear.append((A_test - pred_linear)**2)
    errors_single.append((A_test - pred_single)**2)
    errors_double.append((A_test - pred_double)**2)

    print(f"pH {ph_test}: Actual = {A_test:.4f}, "
          f"Linear = {pred_linear:.4f}, "
          f"Single = {pred_single:.4f}, "
          f"Double = {pred_double:.4f}")
    cv_linear = np.sqrt(np.mean(errors_linear))
cv_single = np.sqrt(np.mean(errors_single))
cv_double = np.sqrt(np.mean(errors_double))

print("Linear interpolation CV RMSE:", cv_linear)
print("Single-transition CV RMSE:", cv_single)
print("Two-transition CV RMSE:", cv_double)

validation_ph = ph_exp[1:-1]

mask = (validation_ph >= 4.5) & (validation_ph <= 6.5)

local_linear = np.sqrt(
    np.mean(np.array(errors_linear)[mask])
)

local_single = np.sqrt(
    np.mean(np.array(errors_single)[mask])
)

local_double = np.sqrt(
    np.mean(np.array(errors_double)[mask])
)

print("Sweat-range Linear RMSE:", local_linear)
print("Sweat-range Single RMSE:", local_single)
print("Sweat-range Double RMSE:", local_double)
q = df[df["compound"] == "Quinalizarin"]
q = q.sort_values("pH")

ph_exp = q["pH"].to_numpy(dtype=float)

wavelengths = q.columns[2:].str.replace(
    " nm", ""
).astype(float).to_numpy()

spectra = q.iloc[:, 2:].to_numpy(dtype=float)

print(spectra.shape)
def population_matrix(ph, pka):

    f1 = 1 / (1 + 10 ** (pka - ph))
    f0 = 1 - f1

    return np.column_stack([f0, f1])
F = population_matrix(ph_exp, 6.5)

print(F)
print(F.shape)
S, _, _, _ = np.linalg.lstsq(
    F, spectra, rcond=None
)

print(S.shape)
pka_values = np.linspace(2, 12, 401)

errors = []

for candidate in pka_values:

    F = population_matrix(ph_exp, candidate)

    S, _, _, _ = np.linalg.lstsq(
        F, spectra, rcond=None
    )

    predicted = F @ S

    sse = np.sum((spectra - predicted)**2)

    errors.append(sse)

best_index = np.argmin(errors)

best_pka = pka_values[best_index]

print("Best full-spectrum apparent pKa:", best_pka)
plt.plot(pka_values, errors)

plt.axvline(best_pka, color="red",
            linestyle="--", label="Best apparent pKa")

plt.xlabel("Candidate pKa")
plt.ylabel("Sum of Squared Errors")
plt.title("Full-Spectrum Equilibrium Optimisation")
plt.legend()
plt.show()
F_best = population_matrix(ph_exp, best_pka)

S_best, _, _, _ = np.linalg.lstsq(
    F_best, spectra, rcond=None
)

target_ph = np.array([4.5, 6.5])

F_target = population_matrix(target_ph, best_pka)

predicted_spectra = F_target @ S_best

A45_equilibrium = predicted_spectra[0]
A65_equilibrium = predicted_spectra[1]
plt.plot(wavelengths, A45_equilibrium,
         label="pH 4.5")

plt.plot(wavelengths, A65_equilibrium,
         label="pH 6.5")

plt.xlabel("Wavelength (nm)")
plt.ylabel("Predicted absorbance")
plt.title("Equilibrium-Based Sweat pH Spectra")
plt.legend()
plt.show()

A4 = spectra[ph_exp == 4][0]
A5 = spectra[ph_exp == 5][0]
A6 = spectra[ph_exp == 6][0]
A7 = spectra[ph_exp == 7][0]

A45_linear = (A4 + A5) / 2
A65_linear = (A6 + A7) / 2
plt.figure(figsize=(9, 5))

plt.plot(wavelengths, A45_linear,
         "--", label="Linear pH 4.5")

plt.plot(wavelengths, A45_equilibrium,
         label="Equilibrium pH 4.5")

plt.plot(wavelengths, A65_linear,
         "--", label="Linear pH 6.5")

plt.plot(wavelengths, A65_equilibrium,
         label="Equilibrium pH 6.5")

plt.xlabel("Wavelength (nm)")
plt.ylabel("Absorbance")
plt.title("Comparison of Spectral Prediction Methods")
plt.legend()
plt.show()
from common import absorbance_to_colour, ciede2000

c45_linear = absorbance_to_colour(
    wavelengths, A45_linear
)

c65_linear = absorbance_to_colour(
    wavelengths, A65_linear
)

c45_eq = absorbance_to_colour(
    wavelengths, A45_equilibrium
)

c65_eq = absorbance_to_colour(
    wavelengths, A65_equilibrium
)
de_linear = ciede2000(
    c45_linear["lab"], c65_linear["lab"]
)

de_equilibrium = ciede2000(
    c45_eq["lab"], c65_eq["lab"]
)

print("Linear interpolation Delta E:", de_linear)

print("Equilibrium model Delta E:", de_equilibrium)
fig, ax = plt.subplots(2, 2, figsize=(8, 6))

colours = [
    [c45_linear, c65_linear],
    [c45_eq, c65_eq]
]

labels = [
    ["Linear - pH 4.5", "Linear - pH 6.5"],
    ["Equilibrium - pH 4.5", "Equilibrium - pH 6.5"]
]

for i in range(2):
    for j in range(2):

        ax[i, j].imshow([[colours[i][j]["rgb"]]])
        ax[i, j].set_title(labels[i][j])
        ax[i, j].axis("off")

plt.suptitle("Effect of Prediction Method on Dye Colour")
plt.tight_layout()
plt.show()
def fit_spectrum_model(ph_train, spectra_train):

    best_error = np.inf

    for candidate in np.linspace(2, 12, 401):

        F = population_matrix(ph_train, candidate)

        S, _, _, _ = np.linalg.lstsq(
            F, spectra_train, rcond=None
        )

        predicted = F @ S

        sse = np.sum((spectra_train - predicted)**2)

        if sse < best_error:

            best_error = sse
            fitted_pka = candidate
            fitted_S = S

    return fitted_pka, fitted_S
results_cv = []

for i in range(1, len(ph_exp) - 1):

    ph_test = ph_exp[i]

    actual = spectra[i]

    ph_train = np.delete(ph_exp, i)

    spectra_train = np.delete(spectra, i, axis=0)

    # Linear interpolation between neighbouring spectra
    weight = (ph_test - ph_exp[i-1]) / (
        ph_exp[i+1] - ph_exp[i-1]
    )

    predicted_linear = (
        (1 - weight) * spectra[i-1]
        + weight * spectra[i+1]
    )

    # Fit equilibrium model without the withheld spectrum
    fitted_pka, fitted_S = fit_spectrum_model(
        ph_train, spectra_train
    )

    predicted_eq = (
        population_matrix(
            np.array([ph_test]), fitted_pka
        ) @ fitted_S
    )[0]

    rmse_linear = np.sqrt(
        np.mean((actual - predicted_linear)**2)
    )

    rmse_eq = np.sqrt(
        np.mean((actual - predicted_eq)**2)
    )

    actual_colour = absorbance_to_colour(wavelengths, actual)

    linear_colour = absorbance_to_colour(wavelengths, predicted_linear)

    eq_colour = absorbance_to_colour(wavelengths, predicted_eq)

    error_linear_colour = ciede2000(
        actual_colour["lab"], linear_colour["lab"]
    )

    error_eq_colour = ciede2000(
        actual_colour["lab"], eq_colour["lab"]
    )

    results_cv.append({
        "pH": ph_test,
        "Linear RMSE": rmse_linear,
        "Equilibrium RMSE": rmse_eq,
        "Fitted pKa": fitted_pka,
        "Linear Colour Error": error_linear_colour,
        "Equilibrium Colour Error": error_eq_colour
    })


cv_df = pd.DataFrame(results_cv)

print(cv_df.round(4).to_string(index=False))

print("Mean Linear Colour Error:",
      cv_df["Linear Colour Error"].mean())

print("Mean Equilibrium Colour Error:",
      cv_df["Equilibrium Colour Error"].mean())

sweat_cv = cv_df[
    (cv_df["pH"] >= 4.5) &
    (cv_df["pH"] <= 6.5)
]

print("Sweat-range Linear Colour Error:",
      sweat_cv["Linear Colour Error"].mean())

print("Sweat-range Equilibrium Colour Error:",
      sweat_cv["Equilibrium Colour Error"].mean())
all_results = []

for dye in df["compound"].unique():

    dye_data = df[df["compound"] == dye]
    dye_data = dye_data.sort_values("pH")

    dye_ph = dye_data["pH"].to_numpy(dtype=float)

    dye_spectra = dye_data.iloc[:, 2:].to_numpy(dtype=float)

    print("Processing:", dye)
    fitted_pka, fitted_S = fit_spectrum_model(
        dye_ph, dye_spectra
    )

    target_ph = np.array([4.5, 6.5])

    predicted_eq = (
        population_matrix(target_ph, fitted_pka)
        @ fitted_S
    )
    A4 = dye_spectra[dye_ph == 4][0]
    A5 = dye_spectra[dye_ph == 5][0]
    A6 = dye_spectra[dye_ph == 6][0]
    A7 = dye_spectra[dye_ph == 7][0]

    A45_linear = (A4 + A5) / 2
    A65_linear = (A6 + A7) / 2
    linear45 = absorbance_to_colour(
        wavelengths, A45_linear
    )

    linear65 = absorbance_to_colour(
        wavelengths, A65_linear
    )

    eq45 = absorbance_to_colour(
        wavelengths, predicted_eq[0]
    )

    eq65 = absorbance_to_colour(
        wavelengths, predicted_eq[1]
    )
    de_linear = ciede2000(
        linear45["lab"], linear65["lab"]
    )

    de_eq = ciede2000(
        eq45["lab"], eq65["lab"]
    )

    all_results.append({
        "Dye": dye,
        "Apparent pKa": fitted_pka,
        "Linear Delta E": de_linear,
        "Equilibrium Delta E": de_eq,
        "Difference": de_eq - de_linear
    })
    comparison_df = pd.DataFrame(all_results)

print(comparison_df.round(3).to_string(index=False))
comparison_df.plot(
    x="Dye",
    y=["Linear Delta E", "Equilibrium Delta E"],
    kind="bar",
    figsize=(10, 5)
)

plt.ylabel("CIEDE2000 Colour Difference")
plt.title("Effect of Spectral Prediction Method on Dye Ranking")
plt.xticks(rotation=15)
plt.tight_layout()
plt.show()
validation_results = []

for dye in df["compound"].unique():

    dye_data = df[df["compound"] == dye].sort_values("pH")

    ph = dye_data["pH"].to_numpy(dtype=float)
    A = dye_data.iloc[:, 2:].to_numpy(dtype=float)

    for i in range(1, len(ph) - 1):

        actual = A[i]

        # Linear interpolation
        weight = (ph[i] - ph[i-1]) / (ph[i+1] - ph[i-1])

        linear_prediction = (
            (1 - weight) * A[i-1] + weight * A[i+1]
        )

        # Equilibrium prediction
        ph_train = np.delete(ph, i)
        A_train = np.delete(A, i, axis=0)

        fitted_pka, fitted_S = fit_spectrum_model(
            ph_train, A_train
        )

        eq_prediction = (
            population_matrix(
                np.array([ph[i]]), fitted_pka
            ) @ fitted_S
        )[0]

        # Convert spectra to colours
        actual_colour = absorbance_to_colour(wavelengths, actual)
        linear_colour = absorbance_to_colour(wavelengths, linear_prediction)
        eq_colour = absorbance_to_colour(wavelengths, eq_prediction)

        linear_error = ciede2000(
            actual_colour["lab"], linear_colour["lab"]
        )

        eq_error = ciede2000(
            actual_colour["lab"], eq_colour["lab"]
        )

        validation_results.append({
            "Dye": dye,
            "pH": ph[i],
            "Linear Colour Error": linear_error,
            "Equilibrium Colour Error": eq_error
        })

validation_df = pd.DataFrame(validation_results)

# Compare prediction errors inside sweat pH range
sweat_validation = validation_df[
    validation_df["pH"].between(4.5, 6.5)
]

summary = sweat_validation.groupby("Dye")[
    ["Linear Colour Error", "Equilibrium Colour Error"]
].mean()

summary["Improvement (%)"] = (
    (summary["Linear Colour Error"]
     - summary["Equilibrium Colour Error"])
    / summary["Linear Colour Error"]
) * 100

print(summary.round(3).to_string())
ph_grid = np.linspace(4.5, 6.5, 9)

plt.figure(figsize=(10, 6))

for dye in df["compound"].unique():

    dye_data = df[df["compound"] == dye].sort_values("pH")

    dye_ph = dye_data["pH"].to_numpy(dtype=float)
    dye_spectra = dye_data.iloc[:, 2:].to_numpy(dtype=float)

    pka, S = fit_spectrum_model(dye_ph, dye_spectra)

    predicted_spectra = population_matrix(ph_grid, pka) @ S

    labs = []

    for spectrum in predicted_spectra:

        colour = absorbance_to_colour(wavelengths, spectrum)

        labs.append(colour["lab"])

    sensitivity = []

    for i in range(len(ph_grid) - 1):

        delta_e = ciede2000(labs[i], labs[i + 1])

        delta_ph = ph_grid[i + 1] - ph_grid[i]

        sensitivity.append(delta_e / delta_ph)

    midpoints = (ph_grid[:-1] + ph_grid[1:]) / 2

    plt.plot(midpoints, sensitivity, marker="o", label=dye)

plt.xlabel("pH")
plt.ylabel("Colour sensitivity (ΔE00 per pH unit)")
plt.title("Predicted Colour Sensitivity Across Sweat pH")
plt.legend()
plt.grid(alpha=0.3)
plt.tight_layout()
plt.show()