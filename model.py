"""UPI MDR simulation: ticket-size model -> fee pool -> split -> merchant burden -> behaviour & fiscal scenarios.
Run:  python model.py        (reads params.json, writes out/results.json)
Every number on the poster comes from out/results.json.
"""
import json, math
import numpy as np
from scipy.stats import norm

P = json.load(open("params.json"))
rng = np.random.default_rng(P["seed"])
N = P["n_sims"]
LAKH_CR_TO_CR = 1e5  # 1 lakh crore = 1,00,000 crore


def tri(d, size=None):
    return rng.triangular(d["low"], d["mode"], d["high"], size)


# ---------- 1. calibrate lognormal payment-size model ----------
T = P["ticket_distribution"]
a, b = math.log(T["threshold"]), math.log(T["cap_from"])


def calibrate(c2, v2):
    """Lognormal(mu, sigma) matching: share of payments above threshold = c2, share of value above threshold = v2."""
    zc, zv = norm.ppf(1 - c2), norm.ppf(1 - v2)
    sigma = zc - zv
    mu = a - zc * sigma
    return mu, sigma


def take_rate(mu, sigma):
    """Expected fee per rupee of P2M value under: 0.4% above threshold, capped at cap_fee from cap_from (full-rate payments)."""
    ex = np.exp(mu + sigma ** 2 / 2)
    part_mean = ex * (norm.cdf((b - mu - sigma ** 2) / sigma) - norm.cdf((a - mu - sigma ** 2) / sigma))
    p_cap = 1 - norm.cdf((b - mu) / sigma)
    fee_per_payment = T["rate"] * part_mean + T["cap_fee"] * p_cap
    value_share_above = 1 - norm.cdf((a - mu - sigma ** 2) / sigma)
    value_share_capped = 1 - norm.cdf((b - mu - sigma ** 2) / sigma)
    return fee_per_payment / ex, value_share_above, value_share_capped, ex


# ---------- 2. base case (modal inputs) ----------
upi_annual = sum(P["upi"]["monthly_value_lakh_cr"].values()) * 12 / P["upi"]["annualise_from_months"]  # lakh crore
mu0, sg0 = calibrate(T["count_share_above_threshold"]["mode"], T["value_share_above_threshold"]["mode"])
tau0, vs0, vcap0, ex0 = take_rate(mu0, sg0)
p2m0 = upi_annual * P["p2m_share_of_upi_value"]["mode"]
elig0 = P["eligibility_of_above_threshold_value"]["mode"]
flat0 = p2m0 * LAKH_CR_TO_CR * elig0 * T["rate"] * vs0
pool0 = p2m0 * LAKH_CR_TO_CR * elig0 * tau0

base = dict(
    upi_annual_lakh_cr=upi_annual,
    p2m_lakh_cr=p2m0,
    above_threshold_lakh_cr=p2m0 * vs0,
    eligible_lakh_cr=p2m0 * vs0 * elig0,
    mu=mu0, sigma=sg0, mean_ticket=ex0,
    share_payments_below_500=float(norm.cdf((math.log(500) - mu0) / sg0)),
    value_share_above_cap=float(vcap0),
    naive_pool_cr=p2m0 * LAKH_CR_TO_CR * vs0 * T['rate'],
    flat_pool_cr=flat0, pool_cr=pool0, cap_trim_cr=flat0 - pool0, cap_trim_pct=(flat0 - pool0) / flat0 * 100,
    take_rate_on_eligible_pct=tau0 / vs0 * 100,
)

# ---------- 3. Monte Carlo over uncertain inputs ----------
c2 = tri(T["count_share_above_threshold"], N)
v2 = tri(T["value_share_above_threshold"], N)
mu, sg = calibrate(c2, v2)
tau, vs, vcap, ex = take_rate(mu, sg)
share = tri(P["p2m_share_of_upi_value"], N)
upi_draw = upi_annual * rng.normal(1.0, 0.03, N)
p2m = upi_draw * share * LAKH_CR_TO_CR  # crore
elig = tri(P["eligibility_of_above_threshold_value"], N)
pool = p2m * elig * tau
flat = p2m * elig * T["rate"] * vs
elig_value = p2m * vs * elig  # crore of value paying the full 0.4%


def q(x, ps=(5, 50, 95)):
    return [float(np.percentile(x, p)) for p in ps]


