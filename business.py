"""Public-data experiments. Only aggregates leave the runner."""
from collections import Counter, defaultdict
from io import BytesIO
import sqlite3
from zipfile import ZipFile
import pandas as pd
from sources import download, save


def excel(name):
    with ZipFile(download(name)) as archive:
        sheets = [p for p in archive.namelist() if p.endswith((".xlsx", ".xls"))]
        if len(sheets) != 1 or archive.getinfo(sheets[0]).file_size > 60_000_000:
            raise ValueError("Unexpected workbook")
        return pd.read_excel(BytesIO(archive.read(sheets[0])), header=int(name == "credit"))


def ad_query(db, question):
    metrics = {
        "cost per approval": "SUM(Spent)*1.0/NULLIF(SUM(Approved_Conversion),0)",
        "approval rate": "SUM(Approved_Conversion)*1.0/NULLIF(SUM(Clicks),0)",
        "ctr": "SUM(Clicks)*1.0/NULLIF(SUM(Impressions),0)",
    }
    phrase = question.lower().strip().removeprefix("show ").rstrip("?")
    metric, _, dimension = phrase.partition(" by ")
    if dimension != "campaign" or metric not in metrics:
        raise ValueError("Use CTR, approval rate or cost per approval by campaign")
    query = (f"SELECT xyz_campaign_id, {metrics[metric]} AS metric FROM ads "
             "GROUP BY xyz_campaign_id ORDER BY xyz_campaign_id")
    return {str(k): round(v, 6) if v is not None else None for k, v in db.execute(query)}


def marketing():
    df = pd.read_csv(download("ads"))
    cols = ["Impressions", "Clicks", "Spent", "Approved_Conversion"]
    if df[cols].isna().any().any() or (df[cols] < 0).any().any() or df.ad_id.duplicated().any():
        raise ValueError("Invalid ad rows")
    with sqlite3.connect(":memory:") as db:
        df.to_sql("ads", db, index=False)
        db.execute("PRAGMA query_only=ON")
        answers = {m: ad_query(db, m+" by campaign") for m in
                   ("ctr", "approval rate", "cost per approval")}
    # Audit the SQL using a second aggregation engine.
    totals = df.groupby("xyz_campaign_id")[cols].sum()
    for key, row in totals.iterrows():
        for metric, num, den in [("ctr", "Clicks", "Impressions"),
                                 ("approval rate", "Approved_Conversion", "Clicks"),
                                 ("cost per approval", "Spent", "Approved_Conversion")]:
            expected = round(float(row[num]/row[den]), 6) if row[den] else None
            if answers[metric][str(key)] != expected:
                raise ValueError("SQL disagreement")
    return {"ad_rows": len(df), "sql_verified": True, **answers,
            "approval_rows_without_clicks": int(((df.Clicks == 0) & (df.Approved_Conversion > 0)).sum())}


def credit_audit():
    df = excel("credit")
    # Aggregate historical outcome audit only. No personal scores or protected attributes.
    status = df["PAY_0"]
    outcome = df.iloc[:, -1]
    if len(df) != 30000 or set(outcome.unique()) != {0, 1}:
        raise ValueError("Unexpected UCI schema")
    bands = pd.cut(status, [-float("inf"), 0, 1, float("inf")],
                   labels=["status <= 0", "status 1", "status >= 2"])
    summary = {}
    for label, values in outcome.groupby(bands, observed=True):
        n, p = len(values), float(values.mean())
        z = 1.96
        center = (p+z*z/(2*n))/(1+z*z/n)
        radius = z*(p*(1-p)/n+z*z/(4*n*n))**.5/(1+z*z/n)
        summary[str(label)] = {"count": n, "historical_rate": round(p, 4),
                               "wilson95": [round(center-radius, 4), round(center+radius, 4)]}
    return {"records": len(df), "missing_status": int(status.isna().sum()), "bands": summary}


def backtest(series):
    # One-day-ahead expanding evaluation. A zero may reflect a closed store.
    history = series.shift(7)
    rolling = sum(series.shift(lag) for lag in (7, 14, 21, 28))/4
    holdout = series.index >= series.index.max() - pd.Timedelta(days=55)
    target = series[holdout]
    if len(target) != 56 or target.sum() <= 0:
        raise ValueError("Insufficient retail history")
    scores = {}
    for name, pred in [("weekly_lag", history), ("weekday_mean", rolling)]:
        if pred[holdout].isna().any():
            raise ValueError("Missing prior week")
        errors = (pred[holdout] - target).abs()
        scores[name] = {"mae": round(float(errors.mean()), 2),
                        "wape": round(float(errors.sum()/target.sum()), 4)}
    return {"days": len(target), "from": str(target.index.min().date()),
            "to": str(target.index.max().date()), **scores}


def baskets(df):
    cutoff = df.InvoiceDate.max().normalize() - pd.Timedelta(days=55)
    prior = df[df.InvoiceDate < cutoff]
    after = df[df.InvoiceDate >= cutoff].sort_values(["InvoiceDate", "InvoiceNo"])
    freq, pairs = Counter(), defaultdict(Counter)
    for products in prior.groupby("InvoiceNo").StockCode:
        items = set(products[1])
        freq.update(items)
        if 2 <= len(items) <= 60:
            for item in items:
                pairs[item].update(sorted(items - {item}))
    popular = [k for k, _ in freq.most_common(11)]
    hits = Counter()
    n = 0
    for _, group in after.groupby("InvoiceNo", sort=False):
        items = list(dict.fromkeys(group.StockCode))
        if len(items) < 2:
            continue
        seed, relevant = items[0], set(items[1:])
        baseline = [x for x in popular if x != seed][:10]
        neighbors = [k for k, _ in pairs[seed].most_common(10)]
        ranked = list(dict.fromkeys(neighbors+baseline))[:10]
        for model, recs in [("popularity", baseline), ("co_purchase", ranked)]:
            hits[model] += int(bool(relevant.intersection(recs)))
        n += 1
    if not n:
        raise ValueError("Empty evaluation split")
    return {"held_out_baskets": n, "training_products": len(freq),
            "hit_rate_at_10": {k: round(v/n, 4) for k, v in hits.items()}}


def retail_data():
    data = excel("retail")
    data = data.loc[(data.Quantity > 0) & (data.UnitPrice > 0) &
                    (data.Country == "United Kingdom"),
                    ["InvoiceNo", "InvoiceDate", "StockCode", "Quantity"]].copy()
    data["StockCode"] = data.StockCode.astype(str)
    data["InvoiceNo"] = data.InvoiceNo.astype(str)
    data = data[data.StockCode.str.match(r"^\d{5}[A-Za-z]*$")]
    data = data[data.InvoiceDate < data.InvoiceDate.max().normalize()]
    daily = data.set_index("InvoiceDate").Quantity.resample("D").sum()
    return {"uk_positive_lines": len(data), "forecast": backtest(daily),
            "recommendations": baskets(data)}


if __name__ == "__main__":
    import sys
    key = sys.argv[1]
    save(key, {"ads": marketing, "retail": retail_data, "credit": credit_audit}[key](), [key])
