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

# ================================================================ rounding: ONE rule, nearest Rs 10 crore, used for every pool figure
r10 = lambda v: int(round(v / 10.0) * 10)
fmt = lambda v: f"{r10(v):,}"
POOL_R, NAIVE_R, FLAT_R = r10(POOL), r10(NAIVE), r10(FLAT)
STEP_EX_R, STEP_CAP_R = r10(NAIVE - FLAT), r10(FLAT - POOL)
assert NAIVE_R - STEP_EX_R - STEP_CAP_R == POOL_R, (NAIVE_R, STEP_EX_R, STEP_CAP_R, POOL_R)
MC5_R, MC95_R = r10(MC5), r10(MC95)
# GST bridge (base case, shown to the nearest Rs 1 crore because it is an arithmetic chain)
ITC_SHARE, GST_RATE, G_EFF = 0.75, 0.18, 0.1084
GROSS_GST = GST_RATE * POOL; ITC_OFF = GROSS_GST * ITC_SHARE; NET_GST = GROSS_GST - ITC_OFF
GG, IO, NG = round(GROSS_GST), round(ITC_OFF), round(NET_GST)
assert GG - IO == NG, (GG, IO, NG)
ELIG_CR = b["eligible_lakh_cr"] * 1e5
SLOPE = {l_: l_ * G_EFF * ELIG_CR / 100 for l_ in (0.05, 0.15, 0.30)}        # Rs cr lost per 1 pp of eligible value moved to cash
BE = {l_: NET_GST / s_ for l_, s_ in SLOPE.items()}
assert abs(BE[0.15] - 1.008) < 0.01 and abs(BE[0.05] - 3.02) < 0.02 and abs(BE[0.30] - 0.504) < 0.01
assert abs(0.004 * 75000 - 300) < 1e-9                                       # cap check shown on the poster
BASE_X = pool_fn()

# ================================================================ page frame (colour border; extends into the bleed)
rect(-BL, -BL, W + 2 * BL, H + 2 * BL, fill=MINT)
rect(8, 8, W - 16, H - 16, fill=IVORY)

# ---------------------------------------------------------------- title block (Arial-metric Bold 40 pt + 1 pt rule; subtitle 28 pt; descriptor 24 pt)
T(X0, 35.5, "THE ₹2,000 UPI TOLL GATE", 40, True, INK, role="title", maxw=FULL)
line(X0, 40, X0 + FULL, 40, INK, 0.3528)            # 1 pt
T(X0, 51, "Who Pays, Who Profits, and What Happens to GST?", 28, True, FOREST_D, maxw=FULL)
T(X0, 60.5, "A model-based analysis of merchant payment fees, revenue distribution and cash substitution in India.", 24, False, INK, maxw=FULL)

# ================================================================ HERO: the toll gate (plan view)
HY, HH = 66, 169
G(X0, HY, FULL, HH, "hero toll gate")
T(X0, HY + 8, "100 UPI payments reach the ₹2,000 gate (model)", 24, True, FOREST_D, maxw=250)
chip = "15 Oct 2026 start deferred; no new date as of 20 Dec 2026 [8]"
cw_ = tw(chip, 24) + 8
rect(X0 + FULL - cw_, HY + 0.5, cw_, 11, stroke=FOREST_D, lw=0.6, r=1.5)
T(X0 + FULL - cw_ + 4, HY + 8.2, chip, 24, False, INK)
RY0, RY1 = HY + 14, HY + 114
rect(X0, RY0, FULL, RY1 - RY0, fill=HexColor("#CFC5A8"))
LA0, LA1 = RY0 + 3, RY0 + 56
LB0, LB1 = RY0 + 60, RY1 - 3
GX = 395
rect(X0, LA0, FULL, LA1 - LA0, fill=HexColor("#BFD9C6")); rect(X0, LB0, FULL, LB1 - LB0, fill=ORANGE_L)
for xx in np.arange(X0 + 2, X0 + FULL - 6, 14):
    line(xx, (LA1 + LB0) / 2, xx + 7, (LA1 + LB0) / 2, white, 0.9)


def car(x, ycen, L, wd, col):
    rect(x, ycen - wd / 2, L, wd, fill=col, r=wd * 0.32)
    rect(x + L * 0.58, ycen - wd * 0.36, L * 0.17, wd * 0.72, fill=FOREST_D, alpha=0.55, r=0.4)
    rect(x + L * 0.20, ycen - wd * 0.30, L * 0.30, wd * 0.60, fill=white, alpha=0.30, r=0.4)