mc = dict(
    pool_cr=q(pool), flat_pool_cr=q(flat), cap_trim_pct=q((flat - pool) / flat * 100),
    sigma=q(sg), eligible_value_cr=q(elig_value),
)

# validation against analyst estimates
AN = P["analyst_pool_cr"]
inside = float(np.mean((pool >= AN["range_low"]) & (pool <= AN["range_high"])))
mc["share_of_runs_inside_analyst_range"] = inside

# ---------- 4. who gets the money ----------
sp = {k: v for k, v in P["split_scenarios"]["npci_framework"].items() if k != "ref"}
sc = {k: v for k, v in P["split_scenarios"]["citi_estimate"].items() if k != "ref"}
med_pool = mc["pool_cr"][1]
split = dict(
    npci={k: v * med_pool for k, v in sp.items()},
    citi={k: v * med_pool for k, v in sc.items()},
)
apps = {k: v for k, v in P["app_volume_share_oct_2026"].items() if k not in ("ref", "note")}
app_pool_npci = split["npci"]["UPI app"]
app_pool_citi = split["citi"]["UPI apps"]
split["apps_by_app_npci"] = {k: v * app_pool_npci for k, v in apps.items()}
split["apps_by_app_citi"] = {k: v * app_pool_citi for k, v in apps.items()}
split["top2_share_of_app_volume"] = apps["PhonePe"] + apps["Google Pay"]
split["banks_total_npci_share"] = sp["Issuer bank"] + sp["Acquirer"] + sp["App's partner bank"]

# ---------- 5. merchant burden grid ----------
G = P["merchant_grid"]
margins = np.array(G["net_margins_pct"], float)
shares = np.array(G["high_ticket_share_pct"], float)
r_itc, r_noitc = T["rate"], T["rate"] * (1 + P["gst"]["rate_on_mdr"])
grid_noitc = (shares[:, None] / 100 * r_noitc) / (margins[None, :] / 100) * 100
grid_itc = (shares[:, None] / 100 * r_itc) / (margins[None, :] / 100) * 100
bm = G["benchmark_margin_pct"]
merchant = dict(
    margins=margins.tolist(), shares=shares.tolist(),
    grid_noitc=grid_noitc.tolist(), grid_itc=grid_itc.tolist(),
    eff_rate_itc_pct=r_itc * 100, eff_rate_noitc_pct=r_noitc * 100,
    example_dmart_60_noitc=float(0.6 * r_noitc / (bm / 100) * 100),
    example_dmart_60_itc=float(0.6 * r_itc / (bm / 100) * 100),
    example_2pct_100_noitc=float(1.0 * r_noitc / 0.02 * 100),
)

# ---------- 6. behaviour: pool retained vs attrition ----------
B = P["behaviour"]
att = B["attrition_scenarios_pct_of_eligible_value"]
behaviour = dict(
    attrition_pct=att,
    pool_retained_cr=[med_pool * (1 - x / 100) for x in att],
    per_10pct_loss_cr=med_pool * 0.10,
)

# ---------- 7. fiscal break-even: GST on MDR vs GST lost on unreported cash sales ----------
g_rate = rng.triangular(P["gst"]["avg_effective_rate_on_sales"]["low"], P["gst"]["avg_effective_rate_on_sales"]["mode"],
                        P["gst"]["avg_effective_rate_on_sales"]["high"], N)
itc_share = tri(P["gst"]["share_of_mdr_payers_with_itc"], N)
lam_mc = tri(B["unreported_share_of_cash_sales"], N)
gst_gain = P["gst"]["rate_on_mdr"] * pool * (1 - itc_share)  # net GST on MDR actually retained by the exchequer
sub = P["subsidy"]["fy27_incentive_cr"]

x_grid = np.linspace(0, 5, 101)  # % of eligible value moved to cash
lams = B["unreported_share_of_cash_sales"]["scenarios"]
med_elig = float(np.median(elig_value))
med_g = float(np.median(g_rate))
loss_lines = {f"{int(l*100)}": [float(med_elig * x / 100 * l * med_g) for x in x_grid] for l in lams}
gain_med = float(np.median(gst_gain))
xstar_base = {}
for l in lams:
    xs = gst_gain / (l * g_rate * elig_value) * 100
    xs_sub = (gst_gain + sub) / (l * g_rate * elig_value) * 100
    xstar_base[f"{int(l*100)}"] = dict(no_subsidy=q(xs), with_subsidy=q(xs_sub))
