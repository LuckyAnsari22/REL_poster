"""A1 REL poster v5 - research-accuracy revision (all claims cited [1]-[11]).  Fully vector (reportlab); every chart is drawn from model output.
Reads out/results.json, out/map.json, data/india_states.geojson.  Writes out/REL_Poster_v5*.pdf and out/poster_v5_qc.json.
Palette: forest green / warm ivory / restrained orange / black.  Fonts: Liberation Sans (Arial metrics), FreeSans for the rupee sign.
Units: all coordinates in mm from the top-left of the page; page 594 x 841 mm.
"""
import json, re, math, random
import numpy as np
from scipy.stats import norm
from shapely.geometry import shape
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.colors import HexColor, white, black
from reportlab.lib.enums import TA_LEFT

FD = "/usr/share/fonts/truetype/"
for n, f in [("Sans", "liberation/LiberationSans-Regular.ttf"), ("Sans-Bold", "liberation/LiberationSans-Bold.ttf"),
             ("Sans-Italic", "liberation/LiberationSans-Italic.ttf"), ("Free", "freefont/FreeSans.ttf"), ("Free-Bold", "freefont/FreeSansBold.ttf")]:
    pdfmetrics.registerFont(TTFont(n, FD + f))
pdfmetrics.registerFontFamily("Sans", normal="Sans", bold="Sans-Bold", italic="Sans-Italic", boldItalic="Sans-Bold")

R = json.load(open("out/results.json")); MAP = json.load(open("out/map.json"))["states"]
GEO = json.load(open("data/india_states.geojson"))
b, mc, fis = R["base"], R["mc"], R["fiscal"]

# ---------------------------------------------------------------- geometry
W, H = 594, 841
X0, FULL, GAP = 25, 544, 10
CW = (FULL - 2 * GAP) / 3
COL = [X0 + i * (CW + GAP) for i in range(3)]

# ---------------------------------------------------------------- palette
FOREST, FOREST_D, FOREST_M = HexColor("#1B4332"), HexColor("#12301F"), HexColor("#2D6A4F")
SAGE, SAGE_L = HexColor("#95C3A5"), HexColor("#D5E6D8")
IVORY, IVORY_D, SAND = HexColor("#FBF7EC"), HexColor("#EFE7D2"), HexColor("#DDD3B8")
ORANGE, ORANGE_L = HexColor("#B84A12"), HexColor("#F0BE98")
INK, GREY, RULE = HexColor("#111111"), HexColor("#3F3B33"), HexColor("#CFC6AC")
MINT = HexColor("#CFE5D8")

import os
BL = float(os.environ.get("BLEED", "0"))
OUT = "out/REL_Poster_v5_bleed.pdf" if BL else "out/REL_Poster_v5.pdf"
c = canvas.Canvas(OUT, pagesize=((W + 2 * BL) * mm, (H + 2 * BL) * mm), initialFontName="Sans")
if BL:
    c.setTrimBox((BL * mm, BL * mm, (W + BL) * mm, (H + BL) * mm)); c.setBleedBox((0, 0, (W + 2 * BL) * mm, (H + 2 * BL) * mm))
    c.translate(BL * mm, BL * mm)
c.setTitle("THE ₹2,000 UPI TOLL GATE: Who Pays, Who Profits, and What Happens to GST?")
c.setAuthor("Lucky Ansari, Chinmai Patil; mentor CMA Dr. Ashok Panigrahi")
c.setSubject("REL Symposium 2026, NMIMS MPSTME")
warn, GRAPH, FONTLOG = [], [], []


def Y(v): return (H - v) * mm


def G(x, y, w, h, name): GRAPH.append((name, x, y, w, h))


def rup(s):
    out, bold = [], False
    for tok in re.split(r"(<b>|</b>)", s):
        if tok == "<b>": bold = True; out.append(tok)
        elif tok == "</b>": bold = False; out.append(tok)
        else: out.append(tok.replace("₹", f'<font name="{"Free-Bold" if bold else "Free"}">₹</font>'))
    return "".join(out)


def para(text, x, y, w, size=24, bold=False, color=INK, maxh=None, name="", lead=1.18, role="body"):
    st = ParagraphStyle("s", fontName="Sans-Bold" if bold else "Sans", fontSize=size, leading=size * lead, textColor=color, alignment=TA_LEFT)
    p = Paragraph(rup(text), st); _, h = p.wrap(w * mm, 10000 * mm); hm = h / mm
    FONTLOG.append((size, role, name))
    if maxh is not None and hm > maxh + 0.01: warn.append(f"OVERFLOW {name}: needs {hm:.1f} mm, has {maxh:.1f} mm")
    p.drawOn(c, x * mm, Y(y) - h)
    return hm


def tw(s, size, bold=False):
    fn = "Sans-Bold" if bold else "Sans"
    return sum(pdfmetrics.stringWidth(t, ("Free-Bold" if bold else "Free") if t == "₹" else fn, size) for t in re.split(r"(₹)", s) if t) / mm