def truck(x, ycen, L, wd, col):
    cab = L * 0.20
    rect(x + L - cab, ycen - wd * 0.42, cab, wd * 0.84, fill=INK, r=wd * 0.18)
    rect(x + L - cab + cab * 0.45, ycen - wd * 0.32, cab * 0.4, wd * 0.64, fill=white, alpha=0.4, r=0.3)
    rect(x, ycen - wd / 2, L - cab - 0.8, wd, fill=col, stroke=INK, lw=0.25, r=0.9)
    for k in range(1, 5): line(x + (L - cab) * k / 5, ycen - wd / 2 + 1, x + (L - cab) * k / 5, ycen + wd / 2 - 1, white, 0.3)


rng = random.Random(11); order = list(range(96)); rng.shuffle(order)
mean_small = sum(SMALL) / 96
lenf = lambda v: max(9.0, min(15.0, 13 * (v / mean_small) ** 0.4))
cols = [FOREST, FOREST_M, HexColor("#3F7D5C"), FOREST_D]
NC, pitch_x, pitch_y, x_start = 20, 17.9, 10.2, X0 + 4
for i, k in enumerate(order):
    r_, cc = divmod(i, NC)
    L = lenf(SMALL[k])
    car(x_start + cc * pitch_x + (15 - L), LA0 + 6 + r_ * pitch_y, L, 7.0, cols[(cc + 2 * r_) % 4])
tx = x_start + 4
for v in TRUCK:
    L = 1.32 * 13 * (v / mean_small) ** 0.4
    truck(tx, (LB0 + LB1) / 2, L, 17, ORANGE); tx += L + 12
assert tx < GX - 6, tx
rect(GX - 2, RY0 - 2, 4, RY1 - RY0 + 4, fill=INK)
rect(GX - 7, RY0 - 2, 14, 3.2, fill=INK); rect(GX - 7, RY1 - 1.2, 14, 3.2, fill=INK)
circle(GX, (LA1 + LB0) / 2, 19, fill=IVORY, stroke=INK, lw=1.8)
T(GX, (LA1 + LB0) / 2 + 3.6, "₹2,000", 28, True, INK, anchor="c")
T(GX + 25, LA0 + 14, "FREE", 28, True, FOREST_D)
para("Up to ₹2,000: no fee", GX + 25, LA0 + 18.5, 569 - (GX + 25), 24, False, INK, maxh=20, name="hero free")
rect(GX + 25, LB0 + 5, 22, 16, fill=ORANGE, r=1.5); rect(GX + 28, LB0 + 9, 16, 5, fill=IVORY, r=0.6)
T(GX + 51, LB0 + 13, "FEE", 28, True, ORANGE)
para("0.4% on the merchant; capped at ₹300", GX + 25, LB0 + 25, 569 - (GX + 25), 24, False, INK, maxh=22, name="hero fee")
BY = HY + 118
w33 = FULL * 0.33
rect(X0, BY, w33, 16, fill=FOREST); rect(X0 + w33, BY, FULL - w33, 16, fill=ORANGE)
T(X0 + 4, BY + 11.2, "96 cars carry 33% of value", 24, True, IVORY, maxw=w33 - 6)
T(X0 + w33 + 4, BY + 11.2, "4 trucks carry 67% of value (model estimate [5][6])", 24, True, white)
T(X0, BY + 26, "Cars: payments up to ₹2,000. Trucks: above it. Length grows with value (not to scale).", 24, False, INK, maxw=FULL)
T(X0, BY + 35.5, "Not every truck pays: P2PM small merchants pay zero, ₹5-flat sectors pay ₹5 [1][3].", 24, False, INK, maxw=FULL)
T(X0, BY + 45, "MoF: about 96% of merchant transactions unaffected (basis not stated) [1]; this 96/4 is the model's.", 24, False, INK, maxw=FULL)

# ================================================================ KEY NUMBERS (orange)
NY = HY + HH + 3
G(X0, NY, FULL, 32, "key numbers strip")
nums = [("₹18,750 CRORE", "modelled annual fee pool", 46), ("4% → 67%", "payments vs value share (model)", 52), ("60–80%", "bank share, reported (to be verified)", 52)]
for i, (n_, lab, sz) in enumerate(nums):
    x = COL[i]
    T(x, NY + 17, n_, sz, True, ORANGE, maxw=CW)
    T(x, NY + 28.5, lab, 24, False, INK, maxw=CW)

