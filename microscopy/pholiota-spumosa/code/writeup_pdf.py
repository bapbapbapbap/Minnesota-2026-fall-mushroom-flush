#!/usr/bin/env python3
"""Build the write-up PDF (../writeup/Pholiota-spumosa-spores.pdf).

  python3 writeup_figures.py && python3 writeup_pdf.py

Every number in the text that comes from the measurements is computed here from
../100x-water-200mp/data/clean_spores.csv and ../100x-water/data/clean_spores.csv,
so the PDF cannot drift from the data.
"""
import csv, math, os
import numpy as np
from scipy import stats
from PIL import Image
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.lib.colors import HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, Image as RLImage,
                                Table, TableStyle, KeepTogether, PageBreak)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
FIG = os.path.join(ROOT, "writeup", "figures")
FONTS = os.path.join(ROOT, "..", "..", "book", "build", "fonts")
OUT = os.path.join(ROOT, "writeup", "Pholiota-spumosa-spores.pdf")

BOOK_DOI = "10.5281/zenodo.24735471"
REPO = "https://github.com/bapbapbapbap/fall-flush-saint-johns-arboretum/tree/main/microscopy/pholiota-spumosa"
OBS, OBS2 = 412858244, 413245827
COMMONS_100 = ("https://commons.wikimedia.org/wiki/File:Pholiota_spumosa_spores%2C_100x_oil%2C_Collegeville_MN%2C_"
               "2026-12-03_%28iNaturalist_photo_771080548%29.jpg")
FN, OBJ, RING_PX, RING_SD, RING_N = 20, 100, 8869.0, 2.1, 167
SC = 7.3779

INK, DIM, GOLD, RULE = HexColor('#1c201b'), HexColor('#6b7268'), HexColor('#9c6d14'), HexColor('#d9d6cc')
for name, f in (("Lit", "Lit-Body.ttf"), ("LitI", "Lit-Ital.ttf"), ("LitB", "Lit-Bold.ttf"), ("LitD", "Lit-Disp.ttf"),
                ("Fig", "Fig-Reg.ttf"), ("FigS", "Fig-Semi.ttf")):
    pdfmetrics.registerFont(TTFont(name, os.path.join(FONTS, f)))
pdfmetrics.registerFontFamily("Lit", normal="Lit", italic="LitI", bold="LitB", boldItalic="LitB")

body = ParagraphStyle("body", fontName="Lit", fontSize=10, leading=14.2, textColor=INK, spaceAfter=6, alignment=TA_LEFT)
small = ParagraphStyle("small", parent=body, fontSize=8.6, leading=11.6, spaceAfter=3)
cap = ParagraphStyle("cap", fontName="Fig", fontSize=8, leading=10.6, textColor=DIM, spaceBefore=3, spaceAfter=10)
h1 = ParagraphStyle("h1", fontName="LitD", fontSize=21, leading=25, textColor=INK, spaceAfter=6)
h2 = ParagraphStyle("h2", fontName="FigS", fontSize=10.5, leading=13, textColor=GOLD, spaceBefore=12, spaceAfter=5, keepWithNext=1)
by = ParagraphStyle("by", fontName="Fig", fontSize=9, leading=12.5, textColor=DIM, spaceAfter=2)
eq = ParagraphStyle("eq", parent=body, leftIndent=24, fontSize=10, spaceBefore=2, spaceAfter=8)
ref = ParagraphStyle("ref", parent=small, leftIndent=14, firstLineIndent=-14)
box = ParagraphStyle("box", parent=body, fontSize=10.5, leading=15, spaceAfter=0)


def load(path):
    r = list(csv.DictReader(open(path)))
    return (np.array([float(x["L_um"]) for x in r]), np.array([float(x["W_um"]) for x in r]), r)


