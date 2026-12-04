#!/usr/bin/env python3
"""
measure_spores.py - spore length and width from a phone photo taken through a
microscope eyepiece, calibrated against the eyepiece's own field stop.

  python3 measure_spores.py ../photos/20261203_113325.jpg --keep 5 8 27

1. Calibration: the field stop (the sharp ring in the photo) is fit with a
   circle. At the specimen its diameter is FN / objective magnification, so
   um_per_px = (FN * 1000 / obj) / ring_diameter_px.
2. Candidates: Laplacian-of-Gaussian blobs on the green channel, normalised by
   its smoothed background, inside the lit part of the field.
3. Fit: 48 rays from each candidate centre. On each ray the edge is where
   brightness climbs from the spore's dark rim back toward background, at 30%,
   50% and 70% of that rise. Rays that run into a neighbour are dropped, so a
   spore touching others is fit from its free outline. RANSAC + direct
   least-squares ellipse fit (Fitzgibbon 1999); reported size = 50% edge.
4. Automatic pass: >= 14 inlier rays, RMS < 0.8 px, largest uncovered arc
   <= 150 deg, plausible size and Q.
5. Visual check (by eye, on figures/candidates_raw.jpg, which has no ellipses
   drawn): single spore, in focus, not stacked. The ids that pass go in --keep.

Outputs (written to ../data and ../figures):
  data/candidates.csv          every automatic fit, with id and clean flag
  data/clean_spores.csv        the kept spores only
  data/summary.txt             means, sd, 95% CI (t), systematic bands
  figures/candidates_fits.jpg  every automatic fit with its ellipse
  figures/candidates_raw.jpg   the same spots, no ellipse (for the visual check)
  figures/clean_spores.png     the kept spores, 8x, with 5 um scale bars
"""
import argparse, csv, math, os
import numpy as np
from PIL import Image, ImageOps, ImageDraw, ImageFont
from scipy import ndimage as ndi, stats
from skimage import feature
import spore_measure as S

HERE = os.path.dirname(os.path.abspath(__file__))


def fit_partial(cy, cx, edges, n_rays=48, scale=1.0):
    ang = np.linspace(0, 2 * np.pi, n_rays, endpoint=False)
    ok = ~np.isnan(edges)
    if ok.sum() < 16:
        return None
    pts = np.c_[cx + edges[ok] * np.cos(ang[ok]), cy + edges[ok] * np.sin(ang[ok])]
    angs = ang[ok]
    rng = np.random.default_rng(0)
    best = None
    for _ in range(150):
        p = S.ellipse_direct(pts[rng.choice(len(pts), 6, replace=False)])
        if p is None or p[2] > 30 * scale or p[3] < 4 * scale:
            continue
        inl = S.ellipse_resid(p, pts) < 1.0 * scale
        if best is None or inl.sum() > best.sum():
            best = inl
    if best is None or best.sum() < 14:
        return None
    a_in = np.sort(angs[best])
    gap = np.max(np.diff(np.r_[a_in, a_in[0] + 2 * np.pi]))
    p = S.ellipse_direct(pts[best])
    if p is None:
        return None
    res = S.ellipse_resid(p, pts[best])
    return dict(p=p, rms=float(np.sqrt((res ** 2).mean())), n_in=int(best.sum()), gap=math.degrees(gap))


