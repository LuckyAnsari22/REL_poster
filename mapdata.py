"""Allocate the model's median fee pool across states using PhonePe Pulse 2024 merchant-payment values (data/pulse_merchant_2024.json).
Assumes PhonePe's state mix is representative of all UPI merchant payments and that ticket sizes do not vary by state (both illustrative)."""
import json
R = json.load(open("out/results.json")); pool = R["mc"]["pool_cr"][1]
d = json.load(open("data/pulse_merchant_2024.json"))
names = {"andaman-&-nicobar-islands": "Andaman and Nicobar Islands", "dadra-&-nagar-haveli-&-daman-&-diu": "Dadra and Nagar Haveli and Daman and Diu",
         "jammu-&-kashmir": "Jammu and Kashmir"}
amt = {s: sum(v["amount"] for v in q.values()) for s, q in d.items()}
tot = sum(amt.values())
out = {names.get(s, s.replace("-", " ").title()): dict(share_pct=a / tot * 100, pool_cr=a / tot * pool, merchant_value_cr=a / 1e7) for s, a in amt.items()}
json.dump(dict(total_merchant_value_lakh_cr=tot / 1e12, pool_cr=pool, states=out), open("out/map.json", "w"), indent=1)
print("map.json written;", len(out), "states")
