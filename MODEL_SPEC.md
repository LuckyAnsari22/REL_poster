# Who pays when UPI stops being free? Model specification

Everything is driven by `params.json`; `./build.sh` regenerates results, figures and the A1 poster.
Requires python3, numpy, scipy, matplotlib, reportlab, qrcode, Pillow; fonts Liberation Sans (Arial metrics) and FreeSans (rupee sign).

## 1. Policy being modelled (announced NPCI framework, circular OC-237/2026-27)
- 0.4% MDR on P2M UPI payments above Rs 2,000; fee capped at Rs 300 for payments of Rs 75,000 and above.
- P2P free. Small merchants up to Rs 1 lakh/month via UPI QR exempt. Flat Rs 5 above Rs 2,000 for railways, fuel, telecom, insurance, agri inputs, utilities, card dues, tax. 0.02% (cap Rs 300) for capital markets. Credit-linked UPI excluded. No surcharging.
- 18% GST on MDR (effective 0.472%); ITC available to registered regular merchants only.
- Split: issuer 40 / acquirer 30 / app 20 / app's partner bank 10 (NPCI); Citi: banks 60 / apps 25 / aggregators 15.
- STATUS: effective date was 15 Oct 2026, then postponed past Diwali; rollout still pending in early Dec 2026. Re-check before the symposium and call it the "announced framework".

## 2. Inputs (all in params.json with source refs)
| Input | Base (low-high) | Type |
|---|---|---|
| UPI value, annualised from Nov 2026 | Rs 31.13 lakh cr/month | NPCI data |
| P2M share of UPI value | 29% (28-31) | CareEdge |
| Share of P2M payments above Rs 2,000 | 4% (3.5-4.5) | Jefferies, IIMB, CareEdge |
| Share of P2M value above Rs 2,000 | 67% (62-71) | same |
| Share of above-threshold value paying full 0.4% | 72% (65-80) | derived from Goldman/Citi 45-50% of P2M value |
| App volume shares | PhonePe 45.1, GPay 31.9, Paytm ~8 | NPCI/MediaNama Oct 2026 |
| GST rate on goods (average) | 10.84% (9.5-12) | PTI/News18 |
| Share of MDR payers with ITC | 75% (50-90) | ASSUMPTION |
| Share of cash-diverted sales left unreported | 5 / 15 / 30% | ASSUMPTION |
| Subsidy (Budget FY27) | Rs 2,000 cr | Union Budget |
| Merchant net margin benchmark | 4.3% | DMart FY26 |

## 3. Equations
1. Lognormal ticket size, ln X ~ N(mu, sigma). Calibrate on two constraints: P(X>2000)=c (count share), E[X;X>2000]/E[X]=v (value share). With z_c = Phi^-1(1-c), z_v = Phi^-1(1-v): sigma = z_c - z_v, mu = ln 2000 - z_c*sigma. Base: sigma 2.19, mu 3.766, mean ticket Rs 476.
2. Let a = Rs 2,000, b = Rs 75,000, E = exp(mu + sigma^2/2) (mean ticket). Expected fee per payment (closed form):
   fee = 0.004 * E * [Phi((ln b - mu - sigma^2)/sigma) - Phi((ln a - mu - sigma^2)/sigma)] + 300 * P(X > b),
   i.e. 0.4% of value between a and b, plus a flat Rs 300 for payments above b. Take rate tau = fee / E (fee per rupee of all P2M value).
3. Pool (Rs cr) = annual P2M value x eligibility x tau, where eligibility (72%) is the share of above-threshold value that pays the full 0.4% (rest is exempt, Rs 5 flat or 0.02%). Naive pool = P2M value x value share above a x 0.4%; "flat" pool = same but only on eligible value (before the cap).
4. Stakeholder split = pool x split shares; PhonePe + GPay = app share x 77% (their share of app volume).
5. Merchant burden (% of net profit) = share of sales above 2,000 x 0.472% / net margin  (no ITC); with ITC the GST part is recovered, leaving 0.4%.
6. GST gained = 18% x pool x (1 - ITC share).
7. GST lost = (value moved to cash x lambda) x avg GST rate, lambda = unreported share.
8. Break-even share x* = GST gained / (lambda x g x eligible value).
9. Monte Carlo: 10,000 draws, seed 42, triangular distributions over the low/base/high ranges above.

