#!/usr/bin/env python3
"""
spore_measure.py — measure every resolvable spore in a phone-through-eyepiece photo.

Calibration: the eyepiece field stop (the sharp ring in the photo) is a built-in
ruler. Its true diameter at the specimen is FN / objective magnification, so
    um_per_px = (FN * 1000 / objective_mag) / ring_diameter_px

Detection: candidate blobs (Laplacian of Gaussian on darkness), then for each
one, rays are cast from the centre; on each ray the spore's outer edge is the
point where brightness climbs back from the dark rim toward the background.
An ellipse is fit to those edge points with RANSAC, so rays that run into a
neighbouring spore are thrown out instead of stretching the fit. A spore is
kept only if enough rays agree on a clean ellipse.

Edge definition is the main systematic: the edge is taken at a fraction of the
way from rim-darkness back up to background. 0.5 is the reported value; 0.3 and
0.7 bracket it.

Usage:
  python3 spore_measure.py photo.jpg --fn 20 --obj 40 --out results/name
Outputs: <out>.csv (one row per spore), <out>_overlay.jpg, <out>_summary.txt
"""
import argparse, csv, math
import numpy as np
from PIL import Image, ImageOps, ImageDraw, ImageFont
from scipy import ndimage as ndi, stats
from skimage import feature, measure

EDGE_FRACS = (0.3, 0.5, 0.7)


def load(path):
    im = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
    a = np.asarray(im).astype(float)
    return im, a, a.mean(2)


def fit_circle(pts):
    A = np.c_[2 * pts[:, 0], 2 * pts[:, 1], np.ones(len(pts))]
    b = (pts ** 2).sum(1)
    cx, cy, c = np.linalg.lstsq(A, b, rcond=None)[0]
    return cx, cy, math.sqrt(c + cx ** 2 + cy ** 2)


def field_stop(g):
    """Find the sharp field-stop ring: on each row, the outermost strong edges."""
    h, w = g.shape
    gs = ndi.gaussian_filter(g, 1.0)
    pts = []
    for y in range(int(h * 0.25), int(h * 0.6), 10):
        d = np.abs(np.diff(gs[y]))
        lo, hi = int(w * 0.03), int(w * 0.25)
        pts.append((np.argmax(d[lo:hi]) + lo, y))
        lo, hi = int(w * 0.75), int(w * 0.98)
        pts.append((np.argmax(d[lo:hi]) + lo, y))
    pts = np.array(pts, float)
    for _ in range(5):                      # iterative outlier rejection
        cx, cy, r = fit_circle(pts)
        res = np.hypot(pts[:, 0] - cx, pts[:, 1] - cy) - r
        keep = np.abs(res) < max(3 * res.std(), 2)
        if keep.all():
            break
        pts = pts[keep]
    se_r = res[keep].std() / math.sqrt(keep.sum())
    return cx, cy, r, res[keep].std(), se_r, len(pts)


def field_stop_radial(g, cx, cy, rmin, rmax, iters=4, scale=1.0):
    """Field stop as a thin line: for frames where field_stop() locks onto the
    soft edge of the lit disc instead (e.g. 100x, where the lit disc sits well
    inside the ring). From a rough centre, each of 360 rays looks for the
    sharpest thin bright line between rmin and rmax; a circle is fit to those
    points with outlier rejection, and the centre is re-estimated."""
    gs = ndi.gaussian_filter(g, 0.7 * scale)
    rs = np.arange(rmin, rmax, 0.25)
    for _ in range(iters):
        pts = []
        for t in np.radians(np.arange(0, 360, 1.0)):
            p = ndi.map_coordinates(gs, [cy + rs * np.sin(t), cx + rs * np.cos(t)], order=1)
            th = p - ndi.median_filter(p, int(round(25 * scale)) | 1)  # top-hat: thin line over local level
            k = int(np.argmax(th))
            if th[k] > 2:
                pts.append((cx + rs[k] * np.cos(t), cy + rs[k] * np.sin(t)))
        pts = np.array(pts, float)
        for _ in range(6):
            x0, y0, r = fit_circle(pts)
            res = np.hypot(pts[:, 0] - x0, pts[:, 1] - y0) - r
            keep = np.abs(res) < max(2.5 * res.std(), 1.5 * scale)
            if keep.all():
                break
            pts = pts[keep]
        cx, cy = x0, y0
    sd = res[keep].std()
    return cx, cy, r, sd, sd / math.sqrt(keep.sum()), int(keep.sum())


