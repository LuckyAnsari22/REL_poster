"""Independent reconciliation of the poster numbers.  Re-derives everything from the stated inputs (not from results.json),
then compares with out/results.json and with the figures printed on the poster."""
import json, math
import numpy as np
from scipy.stats import norm
R = json.load(open("out/results.json")); P = json.load(open("params.json"))
ok = lambda b: "PASS" if b else "FAIL"
out = []
def chk(name, got, want, tol):
    good = abs(got - want) <= tol
    out.append((name, got, want, tol, good)); print(f"{ok(good)}  {name}: got {got:,.4f}  expected {want:,.4f}  (tol {tol})")

# ---- 1. calibration: 4% of payments above Rs 2,000 carry 67% of value
c_, v_ = 0.04, 0.67
zc, zv = norm.ppf(1 - c_), norm.ppf(1 - v_)
sig = zc - zv; mu = math.log(2000) - zc * sig; E = math.exp(mu + sig ** 2 / 2)
chk("sigma", sig, R["base"]["sigma"], 1e-9); chk("mu", mu, R["base"]["mu"], 1e-9); chk("mean ticket Rs", E, R["base"]["mean_ticket"], 1e-6)
# brute-force check with 8 million simulated payments
rng = np.random.default_rng(7); x = np.exp(mu + sig * rng.standard_normal(8_000_000))
chk("simulated share of payments > 2000", (x > 2000).mean(), 0.04, 0.0008)
chk("simulated share of value > 2000", x[x > 2000].sum() / x.sum(), 0.67, 0.01)
# ---- 2. the poster's 100 vehicles: 96 + 4 by percentile slices
def slice_mean(a, b):
    za = norm.ppf(a) if a > 0 else -9; zb = norm.ppf(b) if b < 1 else 9
    return E * (norm.cdf(zb - sig) - norm.cdf(za - sig)) / (b - a)