xs_mix = gst_gain / (lam_mc * g_rate * elig_value) * 100
fiscal = dict(
    x_grid_pct=x_grid.tolist(), loss_lines_cr=loss_lines,
    gst_gain_cr=q(gst_gain), gst_gain_median_cr=gain_med, subsidy_cr=sub,
    breakeven_pct_of_eligible_value=xstar_base,
    breakeven_mixed_lambda=q(xs_mix),
    median_eligible_value_cr=med_elig, median_g=med_g,
    share_of_runs_breakeven_below_1pct_lambda15=float(np.mean(gst_gain / (0.15 * g_rate * elig_value) * 100 < 1.0)),
)

# ---------- 8. curves for figures ----------
xs = np.logspace(1, 6, 400)
lx = np.log(xs)
cdf_count = norm.cdf((lx - mu0) / sg0)
cdf_value = norm.cdf((lx - mu0 - sg0 ** 2) / sg0)
curves = dict(x=xs.tolist(), cdf_count=cdf_count.tolist(), cdf_value=cdf_value.tolist())

# sensitivity of cap trim to tail heaviness (sigma), holding everything else at base
sens = []
for s_ in (1.9, 2.19, 2.5):
    zc = norm.ppf(1 - T["count_share_above_threshold"]["mode"])
    mu_s = a - zc * s_
    t_, vs_, _, _ = take_rate(mu_s, s_)
    f_ = T["rate"] * vs_
    sens.append(dict(sigma=s_, value_share_above=float(vs_), cap_trim_pct=float((f_ - t_) / f_ * 100)))

res = dict(base=base, mc=mc, split=split, merchant=merchant, behaviour=behaviour, fiscal=fiscal,
           curves=curves, sensitivity_sigma=sens, params_snapshot=dict(analyst=AN))
json.dump(res, open("out/results.json", "w"), indent=1)

# ---------- console summary ----------
print(f"UPI annualised value  : Rs {upi_annual:,.1f} lakh crore")
print(f"P2M annualised        : Rs {p2m0:,.1f} lakh crore | above 2,000: Rs {p2m0*vs0:,.1f} | full-rate eligible: Rs {p2m0*vs0*elig0:,.1f}")
print(f"Calibrated sigma={sg0:.3f} mu={mu0:.3f} mean ticket=Rs {ex0:,.0f} | payments<500: {base['share_payments_below_500']*100:.1f}% (IIMB says ~86%)")
print(f"Value share in payments >= 75,000: {vcap0*100:.1f}% of P2M value")
print(f"Flat 0.4% pool (no cap): Rs {flat0:,.0f} cr | with cap: Rs {pool0:,.0f} cr | cap trims {base['cap_trim_pct']:.1f}%")
print(f"Monte Carlo pool 5/50/95: {[round(x) for x in mc['pool_cr']]} | runs inside analyst range {inside*100:.0f}%")
print(f"Cap trim % 5/50/95: {[round(x,1) for x in mc['cap_trim_pct']]} | sigma 5/50/95 {[round(x,2) for x in mc['sigma']]}")
print("Sigma sensitivity:", sens)
print("NPCI split (cr):", {k: round(v) for k, v in split['npci'].items()})
print("Citi split (cr):", {k: round(v) for k, v in split['citi'].items()})
print("Apps (NPCI 20%) by app:", {k: round(v) for k, v in split['apps_by_app_npci'].items()})
print(f"Merchant example DMart margin 4.3%, 60% high-ticket: noITC {merchant['example_dmart_60_noitc']:.1f}% | ITC {merchant['example_dmart_60_itc']:.1f}%")
print(f"Per 10% of eligible value leaving UPI: -Rs {behaviour['per_10pct_loss_cr']:,.0f} cr")
print(f"GST net gain on MDR 5/50/95: {[round(x) for x in fiscal['gst_gain_cr']]}")
for k, v in fiscal["breakeven_pct_of_eligible_value"].items():
    print(f"  break-even cash shift (lambda={k}%): no subsidy {[round(x,2) for x in v['no_subsidy']]} | with Rs2,000cr {[round(x,2) for x in v['with_subsidy']]}")
print("Break-even mixed lambda 5/50/95:", [round(x, 2) for x in fiscal["breakeven_mixed_lambda"]])