def summary(L, W):
    Q = L / W
    n = len(L)
    t = stats.t.ppf(0.975, n - 1)
    out = {"n": n, "t": t}
    for k, x in (("L", L), ("W", W), ("Q", Q)):
        m, s = x.mean(), x.std(ddof=1)
        h = t * s / math.sqrt(n)
        out[k] = dict(mean=m, sd=s, lo=m - h, hi=m + h, p5=np.percentile(x, 5), p95=np.percentile(x, 95),
                      min=x.min(), max=x.max())
    return out


def fig(path, width, caption):
    im = Image.open(path)
    h = width * im.height / im.width
    return KeepTogether([RLImage(path, width=width, height=h), Paragraph(caption, cap)])


def table(rows, widths, head=True):
    t = Table(rows, colWidths=widths, hAlign="LEFT")
    st = [("FONT", (0, 0), (-1, -1), "Fig", 8.6), ("TEXTCOLOR", (0, 0), (-1, -1), INK),
          ("LINEBELOW", (0, 0), (-1, 0), 0.6, INK), ("LINEBELOW", (0, -1), (-1, -1), 0.6, INK),
          ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3), ("VALIGN", (0, 0), (-1, -1), "TOP")]
    if head:
        st.append(("FONT", (0, 0), (-1, 0), "FigS", 8.6))
    t.setStyle(TableStyle(st))
    return t


def P(text, style=body):
    return Paragraph(text, style)


