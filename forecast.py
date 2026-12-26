"""One-day inventory planning with rolling-origin validation."""
from random import Random
from statistics import mean, median


def generate(seed=11):
    rng = Random(seed)
    return [(day, day % 11 == 3, round(80 + day*.2 + 35*(day % 7 >= 5)
             + 45*(day % 11 == 3) + rng.gauss(0, 5))) for day in range(140)]


def predict(history, day, promo):
    peers = [units for d, p, units in history if d%7 == day%7 and not p]
    uplifts = [units - median([y for j, flag, y in history if j%7 == d%7 and not flag])
               for d, p, units in history if p]
    return round(mean(peers[-4:]) + (median(uplifts) if promo else 0))


def evaluate(data):
    errors = []
    for t in range(56, len(data)):
        day, promo, actual = data[t]
        estimate = predict(data[:t], day, promo)
        errors.append((abs(actual-data[t-7][2]), abs(actual-estimate), actual-estimate))
    return errors


def run():
    data = generate()
    errors = evaluate(data)
    day = len(data)
    promo = day % 11 == 3
    point = predict(data, day, promo)
    buffer = max(0, sorted(e[2] for e in errors)[int(.9*len(errors))])
    return {"origins": len(errors), "seasonal_mae": round(mean(e[0] for e in errors), 2),
            "adjusted_mae": round(mean(e[1] for e in errors), 2),
            "next_day": point, "promotion": promo, "safety_units": buffer,
            "order_if_no_stock": point+buffer}