# ================================================================ ABSTRACT + QUESTION
AY = NY + 34.5
bar(X0, AY, 2 * CW + GAP, "ABSTRACT"); bar(COL[2], AY, CW, "QUESTION & HYPOTHESES")
ab = ("India announced a 0.4% merchant fee on UPI payments above ₹2,000, capped at ₹300 [1]. The 15 Oct 2026 start was deferred; no new date is "
      "notified as of 20 Dec 2026 [8]. A model calibrated to analyst estimates [5][6] and 10,000 simulations gives a fee pool of about "
      f"₹{POOL_R:,} crore a year (5–95%: ₹{MC5_R:,}–{MC95_R:,}). The fee is levied on merchants; who finally bears it depends on pass-through [9].")
para(ab, X0, AY + 15.5, 2 * CW + GAP, 24, False, INK, maxh=336.4 - (AY + 15.5), name="abstract", lead=1.12)
para("Who bears the fee, who collects it, and does GST gain or leak? H1: few large payments carry most value. H2: banks collect most. H3: cash switching can erode GST.",
     COL[2], AY + 15.5, CW, 24, False, INK, maxh=336.4 - (AY + 15.5), name="question", lead=1.12)

# ================================================================ MIDDLE BAND
MY = 340
bar(COL[0], MY, CW, "METHOD"); bar(COL[1], MY, CW, "RESULTS: POOL & SPLIT"); bar(COL[2], MY, CW, "RESULTS: STATE MAP")
x, y0 = COL[0], MY + 17
G(x, y0, CW, 64, "method workflow")
steps = ["Read the official rules [1][2]", "Fit 4% of payments to 67% [5][6]", "Apply fee, cap and exemptions", "Simulate 10,000 runs", "Split each fee: NPCI split [2]"]
for i, s_ in enumerate(steps):
    yy = y0 + 5 + i * 12.6
    if i < 4: line(x + 5, yy + 5, x + 5, yy + 12.6 - 5, FOREST, 0.8)
    circle(x + 5, yy, 4.6, fill=FOREST); T(x + 5, yy + 3.1, str(i + 1), 24, True, IVORY, anchor="c")
    T(x + 13, yy + 3.1, s_, 24, False, INK, maxw=CW - 13)
cy_ = y0 + 68
rect(x, cy_, CW, 21, stroke=FOREST, lw=0.6, r=1.5)
T(x + 4, cy_ + 9, "Cap check: 0.4% × ₹75,000 = ₹300", 24, True, FOREST_D, maxw=CW - 8)
T(x + 4, cy_ + 18, "so ₹75,000 and above pays ₹300 [1]", 24, False, INK, maxw=CW - 8)
G(x, cy_ + 21, CW, 0, "x")
# --- payment-size distribution
dy = cy_ + 27
dh = (y0 + 228) - dy
G(x, dy, CW, dh, "distribution chart")
para("Model: 4% of payments carry 67% of value [5][6]", x, dy, CW, 24, True, FOREST_D, maxh=22, name="dist head", lead=1.1)
px0, px1, py0, py1 = x + 6, x + CW - 14, dy + 30, dy + dh - 24
t_lo, t_hi = 1.0, 5.0
sx = lambda t: px0 + (t - t_lo) / (t_hi - t_lo) * (px1 - px0)
ts = np.linspace(t_lo, t_hi, 240)
m10, s10 = mu / math.log(10), sig / math.log(10)
cnt = norm.pdf(ts, m10, s10); val = norm.pdf(ts, m10 + sig * sig / math.log(10), s10)
ymax = 0.44
sy = lambda d: py1 - d / ymax * (py1 - py0)
tg = math.log10(2000)
poly([(sx(ts[0]), sy(0))] + [(sx(t), sy(d)) for t, d in zip(ts, val)] + [(sx(ts[-1]), sy(0))], fill=SAGE_L, stroke=None)
tsr = ts[ts >= tg]; vr = val[ts >= tg]; cr = cnt[ts >= tg]
poly([(sx(tg), sy(0))] + [(sx(t), sy(d)) for t, d in zip(tsr, vr)] + [(sx(tsr[-1]), sy(0))], fill=ORANGE_L, stroke=None)
for i in range(len(ts) - 1): line(sx(ts[i]), sy(val[i]), sx(ts[i + 1]), sy(val[i + 1]), FOREST_M, 0.7)
poly([(sx(tg), sy(0))] + [(sx(t), sy(d)) for t, d in zip(tsr, cr)] + [(sx(tsr[-1]), sy(0))], fill=ORANGE, stroke=None)
for i in range(len(ts) - 1): line(sx(ts[i]), sy(cnt[i]), sx(ts[i + 1]), sy(cnt[i + 1]), FOREST_D, 0.9)
line(px0, py1, px1, py1, INK, 0.4)
line(sx(tg), py0 - 3, sx(tg), py1, INK, 0.5, dash=(1.5, 1))
T(sx(tg) - 2, py0 - 0.5, "₹2,000", 24, True, INK, anchor="r")
for t_, lab in [(1, "₹10"), (2, "₹100"), (3, "₹1,000"), (4, "₹10,000"), (5, "₹1 lakh")]:
    line(sx(t_), py1, sx(t_), py1 + 1.8, INK, 0.4); T(sx(t_), py1 + 10, lab, 24, False, INK, anchor="c")