def ellipse_xy(s, x0, y0, z, a=None, b=None):
    a = s["L"] / 2 if a is None else a
    b = s["W"] / 2 if b is None else b
    t = np.linspace(0, 2 * np.pi, 120)
    xs = (s["x"] - x0 + a * np.cos(t) * np.cos(s["th"]) - b * np.sin(t) * np.sin(s["th"])) * z
    ys = (s["y"] - y0 + a * np.cos(t) * np.sin(s["th"]) + b * np.sin(t) * np.cos(s["th"])) * z
    pts = list(zip(xs, ys))
    return pts + [pts[0]]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("photo")
    ap.add_argument("--fn", type=float, default=20, help="eyepiece field number (assumed 20)")
    ap.add_argument("--obj", type=float, default=40, help="objective magnification")
    ap.add_argument("--keep", type=int, nargs="*", default=[], help="candidate ids that pass the visual check")
    ap.add_argument("--outdir", default=os.path.join(HERE, ".."))
    ap.add_argument("--ring-guess", type=float, nargs=4, metavar=("CX", "CY", "RMIN", "RMAX"),
                    help="find the field stop as a thin line between RMIN and RMAX px from a rough "
                         "centre (use when the default edge search fails, e.g. at 100x)")
    ap.add_argument("--scale", type=float, default=1.0,
                    help="pixel scale relative to the 0.167 um/px frame the size and fit limits were set on "
                         "(1659 x 2212 copy of the 100x frame = 1; its 16320 x 12240 camera original = 7.378). "
                         "Every pixel-based limit is multiplied by it, so the same spores pass the same physical tests.")
    ap.add_argument("--match-old", metavar="CANDIDATES_CSV",
                    help="earlier candidates.csv (with its clean flags) from the same frame at another scale: "
                         "keep the spores it kept, matched by position; list new fits it never saw")
    ap.add_argument("--old-scale", type=float, default=1.0, help="scale of --match-old")
    args = ap.parse_args()
    data_dir, fig_dir = os.path.join(args.outdir, "data"), os.path.join(args.outdir, "figures")
    os.makedirs(data_dir, exist_ok=True); os.makedirs(fig_dir, exist_ok=True)

    sc = args.scale
    Image.MAX_IMAGE_PIXELS = None
    im = ImageOps.exif_transpose(Image.open(args.photo)).convert("RGB")
    a8 = np.asarray(im)                                  # uint8; a 200 MP frame as float64 would not fit in memory
    gray = a8.mean(2, dtype=np.float32)
    if args.ring_guess:
        cx0, cy0, r, ring_sd, ring_se, ring_n = S.field_stop_radial(gray, *args.ring_guess, scale=sc)
    else:
        cx0, cy0, r, ring_sd, ring_se, ring_n = S.field_stop(gray)
    del gray
    upp = args.fn * 1000 / args.obj / (2 * r)

    G = a8[:, :, 1].astype(np.float32)
    d = max(1, int(round(sc)))                           # background is smooth: compute it on a d-times smaller copy
    if d == 1:
        bg = ndi.gaussian_filter(G, 80)
    else:
        bgs = ndi.gaussian_filter(G[::d, ::d], 80 * sc / d)
        bg = ndi.zoom(bgs, (G.shape[0] / bgs.shape[0], G.shape[1] / bgs.shape[1]), order=1)[:G.shape[0], :G.shape[1]]
        del bgs
    norm = G / np.maximum(bg, 1)
    del G
    p95 = np.percentile(bg[::d, ::d], 95)

    def lit(y, x):
        return bg[y, x] > 0.8 * p95 and math.hypot(x - cx0, y - cy0) < r - 40 * sc

    st = max(1, int(round(2 * sc)))                      # blob search on a copy at the original 2x-downsampled scale
    if st == 2:
        small = ndi.gaussian_filter(np.clip(1 - norm, 0, None), 1.0)[::2, ::2]
    else:
        h2, w2 = norm.shape[0] // st, norm.shape[1] // st
        small = np.clip(1 - norm[:h2 * st, :w2 * st].reshape(h2, st, w2, st).mean((1, 3)), 0, None)
        small = ndi.gaussian_filter(small, 0.5)         # the 1 px blur of the original, at this half scale
    blobs = feature.blob_log(small, min_sigma=3, max_sigma=7, num_sigma=5, threshold=0.01, overlap=0.5)
    seeds = [(int(y * st), int(x * st)) for y, x, _ in blobs if lit(int(y * st), int(x * st))]

    out = []
    for by, bx in seeds:
        cy, cx, f = float(by), float(bx), None
        for _ in range(3):
            _, e = S.ray_edges(norm, cy, cx, scale=sc)
            g = fit_partial(cy, cx, e[0.5], scale=sc)
            if g is None:
                break
            cx, cy = g["p"][0], g["p"][1]
            f = g
        if f is None:
            continue
        _, e = S.ray_edges(norm, cy, cx, scale=sc)
        fits = {fr: fit_partial(cy, cx, e[fr], scale=sc) for fr in S.EDGE_FRACS}
        m = fits[0.5]
        if m is None:
            continue
        xc, yc, A, B, th = m["p"]
        L, W = 2 * A, 2 * B
        if not (18 * sc < L < 50 * sc and 12 * sc < W < 36 * sc and 1.0 <= L / W < 2.4 and m["rms"] < 0.8 * sc
                and m["gap"] <= 150):
            continue
        if math.hypot(xc - bx, yc - by) > 12 * sc:
            continue
        rec = dict(x=xc, y=yc, th=th, L=L, W=W, rms=m["rms"], n_in=m["n_in"], gap=m["gap"])
        for fr, k in ((0.3, "30"), (0.7, "70")):
            rec["L" + k] = 2 * fits[fr]["p"][2] if fits[fr] else np.nan
            rec["W" + k] = 2 * fits[fr]["p"][3] if fits[fr] else np.nan
        out.append(rec)

    out.sort(key=lambda s: s["rms"])
    kept = []
    for s in out:
        if all(math.hypot(s["x"] - k["x"], s["y"] - k["y"]) > 12 * sc for k in kept):
            kept.append(s)
    kept.sort(key=lambda s: (round(s["y"] / (120 * sc)), s["x"]))
    for i, s in enumerate(kept, 1):
        s["id"] = i
    keep = set(args.keep)
    if args.match_old:
        f = sc / args.old_scale
        old = [dict(r, x=float(r["x_px"]) * f, y=float(r["y_px"]) * f) for r in csv.DictReader(open(args.match_old))]
        for s in kept:
            near = min(old, key=lambda o: math.hypot(o["x"] - s["x"], o["y"] - s["y"]))
            dist = math.hypot(near["x"] - s["x"], near["y"] - s["y"])
            s["old"] = int(near["id"]) if dist < 12 * sc else None
            if s["old"] is not None and near["clean"] == "1":
                keep.add(s["id"])
        n_old_clean = sum(r["clean"] == "1" for r in old)
        found = {s["old"] for s in kept if s.get("old") is not None}
        missed = sorted(int(r["id"]) for r in old if r["clean"] == "1" and int(r["id"]) not in found)
        new_only = [s["id"] for s in kept if s.get("old") is None]
        with open(os.path.join(data_dir, "match_old.txt"), "w") as fh:
            fh.write(f"earlier clean spores: {n_old_clean}; refit and kept here: {n_old_clean - len(missed)}\n")
            fh.write(f"earlier clean spores with no passing fit here (old ids): {missed}\n")
            fh.write(f"fits here that the earlier run never had (new ids, not visually checked, not kept): {new_only}\n")
            for s in kept:
                fh.write(f"new {s['id']} <- old {s.get('old')}\n")
    clean = [s for s in kept if s["id"] in keep]

    cols = ["id", "clean", "x_px", "y_px", "L_um", "W_um", "Q", "L_um_edge30", "W_um_edge30",
            "L_um_edge70", "W_um_edge70", "inlier_rays_of_48", "max_gap_deg", "fit_rms_px"]

    def row(s):
        return {"id": s["id"], "clean": int(s in clean), "x_px": round(s["x"], 1), "y_px": round(s["y"], 1),
                "L_um": round(s["L"] * upp, 3), "W_um": round(s["W"] * upp, 3), "Q": round(s["L"] / s["W"], 3),
                "L_um_edge30": round(s["L30"] * upp, 3), "W_um_edge30": round(s["W30"] * upp, 3),
                "L_um_edge70": round(s["L70"] * upp, 3), "W_um_edge70": round(s["W70"] * upp, 3),
                "inlier_rays_of_48": s["n_in"], "max_gap_deg": round(s["gap"]), "fit_rms_px": round(s["rms"], 2)}

    for name, rows in (("candidates.csv", kept), ("clean_spores.csv", clean)):
        with open(os.path.join(data_dir, name), "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=cols)
            w.writeheader()
            for s in rows:
                w.writerow(row(s))

    # galleries
    font = ImageFont.truetype("DejaVuSans-Bold.ttf", 14)
    R, Z, ncol = int(round(30 * sc)), 3 / sc, 10
    T = int(round(2 * R * Z))
    for name, draw in (("candidates_fits.jpg", True), ("candidates_raw.jpg", False)):
        gal = Image.new("RGB", (ncol * T, ((len(kept) + ncol - 1) // ncol) * (T + 20)), "white")
        gd = ImageDraw.Draw(gal)
        for i, s in enumerate(kept):
            x0, y0 = int(s["x"]) - R, int(s["y"]) - R
            t = im.crop((x0, y0, x0 + 2 * R, y0 + 2 * R)).resize((T, T), Image.LANCZOS)
            if draw:
                ImageDraw.Draw(t).line(ellipse_xy(s, x0, y0, Z), fill=(255, 0, 0), width=1)
            px, py = (i % ncol) * T, (i // ncol) * (T + 20)
            gal.paste(t, (px, py))
            label = f"#{s['id']} {s['L']*upp:.1f}x{s['W']*upp:.1f}" if draw else f"#{s['id']} ({int(s['x'])},{int(s['y'])})"
            gd.text((px + 3, py + T + 2), label + (" KEEP" if s in clean else ""),
                    fill=(0, 110, 0) if s in clean else "black", font=font)
        gal.save(os.path.join(fig_dir, name), quality=90)

    if clean:
        # grid: up to 6 columns at 8x for a handful of spores, 12 columns at 4x for many
        few = len(clean) <= 6
        R2, Z2, ncol2 = int(round(30 * sc)), (8 if few else 4) / sc, (len(clean) if few else 12)
        big = ImageFont.truetype("DejaVuSans-Bold.ttf", 26 if few else 14)
        T2 = int(round(2 * R2 * Z2))
        lab = 60 if few else 28
        nrow2 = (len(clean) + ncol2 - 1) // ncol2
        fig = Image.new("RGB", (ncol2 * T2 + 40, nrow2 * (T2 + lab) + 10), "white")
        fd = ImageDraw.Draw(fig)
        for n, s in enumerate(clean):
            x0, y0 = int(s["x"]) - R2, int(s["y"]) - R2
            t = im.crop((x0, y0, x0 + 2 * R2, y0 + 2 * R2)).resize((T2, T2), Image.LANCZOS)
            td = ImageDraw.Draw(t)
            td.line(ellipse_xy(s, x0, y0, Z2), fill=(220, 0, 0), width=2 if few else 1)
            bar = 5 / upp * Z2
            td.rectangle([T2 - 10 - bar, T2 - 16, T2 - 10, T2 - 12], fill="black")
            if n == 0 or few:
                td.text((T2 - 10 - bar, T2 - 22 - (26 if few else 14)), "5 µm", fill="black", font=big)
            px, py = 20 + (n % ncol2) * T2, 10 + (n // ncol2) * (T2 + lab)
            fig.paste(t, (px, py))
            txt = (f"#{s['id']}  {s['L']*upp:.2f} × {s['W']*upp:.2f} µm  Q {s['L']/s['W']:.2f}" if few
                   else f"#{s['id']} {s['L']*upp:.2f}×{s['W']*upp:.2f}")
            fd.text((px + 4, py + T2 + 4), txt, fill="black", font=big)
        fig.save(os.path.join(fig_dir, "clean_spores.png"))

    lines = [f"photo: {os.path.basename(args.photo)}",
             f"field stop: {2*r:.1f} px across (circle-fit residual sd {ring_sd:.1f} px, {ring_n} edge points)",
             f"calibration: FN{args.fn:g} / {args.obj:g}x = {args.fn*1000/args.obj:.0f} um field -> {upp:.4f} um/px",
             f"candidate spots: {len(seeds)}; automatic fits: {len(kept)}; clean (visual check): {len(clean)} {sorted(args.keep)}", ""]
    n = len(clean)
    if n >= 2:
        t = stats.t.ppf(0.975, n - 1)
        for label, f in (("length um", lambda s: s["L"] * upp), ("width um ", lambda s: s["W"] * upp),
                         ("Q        ", lambda s: s["L"] / s["W"])):
            x = np.array([f(s) for s in clean])
            mu, sd = x.mean(), x.std(ddof=1)
            h = t * sd / math.sqrt(n)
            lines.append(f"{label}: mean {mu:.2f}  sd {sd:.2f}  95% CI of mean (t, {n-1} df) {mu-h:.2f}-{mu+h:.2f}  range {x.min():.2f}-{x.max():.2f}")
        L30 = np.mean([s["L30"] for s in clean]) * upp; L70 = np.mean([s["L70"] for s in clean]) * upp
        W30 = np.mean([s["W30"] for s in clean]) * upp; W70 = np.mean([s["W70"] for s in clean]) * upp
        Lm = np.mean([s["L"] for s in clean]) * upp; Wm = np.mean([s["W"] for s in clean]) * upp
        lines += ["", "systematic bands on the means (not in the CI):",
                  f"  edge definition 30%/70%: length {L30:.2f}-{L70:.2f} um, width {W30:.2f}-{W70:.2f} um",
                  f"  field number FN18-FN22: length {Lm*0.9:.2f}-{Lm*1.1:.2f} um, width {Wm*0.9:.2f}-{Wm*1.1:.2f} um"]
    with open(os.path.join(data_dir, "summary.txt"), "w") as fh:
        fh.write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