def ray_edges(norm, cy, cx, n_rays=48, rmax=34, scale=1.0):
    """Outer edge radius on each ray for each edge definition (NaN if unclean).
    scale: pixels per pixel of the 0.167 um/px frame the constants were tuned on;
    every length below is in those units times scale, sampled every 0.5 px."""
    ang = np.linspace(0, 2 * np.pi, n_rays, endpoint=False)
    rmax = rmax * scale
    rs = np.arange(0, rmax, 0.5)
    out = {f: np.full(n_rays, np.nan) for f in EDGE_FRACS}
    for i, t in enumerate(ang):
        ys, xs = cy + rs * np.sin(t), cx + rs * np.cos(t)
        prof = ndi.map_coordinates(norm, [ys, xs], order=1, mode="nearest")
        prof = ndi.gaussian_filter1d(prof, 1.0 * scale)
        # dark rim: deepest point in the first 22 px
        k = np.argmin(prof[: int(22 * scale / 0.5)])
        if k < 4 * scale:                   # rim right at the centre: not a spore centre
            continue
        rim = prof[k]
        # background reached after the rim?
        after = prof[k:]
        bg_idx = np.where(after > 0.93)[0]
        if len(bg_idx) == 0:
            continue                        # ran into a neighbour / clump
        j_bg = k + bg_idx[0]
        # must not dip again before reaching background (another spore)
        if prof[k:j_bg + 1].min() < rim - 0.02:
            continue
        nb = int(round(8 * scale))
        top = min(1.0, np.median(prof[j_bg:j_bg + nb]))
        for f in EDGE_FRACS:
            level = rim + f * (top - rim)
            seg = prof[k:j_bg + nb + 1]
            idx = np.where(seg >= level)[0]
            if len(idx) == 0:
                continue
            j = k + idx[0]
            # sub-sample interpolate
            p0, p1 = prof[j - 1], prof[j]
            frac = (level - p0) / (p1 - p0) if p1 != p0 else 0
            out[f][i] = rs[j - 1] + frac * 0.5
    return ang, out


def ellipse_direct(pts):
    """Fitzgibbon direct least-squares ellipse fit -> (xc, yc, a, b, theta) or None."""
    x, y = pts[:, 0], pts[:, 1]
    mx, my = x.mean(), y.mean()
    sc = max(x.std(), y.std(), 1e-6)
    x, y = (x - mx) / sc, (y - my) / sc
    D1 = np.c_[x * x, x * y, y * y]
    D2 = np.c_[x, y, np.ones_like(x)]
    S1, S2, S3 = D1.T @ D1, D1.T @ D2, D2.T @ D2
    try:
        T = -np.linalg.solve(S3, S2.T)
    except np.linalg.LinAlgError:
        return None
    M = S1 + S2 @ T
    M = np.array([M[2] / 2, -M[1], M[0] / 2])
    w, v = np.linalg.eig(M)
    v = np.real(v)
    cond = 4 * v[0] * v[2] - v[1] ** 2
    idx = np.where(cond > 0)[0]
    if len(idx) == 0:
        return None
    a1 = v[:, idx[0]]
    A, B, C = a1
    Dd, E, F = T @ a1
    # centre
    den = B * B - 4 * A * C
    if den >= 0:
        return None
    x0 = (2 * C * Dd - B * E) / den
    y0 = (2 * A * E - B * Dd) / den
    # axes
    num = 2 * (A * E * E + C * Dd * Dd - B * Dd * E + den * F)
    root = np.sqrt((A - C) ** 2 + B * B)
    s1 = -np.sqrt(abs(num * (A + C + root))) / den
    s2 = -np.sqrt(abs(num * (A + C - root))) / den
    if not (np.isfinite(s1) and np.isfinite(s2)) or s1 <= 0 or s2 <= 0:
        return None
    theta = 0.5 * np.arctan2(-B, C - A)
    a_, b_ = s1, s2
    if a_ < b_:
        a_, b_ = b_, a_
        theta += np.pi / 2
    return (x0 * sc + mx, y0 * sc + my, a_ * sc, b_ * sc, theta)