T(sx(3.40), sy(0.16), "67% of value", 24, True, INK)
T(sx(1.18), sy(0.12), "payments", 24, True, FOREST_D)
T(x, py1 + 20.5, "Count (line) and value (shading) by size.", 24, False, INK, maxw=CW)

# --- waterfall
x = COL[1]; wy = y0
G(x, wy, CW, 128, "fee-pool waterfall")
T(x, wy + 8, "Annual fee pool, ₹ crore (nearest 10)", 24, True, FOREST_D, maxw=CW)
bx0, bx1 = x, x + CW - 2; sc = (bx1 - bx0) / 30000
PITCH = 17.4
def wrow(i, lab, right, rcol=INK):
    ry = wy + 13 + i * PITCH
    T(x, ry + 8, lab, 24, False, INK, maxw=CW - tw(right, 24, True) - 4 if right else CW)
    if right: T(x + CW, ry + 8, right, 24, True, rcol, anchor="r")
    return ry + 10.5
yb = wrow(0, "All value above ₹2,000 at 0.4%", f"{NAIVE_R:,}", FOREST_D); rect(bx0, yb, NAIVE_R * sc, 6.5, fill=SAGE)
y2 = wrow(1, "P2PM exemptions", f"−{STEP_EX_R:,} together")
y3 = wrow(2, "₹5-flat sector categories", "")
# one hatched block spanning rows 2 and 3 (the two mechanisms are not separated in the model)
bx_ = bx0 + FLAT_R * sc; bw_ = (NAIVE_R - FLAT_R) * sc
rect(bx_, y2, bw_, y3 + 6.5 - y2, fill=SAND, stroke=INK, lw=0.25)
c.saveState(); cp = c.beginPath(); cp.rect(bx_ * mm, Y(y3 + 6.5), bw_ * mm, (y3 + 6.5 - y2) * mm); c.clipPath(cp, stroke=0, fill=0)
for k in np.arange(-(y3 + 6.5 - y2), bw_, 3.0):
    line(bx_ + k, y3 + 6.5, bx_ + k + (y3 + 6.5 - y2), y2, INK, 0.15)
c.restoreState()
y4 = wrow(3, "₹300 cap above ₹75,000", f"−{STEP_CAP_R:,}"); rect(bx0 + POOL_R * sc, y4, (FLAT_R - POOL_R) * sc, 6.5, fill=SAND, stroke=INK, lw=0.25)
y5 = wrow(4, "Modelled pool (5–95% whisker)", f"{POOL_R:,}", ORANGE); rect(bx0, y5, POOL_R * sc, 6.5, fill=ORANGE)
line(bx0 + MC5 * sc, y5 + 3.25, bx0 + MC95 * sc, y5 + 3.25, INK, 0.6)
for v_ in (MC5, MC95): line(bx0 + v_ * sc, y5 + 0.6, bx0 + v_ * sc, y5 + 5.9, INK, 0.6)
T(x, wy + 13 + 5 * PITCH + 7.5, f"5–95% (10,000 runs): {MC5_R:,}–{MC95_R:,}", 24, False, INK, maxw=CW)
T(x, wy + 13 + 5 * PITCH + 17, "Analysts: 10,000–30,000 [5][6]", 24, False, INK, maxw=CW)
T(x, wy + 13 + 5 * PITCH + 26.5, "Split of the −8,010 not estimated.", 24, False, INK, maxw=CW)

