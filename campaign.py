"""Which traffic segments explain a change in cost per app open?"""
from collections import Counter
from math import sqrt
from random import Random


def generate(seed=7, incident="network-b"):
    rng = Random(seed)
    rows = []
    for week in (0, 1):
        for day in range(7):
            for network, base in zip(("network-a", "network-b", "network-c"), (.24, .17, .21)):
                anomaly = week and network == incident
                impressions = rng.randint(18000, 23000)
                clicks = round(impressions * (.038 if anomaly else .025))
                opens = sum(rng.random() < (base * .32 if anomaly else base)
                            for _ in range(clicks))
                rows.append(dict(week=week, day=day, network=network,
                                 impressions=impressions, clicks=clicks,
                                 opens=opens, spend=round(clicks * 2.8, 2)))
    return rows


def summarize(rows):
    totals = Counter()
    for r in rows:
        totals.update({k: r[k] for k in ("clicks", "opens", "spend", "impressions")})
    return dict(ctr=round(totals["clicks"]/totals["impressions"], 5),
                open_rate=round(totals["opens"]/totals["clicks"], 5),
                cost_per_open=round(totals["spend"]/totals["opens"], 2)
                if totals["opens"] else None, **totals)


def compare(rows):
    return [summarize([r for r in rows if r["week"] == w]) for w in (0, 1)]


def investigate(rows):
    evidence = []
    for network in sorted({row["network"] for row in rows}):
        a, b = compare([r for r in rows if r["network"] == network])
        pooled = (a["opens"]+b["opens"])/(a["clicks"]+b["clicks"])
        se = sqrt(pooled*(1-pooled)*(1/a["clicks"]+1/b["clicks"]))
        delta = a["open_rate"] - b["open_rate"]
        if se and delta > 3*se:
            evidence.append(dict(network=network, z=round(delta/se, 2),
                                 expected_open_gap=round(delta*b["clicks"]),
                                 prior=a["open_rate"], current=b["open_rate"]))
    return sorted(evidence, key=lambda x: -x["expected_open_gap"])


def report(rows):
    flags = investigate(rows)
    return {"weeks": compare(rows), "flags": flags,
            "next_check": "Check placement mix and SDK event loss before changing spend."
            if flags else "No segment crossed the screening threshold."}


def run():
    return report(generate())
