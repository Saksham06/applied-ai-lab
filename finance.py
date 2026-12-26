"""Trace a cash conversion gap through synthetic financial statements."""
from collections import deque

# Units are INR millions. Edges represent explicit note references.
NOTES = {
    "CFO": ("Operating cash flow bridge", ["AR", "INV", "AP"]),
    "AR": ("Trade receivables increased", ["N7"]),
    "N7": ("Distributor payment terms extended from 30 to 60 days.", []),
    "INV": ("Inventory increased", ["N9"]),
    "N9": ("Inventory purchased ahead of a seasonal launch.", []),
    "AP": ("Supplier payables increased", ["N11"]),
    "N11": ("Supplier payment cycle extended.", [])
}
PERIODS = [
    dict(revenue=400, earnings=52, depreciation=8, AR=5, INV=3, AP=2, cfo=54),
    dict(revenue=500, earnings=65, depreciation=9, AR=32, INV=14, AP=4, cfo=32)
]


def analyst(periods):
    old, new = periods
    bridge = {key: sign*(new[key]-old[key]) for key, sign in
              [("earnings", 1), ("depreciation", 1), ("AR", -1), ("INV", -1), ("AP", 1)]}
    return {"revenue_growth": new["revenue"]/old["revenue"]-1,
            "cash_change": new["cfo"]-old["cfo"], "bridge": bridge}


def researcher(facts):
    drivers = {k for k in ("AR", "INV", "AP") if facts["bridge"][k] < 0}
    queue = deque([["CFO"]])
    evidence = []
    while queue:
        path = queue.popleft()
        text, children = NOTES[path[-1]]
        if not children and path[1] in drivers:
            evidence.append({"path": path, "quote": text})
        for child in children:
            if child not in path:
                queue.append(path + [child])
    return evidence


def verify(periods, facts, evidence):
    for p in periods:
        if p["earnings"]+p["depreciation"]-p["AR"]-p["INV"]+p["AP"] != p["cfo"]:
            raise ValueError("Statement does not reconcile")
    if facts != analyst(periods) or sum(facts["bridge"].values()) != facts["cash_change"]:
        raise ValueError("Unsupported bridge")
    if evidence != researcher(facts):
        raise ValueError("Unsupported citation")
    return dict(**facts, evidence=evidence, reconciled=True)


def run():
    facts = analyst(PERIODS)
    return verify(PERIODS, facts, researcher(facts))