# --- Sankey
sy0 = wy + 131
G(x, sy0, CW, 228 - 131, "sankey")
T(x, sy0 + 8, "₹10,000 payment: merchant pays ₹47.20", 24, True, FOREST_D, maxw=CW)
T(x, sy0 + 17.5, "= ₹40 fee (0.4%) + ₹7.20 GST (18%) [4]", 24, False, INK, maxw=CW)
tot = 47.2; sc2 = 50 / tot; L0y = sy0 + 24
rect(x, L0y, 6, tot * sc2, fill=INK)
GRN2, GRN3 = HexColor("#5E9C77"), HexColor("#8DBBA0")
outs = [("Issuer bank", 16.0, FOREST), ("Acquirer", 12.0, FOREST_M), ("UPI app", 8.0, GRN2), ("App's bank", 4.0, GRN3), ("GST", 7.20, GREY)]
slot, cur = 10.6, 0
for i, (nm, v, col_) in enumerate(outs):
    a0 = L0y + cur * sc2; a1 = a0 + v * sc2; cur += v
    ty = L0y + i * slot; t0, t1 = ty, ty + v * sc2
    p0, p3 = (x + 6, a0), (x + 76, t0); q0, q3 = (x + 6, a1), (x + 76, t1)
    poly(bez(p0, (x + 41, a0), (x + 41, t0), p3) + bez(q3, (x + 41, t1), (x + 41, a1), q0), fill=col_, alpha=0.85)
    rect(x + 76, t0, 5, max(v * sc2, 1.2), fill=col_)
    T(x + 86, ty + max(v * sc2, 1.2) / 2 + 3.2, f"{nm}  ₹{v:.2f}", 24, i < 4, INK, maxw=CW - 86)
para("Banks: 80% by the reported 40/30/20/10 split [2]; 60% in Citi's view [5].", x, sy0 + 78, CW, 24, False, INK, maxh=22, name="bank note", lead=1.1)

# --- choropleth (PhonePe proxy)
x = COL[2]
G(x, y0, CW, 228, "state choropleth + ranking")
T(x, y0 + 8, "PhonePe state shares, 2024 (proxy)", 24, True, FOREST_D, maxw=CW)
LON0, LON1, LAT0, LAT1 = 68.0, 97.6, 6.4, 37.2
kx = math.cos(math.radians(21)); mh_ = 142; mw_ = mh_ * (LON1 - LON0) * kx / (LAT1 - LAT0)
mx0 = x + (CW - mw_) / 2; my0 = y0 + 13
cls = [(1, "#E9F1E2"), (3, "#BBD8B2"), (6, "#7FB48A"), (10, "#3E8A62"), (999, "#1B4332")]
def bin_of(v):
    for i, (lim, col_) in enumerate(cls):
        if v < lim: return i
cfor = lambda v: HexColor(cls[bin_of(v)][1])
proj = lambda lo, la: (mx0 + (lo - LON0) / (LON1 - LON0) * mw_, my0 + (LAT1 - la) / (LAT1 - LAT0) * mh_)
top5 = sorted(((v["share_pct"], k) for k, v in MAP.items()), reverse=True)[:5]
assert bin_of(top5[0][0]) == 4 and top5[0][1] == "Maharashtra" and top5[0][0] > 10
cent = {}
for f in GEO["features"]:
    nm = f["properties"]["st_nm"]; sh = shape(f["geometry"]); col_ = cfor(MAP[nm]["share_pct"]) if nm in MAP else SAND
    for pg in (sh.geoms if sh.geom_type == "MultiPolygon" else [sh]):
        pts = [proj(lo, la) for lo, la in pg.exterior.coords]
        if len(pts) > 2: poly(pts, fill=col_, stroke=white, lw=0.12)
    big = max((sh.geoms if sh.geom_type == "MultiPolygon" else [sh]), key=lambda g_: g_.area)
    cent[nm] = proj(big.representative_point().x, big.representative_point().y)
# rank badges on the map
BADGE = {"Telangana": (0, 2), "Andhra Pradesh": (3, 3), "Karnataka": (-4, 4), "Maharashtra": (-2, 0), "Uttar Pradesh": (0, 0)}
for i, (v, k) in enumerate(top5):
    bxp, byp = cent[k]; ox, oy = BADGE.get(k, (0, 0))
    circle(bxp + ox, byp + oy, 4.6, fill=INK, stroke=white, lw=0.5); T(bxp + ox, byp + oy + 3.1, str(i + 1), 24, True, white, anchor="c")