def ellipse_resid(p, pts):
    xc, yc, a, b, th = p
    t = np.linspace(0, 2 * np.pi, 180, endpoint=False)
    ex = xc + a * np.cos(t) * np.cos(th) - b * np.sin(t) * np.sin(th)
    ey = yc + a * np.cos(t) * np.sin(th) + b * np.sin(t) * np.cos(th)
    d = np.hypot(pts[:, 0:1] - ex[None], pts[:, 1:2] - ey[None])
    return d.min(1)


def fit_ellipse(cy, cx, ang, radii, thr=1.2, trials=200):
    ok = ~np.isnan(radii)
    if ok.sum() < 20:
        return None
    pts = np.c_[cx + radii[ok] * np.cos(ang[ok]), cy + radii[ok] * np.sin(ang[ok])]
    rng = np.random.default_rng(0)
    best, best_in = None, None
    for _ in range(trials):
        sub = pts[rng.choice(len(pts), 6, replace=False)]
        p = ellipse_direct(sub)
        if p is None or p[2] > 40 or p[3] < 3:
            continue
        inl = ellipse_resid(p, pts) < thr
        if best_in is None or inl.sum() > best_in.sum():
            best, best_in = p, inl
    if best_in is None or best_in.sum() < 18:
        return None
    p = ellipse_direct(pts[best_in])          # refit on all inliers
    if p is None:
        return None
    res = ellipse_resid(p, pts[best_in])
    xc, yc, a, b, th = p
    return dict(xc=xc, yc=yc, L=2 * a, W=2 * b, theta=th,
                rms=float(np.sqrt((res ** 2).mean())),
                n_in=int(best_in.sum()), n_rays=len(ang))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("photo")
    ap.add_argument("--fn", type=float, default=20, help="eyepiece field number")
    ap.add_argument("--fn-range", type=float, nargs=2, default=(18, 22))
    ap.add_argument("--obj", type=float, default=40, help="objective magnification")
    ap.add_argument("--out", default="spores")
    ap.add_argument("--exclude", type=int, nargs="*", default=[],
                    help="spore ids to drop after checking the _qc.jpg tiles (ids from a previous run)")
    args = ap.parse_args()

    im, a, g = load(args.photo)
    cx0, cy0, r, ring_sd, ring_se, ring_n = field_stop(g)
    D = 2 * r
    field_um = args.fn * 1000 / args.obj
    upp = field_um / D

    bg = ndi.gaussian_filter(g, 80)
    norm = g / np.maximum(bg, 1)
    lit = bg > 200
    inside = np.hypot(*np.mgrid[0:g.shape[0], 0:g.shape[1]][::-1] - np.array([cx0, cy0])[:, None, None]) < r - 40
    valid = lit & inside

    dark = np.clip(1 - norm, 0, None)
    small = ndi.gaussian_filter(dark, 1.0)[::2, ::2]
    blobs = feature.blob_log(small, min_sigma=3, max_sigma=6, num_sigma=4, threshold=0.02, overlap=0.5)

    spores = []
    for by, bx, s in blobs:
        by, bx = int(by * 2), int(bx * 2)
        if not valid[by, bx]:
            continue
        # refine centre: rays from the blob centre, fit, then re-cast from the fit centre
        cy, cx = float(by), float(bx)
        fits = None
        for _ in range(2):
            ang, edges = ray_edges(norm, cy, cx)
            f = fit_ellipse(cy, cx, ang, edges[0.5])
            if f is None:
                break
            cy, cx = f["yc"], f["xc"]
            fits = f
        if fits is None:
            continue
        ang, edges = ray_edges(norm, cy, cx)
        per = {fr: fit_ellipse(cy, cx, ang, edges[fr]) for fr in EDGE_FRACS}
        if any(v is None for v in per.values()):
            continue
        m = per[0.5]
        Q = m["L"] / m["W"]
        if not (20 < m["L"] < 60 and 14 < m["W"] < 40 and 1.05 < Q < 2.3 and m["rms"] < 0.9):
            continue
        if math.hypot(m["xc"] - bx, m["yc"] - by) > 10:
            continue
        spores.append(dict(x=m["xc"], y=m["yc"], theta=m["theta"],
                           L_px=m["L"], W_px=m["W"], rms_px=m["rms"],
                           rays_used=m["n_in"],
                           L_px_in=per[0.3]["L"], W_px_in=per[0.3]["W"],
                           L_px_out=per[0.7]["L"], W_px_out=per[0.7]["W"]))

    # de-duplicate: keep the cleanest fit within 10 px
    spores.sort(key=lambda s: s["rms_px"])
    kept = []
    for s in spores:
        if all(math.hypot(s["x"] - k["x"], s["y"] - k["y"]) > 10 for k in kept):
            kept.append(s)
    kept.sort(key=lambda s: (round(s["y"] / 150), s["x"]))
    for i, s in enumerate(kept, 1):
        s["id"] = i
    all_kept = kept
    kept = [s for s in kept if s["id"] not in set(args.exclude)]
    for s in kept:
        s["L_um"] = s["L_px"] * upp
        s["W_um"] = s["W_px"] * upp
        s["Q"] = s["L_px"] / s["W_px"]

    # ---- outputs
    cols = ["id", "x", "y", "L_um", "W_um", "Q", "L_px", "W_px", "rms_px", "rays_used",
            "L_px_in", "W_px_in", "L_px_out", "W_px_out", "theta"]
    with open(args.out + ".csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        for s in kept:
            w.writerow({c: (round(s[c], 3) if isinstance(s[c], float) else s[c]) for c in cols})

    ov = im.copy()
    d = ImageDraw.Draw(ov)
    try:
        font = ImageFont.truetype("DejaVuSans-Bold.ttf", 22)
    except Exception:
        font = ImageFont.load_default()
    d.ellipse([cx0 - r, cy0 - r, cx0 + r, cy0 + r], outline=(0, 160, 255), width=3)
    for s in all_kept:
        col = (255, 0, 0) if s in kept else (140, 140, 140)
        t = np.linspace(0, 2 * np.pi, 60)
        a_, b_ = s["L_px"] / 2, s["W_px"] / 2
        xs = s["x"] + a_ * np.cos(t) * np.cos(s["theta"]) - b_ * np.sin(t) * np.sin(s["theta"])
        ys = s["y"] + a_ * np.cos(t) * np.sin(s["theta"]) + b_ * np.sin(t) * np.cos(s["theta"])
        d.line(list(zip(xs, ys)) + [(xs[0], ys[0])], fill=col, width=2)
        d.text((s["x"] + a_ + 3, s["y"] - 12), str(s["id"]), fill=col, font=font)
    ov.save(args.out + "_overlay.jpg", quality=92)

    # QC tiles: every detected spore, zoomed, with its fit, so bad fits can be excluded by id
    R, Z, ncol = 32, 3, 7
    tile = 2 * R * Z
    qc = Image.new("RGB", (ncol * tile, ((len(all_kept) + ncol - 1) // ncol) * (tile + 26)), "white")
    qd = ImageDraw.Draw(qc)
    try:
        sfont = ImageFont.truetype("DejaVuSans-Bold.ttf", 15)
    except Exception:
        sfont = font
    for i, s in enumerate(all_kept):
        x0, y0 = int(s["x"]) - R, int(s["y"]) - R
        t_im = im.crop((x0, y0, x0 + 2 * R, y0 + 2 * R)).resize((tile, tile), Image.LANCZOS)
        td = ImageDraw.Draw(t_im)
        t = np.linspace(0, 2 * np.pi, 80)
        a_, b_ = s["L_px"] / 2, s["W_px"] / 2
        xs = (s["x"] - x0 + a_ * np.cos(t) * np.cos(s["theta"]) - b_ * np.sin(t) * np.sin(s["theta"])) * Z
        ys = (s["y"] - y0 + a_ * np.cos(t) * np.sin(s["theta"]) + b_ * np.sin(t) * np.cos(s["theta"])) * Z
        td.line(list(zip(xs, ys)) + [(xs[0], ys[0])], fill=(255, 0, 0), width=1)
        px, py = (i % ncol) * tile, (i // ncol) * (tile + 26)
        qc.paste(t_im, (px, py))
        tag = "" if s in kept else " X"
        qd.text((px + 4, py + tile + 3), f"#{s['id']} {s['L_px']*upp:.1f}x{s['W_px']*upp:.1f}{tag}",
                fill="black" if s in kept else (170, 0, 0), font=sfont)
    qc.save(args.out + "_qc.jpg", quality=92)

    n = len(kept)
    lines = [f"photo: {args.photo}",
             f"field stop: diameter {D:.1f} px (ring fit sd {ring_sd:.1f} px, {ring_n} edge points)",
             f"calibration: FN{args.fn:g} / {args.obj:g}x = {field_um:.0f} um field -> {upp:.4f} um/px",
             f"spores detected: {len(all_kept)}; excluded after QC: {sorted(args.exclude) or 'none'}; used: {n}", ""]
    if n >= 3:
        L = np.array([s["L_um"] for s in kept]); W = np.array([s["W_um"] for s in kept])
        Q = np.array([s["Q"] for s in kept])
        tq = stats.t.ppf(0.975, n - 1)
        rng = np.random.default_rng(0)

        def boot(x):
            bs = rng.choice(x, (10000, len(x))).mean(1)
            return np.percentile(bs, [2.5, 97.5])

        def row(name, x, unit):
            m, sd = x.mean(), x.std(ddof=1)
            lo, hi = m - tq * sd / math.sqrt(n), m + tq * sd / math.sqrt(n)
            b = boot(x)
            p5, p95 = np.percentile(x, [5, 95])
            return (f"{name}: mean {m:.2f}{unit}  sd {sd:.2f}  "
                    f"95% CI of mean (t) {lo:.2f}-{hi:.2f}  (bootstrap {b[0]:.2f}-{b[1]:.2f})  "
                    f"5-95th pct of spores {p5:.2f}-{p95:.2f}  min-max {x.min():.2f}-{x.max():.2f}")
        lines += [row("Length", L, " um"), row("Width ", W, " um"), row("Q     ", Q, "")]
        # systematics
        Lin = np.mean([s["L_px_in"] for s in kept]) * upp
        Lout = np.mean([s["L_px_out"] for s in kept]) * upp
        Win = np.mean([s["W_px_in"] for s in kept]) * upp
        Wout = np.mean([s["W_px_out"] for s in kept]) * upp
        f_lo, f_hi = args.fn_range
        lines += ["", "systematic bands on the means (not in the CI above):",
                  f"  edge definition (0.3 / 0.7 of rim->background): L {Lin:.2f}-{Lout:.2f} um, W {Win:.2f}-{Wout:.2f} um",
                  f"  field number FN{f_lo:g}-FN{f_hi:g}: x{f_lo/args.fn:.2f}-x{f_hi/args.fn:.2f} -> "
                  f"L {L.mean()*f_lo/args.fn:.2f}-{L.mean()*f_hi/args.fn:.2f} um, W {W.mean()*f_lo/args.fn:.2f}-{W.mean()*f_hi/args.fn:.2f} um",
                  f"  ring diameter: +/-{100*2*ring_se/D:.2f}% (negligible)",
                  "", "selection note: only spores with a clean outline on most of their rim are kept;",
                  "spores buried in clumps are skipped, so this samples the clump edges and loose spores."]
    open(args.out + "_summary.txt", "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
