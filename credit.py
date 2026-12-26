"""Review data quality and model behavior on synthetic account records."""
import math
import re

POLICY = {
    "P1": "Late repayment history requires a reconciliation of days past due.",
    "P2": "Revolving balance utilization requires comparison against the statement limit.",
    "P3": "Missing statement values require a source document review.",
    "P4": "A disputed payment requires transaction matching."
}
TERMS = {"arrears": "late", "delinquency": "late", "usage": "utilization",
         "debt": "balance", "overdue": "late", "unavailable": "missing"}


def retrieve(question):
    def words(text, expand):
        tokens = re.findall("[a-z]+", text.lower())
        return {TERMS.get(t, t) if expand else t for t in tokens}
    scores = {}
    for expand in (False, True):
        query = words(question, expand)
        overlap = {k: len(query & words(text, expand)) for k, text in POLICY.items()}
        for rank, key in enumerate(sorted(overlap, key=overlap.get, reverse=True), 1):
            if overlap[key]:
                scores[key] = scores.get(key, 0) + 1/(60+rank)
    return [{"source": k, "text": POLICY[k]} for k in
            sorted(scores, key=scores.get, reverse=True)[:2]]


def review(statement):
    fields = dict(re.findall(r"^(balance|limit|days_late): *(\d+)$", statement, re.M))
    if len(fields) != 3 or not int(fields["limit"]):
        return {"status": "incomplete", "evidence": retrieve("missing statement")}
    usage = int(fields["balance"])/int(fields["limit"])
    days = int(fields["days_late"])
    effects = {"intercept": -3., "usage": 2*usage, "arrears": .04*days}
    score = 1/(1+math.exp(-sum(effects.values())))
    return {"status": "simulation only", "log_odds_terms": effects,
            "illustrative_score": round(score, 5),
            "evidence": retrieve("usage arrears")}


def run():
    return review("balance: 7500\nlimit: 10000\ndays_late: 15")