lgy = my0 + mh_ + 8
labs = ["<1", "1–3", "3–6", "6–10", ">10"]
for i, ((lim, col_), lb) in enumerate(zip(cls, labs)):
    xx = x + i * 34
    rect(xx, lgy - 6.5, 7, 7, fill=HexColor(col_), stroke=INK, lw=0.2); T(xx + 9, lgy, lb, 24, False, INK)
ty0 = lgy + 4
bsc = (CW - 108) / top5[0][0]
for i, (v, k) in enumerate(top5):
    yy = ty0 + i * 9.7
    circle(x + 4.4, yy + 4.6, 4.5, fill=INK); T(x + 4.4, yy + 7.7, str(i + 1), 24, True, white, anchor="c")
    T(x + 12, yy + 7.5, k, 24, False, INK, maxw=62)
    rect(x + 76, yy + 1.8, v * bsc, 6.4, fill=cfor(v), stroke=INK, lw=0.15); T(x + 76 + v * bsc + 2, yy + 7.5, f"{v:.1f}%", 24, True, INK)
T(x, ty0 + 5 * 9.7 + 8.5, "100% = all states, PhonePe [7]; map [10]", 24, False, INK, maxw=CW)

# ================================================================ BOTTOM BAND
BY0 = 589
bar(COL[0], BY0, CW, "GST ON THE FEE"); bar(COL[1], BY0, CW, "GST AT RISK: CASH"); bar(COL[2], BY0, CW, "SENSITIVITY")
cy = BY0 + 17
# --- GST bridge
x = COL[0]; G(x, cy, CW, 100, "gst bridge")
T(x, cy + 8, "Base case, ₹ crore a year", 24, True, FOREST_D, maxw=CW)
bsc = (CW - 2) / 3600
rows_ = [(f"18% GST on the fee ({POOL_R:,})", GG, 0, GG, FOREST_M), ("ITC offset (75% assumed)", -IO, GG - IO, GG, SAND), ("Net GST retained", NG, 0, NG, FOREST_D)]
for i, (lab, val_, lo_, hi_, col_) in enumerate(rows_):
    ry = cy + 12 + i * 17
    T(x, ry + 8, lab, 24, False, INK, maxw=CW - 34); T(x + CW, ry + 8, f"{val_:,}".replace("-", "−"), 24, True, INK, anchor="r")
    rect(x + lo_ * bsc, ry + 10.5, (hi_ - lo_) * bsc, 6, fill=col_, stroke=INK if col_ == SAND else None, lw=0.25)
T(x, cy + 12 + 51 + 8, "(a) GST on the fee: this bridge [4]", 24, True, INK, maxw=CW)
T(x, cy + 12 + 51 + 17.5, "(b) GST on the sale: next chart", 24, True, INK, maxw=CW)
T(x, cy + 12 + 51 + 27, "ITC 50–90%: net ₹340–1,690 cr", 24, False, INK, maxw=CW)

# --- GST scenario
x = COL[1]; G(x, cy, CW, 100, "gst scenario chart")
T(x, cy + 8, "Net GST change, ₹ crore a year", 24, True, FOREST_D, maxw=CW)
px0, px1, py0, py1 = x + 34, x + CW - 20, cy + 13, cy + 56
XM = 1.5; YMIN, YMAX = -2000, 1000
gx = lambda v: px0 + v / XM * (px1 - px0); gy = lambda v: py1 - (v - YMIN) / (YMAX - YMIN) * (py1 - py0)
rect(px0, gy(0), px1 - px0, gy(YMIN) - gy(0), fill=SAND, alpha=0.45); rect(px0, gy(YMAX), px1 - px0, gy(0) - gy(YMAX), fill=SAGE_L, alpha=0.7)
for v_ in (-2000, -1000, 0, 1000):
    line(px0, gy(v_), px1, gy(v_), INK if v_ == 0 else RULE, 0.4 if v_ == 0 else 0.2)
    T(px0 - 2, gy(v_) + 3.2, ("0" if v_ == 0 else f"{v_:+,}".replace("-", "−")), 24, False, INK, anchor="r")
sty = {0.05: (GRN2, None, "5%"), 0.15: (FOREST_D, None, "15%"), 0.30: (INK, (1.2, 1.2), "30%")}
for lam, (col_, dsh, lab) in sty.items():
    p1, p2 = (gx(0), gy(NET_GST)), (gx(XM), gy(NET_GST - SLOPE[lam] * XM))
    line(p1[0], p1[1], p2[0], p2[1], col_, 1.1, dash=dsh)
    T(p2[0] + 2, p2[1] + 3.2, lab, 24, True, col_ if lam != 0.05 else FOREST_M)
    if BE[lam] <= XM: circle(gx(BE[lam]), gy(0), 2.0, fill=INK, stroke=white, lw=0.4)
