---
title: "THE ₹2,000 UPI TOLL GATE: research-accuracy audit and print checklist (poster v5)"
author: "Lucky Ansari. Checked 20 Dec 2026."
---

Status key: **Verified** = stated in the source named. **Verified (secondary)** = reported by reputable media quoting officials, primary text not retrieved. **Model assumption** = our input or estimate, labelled on the poster. **To be verified** = could not be confirmed.

# 1. Claim audit

| # | Claim on poster | Number | Source | Status |
|---|---|---|---|---|
| 1 | MDR applies to specified P2M payments above ₹2,000 | 0.4%, ₹2,000 | [1] PIB 15 Sep 2026 | Verified |
| 2 | Cap for payments of ₹75,000 and above; arithmetic 0.4% × ₹75,000 = ₹300 | ₹300 | [1]; shown on poster; `reconcile.py` | Verified |
| 3 | Qualifying small merchants (P2PM, up to ₹1 lakh a month on UPI QR) pay zero MDR | ₹1 lakh | [1] | Verified |
| 4 | ₹5 flat for railways, telecom, insurance, fuel, agricultural inputs | ₹5 | [1] | Verified |
| 5 | ₹5 flat also covers utility bills, education, government payments | ₹5 | [3] Canara MCC table; Business Today | Verified (secondary) |
| 6 | "About 96% of merchant transactions unaffected" (MoF statement) | 96% | [1], quoted: "approximately 96% of merchant transactions will remain unaffected" | Verified as a statement. **Basis (count or value) is not stated.** The PIB text says "merchant transactions", not "P2M". |
| 7 | Hero split of 96 cars and 4 trucks (payments up to or above ₹2,000) | 96 / 4 | Model, calibrated on [5][6] | Model assumption. Labelled as the model's, separate from the MoF statistic. |
| 8 | 4% of payments carry about 67% of value | 4%, 67% | [5] Jefferies via Business Today; [6] CareEdge 67.2% | Model assumption (analyst estimates). Press figures range 65–70%. CareEdge also reports a 20.1% share of transactions above ₹2,000 (Q1 FY27), which does not fit a 4% count; unresolved, shown as a limitation. |
| 9 | 15 Oct 2026 start was deferred; no new date as of 20 Dec 2026 | 13 Oct 2026 | [8] NPCI statement of 13 Oct ("immediately post Diwali, date to be notified"), reported by Inc42, Moneylife, Deccan Herald; PNI, Inc42 18 Dec | Verified (secondary). Diwali has passed and a fresh search on 20 Dec found no revised date. **Re-check on the day before printing.** |
| 10 | Merchant pays ₹47.20 on ₹10,000 = ₹40 fee + ₹7.20 GST | 40 + 7.20 | Arithmetic; GST 18% on MDR per [4] | Verified (secondary) for GST; GST notification text not retrieved |
| 11 | Modelled annual fee pool | ₹18,750 cr (5–95%: 17,210–20,860) | Model, 10,000 runs; `reconcile.py` | Model assumption. Nearest ₹10 crore, used everywhere. |
| 12 | Waterfall: 28,610 − 8,010 − 1,850 = 18,750 | as shown | Model; sum checked | Model assumption |
| 13 | P2PM exemptions and ₹5-flat sectors | 8,010 combined | Model residual from eligibility factor 72% (derived from analysts' 45–50% of P2M value eligible) | Model assumption. **The split between the two mechanisms is not estimated**, so they share one hatched block. |
| 14 | ₹300 cap trims the pool | ₹1,850 cr (9%) | Model | Model assumption |
| 15 | Analyst fee-pool estimates | ₹10,000–30,000 cr | [5][6] (UBS low end to CareEdge high end) | Verified (secondary) |
| 16 | Banks take 80% under the reported 40/30/20/10 split | ₹32 of ₹40 | [2] as reported by Entrepreneur, IBTimes | To be verified. NPCI circular text not retrieved. 80% counts the app's partner bank as a bank. |
| 17 | Banks take 60% in Citi's view (UBS: 60–70%) | 60% | [5] | Verified (secondary). This is where "60%" comes from. |
| 18 | GST bridge: 18% of 18,750 = 3,375; ITC offset 2,531; net 844 | ₹ crore | Arithmetic; `reconcile.py` | Arithmetic verified |
| 19 | ITC claimed by 75% of payers | 75% (range 50–90%) | None public | Model assumption. Net would be ₹340–1,690 cr across 50–90%. |
| 20 | Registered merchants can claim ITC on GST paid on MDR | qualitative | [4] PTI, CBIC official | Verified (secondary) |
| 21 | Cash switching erases the net GST | break-even 1.0% (15% unreported) | Model: net GST ÷ (unreported share × 10.84% × eligible value) | Scenario, not forecast. Break-evens: 3.0% at 5% unreported, 1.0% at 15%, 0.5% at 30%. |
| 22 | Average effective GST rate on sales | 10.84% | PTI, earlier research | **To be verified.** Not printed on the poster; flagged in Limitations as "GST rate". |
| 23 | Unreported share of cash sales | 5 / 15 / 30% | None | Model assumption |
| 24 | State shares of PhonePe merchant payment value, 2024 | Maharashtra 12.4%, Karnataka 12.1%, Telangana 9.4%, Uttar Pradesh 9.3%, Andhra Pradesh 7.8% | [7] PhonePe Pulse 2024 | Verified at build (not re-fetched today). One platform, not national. 100% = sum over all states. |
| 25 | State boundaries | n/a | [10] udit-001/india-maps-data | **To be verified** against Survey of India, especially Jammu & Kashmir and Ladakh |
| 26 | Fee is levied on merchants; incidence depends on pass-through | qualitative | [1]; [9] NPCI told the Supreme Court merchants may not pass MDR on | Verified (secondary). Indirect price pass-through is untested. |
| 27 | Sensitivity ranges (eligible 65–80%, value 62–71%, P2M 28–31%, count 3.5–4.5%) | as shown | Model, ranges from press and analyst notes | Model assumption |
| 28 | QR code in footer, labelled "Scan for more" | link `https://q.me-qr.com/guyxp05t` | Supplied by you; redrawn as vector and re-decoded from the final render | Link read from the QR. **Destination page not opened by me** (fetch limit); please scan once on a phone. It is a me-qr.com short link, which can stop working if that account lapses. |

# 2. Rules in your list that I met, changed or could not meet

| Rule | Outcome |
|---|---|
| 2: separate bars for P2PM exemptions and ₹5-flat sectors | **Partly met.** The two mechanisms are on separate labelled rows. The model has only one combined figure (−8,010) and no source gives the split, so a split would be invented. They share one hatched block labelled "together" and "split not estimated". If you give me the split, or approve a labelled assumption, I can separate the bars. |
| 5: one rounding; headline | Nearest ₹10 crore everywhere. This makes the waterfall add up (28,610 − 8,010 − 1,850 = 18,750). Your headline text said ₹19,000, which conflicts with rule 5, so the poster says ₹18,750 CRORE. |
| 8: break-even "near 1.1%" | The poster now says 1.0%. The earlier 1.12% used the simulation median gain (₹941 cr); the bridge uses the base case (₹844 cr), and 844 ÷ 837 = 1.0%. Both numbers now agree with the bridge. |
| 9: bigger map | Only slightly: 142 mm tall against 134 mm before. The column width limits it. |
| 12: margin claim | Removed. The "6.6% of margin" figure needed an assumed 4.3% margin I could not source. |
| 13: survey | Moved to Limitations and next steps. |
| 14: citations [1]–[11] | There are [1]–[10]. The old [8] (UPI app market share) is no longer used on the poster, so I dropped it rather than leave an uncited reference. |
| Sankey, GST chart, tornado "enlarged" | The Sankey flow is larger and the chart text is 24 pt. All three still share 175 mm columns. |
| 24 pt for source notes | Met with inline numbered citations at 24 pt. Only the reference list is smaller (13 pt). |
| Orange only for trucks, fee, three key numbers | Met. The fee-pool bar and the value-above-gate shading in the distribution chart are orange because they show the fee and the trucks' share. |

# 3. Typography and print checklist

| Item | Result | Evidence |
|---|---|---|
| Page size | Pass | 1683.78 × 2383.94 pt = A1 (594 × 841 mm) |
| Bleed | Provided | `REL Poster v5 A1 bleed.pdf`: 3 mm bleed, TrimBox and BleedBox set, no crop marks |
| Fonts | Pass | Embedded: Liberation Sans (Arial metrics) regular and bold, FreeSans for the ₹ sign |
| Sizes used | | 13 pt (references only), 24 pt, 28 pt, 40 pt, 46 pt and 52 pt (key numbers) |
| Minimum size outside references | Pass: 24 pt | Read from the PDF text layer |
| Title | Pass | 40 pt bold, 1 pt rule beneath |
| Section headings | Pass | 28 pt bold, one style |
| Graphics area | Pass | 55.4% of the page by bounding box (51.9% without the key-numbers strip). Bounding boxes include whitespace inside each figure. |
| Contrast (WCAG ratio) | Pass | Black on ivory 17.6; dark grey on ivory 10.4; orange on ivory 4.9 (large key numbers only); white on orange 5.2; ivory on forest 10.3 |
| Overlaps | Pass | 0 overlapping word pairs in the PDF |
| Margins | Pass | Text spans 24.2–569.0 mm across and 24.2–812.0 mm down (25 mm margin box; the 0.8 mm is glyph side bearing) |
| Export resolution | Vector, except the logo | Logo is 418 × 89 px, about 133 ppi at 80 mm. This is below 300 ppi and may look soft in print. Please supply a vector or higher-resolution NMIMS / MPSTME logo. |
| QR code | Pass | 38 mm square with 4-module quiet zone, symbol about 30 mm, black on white, vector. Decodes to the link above from a 100 dpi render of the poster. Typical phone scanning distance is roughly 30 to 60 cm. |
| Reduced-size check | Done | Viewed at 22 dpi and 60 dpi: the toll gate, three numbers and section order read clearly |

# 4. Numbers checked by script

`reconcile.py` now runs 34 checks, all passing: calibration, 96/4 vehicle slices, waterfall sum, cap check, GST bridge, break-evens and state shares.
