#!/usr/bin/env python3
"""Figures for the write-up (../writeup/figures/), from the 200 MP 100x run.

  python3 writeup_figures.py

  fig1_frame.jpg       the 100x frame, field-stop circle as fitted, 20 um bar
  fig2_method.png      one spore: 48 rays, the 30/50/70% edge points, the fitted ellipse
  fig3_histograms.png  length, width and Q of the 111 spores, with Smith & Hesler (1968)
  fig4_lw.png          length vs width (copied from ../100x-water-200mp/figures/spore_LW.png)
  fig5_spores.jpg      the 111 measured spores (copied from ../100x-water-200mp/figures/clean_spores.png)
"""
import csv, math, os, shutil
import numpy as np
from PIL import Image, ImageOps, ImageDraw, ImageFont
from scipy import ndimage as ndi
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import spore_measure as S
import measure_spores as M

HERE = os.path.dirname(os.path.abspath(__file__))
RUN = os.path.join(HERE, "..", "100x-water-200mp")
OUT = os.path.join(HERE, "..", "writeup", "figures")
PHOTO = os.path.join(HERE, "..", "photos", "20261203_184155.jpg")
FONTS = os.path.join(HERE, "..", "..", "..", "book", "build", "fonts")
SC = 7.3779
RING_GUESS = (857 * SC, 1036 * SC, 565 * SC, 640 * SC)
FN, OBJ = 20, 100
INK, GOLD, DIM = "#1d2420", "#9c6d14", "#6b7268"

for f in ("Fig-Reg.ttf", "Fig-Semi.ttf"):
    font_manager.fontManager.addfont(os.path.join(FONTS, f))
plt.rcParams.update({"font.family": "Figtree", "font.size": 9, "axes.edgecolor": INK, "axes.labelcolor": INK,
                     "xtick.color": INK, "ytick.color": INK, "axes.spines.top": False, "axes.spines.right": False})


def load_rows():
    return list(csv.DictReader(open(os.path.join(RUN, "data", "clean_spores.csv"))))