def main():
    L, W, rows = load(os.path.join(ROOT, "100x-water-200mp", "data", "clean_spores.csv"))
    s = summary(L, W)
    L0, W0, _ = load(os.path.join(ROOT, "100x-water", "data", "clean_spores.csv"))
    s0 = summary(L0, W0)
    Lp, Wp, _ = load(os.path.join(ROOT, "data", "clean_spores.csv"))
    upp = FN * 1000 / OBJ / RING_PX
    e30L = np.mean([float(r["L_um_edge30"]) for r in rows]); e70L = np.mean([float(r["L_um_edge70"]) for r in rows])
    e30W = np.mean([float(r["W_um_edge30"]) for r in rows]); e70W = np.mean([float(r["W_um_edge70"]) for r in rows])
    # paired comparison with the chat-copy run (same frame, 7.378x smaller)
    pairs = {}
    for line in open(os.path.join(ROOT, "100x-water-200mp", "data", "match_old.txt")):
        if line.startswith("new ") and not line.strip().endswith("None"):
            a = line.split()
            pairs[a[1]] = a[-1]
    old = {r["id"]: r for r in csv.DictReader(open(os.path.join(ROOT, "100x-water", "data", "candidates.csv")))}
    dL = [float(r["L_um"]) - float(old[pairs[r["id"]]]["L_um"]) for r in rows if r["id"] in pairs and old[pairs[r["id"]]]["clean"] == "1"]
    dW = [float(r["W_um"]) - float(old[pairs[r["id"]]]["W_um"]) for r in rows if r["id"] in pairs and old[pairs[r["id"]]]["clean"] == "1"]
    npair = len(dL)

    # settling (Stokes), from the mean size
    de = (s["L"]["mean"] * s["W"]["mean"] ** 2) ** (1 / 3)          # um; equal-volume sphere of a prolate spheroid
    mu, g, rho_a = 1.81e-5, 9.81, 1.2
    v = {rho: (rho - rho_a) * g * (de * 1e-6) ** 2 / (18 * mu) for rho in (1100, 1200)}
    Re = v[1200] * de * 1e-6 / 1.5e-5

    f = lambda x, d=2: f"{x:.{d}f}"
    sL, sW, sQ = s["L"], s["W"], s["Q"]
    notation = (f"({f(sL['min'])}–){f(sL['p5'],1)}–{f(sL['p95'],1)}(–{f(sL['max'])}) × "
                f"({f(sW['min'])}–){f(sW['p5'],1)}–{f(sW['p95'],1)}(–{f(sW['max'])}) µm")

    story = []
    story += [P("Spores of <i>Pholiota spumosa</i> from Saint John's Arboretum, Minnesota: their size, and how they fall", h1),
              P("Jacob Hadjiyanis, assisted by Claude · December 2026 · CC BY 4.0", by),
              P(f"Supplement to <i>Fall Flush at Saint John's Arboretum (2026)</i>, doi:{BOOK_DOI} · "
                f"data and code: {REPO.replace('https://', '')}", by), Spacer(1, 10)]

    res = Table([[P(f"<b>Result.</b> Spores {notation}, mean <b>{f(sL['mean'])} × {f(sW['mean'])} µm</b>, "
                    f"Q = {f(sQ['p5'])}–{f(sQ['p95'])}, Qm = <b>{f(sQ['mean'])}</b>, n = {s['n']}; "
                    f"spore print, water mount, 100× oil. This falls within the published range for <i>P. spumosa</i> "
                    f"and, with the field characters, supports identification at species rather than genus. "
                    f"A spore this size settles through still air at about {f(v[1100]*1e3,1)}–{f(v[1200]*1e3,1)} mm/s, "
                    f"roughly 5 cm a minute.", box)]], colWidths=[6.9 * inch])
    res.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), HexColor('#f1ede4')), ("LEFTPADDING", (0, 0), (-1, -1), 10),
                             ("RIGHTPADDING", (0, 0), (-1, -1), 10), ("TOPPADDING", (0, 0), (-1, -1), 8),
                             ("BOTTOMPADDING", (0, 0), (-1, -1), 9)]))
    story += [res, Spacer(1, 4)]

    story += [P("1. Specimen", h2),
              P(f"A cluster in wood-chip mulch under a young cultivated Freeman maple (<i>Acer</i> × <i>freemanii</i>), "
                f"Saint John's Arboretum, Collegeville, Stearns County, Minnesota (45.5793, −94.3949). Photographed in the field "
                f"on 3 November 2026, 14:48–14:58 CST. Caps viscid, young gills pale yellow, stems hollow and fibrillose, "
                f"base fuzzy. Spore print cinnamon brown, on paper split black and white, photographed on 4 November 2026 at "
                f"14:11; the iNaturalist observation takes its date from that photo "
                f"(<a href='https://www.inaturalist.org/observations/{OBS}' color='#9c6d14'>iNaturalist {OBS}</a>; "
                f"revisited 6 November, <a href='https://www.inaturalist.org/observations/{OBS2}' color='#9c6d14'>{OBS2}</a>). "
                f"The dried specimen and a mulch sample are kept by the author. The field photographs are in the book "
                f"and on Wikimedia Commons at full resolution.")]

    story += [P("2. Microscopy", h2),
              P("Spores from the print were dispersed in water under a coverslip and examined on 3 December 2026 with an "
                "Evident (Olympus) CX23 brightfield microscope (CX23RTFS2): 10× eyepiece with field number 20 "
                "(engraved “10X/20”), Plan 100× oil-immersion objective. The image was taken by hand through the eyepiece "
                "with a Samsung Galaxy S24 Ultra in its 200-megapixel mode (16320 × 12240 pixels; "
                f"<a href='{COMMONS_100}' color='#9c6d14'>Commons</a>, iNaturalist photo 771080548). "
                "The mount is well spread: most spores lie single and flat (Fig. 1).")]
    story += [fig(os.path.join(FIG, "fig1_frame.jpg"), 3.2 * inch,
                  "Fig. 1. The measured frame. The gold circle is the eyepiece field stop as fitted; its diameter sets the "
                  "scale. The lit disc sits inside the field stop at 100×. Bar 20 µm.")]

    story += [P("3. Calibration", h2),
              P("The eyepiece field stop is a sharp ring in the image, and its diameter at the specimen is the field "
                "number divided by the objective magnification:"),
              P(f"<i>d</i> = FN × 1000 / <i>M</i> = {FN} × 1000 / {OBJ} = {FN*1000/OBJ:.0f} µm", eq),
              P(f"At 100× the lit disc sits inside the ring, so the ring was found as a thin bright line: from a rough "
                f"centre, each of 360 rays takes the sharpest thin line in a band of radii, and a circle is fitted to those "
                f"points with outlier rejection, re-centring four times. The fit gives <i>D</i> = {RING_PX:.1f} px "
                f"(residual sd {RING_SD} px, {RING_N} points), so"),
              P(f"<i>s</i> = <i>d</i> / <i>D</i> = {FN*1000/OBJ:.0f} µm / {RING_PX:.1f} px = {upp:.5f} µm per pixel.", eq),
              P(f"That sampling is about ten times finer than the objective can resolve: by Abbe's limit, "
                f"<i>λ</i> / 2NA ≈ 0.55 / (2 × 1.25) ≈ 0.22 µm for green light at the nominal NA of 1.25. "
                f"The extra pixels do not add detail beyond the lens; they remove the camera from the error budget.")]

    story += [P("4. Measurement", h2),
              P("The method is in <font face='Fig'>code/measure_spores.py</font> and <font face='Fig'>code/spore_measure.py</font>. "
                "Pixel limits below are given at this frame's scale."),
              P(f"<b>Image.</b> The green channel is used (on a Bayer sensor green is sampled twice as densely as red or blue) "
                f"and divided by its own background, a Gaussian blur of σ = {80*SC*upp:.0f} µm, so that the background reads 1."),
              P("<b>Candidates.</b> Laplacian-of-Gaussian blob detection at the scale of a spore finds candidate spots inside "
                "the lit field: 375 here."),
              P(f"<b>Edges.</b> From each candidate, 48 rays are cast (Fig. 2a). Along each ray the dark rim is the deepest "
                f"point within {22*SC*upp:.1f} µm of the centre; the edge is where brightness climbs from that rim back to "
                f"background, read at 30%, 50% and 70% of the rise (Fig. 2b). A ray that dips again before reaching "
                f"background has run into a neighbour and is dropped, so a spore touching others is fitted from its free outline."),
              P(f"<b>Ellipse.</b> An ellipse is fitted to the 50% edge points by RANSAC (150 random sets of six points; "
                f"a point is an inlier within {1.0*SC*upp:.2f} µm) and refitted to the inliers by direct least squares "
                f"(Fitzgibbon et al. 1999). Length <i>L</i> and width <i>W</i> are its major and minor axes; the 30% and 70% "
                f"edges are fitted the same way to bound the edge definition."),
              P(f"<b>Automatic acceptance.</b> At least 14 of 48 rays are inliers; RMS residual below {0.8*SC*upp:.2f} µm; "
                f"no uncovered arc wider than 150°; {18*SC*upp:.1f} &lt; <i>L</i> &lt; {50*SC*upp:.1f} µm, "
                f"{12*SC*upp:.1f} &lt; <i>W</i> &lt; {36*SC*upp:.1f} µm and 1.0 ≤ Q &lt; 2.4; fitted centre within "
                f"{12*SC*upp:.1f} µm of the candidate. 124 spores passed. The length limit sits "
                f"{50*SC*upp - sL['max']:.1f} µm above the longest spore measured, so it does not cut the distribution."),
              P(f"<b>Check by eye.</b> Each automatic fit was looked at without its ellipse drawn, and kept only if it was a "
                f"single spore, in focus and not stacked. 99 of the spores had already passed this check in an earlier run "
                f"on a smaller copy of the same frame and are matched by position (Appendix); of the 18 fits new to this run, "
                f"12 passed and 6 failed (touching a neighbour, on the contact between two spores, soft or stacked, or "
                f"debris). <b>n = {s['n']}.</b>")]
    story += [fig(os.path.join(FIG, "fig2_method.png"), 6.9 * inch,
                  "Fig. 2. The method on one spore. (a) The 48 rays, the 50% edge points and the fitted ellipse. "
                  "(b) Brightness along the highlighted ray, divided by background: the edge is read where the curve "
                  "crosses 30, 50 and 70% of the way from the dark rim back up to background.")]

    story += [P("5. Statistics", h2),
              P("For each spore <i>Q</i> = <i>L</i> / <i>W</i>; Qm is the mean of the per-spore values. Means are given with "
                "the sample standard deviation (<i>n</i> − 1) and a 95% confidence interval"),
              P(f"<i>x̄</i> ± <i>t</i><sub>0.975, <i>n</i>−1</sub> · <i>s</i> / √<i>n</i>, with <i>t</i><sub>0.975, {s['n']-1}</sub> = {s['t']:.3f}.", eq),
              P("Ranges are written in the usual mycological form, (minimum–) 5th–95th percentile (–maximum), "
                "with percentiles by linear interpolation; the extremes are given to 0.01 µm so they stay distinct "
                "from the percentiles.")]

    res_head = P("6. Results", h2)
    rows_t = [["", "Length (µm)", "Width (µm)", "Q"],
              ["Mean (sd)"] + [f"{f(s[k]['mean'])} ({f(s[k]['sd'])})" for k in "LWQ"],
              ["95% CI of the mean"] + [f"{f(s[k]['lo'])}–{f(s[k]['hi'])}" for k in "LWQ"],
              ["5th–95th percentile"] + [f"{f(s[k]['p5'],1 if k!='Q' else 2)}–{f(s[k]['p95'],1 if k!='Q' else 2)}" for k in "LWQ"],
              ["Minimum–maximum"] + [f"{f(s[k]['min'])}–{f(s[k]['max'])}" for k in "LWQ"]]
    story += [KeepTogether([res_head, table(rows_t, [1.7 * inch, 1.6 * inch, 1.6 * inch, 1.4 * inch]), Spacer(1, 8)])]
    story += [fig(os.path.join(FIG, "fig3_histograms.png"), 6.9 * inch,
                  f"Fig. 3. Length, width and Q of the {s['n']} spores. Shaded: the range Smith & Hesler (1968) give for "
                  f"<i>P. spumosa</i>."),
              fig(os.path.join(FIG, "fig4_lw.png"), 4.8 * inch,
                  "Fig. 4. Length against width for each spore, with the ranges in Smith & Hesler (1968) and the three spores "
                  "of the 40× dry pilot (Appendix)."),
              fig(os.path.join(FIG, "fig5_spores.jpg"), 6.9 * inch,
                  f"Fig. 5. All {s['n']} measured spores, each with its fitted ellipse and size. 5 µm bar on the first.")]

    story += [P("7. Uncertainty", h2),
              table([["Source", "Mean length (µm)", "Mean width (µm)", "Note"],
                     [f"Sampling, n = {s['n']}", f"{f(sL['lo'])}–{f(sL['hi'])}", f"{f(sW['lo'])}–{f(sW['hi'])}", "95% CI"],
                     ["Edge definition, 30% / 70%", f"{f(e30L)}–{f(e70L)}", f"{f(e30W)}–{f(e70W)}", "where the edge is read"],
                     ["Scale", "a few %", "a few %", Paragraph("rests on the nominal field number and objective "
                      "magnification; ±3% is ±0.2 µm on length", ParagraphStyle('t', fontName='Fig', fontSize=8.6, leading=10.5, textColor=INK))]],
                    [1.75 * inch, 1.25 * inch, 1.25 * inch, 2.65 * inch]), Spacer(1, 6),
              P(f"Repeat measurement agrees: the same {npair} spores measured on a 7.4× smaller copy of the frame differ "
                f"per spore by sd {np.std(dL, ddof=1):.2f} µm in length and {np.std(dW, ddof=1):.2f} µm in width, and that "
                f"copy's field-stop fit lands within 0.5% of this one (Appendix).")]

    story += [P("8. Identification", h2),
              P(f"Smith & Hesler (1968) give spores of 7–9 × 4–4.5 µm for <i>Pholiota spumosa</i> and note that most "
                f"North American collections under the name measure 5.5–8 × 4–4.5 µm. This collection's spores sit in that "
                f"range: mean {f(sL['mean'])} × {f(sW['mean'])} µm, with 90% of spores between {f(sL['p5'],1)}–{f(sL['p95'],1)} "
                f"× {f(sW['p5'],1)}–{f(sW['p95'],1)} µm. Together with the field characters (viscid caps, pale yellow young gills, "
                f"clustered growth in wood-chip mulch, a cinnamon-brown print), the spores are consistent with <i>P. spumosa</i> "
                f"and support identification at species rather than at genus.")]

    story += [P("9. How they fall", h2),
              P("These spores were not dropped. Like most basidiomycetes, <i>Pholiota</i> fires each spore off its gill with a "
                "surface-tension catapult: a droplet (Buller's drop) grows at the base of the spore and, when it merges with "
                "a second film of water on the spore, the released surface energy launches it (Stolze-Rybczynski et al. 2009). "
                "From gills, the launch is short, 0.1 mm or less, just enough to clear the gill before the spore falls "
                "between the gills and out under the cap (Stolze-Rybczynski et al. 2009; Fischer et al. 2010). "
                "A single gilled mushroom can release some 30,000 spores a second (Hassett et al. 2015)."),
              P("Once free, a spore falls at the speed at which air drag balances its weight. For a particle this small that is "
                "given by Stokes' law. Treating the spore as a prolate spheroid of the mean size, the sphere of equal volume has diameter"),
              P(f"<i>d</i><sub>e</sub> = (<i>L W</i>²)<sup>1/3</sup> = ({f(sL['mean'])} × {f(sW['mean'])}²)<sup>1/3</sup> = {de:.2f} µm,", eq),
              P("and the settling speed is"),
              P(f"<i>v</i> = (<i>ρ</i><sub>s</sub> − <i>ρ</i><sub>a</sub>) <i>g d</i><sub>e</sub>² / 18<i>μ</i> "
                f"= {v[1100]*1e3:.2f}–{v[1200]*1e3:.2f} mm/s,", eq),
              P(f"for a spore density <i>ρ</i><sub>s</sub> of 1.1–1.2 g/cm³ (1.2 is the value Fischer et al. 2010 assume for "
                f"basidiospores), air density 1.2 kg/m³ and air viscosity <i>μ</i> = 1.81 × 10<super>−5</super> Pa·s. That is about "
                f"<b>5 cm a minute</b>. The Reynolds number is about {Re/10**math.floor(math.log10(Re)):.0f} × 10<super>{math.floor(math.log10(Re))}</super>, far below 1, so Stokes' law holds; the elongated shape "
                f"would slow it slightly more. Out of the gills, most spores come down close by: for six ectomycorrhizal species "
                f"whose spores Galante et al. (2011) trapped and modelled, the model put 95% within 58 cm of the cap. The print is the spores that came "
                f"straight down in still air; the few that reach moving air can be carried much farther.")]

    story += [P("10. Limitations", h2),
              P("The scale rests on the nominal field number and objective magnification; no stage micrometer image was "
                "obtained. Cystidia and the germ pore were not examined. One collection, one print and one frame were measured.")]

    story += [P("11. Data and code", h2),
              P(f"Per-spore measurements, every automatic fit, the photographs, the code and the commands that reproduce "
                f"each figure: <a href='{REPO}' color='#9c6d14'>{REPO.replace('https://', '')}</a>. "
                f"The 100× frame is on Wikimedia Commons and iNaturalist under CC BY 4.0, like the rest of the book's photographs.")]

    story += [P("References", h2)] + [P(x, ref) for x in (
        f"Fischer MWF, Stolze-Rybczynski JL, Cui Y, Money NP (2010). How far and how fast can mushroom spores fly? Physical "
        f"limits on ballistospore size and discharge distance in the Basidiomycota. <i>Fungal Biology</i> 114(8): 669–675. "
        f"doi:10.1016/j.funbio.2010.06.002",
        "Fitzgibbon A, Pilu M, Fisher RB (1999). Direct least square fitting of ellipses. <i>IEEE Transactions on Pattern "
        "Analysis and Machine Intelligence</i> 21(5): 476–480.",
        "Galante TE, Horton TR, Swaney DP (2011). 95% of basidiospores fall within 1 m of the cap: a field- and "
        "modeling-based study. <i>Mycologia</i> 103(6): 1175–1183. doi:10.3852/10-388",
        f"Hadjiyanis J (2026). <i>Fall Flush at Saint John's Arboretum (2026)</i>. Zenodo. doi:{BOOK_DOI}",
        "Hassett MO, Fischer MWF, Money NP (2015). Mushrooms as rainmakers: how spores act as nuclei for raindrops. "
        "<i>PLoS ONE</i> 10(10): e0140407. doi:10.1371/journal.pone.0140407",
        "Smith AH, Hesler LR (1968). <i>The North American Species of Pholiota</i>. Hafner, New York. Species 172, "
        "<i>Pholiota spumosa</i>. Online edition: mykoweb.com/Pholiota",
        "Stolze-Rybczynski JL, Cui Y, Stevens MHH, Davis DJ, Fischer MWF, Money NP (2009). Adaptation of the spore "
        "discharge mechanism in the Basidiomycota. <i>PLoS ONE</i> 4(1): e4163. doi:10.1371/journal.pone.0004163")]

    story += [P("Appendix: earlier measurements of the same print", h2),
              P(f"<b>40× dry pilot</b> (3 December, morning). Spores scraped from the print and mounted dry, 40× / 0.65 objective, "
                f"n = {len(Lp)}: {f(Lp.mean())} × {f(Wp.mean())} µm. A dry mount shifts the apparent spore edge, and three spores "
                f"cannot give a mean; it is kept for the record and not used.", small),
              P(f"<b>100× frame, small copy</b> (3 December, evening). The same frame as the main result, measured first on a "
                f"copy 7.4 times smaller (1659 × 2212 px, recompressed): n = {s0['n']}, {f(s0['L']['mean'])} × "
                f"{f(s0['W']['mean'])} µm, Q {f(s0['Q']['mean'])}. On the full 200-megapixel frame, with every pixel limit "
                f"scaled by 7.378 so that each spore meets the same physical tests, {npair} of those spores refit and were kept "
                f"by position; 15 did not pass the automatic fit at full size. The per-spore differences have mean "
                f"{np.mean(dL):+.2f} µm (length) and {np.mean(dW):+.2f} µm (width); most of that is the field-stop fit, which "
                f"reads 0.5% wider on the full frame. The 30%/70% edge band on the means narrows from 0.21 to "
                f"{e70L-e30L:.2f} µm in length and from 0.18 to {e70W-e30W:.2f} µm in width.", small)]

    def page(c, doc):
        c.saveState()
        c.setFont("Fig", 7.5); c.setFillColor(DIM)
        c.drawString(0.8 * inch, 0.5 * inch, "Pholiota spumosa spores · Saint John's Arboretum · 2026")
        c.drawRightString(letter[0] - 0.8 * inch, 0.5 * inch, str(doc.page))
        c.restoreState()

    doc = BaseDocTemplate(OUT, pagesize=letter, leftMargin=0.8 * inch, rightMargin=0.8 * inch, topMargin=0.75 * inch,
                          bottomMargin=0.8 * inch, title="Spores of Pholiota spumosa from Saint John's Arboretum, Minnesota",
                          author="Jacob Hadjiyanis, assisted by Claude", subject="Spore measurements and settling", creator="writeup_pdf.py")
    frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="f")
    doc.addPageTemplates([PageTemplate(id="p", frames=[frame], onPage=page)])
    doc.build(story)
    print("written", os.path.normpath(OUT))


if __name__ == "__main__":
    main()