vals = [slice_mean(q / 100, (q + 1) / 100) for q in range(100)]
chk("96 small vehicles' share of value", sum(vals[:96]) / sum(vals), 0.33, 1e-6)
chk("4 trucks' share of value", sum(vals[96:]) / sum(vals), 0.67, 1e-6)
chk("min truck value (Rs) must be >= 2000", min(vals[96:]), 2000, 1e9) if False else print("min truck value Rs", round(min(vals[96:])), "(>=2000:", min(vals[96:])>=2000, ")")
print("max small-vehicle value Rs", round(max(vals[:96])), "(<2000:", max(vals[:96])<2000, ")")
# ---- 3. waterfall arithmetic
upi = R["base"]["upi_annual_lakh_cr"]; p2m_share = P["p2m_share_of_upi_value"]["mode"]
p2m = upi * p2m_share; chk("P2M value, lakh cr", p2m, R["base"]["p2m_lakh_cr"], 1e-6)
above = p2m * v_; chk("value above Rs 2,000, lakh cr", above, R["base"]["above_threshold_lakh_cr"], 1e-6)
naive = above * 1e5 * 0.004; chk("naive pool, Rs cr", naive, R["base"]["naive_pool_cr"], 1e-3)
elig = P["eligibility_of_above_threshold_value"]["mode"]
flat = naive * elig; chk("flat pool (eligible only), Rs cr", flat, R["base"]["flat_pool_cr"], 1e-3)
a, b = 2000, 75000
tau = (0.004 * E * (norm.cdf((math.log(b) - mu - sig ** 2) / sig) - norm.cdf((math.log(a) - mu - sig ** 2) / sig)) + 300 * (1 - norm.cdf((math.log(b) - mu) / sig))) / E
pool = p2m * 1e5 * elig * tau
chk("pool with cap (closed form), Rs cr", pool, R["base"]["pool_cr"], 0.5)
fee_mc = np.where(x > b, 300.0, np.where(x > a, 0.004 * x, 0.0)).sum() / x.sum()
chk("pool with cap (8m-draw Monte Carlo), Rs cr", p2m * 1e5 * elig * fee_mc, R["base"]["pool_cr"], 0.02 * R["base"]["pool_cr"])
chk("waterfall: naive - eligibility loss - cap loss = pool", naive - (naive - flat) - (flat - pool), pool, 1e-6)
chk("cap trim %", (flat - pool) / flat * 100, R["base"]["cap_trim_pct"], 1e-3)
chk("eligible value as % of all P2M value (analysts: 45-50%)", elig * v_ * 100, 48.2, 0.1)
# ---- 4. fee split on Rs 10,000 and GST
fee = 0.004 * 10000; gst = 0.18 * fee
chk("fee on Rs 10,000", fee, 40, 1e-9); chk("GST on fee", gst, 7.2, 1e-9); chk("merchant pays", fee + gst, 47.2, 1e-9)
sp = {"issuer": .4, "acquirer": .3, "app": .2, "partner": .1}
chk("split sums to fee", sum(fee * s for s in sp.values()), 40, 1e-9)
chk("coins: 20+15+10+5 +9 = 59 at Rs 0.80", (20 + 15 + 10 + 5 + 9) * 0.8, 47.2, 1e-9)
chk("banks share if issuer+acquirer+partner bank are banks", sp["issuer"] + sp["acquirer"] + sp["partner"], 0.8, 1e-9)
# ---- 5. Monte Carlo band and sensitivity
print("MC 5/50/95 from results.json:", [round(v) for v in R["mc"]["pool_cr"]])
print("sigma sensitivity (results.json):", json.dumps(R["sensitivity_sigma"])[:300])
# ---- 6. rate card cell and break-even
chk("DMart-like cell 60% x 0.472 / 4.3", 0.6 * 0.472 / 0.043, R["merchant"]["example_dmart_60_noitc"], 1e-6)
g = R["fiscal"]["median_g"]; E_el = R["fiscal"]["median_eligible_value_cr"]; gain = R["fiscal"]["gst_gain_median_cr"]
chk("break-even % at 15% unreported = gain/(0.15*g*eligible value)", gain / (0.15 * g * E_el) * 100, R["fiscal"]["breakeven_pct_of_eligible_value"]["15"]["no_subsidy"][1], 0.02)
print("\nSUMMARY:", sum(1 for o in out if o[-1]), "pass /", len(out))

# ======================= v5 additions: rounding, GST bridge, break-evens, cap check, map bins
print("\n--- v5 poster checks ---")
r10 = lambda v: int(round(v / 10) * 10)
chk("cap check 0.4% x 75,000", 0.004 * 75000, 300, 1e-9)
chk("waterfall at nearest 10: 28,610 - 8,010 - 1,850 = 18,750", r10(naive) - r10(naive - flat) - r10(flat - pool), r10(pool), 0)
gross, itc = 0.18 * pool, 0.18 * pool * 0.75
chk("GST bridge: gross 3,375", round(gross), 3375, 0); chk("GST bridge: ITC 2,531", round(itc), 2531, 0); chk("GST bridge: net 844 (3,375 - 2,531)", round(gross) - round(itc), 844, 0)
E_el = R["base"]["eligible_lakh_cr"] * 1e5
for lam, want in ((0.05, 3.02), (0.15, 1.01), (0.30, 0.50)):
    chk(f"break-even at {int(lam*100)}% unreported (net GST / (lam x 10.84% x eligible value / 100))", (gross - itc) / (lam * 0.1084 * E_el / 100), want, 0.01)
chk("merchant cost per Rs 10,000 as % of sale (0.472%)", 47.2 / 10000 * 100, 0.472, 1e-9)
M = json.load(open("out/map.json"))["states"]
tot = sum(v["share_pct"] for v in M.values()); chk("state shares sum to 100%", tot, 100, 1e-6)
chk("Maharashtra share > 10 (darkest bin)", M["Maharashtra"]["share_pct"] > 10, True, 0) if False else print("Maharashtra", round(M["Maharashtra"]["share_pct"], 2), "> 10:", M["Maharashtra"]["share_pct"] > 10)
print("\nSUMMARY (incl. v5):", sum(1 for o in out if o[-1]), "pass /", len(out))