def main():
    os.makedirs(OUT, exist_ok=True)
    Image.MAX_IMAGE_PIXELS = None
    im = ImageOps.exif_transpose(Image.open(PHOTO)).convert("RGB")
    a8 = np.asarray(im)
    gray = a8.mean(2, dtype=np.float32)
    cx, cy, r, sd, _, n = S.field_stop_radial(gray, *RING_GUESS, scale=SC)
    del gray
    upp = FN * 1000 / OBJ / (2 * r)
    print(f"field stop {2*r:.1f} px (sd {sd:.1f}, {n} pts) -> {upp:.5f} um/px; centre ({cx:.0f}, {cy:.0f})")

    # ---- fig 1: the frame, the fitted field stop, a 20 um bar
    k = 8
    small = im.resize((im.width // k, im.height // k), Image.LANCZOS)
    d = ImageDraw.Draw(small)
    d.ellipse([(cx - r) / k, (cy - r) / k, (cx + r) / k, (cy + r) / k], outline=(214, 150, 40), width=3)
    fnt = ImageFont.truetype(os.path.join(FONTS, "Fig-Semi.ttf"), 34)
    m = 30
    box = (int((cx - r) / k) - m, int((cy - r) / k) - m, int((cx + r) / k) + m, int((cy + r) / k) + m)
    small = small.crop(box)
    d = ImageDraw.Draw(small)
    bar = 20 / upp / k
    x1, y1 = small.width - 40, small.height - 40
    d.rectangle([x1 - bar, y1 - 8, x1, y1], fill=(255, 255, 255))
    d.text((x1 - bar, y1 - 52), "20 µm", fill=(255, 255, 255), font=fnt)
    small.save(os.path.join(OUT, "fig1_frame.jpg"), quality=90)

    # ---- fig 2: the method on one spore (id 2: all 48 rays clean)
    rows = load_rows()
    s = next(r for r in rows if r["id"] == "2")
    x0, y0 = float(s["x_px"]), float(s["y_px"])
    G = a8[:, :, 1].astype(np.float32)
    dd = int(round(SC))
    bgs = ndi.gaussian_filter(G[::dd, ::dd], 80 * SC / dd)
    bg = ndi.zoom(bgs, (G.shape[0] / bgs.shape[0], G.shape[1] / bgs.shape[1]), order=1)[:G.shape[0], :G.shape[1]]
    norm = G / np.maximum(bg, 1)
    ang, e = S.ray_edges(norm, y0, x0, scale=SC)
    fit = M.fit_partial(y0, x0, e[0.5], scale=SC)
    xc, yc, A, B, th = fit["p"]
    R = int(34 * SC) + 20
    crop = im.crop((int(x0) - R, int(y0) - R, int(x0) + R, int(y0) + R))
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(7.2, 3.5), dpi=200, gridspec_kw={"width_ratios": [1, 1.15]})
    ax.imshow(crop, extent=(-R, R, R, -R))
    ray = 6                                           # the ray drawn in the profile panel
    for i, t in enumerate(ang):
        hi = i == ray
        ax.plot([0, 34 * SC * math.cos(t)], [0, 34 * SC * math.sin(t)], lw=1.4 if hi else 0.35,
                c="#f2a541" if hi else "white", alpha=1 if hi else 0.55, zorder=5 if hi else 2)
    ok = ~np.isnan(e[0.5])
    ax.scatter(e[0.5][ok] * np.cos(ang[ok]), e[0.5][ok] * np.sin(ang[ok]), s=6, c="#d62828", lw=0, zorder=3)
    t = np.linspace(0, 2 * np.pi, 200)
    ax.plot(xc - x0 + A * np.cos(t) * np.cos(th) - B * np.sin(t) * np.sin(th),
            yc - y0 + A * np.cos(t) * np.sin(th) + B * np.sin(t) * np.cos(th), c="#d62828", lw=0.9, zorder=4)
    bar = 2 / upp
    ax.plot([R - 30 - bar, R - 30], [R - 30, R - 30], c="black", lw=3)
    ax.text(R - 30 - bar / 2, R - 45, "2 µm", ha="center", va="bottom", fontsize=8)
    ax.set_xlim(-R, R); ax.set_ylim(R, -R); ax.axis("off")
    ax.set_title(f"a  48 rays, 50% edge points and ellipse fit ({2*A*upp:.2f} × {2*B*upp:.2f} µm)", fontsize=8, loc="left")
    # the profile along the highlighted ray, as ray_edges sees it
    tt = ang[ray]
    rs = np.arange(0, 34 * SC, 0.5)
    prof = ndi.map_coordinates(norm, [y0 + rs * np.sin(tt), x0 + rs * np.cos(tt)], order=1, mode="nearest")
    prof = ndi.gaussian_filter1d(prof, 1.0 * SC)
    kmin = int(np.argmin(prof[: int(22 * SC / 0.5)]))
    bx.plot(rs * upp, prof, c=INK, lw=1)
    bx.axhline(prof[kmin], c=DIM, lw=0.6, ls=":")
    bx.text(1.55, prof[kmin] + 0.01, " dark rim", va="bottom", fontsize=7, color=DIM)
    after = prof[kmin:]
    j_bg = kmin + int(np.where(after > 0.93)[0][0])
    nb = int(round(8 * SC))
    top = min(1.0, float(np.median(prof[j_bg:j_bg + nb])))
    rim = float(prof[kmin])
    for i, (f, c) in enumerate(((0.3, "#2a6f97"), (0.5, "#d62828"), (0.7, "#f2a541"))):
        rr = e[f][ray] * upp
        lev = rim + f * (top - rim)
        bx.plot([rs[kmin] * upp - 0.25, rr], [lev, lev], c=c, lw=0.8, ls="--")
        bx.plot([rr], [lev], "o", c=c, ms=4)
        bx.text(rs[kmin] * upp - 0.27, lev, f"{int(f*100)}%  ", color=c, fontsize=7, ha="right", va="center")
    bx.axhline(top, c=DIM, lw=0.6, ls=":")
    bx.text(1.55, top + 0.01, " background", va="bottom", fontsize=7, color=DIM)
    bx.set_xlim(1.5, 3.0)
    bx.set_xlabel("distance from spore centre along the ray (µm)")
    bx.set_ylabel("brightness / background")
    bx.set_title("b  where the edge is read: 30, 50 and 70% of the way\n    from the dark rim back up to background", fontsize=8, loc="left")
    fig.tight_layout(pad=0.4)
    fig.savefig(os.path.join(OUT, "fig2_method.png"))
    plt.close(fig)

    # ---- fig 3: distributions
    L = np.array([float(r["L_um"]) for r in rows]); W = np.array([float(r["W_um"]) for r in rows]); Q = L / W
    fig, axs = plt.subplots(1, 3, figsize=(7.2, 2.4), dpi=200)
    for ax, x, lab, am, sw, bins in ((axs[0], L, "length (µm)", (5.5, 8), (7, 9), np.arange(5.4, 9.21, 0.2)),
                                     (axs[1], W, "width (µm)", (4, 4.5), None, np.arange(3.7, 4.76, 0.075)),
                                     (axs[2], Q, "Q = length / width", None, None, np.arange(1.40, 2.06, 0.05))):
        if am:
            ax.axvspan(*am, color="#999", alpha=0.18, lw=0)
        if sw:
            for xv in sw:
                ax.axvline(xv, c=DIM, lw=0.8, ls="--")
        ax.hist(x, bins=bins, color="#2a6f97", alpha=0.85, edgecolor="white", lw=0.6)
        ax.axvline(x.mean(), c=INK, lw=1)
        ax.set_ylim(0, ax.get_ylim()[1] * 1.18)
        ax.text(x.mean(), ax.get_ylim()[1] * 0.99, f"mean {x.mean():.2f}", va="top", ha="center", fontsize=7.5,
                bbox=dict(fc="white", ec="none", pad=1))
        ax.set_xlabel(lab); ax.set_yticks([])
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig3_histograms.png"))
    plt.close(fig)

    shutil.copy(os.path.join(RUN, "figures", "spore_LW.png"), os.path.join(OUT, "fig4_lw.png"))
    Image.open(os.path.join(RUN, "figures", "clean_spores.png")).convert("RGB").save(
        os.path.join(OUT, "fig5_spores.jpg"), quality=92)
    print("written to", os.path.normpath(OUT))


if __name__ == "__main__":
    main()
