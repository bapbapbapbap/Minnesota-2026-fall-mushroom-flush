# Spore measurements: *Pholiota spumosa* (slender pholiota)

Field-stop-calibrated phone micrography of the slender pholiota collection in
*Fall Flush at Saint John's Arboretum (2026)*. By Jacob Hadjiyanis, assisted by Claude. CC BY 4.0.

**Result (pilot, n = 3):** three clean spores from a dry print average **5.42 × 3.89 µm**, Q 1.41.
Individual spores measure 5.12–5.60 × 3.62–4.37 µm. The 95% CI of the mean is 4.76–6.09 µm (length)
and 2.85–4.92 µm (width). Of 215 candidate spots in the frame, only these three are single, in focus
and not overlapping. The earlier uncalibrated estimate in the iNaturalist notes (7–9 × 5 µm) is not
supported. A dispersed mount is needed to reach n ≈ 30.

![The three clean spores, each with its fitted ellipse and a 5 µm scale bar](figures/clean_spores.png)

## Specimen

- **Observations:** [iNaturalist 412858244](https://www.inaturalist.org/observations/412858244), follow-up [iNaturalist 413245827](https://www.inaturalist.org/observations/413245827). Field photos are in [`photos.csv`](../../photos.csv) under *Pholiota spumosa*.
- **Field characters:** viscid caps, hollow stems, fuzzy base. Clustered in mulch under a young cultivated Freeman maple (*Acer* × *freemanii*).
- **Spore print:** cinnamon brown, on a split black/white surface.
- **Vouchers:** the dried specimen and a mulch sample were kept.

## Methods

**Imaging.** Spores were scraped from the print, mounted dry, and photographed with a handheld Galaxy S24 Ultra through the eyepiece. Camera: main lens, 6.3 mm f/1.7, 1× zoom. Objective: Olympus Plan 40× / 0.65 (∞/0.17, OFN20), brightfield. The frame measured is `photos/20261203_113325.jpg` (3 Dec 2026). The other two frames are the same field:

- `photos/20261203_113328.jpg` was a few seconds later.
- `photos/20261203_113257.jpg` was shot lens-to-lens and is heavily vignetted.

**Calibration.** The eyepiece field stop is visible in the photo as a sharp ring. At the specimen, its diameter is the field number divided by the objective magnification:

    µm/px = (FN × 1000 / M_obj) / D_ring = (20 × 1000 / 40) / 2552.1 px = 0.1959 µm/px

The ring is fit with a circle through 279 edge points (residual sd 1.7 px). The eyepiece FN was not read off the barrel, so FN20 is assumed (see Uncertainty).

**Measurement** (`code/measure_spores.py`):

1. All analysis uses the green channel, normalised by its smoothed background. Green is sampled twice as densely as red or blue on a Bayer sensor, so it is the sharpest channel and least affected by colour fringing.
2. Candidate spores are found by Laplacian-of-Gaussian blob detection inside the lit field.
3. From each candidate, 48 rays are cast. On each ray, the edge is where brightness climbs from the spore's dark rim back toward background, taken at 30%, 50% and 70% of that rise. Rays that run into a neighbour are dropped, so a spore touching others is fit from its free outline.
4. An ellipse is fit with RANSAC and refit by direct least squares (Fitzgibbon et al. 1999). Length and width are its major and minor axes at the 50% edge.

**Clean-spore criteria.** A spore was counted only if it passed both checks:

- **Automatic fit:** at least 14 inlier rays out of 48, RMS residual under 0.8 px, no uncovered arc over 150°, and plausible size and Q.
- **Visual check:** on an unannotated close-up of the raw pixels (`figures/candidates_raw.jpg`), it is one spore, in focus, and not stacked on or under another. The ellipses are left off this view so the fit can't bias the call.

Of 215 candidate spots, 38 passed the automatic fit and 3 passed the visual check.

## Results

| Spore | Candidate id | Position (x, y px) | Length (µm) | Width (µm) | Q | Inlier rays (of 48) | Largest uncovered arc | Fit RMS (px) |
|---|---|---|---|---|---|---|---|---|
| A | 5 | 648, 1552 | 5.12 | 4.37 | 1.17 | 39 | 67° | 0.39 |
| B | 8 | 1428, 1559 | 5.60 | 3.67 | 1.53 | 43 | 22° | 0.47 |
| C | 27 | 1479, 1897 | 5.56 | 3.62 | 1.53 | 32 | 128° | 0.35 |
| **Mean (sd)** | | | **5.42 (0.27)** | **3.89 (0.42)** | **1.41 (0.21)** | | | |
| **95% CI of mean** | | | **4.76–6.09** | **2.85–4.92** | | | | |

The CI uses the t-distribution with 2 degrees of freedom (t = 4.30). No CI is given for Q, because with n = 3 its lower bound falls below 1. A's low Q may mean it is tilted toward end-on, which would make its length read short. C's lower edge touches a neighbour, so it was fit from its free upper outline.

The other 35 automatic fits were rejected at the visual check:

- **Stacked or overlapping pairs** read as one spore. This includes the elongated spot at (755, 1518), which an earlier draft counted as a single 6.85 × 3.82 µm spore.
- **Spores inside clumps**, where the outline merges with neighbours.
- **Out-of-focus spores**, where blur inflates the outline.
- **End-on or partial views.**
- **One clean side-view spore at (950, 1560).** It is bean-shaped and low in contrast, so an ellipse is the wrong model for it.

Including rejected fits pushes the mean up: the 14 fits from an earlier, stricter automatic pass average 7.0 × 4.6 µm. Merged pairs and blur can only add size, so the clean subset is the less biased estimate.

## Uncertainty

The two biggest errors are sample size (±12% on mean length) and field number (±10%). Both systematics below are kept out of the CI.

| Source | Mean length (µm) | Mean width (µm) | How to remove it |
|---|---|---|---|
| Sampling, n = 3 (95% CI) | 4.76–6.09 | 2.85–4.92 | Measure about 30 spores |
| Edge definition (30% / 70% of rim rise) | 5.09–5.75 | 3.70–4.11 | Oil immersion at 100×; stage micrometer imaged the same way |
| Eyepiece field number FN18–FN22 (×0.90–×1.10) | 4.88–5.97 | 3.50–4.28 | Read the FN engraved on the eyepiece |
| Colour channel (green vs RGB mean, spores A and B) | < 0.1 | < 0.03 | — |
| Field-stop ring fit | ±0.01% | ±0.01% | — |

**Selection bias.** Spores inside clumps are never measured, so the sample is loose spores and clump edges. There is no known reason these would differ in size, but they are not a random sample.

**Resolution.** At NA 0.65 the diffraction limit is about 0.4–0.5 µm in green light, the same order as the edge-definition band. Sampling is 0.2 µm/px, so more camera megapixels would not add real detail. Dry mounts add refraction at the spore wall, so dry and wet (KOH) measurements are not directly comparable.

## Next steps

- [ ] Make a dispersed wet mount (water or KOH under a coverslip) to get ≥ 30 isolated spores.
- [ ] Use the 100× / 1.25 oil objective: about twice the resolution, and 2.5× the image scale. The field becomes 200 µm across at FN20.
- [ ] Read the eyepiece FN and rerun with `--fn`.
- [ ] Photograph a stage micrometer through the same setup to check the field-stop calibration.
- [ ] Do a gill squash for pleurocystidia, cheilocystidia and chrysocystidia, and look for a germ pore at 100×.

## Reproduce

Requires Python 3 with NumPy, SciPy, scikit-image and Pillow.

    cd code
    python3 measure_spores.py ../photos/20261203_113325.jpg --fn 20 --obj 40 --keep 5 8 27

This rewrites `data/` (`candidates.csv`, `clean_spores.csv`, `summary.txt`) and `figures/` (`candidates_fits.jpg`, `candidates_raw.jpg`, `clean_spores.png`). Candidate ids are deterministic for a given photo (seeded RANSAC). For a new photo, run without `--keep`, check `figures/candidates_raw.jpg`, then rerun with the ids that pass. `code/spore_measure.py` holds the field-stop fit, ray edges and ellipse fit used here, plus the first-pass measurer.

## References

1. Hadjiyanis J (2026). *Fall Flush at Saint John's Arboretum (2026)*. Zenodo. CC BY 4.0. doi:[10.5281/zenodo.24735471](https://doi.org/10.5281/zenodo.24735471)
2. Fitzgibbon A, Pilu M, Fisher RB (1999). Direct least square fitting of ellipses. *IEEE Trans. Pattern Anal. Mach. Intell.* 21(5): 476–480.
3. Fischler MA, Bolles RC (1981). Random sample consensus: a paradigm for model fitting with applications to image analysis and automated cartography. *Commun. ACM* 24(6): 381–395.
4. Lindeberg T (1998). Feature detection with automatic scale selection. *Int. J. Comput. Vis.* 30(2): 79–116.
