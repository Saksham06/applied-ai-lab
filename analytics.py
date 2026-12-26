"""Compile supported business questions into parameterized, read-only SQLite."""
import re
import sqlite3
from contextlib import closing
from campaign import generate

METRICS = {"ctr": "1.0*SUM(clicks)/NULLIF(SUM(impressions),0)",
           "open rate": "1.0*SUM(opens)/NULLIF(SUM(clicks),0)",
           "cost per open": "SUM(spend)/NULLIF(SUM(opens),0)"}


def compile_query(question):
    parsed = re.fullmatch(r"(?:show )?(ctr|open rate|cost per open) by (network|day)"
                          r" (this|last) week(?: for (network-[abc]))?\??",
                          question.strip().lower())
    if not parsed:
        raise ValueError("Try: show cost per open by network this week")
    metric, dimension, week, segment = parsed.groups()
    sql = (f"SELECT {dimension}, ROUND({METRICS[metric]},5) AS value "
           "FROM campaign WHERE week = ?")
    params = [int(week == "this")]
    if segment:
        sql += " AND network = ?"
        params.append(segment)
    return sql + f" GROUP BY {dimension} ORDER BY value DESC LIMIT 20", params


def ask(question):
    sql, params = compile_query(question)
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("CREATE TABLE campaign(week,day,network,impressions,clicks,opens,spend)")
        db.executemany("INSERT INTO campaign VALUES(:week,:day,:network,:impressions,"
                       ":clicks,:opens,:spend)", generate())
        db.execute("PRAGMA query_only = ON")
        result = db.execute(sql, params).fetchall()
    return {"sql": sql, "parameters": params, "rows": result}


def run():
    return ask("show cost per open by network this week")