for t_ in (0, 0.5, 1.0, 1.5):
    T(gx(t_), py1 + 11.5, f"{t_:g}%" if t_ else "0%", 24, False, INK, anchor="c")
T(x + 8, py1 + 21, "of eligible value moved to cash", 24, False, INK, maxw=CW - 8)
T(x, py1 + 31, "Lines: cash sales unreported (assumed).", 24, False, INK, maxw=CW)
T(x, py1 + 40.5, f"Dots: break-even (5% line: {BE[0.05]:.1f}%).", 24, False, INK, maxw=CW)

# --- tornado
x = COL[2]; G(x, cy, CW, 100, "sensitivity tornado")
T(x, cy + 8, "Fee pool, ₹ crore a year", 24, True, FOREST_D)
T(x + CW, cy + 8, f"base {r10(BASE_X):,}", 24, True, INK, anchor="r")
tor = [("Eligible share (65–80%)", pool_fn(elig=0.65), pool_fn(elig=0.80)),
       ("Value share (62–71%)", pool_fn(val=0.62), pool_fn(val=0.71)),
       ("P2M of UPI (28–31%)", pool_fn(p2m=0.28), pool_fn(p2m=0.31)),
       ("Count share (3.5–4.5%)", pool_fn(cnt=0.035), pool_fn(cnt=0.045))]
tor.sort(key=lambda r: -abs(r[2] - r[1]))
lo_, hi_ = 14500, 22500; tx0, tx1 = x + 2, x + CW - 2
txm = lambda v: tx0 + (v - lo_) / (hi_ - lo_) * (tx1 - tx0)
for i, (lab, a, bb) in enumerate(tor):
    ry = cy + 13 + i * 19
    a, bb = min(a, bb), max(a, bb)
    T(x, ry + 8, lab, 24, False, INK, maxw=CW - 68); T(x + CW, ry + 8, f"{r10(a):,}–{r10(bb):,}", 24, True, INK, anchor="r")
    rect(txm(a), ry + 11, txm(BASE_X) - txm(a), 6.5, fill=SAGE, stroke=INK, lw=0.2); rect(txm(BASE_X), ry + 11, txm(bb) - txm(BASE_X), 6.5, fill=FOREST_M, stroke=INK, lw=0.2)
    line(txm(BASE_X), ry + 9.8, txm(BASE_X), ry + 18.7, INK, 0.7)
T(x, cy + 13 + 4 * 19 + 7.5, "One input at a time, assumed ranges.", 24, False, INK, maxw=CW)

# --- conclusion + limitations
TY = cy + 103
bar(COL[0], TY, 2 * CW + GAP, "CONCLUSION"); bar(COL[2], TY, CW, "LIMITATIONS & NEXT STEPS")
conc = (f"The fee is levied on merchants; final incidence depends on pass-through [9]. About 4% of payments carry 67% of value and banks collect most of the fee [2][5]. "
        f"Net GST of ₹{NG:,} crore (ITC 75% assumed) vanishes if {BE[0.15]:.1f}% of eligible value moves to cash (scenario).")
para(conc, COL[0], TY + 15.5, 2 * CW + GAP, 24, False, INK, maxh=32, name="conclusion", lead=1.12)
yy = TY + 15.5
for it in ["Model; 4% / 67% are estimates [5][6]", "ITC 75%, GST rate, cash: assumed", "PhonePe-only map [7]; survey is next"]:
    rect(COL[2], yy + 2.6, 3, 3, fill=FOREST); T(COL[2] + 7, yy + 6.2, it, 24, False, INK, maxw=CW - 7); yy += 9.9

