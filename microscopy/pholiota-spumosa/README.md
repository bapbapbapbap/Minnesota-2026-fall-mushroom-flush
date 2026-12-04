# Spore measurements: *Pholiota spumosa* (slender pholiota)

Field-stop-calibrated phone micrography of the slender pholiota collection in
*Fall Flush at Saint John's Arboretum (2026)*. By Jacob Hadjiyanis, assisted by Claude. CC BY 4.0.

**Write-up:** [`writeup/Pholiota-spumosa-spores.pdf`](writeup/Pholiota-spumosa-spores.pdf) (doi:[10.5281/zenodo.24811124](https://doi.org/10.5281/zenodo.24811124)) gives the result, method and math, figures, uncertainty, identification, and how the spores fall. Built by `code/writeup_figures.py` and `code/writeup_pdf.py` from the data below.

**Result (n = 111, 100× oil, water mount, 200 MP camera original):** spores (6.04–)6.2–7.7(–7.90) × (3.76–)3.8–4.4(–4.65) µm,
mean **6.90 × 4.10 µm**, Q 1.54–1.87, mean Q **1.68**. The range is the 5th–95th percentile, with the extremes in brackets.
The 95% CI of the mean is 6.82–6.98 µm (length) and 4.06–4.13 µm (width).
This supersedes the n = 114 run on the chat copy of the same frame (6.88 × 4.13 µm); see [200 MP rerun](#200-mp-rerun-camera-original).

This matches published *P. spumosa*. Smith & Hesler (1968) give 7–9 × 4–4.5 µm, and they note that most
North American herbarium collections under the name measure 5.5–8 × 4–4.5 µm. Spores alone do not
separate *P. spumosa* from the rest of the "spumosa complex", so cystidia are still needed (see Next steps).

![Length vs width of 111 spores from the 200 MP original, with the 40× pilot and published ranges](100x-water-200mp/figures/spore_LW.png)

## Specimen

- **Observations:** [iNaturalist 412858244](https://www.inaturalist.org/observations/412858244), follow-up [iNaturalist 413245827](https://www.inaturalist.org/observations/413245827). Field photos are in [`photos.csv`](../../photos.csv) under *Pholiota spumosa*.
- **Field characters:** viscid caps, hollow stems, fuzzy base. Clustered in mulch under a young cultivated Freeman maple (*Acer* × *freemanii*).
- **Spore print:** cinnamon brown, on a split black/white surface.
- **Vouchers:** the dried specimen and a mulch sample were kept.

## Equipment

- **Microscope:** Evident (Olympus) CX23 (model CX23RTFS2), brightfield.
- **Eyepiece:** 10×, field number 20 (engraved "10X/20"; read 3 Dec 2026).
- **Objectives used:** Plan 100× oil (main result); Plan 40× / 0.65 (pilot).
- **Camera:** Samsung Galaxy S24 Ultra, handheld at the eyepiece.

## First 100× run: chat copy, n = 114 (3 Dec 2026, evening; superseded by the 200 MP rerun)

**Mount.** Spores from the print, dispersed in water under a coverslip. The field is well spread:
most spores are single and lie flat in face or profile view.

**Photo.** `photos/20261203_evening_100x_oil_water.jpg`. This is the copy sent through chat
(1659 × 2212 px, recompressed, camera metadata stripped), not the camera original. Sampling is
still 0.167 µm/px, finer than the pilot's 0.196 µm/px. The original should replace it when available.

**Calibration.** At 100× the lit disc sits well inside the field stop, so the default field-stop search
(`field_stop`) locks onto the soft edge of the light instead of the ring. It returned a 92 px residual.
The ring was found instead as a thin line by `field_stop_radial` (`--ring-guess`): 159 edge points,
residual sd 0.33 px, diameter 1196.2 px.

    µm/px = (FN × 1000 / M_obj) / D_ring = (20 × 1000 / 100) / 1196.2 px = 0.1672 µm/px

**Spores.** 399 candidate spots, 125 automatic fits. 11 were rejected by eye on `100x-water/figures/candidates_raw.jpg`:

| Rejected id | Reason |
|---|---|
| 26, 28 | Touching pair read as one |
| 18, 79, 117 | Out of focus, or overlapping a blurred neighbour |
| 98 | Fit landed on hyaline debris |
| 16, 62, 71, 105, 109 | Ellipse off the spore outline |

The other **114** were kept. Per-spore data: `100x-water/data/clean_spores.csv`. All fits: `100x-water/figures/candidates_fits.jpg`. Kept spores with ellipses and 5 µm bars: `100x-water/figures/clean_spores.png`.

| | Length (µm) | Width (µm) | Q |
|---|---|---|---|
| Mean (sd) | 6.88 (0.45) | 4.13 (0.19) | 1.67 (0.11) |
| 95% CI of mean | 6.80–6.97 | 4.10–4.17 | 1.65–1.69 |
| 5th–95th percentile | 6.2–7.7 | 3.9–4.5 | 1.5–1.9 |
| Min–max | 5.98–8.28 | 3.81–4.61 | 1.43–2.01 |

### Uncertainty

| Source | Mean length (µm) | Mean width (µm) | Status |
|---|---|---|---|
| Sampling, n = 114 (95% CI) | 6.80–6.97 | 4.10–4.17 | — |
| Edge definition (30% / 70% of rim rise) | 6.78–6.98 | 4.04–4.22 | Diffraction limit at 100× is about the same size |
| Eyepiece field number | — | — | Removed: FN20 read off the eyepiece |
| Nominal objective magnification and field-stop size | probably a few % | probably a few % | Only a stage micrometer can check this |

`data/summary.txt` still prints an FN18–FN22 band; with FN20 confirmed it no longer applies.

## 200 MP rerun (camera original)

**Photo.** `photos/20261203_184155.jpg`: the camera original of the 100× frame, shot in the S24 Ultra's 200 MP mode
(16320 × 12240 px, 9.1 MB, camera EXIF intact; the phone recorded no GPS fix indoors). The chat copy the n = 114 run used is the same frame
downscaled 7.378× and recompressed.

**Calibration.** Field stop 8869.0 px across (`field_stop_radial`, ring guess scaled ×7.378; residual sd 2.1 px, 167 edge points):

    µm/px = (20 × 1000 / 100) / 8869.0 px = 0.02255 µm/px

That is 0.5% finer than the chat copy's ring scaled up (0.02266 µm/px), so lengths read 0.5% shorter from calibration alone.
A difference that size is inside the stage-micrometer systematic below; only a micrometer can say which ring fit is closer.

**Method.** `measure_spores.py --scale 7.3779`: every pixel-based limit (size gates, fit tolerances, ray length, blur, crop size)
is multiplied by the scale, so spores face the same physical tests as before. At `--scale 1` the code reproduces the n = 114 run
byte for byte (`candidates.csv` and `summary.txt` identical). `--match-old` carries the earlier visual check over by position:
an automatic fit here that lands on a spore kept before is kept.

**Spores.** 124 automatic fits. 99 of the 114 earlier spores refit and are kept; the other 15 (earlier ids 1, 15, 19, 23, 49, 51, 80, 83, 97,
103, 114, 121, 122, 123, 125) did not pass the automatic fit at this resolution. 18 fits are new; checked by eye on
the camera original, 12 pass (new ids 1, 11, 12, 13, 23, 24, 25, 28, 41, 97, 111, 117) and 6 fail (26, 110: touching a neighbour;
47: on the contact between two spores; 109, 120: soft or stacked; 60: debris, 3.2 × 2.3 µm). Total **n = 111**.
Pairing: `100x-water-200mp/data/match_old.txt`. Per-spore data: `100x-water-200mp/data/clean_spores.csv`.

| | Length (µm) | Width (µm) | Q |
|---|---|---|---|
| Mean (sd) | 6.90 (0.43) | 4.10 (0.19) | 1.68 (0.11) |
| 95% CI of mean | 6.82–6.98 | 4.06–4.13 | 1.66–1.70 |
| 5th–95th percentile | 6.2–7.7 | 3.8–4.4 | 1.54–1.87 |
| Min–max | 6.04–7.90 | 3.76–4.65 | 1.45–2.01 |

**What the 7× pixels bought.** Same 99 spores, both resolutions: per-spore differences have sd 0.10 µm (length) and 0.03 µm (width);
at equal calibration the means agree within 0.02 µm. The gain is in the edge: the 30%/70% edge-definition band on the means
narrows from 0.21 to 0.16 µm in length and from 0.18 to 0.12 µm in width. More pixels cannot beat the optics: at 0.023 µm/px the frame
is sampled well past what a 100× oil objective resolves (about 0.25 µm), so the original removes the undersampling and
recompression of the chat copy rather than adding detail beyond the lens.

| Source | Mean length (µm) | Mean width (µm) | Status |
|---|---|---|---|
| Sampling, n = 111 (95% CI) | 6.82–6.98 | 4.06–4.13 | — |
| Edge definition (30% / 70%) | 6.81–6.97 | 4.04–4.16 | Narrower than on the chat copy |
| Field-stop fit, chat copy vs original | 0.5% | 0.5% | Inside the next line |
| Nominal objective magnification and field-stop size | probably a few % | probably a few % | Only a stage micrometer can check this |

Reproduce:

    cd code
    python3 measure_spores.py ../photos/20261203_184155.jpg --fn 20 --obj 100 --scale 7.3779 \
        --ring-guess 6322.9 7643.5 4168.5 4721.9 --outdir ../100x-water-200mp \
        --match-old ../100x-water/data/candidates.csv --old-scale 1 --keep 1 11 12 13 23 24 25 28 41 97 111 117
    python3 plot_lw.py 100x-water-200mp
    python3 writeup_figures.py && python3 writeup_pdf.py   # the write-up

## Pilot: 40× dry mount (3 Dec 2026, morning)

Spores scraped from the print, mounted dry, 40× / 0.65. Frame: `photos/20261203_113325.jpg` (the other two frames are the same field).
Outputs are in `data/` and `figures/`. The print sat in a dense clump: of 215 candidate spots,
38 passed the automatic fit and 3 passed the visual check (ids 5, 8, 27).

**Pilot result:** 5.42 × 3.89 µm, Q 1.41 (n = 3; 95% CI 4.76–6.09 × 2.85–4.92 µm).

**This is superseded by the 100× result.** Its mean length is outside the 100× range. Likely causes:

- n = 3. Spore A (Q 1.17) was probably tilted toward end-on, which shortens it.
- Dry mount. Refraction at the spore wall shifts the apparent edge, so dry and wet measurements are not comparable.
- 40× / 0.65 resolves about half as finely as 100× oil, so the edge band is wider.

An earlier version of this README said the uncalibrated estimate in the iNaturalist notes (7–9 × 5 µm)
was not supported. The 100× data supports a length of about 7 µm. The width is about 4 µm, not 5.

## Measurement method (`code/measure_spores.py`)

1. All analysis uses the green channel, normalised by its smoothed background. Green is sampled twice as densely as red or blue on a Bayer sensor, so it is the sharpest channel.
2. Candidate spores are found by Laplacian-of-Gaussian blob detection inside the lit field.
3. From each candidate, 48 rays are cast. On each ray, the edge is where brightness climbs from the spore's dark rim back toward background, taken at 30%, 50% and 70% of that rise. Rays that run into a neighbour are dropped, so a spore touching others is fit from its free outline.
4. An ellipse is fit with RANSAC and refit by direct least squares (Fitzgibbon et al. 1999). Length and width are its major and minor axes at the 50% edge.
5. **Automatic pass:** at least 14 inlier rays of 48, RMS residual under 0.8 px, no uncovered arc over 150°, plausible size and Q.
6. **Visual check:** on the unannotated crops (`candidates_raw.jpg`), each spore must be single, in focus and not stacked. The ids that pass go in `--keep`.

## Next steps

- [ ] Gill squash from the dried specimen for pleurocystidia, cheilocystidia and chrysocystidia. This is what separates *P. spumosa* from the rest of the complex.
- [ ] Look for the germ pore at 100×. Smith & Hesler describe it as distinct, without a truncate apex.
- [x] Replace the chat copy of the 100× photo with the camera original and rerun (done: 200 MP, n = 111).
- [ ] Photograph a stage micrometer through the same setup to check the field-stop calibration.

## Reproduce

Requires Python 3 with NumPy, SciPy, scikit-image, Pillow and Matplotlib.

    cd code
    # 100x, water mount
    python3 measure_spores.py ../photos/20261203_evening_100x_oil_water.jpg --fn 20 --obj 100 \
        --ring-guess 857 1036 565 640 --outdir ../100x-water \
        --keep $(python3 -c "r={16,18,26,28,62,71,79,98,105,109,117}; print(*[i for i in range(1,126) if i not in r])")
    python3 plot_lw.py
    # 40x dry pilot
    python3 measure_spores.py ../photos/20261203_113325.jpg --fn 20 --obj 40 --keep 5 8 27

Candidate ids are deterministic for a given photo (seeded RANSAC). For a new photo, run without `--keep`, check `figures/candidates_raw.jpg`, then rerun with the ids that pass. If the field-stop residual comes out large, pass `--ring-guess` with a rough ring centre and a radius band that brackets the ring.

## References

1. Hadjiyanis J (2026). *Fall Flush at Saint John's Arboretum (2026)*. Zenodo. CC BY 4.0. doi:[10.5281/zenodo.24735471](https://doi.org/10.5281/zenodo.24735471)
2. Smith AH, Hesler LR (1968). *The North American Species of Pholiota*. Hafner, New York. Species 172, *Pholiota spumosa*. [Online edition (MykoWeb)](https://www.mykoweb.com/Pholiota/species/Pholiota_spumosa.html)
3. Fitzgibbon A, Pilu M, Fisher RB (1999). Direct least square fitting of ellipses. *IEEE Trans. Pattern Anal. Mach. Intell.* 21(5): 476–480.
4. Fischler MA, Bolles RC (1981). Random sample consensus: a paradigm for model fitting with applications to image analysis and automated cartography. *Commun. ACM* 24(6): 381–395.
5. Lindeberg T (1998). Feature detection with automatic scale selection. *Int. J. Comput. Vis.* 30(2): 79–116.
