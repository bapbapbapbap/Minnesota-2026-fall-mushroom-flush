#!/usr/bin/env python3
"""Length vs width of the 100x water-mount spores, with the dry 40x pilot and the
published ranges for Pholiota spumosa (Smith & Hesler 1968).

  python3 plot_lw.py              -> ../100x-water/figures/spore_LW.png (chat copy, n = 114)
  python3 plot_lw.py 100x-water-200mp -> ../100x-water-200mp/figures/spore_LW.png (camera original)
"""
import csv, os, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

HERE = os.path.dirname(os.path.abspath(__file__))


def load(path):
    rows = list(csv.DictReader(open(path)))
    return np.array([float(r["L_um"]) for r in rows]), np.array([float(r["W_um"]) for r in rows])


RUN = sys.argv[1] if len(sys.argv) > 1 else "100x-water"
L, W = load(os.path.join(HERE, "..", RUN, "data", "clean_spores.csv"))
Lp, Wp = load(os.path.join(HERE, "..", "data", "clean_spores.csv"))

fig, ax = plt.subplots(figsize=(7, 5.2), dpi=150)
ax.add_patch(Rectangle((7, 4), 2, 0.5, fill=False, ls="--", lw=1.2, ec="#888"))
ax.text(9.0, 4.52, "Smith & Hesler 1968, P. spumosa: 7–9 × 4–4.5", ha="right", va="bottom", fontsize=8, color="#666")
ax.add_patch(Rectangle((5.5, 4), 2.5, 0.5, fill=True, alpha=0.08, ec="none", fc="#444"))
ax.text(5.52, 4.48, "US herbarium material\nunder that name: 5.5–8 × 4–4.5", va="top", fontsize=8, color="#666")
ax.scatter(L, W, s=14, c="#2a6f97", alpha=0.75, lw=0, label=f"100× oil, water mount (n={len(L)})")
ax.scatter(Lp, Wp, s=30, marker="x", c="#c0392b", label=f"40× dry pilot (n={len(Lp)})")
ax.errorbar(L.mean(), W.mean(), xerr=L.std(ddof=1), yerr=W.std(ddof=1), fmt="o", c="k", ms=6, capsize=3,
            label=f"mean ± sd  {L.mean():.2f} × {W.mean():.2f} µm, Q {np.mean(L / W):.2f}")
ax.set_xlabel("length (µm)"); ax.set_ylabel("width (µm)")
ax.set_xlim(4.8, 9.2); ax.set_ylim(3.3, 4.9)
ax.set_title("Pholiota spumosa spores, Saint John's Arboretum — field-stop calibrated (FN20)", fontsize=9)
ax.legend(fontsize=8, loc="lower right", frameon=False)
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
fig.savefig(os.path.join(HERE, "..", RUN, "figures", "spore_LW.png"))