## 4. Results (base; Rs crore per year)
Naive 0.4% on all above-2,000 value 28,610; flat 0.4% on eligible 20,599; with cap 18,750; Monte Carlo median 18,961 (5-95%: 17,210-20,859). Cap trims ~9% (3% if sigma=1.9, 20% if sigma=2.5). Analyst range 15,000-22,000.

## 4b. State map (Image 05)
Median pool x each state's share of PhonePe Pulse 2024 merchant-payment value (36 states/UTs, `data/pulse_merchant_2024.json`, from the public PhonePe Pulse GitHub data). Top five: Maharashtra 12.4%, Karnataka 12.1%, Telangana 9.4%, Uttar Pradesh 9.3%, Andhra Pradesh 7.8% (51% together).
Assumes PhonePe's geography represents all UPI merchant payments and that the share of large tickets is the same in every state. Both are illustrative; metros likely have larger tickets, so their true share of the pool is probably higher.
Boundaries: district polygons from udit-001/india-maps-data dissolved to states. VERIFY the outer border against the official Survey of India depiction before printing; India has rules about how its map may be shown.

## 5. Honest limits (put these in front of the mentors)
- The model pool sitting inside the analyst range is partly by construction (eligibility is derived from the analysts' own 45-50%). Say "consistent with", not "validated".
- The lognormal tail beyond Rs 75,000 is unobserved; sigma sensitivity is reported.
- ITC share and unreported-cash share are assumptions; the fiscal block is illustrative, not a revenue forecast.
- No survey has been run (`survey_done: false`). The poster states behaviour ranges are assumed. If you run a merchant survey, put results in params.json (behaviour block), set survey_done to true, and rebuild; the Method line changes automatically.
- Out-of-sample check: the fitted distribution gives ~87% of payments under Rs 500 vs IIMB's ~86%.
- Behavioural evidence quoted from LocalCircles (merchants n=32,796; users n>67,000) is self-selected online polling, not representative.

## 6. Poster v3 design notes ("The Rs 2,000 Toll Gate")
- Colour meaning (Indian road signage): green = free (up to Rs 2,000, zero MDR); yellow = the Rs 2,000 line; saffron = the toll (fee); blue shades = banks (issuer, acquirer, partner bank); teal = UPI apps; violet = GST/government; khaki = cash; brick red = loss. Mint border and rules follow the REL template.
- The toll-plaza image is symbolic: 100 vehicles = 100 payments. Each vehicle is the conditional mean of one percentile slice of the fitted lognormal, so the 96 small vehicles carry 33% of the value and the 4 trucks 67%. Vehicles, coins, sacks and scales are illustrations, not data.
- Receipt and coin stacks: Rs 10,000 payment, MDR Rs 40 + GST Rs 7.20 = Rs 47.20; 1 coin = Rs 0.80; NPCI split 40/30/20/10 (16.00 / 12.00 / 8.00 / 4.00) and GST 7.20 (9 coins).
- Scales: GST gained (median Rs 941 cr) against GST lost at 0.5%, 1.1% (break-even) and 3.0% of eligible value moved to cash, with 15% of cash sales unreported (assumption). 1 coin or sack = Rs 250 cr.
- Rate card: share of large sales x 0.472% / net margin, no input tax credit. The ringed cell is a DMart-like case (4.3% margin, 60% large sales = 6.6%).
- Build: `./build.sh [QR_URL]` regenerates the model, art (cairo) and poster (reportlab). Fonts: Liberation Sans (Arial metrics), FreeSans for the rupee sign, Liberation Mono for the receipt.
- Before printing: check the India outline against the Survey of India depiction, re-check the MDR start status, and fill the remaining placeholders (SAP IDs, course). v3.1 is a light, flat version with the NMIMS logo and the supplied QR code (https://q.me-qr.com/guyxp05t).