def T(x, y, s, size=24, bold=False, color=INK, anchor="l", role="body", maxw=None, italic=False):
    """single line; y = baseline"""
    fn = "Sans-Bold" if bold else ("Sans-Italic" if italic else "Sans")
    w = tw(s, size, bold)
    if maxw and w > maxw + 0.01: warn.append(f"TEXT too wide ({w:.0f}>{maxw:.0f}): {s}")
    FONTLOG.append((size, role, s[:30]))
    if anchor == "c": x -= w / 2
    elif anchor == "r": x -= w
    c.setFillColor(color); xx = x * mm
    for t in re.split(r"(₹)", s):
        if not t: continue
        f = ("Free-Bold" if bold else "Free") if t == "₹" else fn
        c.setFont(f, size); c.drawString(xx, Y(y), t); xx += pdfmetrics.stringWidth(t, f, size)
    return w


def rect(x, y, w, h, fill=None, stroke=None, lw=0.3, r=0, alpha=1):
    c.saveState()
    if fill is not None: c.setFillColor(fill); c.setFillAlpha(alpha)
    if stroke is not None: c.setStrokeColor(stroke); c.setLineWidth(lw * mm)
    if r: c.roundRect(x * mm, Y(y + h), w * mm, h * mm, r * mm, stroke=1 if stroke is not None else 0, fill=1 if fill is not None else 0)
    else: c.rect(x * mm, Y(y + h), w * mm, h * mm, stroke=1 if stroke is not None else 0, fill=1 if fill is not None else 0)
    c.restoreState()


def line(x1, y1, x2, y2, col=INK, lw=0.3, dash=None):
    c.saveState(); c.setStrokeColor(col); c.setLineWidth(lw * mm)
    if dash: c.setDash([d * mm for d in dash])
    c.line(x1 * mm, Y(y1), x2 * mm, Y(y2)); c.restoreState()


def poly(pts, fill=None, stroke=None, lw=0.2, alpha=1):
    c.saveState(); p = c.beginPath(); p.moveTo(pts[0][0] * mm, Y(pts[0][1]))
    for x, y in pts[1:]: p.lineTo(x * mm, Y(y))
    p.close()
    if fill is not None: c.setFillColor(fill); c.setFillAlpha(alpha)
    if stroke is not None: c.setStrokeColor(stroke); c.setLineWidth(lw * mm)
    c.drawPath(p, stroke=1 if stroke is not None else 0, fill=1 if fill is not None else 0); c.restoreState()


def circle(x, y, r, fill=None, stroke=None, lw=0.4):
    c.saveState()
    if fill is not None: c.setFillColor(fill)
    if stroke is not None: c.setStrokeColor(stroke); c.setLineWidth(lw * mm)
    c.circle(x * mm, Y(y), r * mm, stroke=1 if stroke is not None else 0, fill=1 if fill is not None else 0); c.restoreState()


def bar(x, y, w, text, h=13):
    rect(x, y, w, h, fill=FOREST)
    if tw(text, 28, True) > w - 8: warn.append(f"heading too wide: {text}")
    T(x + 4, y + h / 2 + 3.5, text, 28, True, IVORY)


def source(x, y, text, w=170):
    para(text, x, y, w, 16, False, GREY, name="source", role="ref", lead=1.1)


def bez(p0, p1, p2, p3, n=40):
    out = []
    for i in range(n + 1):
        t = i / n; a = (1 - t) ** 3; bb = 3 * t * (1 - t) ** 2; cc = 3 * t * t * (1 - t); d = t ** 3
        out.append((a * p0[0] + bb * p1[0] + cc * p2[0] + d * p3[0], a * p0[1] + bb * p1[1] + cc * p2[1] + d * p3[1]))
    return out


# ================================================================ model numbers
sig, mu, E = b["sigma"], b["mu"], b["mean_ticket"]
upi_val = b["upi_annual_lakh_cr"]; p2m_share = b["p2m_lakh_cr"] / upi_val
NAIVE, FLAT, POOL = b["naive_pool_cr"], b["flat_pool_cr"], b["pool_cr"]
MC5, MC50, MC95 = mc["pool_cr"]
assert abs(POOL - 18750) < 5 and abs(NAIVE - 28610) < 5 and abs(FLAT - 20599) < 5


def calib(cnt, val):
    zc, zv = norm.ppf(1 - cnt), norm.ppf(1 - val); s = zc - zv; m = math.log(2000) - zc * s
    return m, s, math.exp(m + s * s / 2)


def pool_fn(cnt=0.04, val=0.67, elig=0.72, p2m=p2m_share, upi=upi_val):
    m, s, e = calib(cnt, val); a, bb = 2000, 75000
    tau = (0.004 * e * (norm.cdf((math.log(bb) - m - s * s) / s) - norm.cdf((math.log(a) - m - s * s) / s)) + 300 * (1 - norm.cdf((math.log(bb) - m) / s))) / e
    return upi * p2m * 1e5 * elig * tau


assert abs(pool_fn() - POOL) < 1.0, (pool_fn(), POOL)
VALS = []
for q in range(100):
    lo, hi = q / 100, (q + 1) / 100
    za = norm.ppf(lo) if lo > 0 else -9; zb = norm.ppf(hi) if hi < 1 else 9
    VALS.append(E * (norm.cdf(zb - sig) - norm.cdf(za - sig)) / (hi - lo))
SMALL, TRUCK = VALS[:96], VALS[96:]
assert abs(sum(SMALL) / sum(VALS) - 0.33) < 1e-6 and min(TRUCK) > 2000 > max(SMALL)