# --- references
RY_ = TY + 48
bar(X0, RY_, FULL, "REFERENCES")
refs = ["PIB, MoF (15 Sep 2026). MDR on specified UPI P2M payments. PRID 2310586.",
        "NPCI OC-237/2026-27 and MDR FAQs (15 Sep 2026), via SCC Online.",
        "Canara Bank (2026). MCC-wise MDR for UPI P2M (₹5 categories).",
        "PTI (16 Sep 2026). 18% GST on MDR; ITC. Telangana Today.",
        "Business Today (2026). Jefferies, Goldman, Citi, UBS, JPMorgan estimates.",
        "CareEdge Ratings (2026). P2M value above ₹2,000, as reported.",
        "PhonePe Pulse (2024). Merchant payments by state.",
        "NPCI statement 13 Oct 2026 via Inc42, Moneylife; PNI (18 Dec 2026).",
        "MediaNama, Elets (2026). Supreme Court: MDR pass-on.",
        "india-maps-data (GitHub). Boundaries; verify vs SoI."]
per = 4
for i in range(3):
    chunk = refs[i * per:(i + 1) * per]
    txt = "<br/>".join(f"[{i * per + j + 1}] {r_}" for j, r_ in enumerate(chunk))
    para(txt, COL[i], RY_ + 15.5, CW, 13, False, INK, maxh=26, name="references", role="ref", lead=1.2)

# --- footer: names, mentor, logo, QR (vector, redrawn from the supplied image; decodes to the same link)
FY = RY_ + 15.5 + 24
QR_GRID = json.load(open("figs/qr_grid.json")); QN = len(QR_GRID)
QT = 38.0                                   # white square incl. quiet zone (mm)
qx0 = X0 + FULL - QT; qy0 = 816 - QT
qm = QT / (QN + 8)                          # module size, 4-module quiet zone
rect(qx0, qy0, QT, QT, fill=white, stroke=INK, lw=0.2)
for r_ in range(QN):
    for c_ in range(QN):
        if QR_GRID[r_][c_]:
            rect(qx0 + (c_ + 4) * qm, qy0 + (r_ + 4) * qm, qm * 1.003, qm * 1.003, fill=black, stroke=None, lw=0)
G(qx0, qy0, QT, QT, "qr")
lw_ = 80; lh_ = lw_ * 89 / 418
LBL_W = 63
lx = qx0 - 4 - LBL_W - 8 - lw_
line(X0, FY, qx0 - 4, FY, INK, 0.3528)
assert FY + 2 + lh_ <= 816.2, (FY, lh_)
fy_mid = FY + 2 + lh_ / 2
ft0 = FY + 2                                # footer row top
b1, b2 = ft0 + 6.4, ft0 + 15.4              # two text baselines
T(X0, b1, "Lucky Ansari", 24, True, INK)
T(X0 + tw("Lucky Ansari", 24, True), b1, "  ·  SAP 70022400539  ·  BTech CE", 24, False, INK, maxw=2 * CW)
T(X0, b2, "Mentor: CMA Dr. Ashok Panigrahi", 24, False, INK, maxw=2 * CW)
c.drawImage("figs/logo_nmims.png", lx * mm, Y(FY + 2 + lh_), width=lw_ * mm, height=lh_ * mm, mask="auto")
G(lx, FY + 2, lw_, lh_, "logo")
T(qx0 - 4, fy_mid + 3.2, "Scan for more", 24, True, INK, anchor="r")
assert X0 + tw("Lucky Ansari", 24, True) + tw("  ·  SAP 70022400539  ·  BTech CE", 24, False) < lx - 6, "name line would reach the logo"

c.showPage(); c.save()

# ================================================================ QC
area = W * H
gsum = sum(w * h for _, _, _, w, h in GRAPH if w * h > 0)
body_under = [(s, r, n) for s, r, n in FONTLOG if s < 24 and r not in ("ref",)]
qc = dict(output=OUT, bleed_mm=BL, page_mm=[W, H], graphics_area_pct=round(gsum / area * 100, 1),
          graphics_without_key_numbers_pct=round((gsum - FULL * 32) / area * 100, 1),
          graphics=[(n, round(w * h)) for n, _, _, w, h in GRAPH if w * h > 0],
          sizes_used=sorted({(s, r) for s, r, _ in FONTLOG}), body_text_below_24pt=body_under,
          numbers=dict(pool=POOL_R, naive=NAIVE_R, exempt_step=STEP_EX_R, cap_step=STEP_CAP_R, mc5=MC5_R, mc95=MC95_R, gross_gst=GG, itc=IO, net_gst=NG,
                       break_even={str(k): round(v, 3) for k, v in BE.items()}), warnings=warn)
json.dump(qc, open("out/poster_v5_qc.json", "w"), indent=1, ensure_ascii=False)
print(json.dumps({k: v for k, v in qc.items() if k not in ("graphics",)}, indent=1, ensure_ascii=False))
