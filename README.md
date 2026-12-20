# Sweat Colour Study

**Computational screening of pH-responsive colourants for sweat-sensing textiles**

An independent application-oriented analysis of published experimental absorbance spectra by Rijak Kaur Sarla, Chemical Engineering undergraduate, IIPE Visakhapatnam.

## Research question

Which pH-responsive colourants offer a distinguishable colour response in the selected pH interval of 4.5–6.5, and how reliably can their spectral and colour responses be predicted?

The study compares four colourants using measured solution spectra, linear interpolation, equilibrium-based spectral modelling, perceptual colour differences and leave-one-pH-out cross-validation. It does not establish performance on fabric or in real sweat.

## Dataset

The upstream [DyeDactic](https://github.com/colorifix/DyeDactic) dataset (`data/pigment_ph_SI.csv`) provides 44 experimental spectra: four colourants, eleven pH conditions (2–12), and 211 absorbance measurements per spectrum (380–800 nm in 2 nm steps).

The dataset labels the orcein sample as alpha-hydroxyorcein; the paper discusses experimental orcein as a mixture, so it should not be interpreted as a verified pure component.

## Methodology

1. Explore experimental absorption spectra and interpolate spectra at intermediate pH values.
2. Convert absorbance to absorptance, (1-10^{-A}), clipping negative absorbance values; normalise peak visible absorptance and calculate modelled transmittance.
3. Integrate the modelled transmitted spectrum with D65 illumination and CIE 1931 colour matching functions; convert the resulting XYZ values to display RGB using gamut handling and the sRGB transfer function.
4. Fit single- and two-transition equilibrium models at 560 nm for quinalizarin and assess predictive performance using withheld pH measurements.
5. Fit a two-component full-spectrum model using a grid search over apparent pKa and least-squares estimation of component spectra.
6. Compare linear interpolation and equilibrium predictions using spectral RMSE and CIEDE2000 colour error.
7. Estimate local colour sensitivity as adjacent-pH CIEDE2000 difference divided by the pH step.

## Preliminary results

Reported outputs from the completed local analysis (not yet independently reproduced in this repository):

| Colourant | Apparent pKa | Linear endpoint ΔE00 | Equilibrium endpoint ΔE00 |
| --- | ---: | ---: | ---: |
| Quinalizarin | 6.750 | 45.581 | 47.041 |
| Alpha-hydroxyorcein | 6.525 | 28.614 | 33.062 |
| Biliverdin | 5.775 | 6.870 | 2.840 |
| Emodin | 7.350 | 22.889 | 32.384 |

Endpoint differences compare predicted colours at pH 4.5 and 6.5.

### Application-specific validation

Mean perceptual colour prediction error at the two withheld measured conditions (pH 5 and 6):

| Colourant | Linear ΔE00 error | Equilibrium ΔE00 error | Reduction (%) |
| --- | ---: | ---: | ---: |
| Quinalizarin | 20.963 | 12.867 | 38.624 |
| Alpha-hydroxyorcein | 7.646 | 3.672 | 51.980 |
| Biliverdin | 2.893 | 3.135 | -8.371 |
| Emodin | 10.168 | 6.445 | 36.619 |

For quinalizarin, linear interpolation achieved lower mean full-spectrum cross-validation RMSE across all interior measured pH values (0.05465 versus 0.06677). The equilibrium approach performed better at pH 5 and 6. These two local validation conditions alone do not establish superiority throughout the selected pH interval.

Quinalizarin displayed the largest predicted endpoint colour difference. Alpha-hydroxyorcein showed a smaller response but lower local prediction error. These are separate screening criteria.

## Dataset representations

- **Chemical Garden:** four flowers represent the four colourants, with eleven petals per flower corresponding to measured pH 2–12. Petal colours are calculated from the corresponding experimental absorbance spectra; geometry is defined mathematically.
- **Chemical Colour Atlas:** a complementary grid of the calculated colours across measured pH and colourants.

Both are data visualisations, not photographs of dyed textiles.

## Limitations and next steps

The colour-rendering pipeline uses normalisation and simplified viewing assumptions; it does not fully remove concentration or optical path length effects. The fitted component spectra and apparent pKa parameters are mathematical model estimates rather than experimentally verified isolated molecular species. No new spectroscopy, artificial-sweat testing, fabric dyeing, skin compatibility or durability tests were conducted.

Future work could investigate inverse colour-to-pH calibration, uncertainty, lighting, substrate effects, reversibility and validation using artificial sweat.

## Repository status

This README documents the reported analysis. The original local Python scripts and generated visualisations are pending upload; reproducibility has not yet been verified against the repository contents.

## References and attribution

- Karlov, D. S., Marques, R., Wheatley, R. J. & Hirst, J. D. (2026). [DyeDactic workflow to predict halochromism of biosynthetic colourants](https://doi.org/10.1038/s42004-025-01881-9). *Communications Chemistry*, 9, 79.
- [Original DyeDactic repository, data and upstream workflow](https://github.com/colorifix/DyeDactic).

This project reuses published experimental data and adapts spectral colour-conversion methods. Python development and troubleshooting were assisted by AI. All upstream data and code remain subject to their original licensing and attribution requirements.
