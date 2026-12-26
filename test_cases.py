import unittest
from copy import deepcopy
import campaign
import finance
import credit
import retail
import analytics
import forecast


class Cases(unittest.TestCase):
    def test_incident_location(self):
        for seed in range(10):
            for n in ("network-a", "network-b", "network-c"):
                self.assertEqual(campaign.investigate(campaign.generate(seed, n))[0]["network"], n)

    def test_quiet_week(self):
        self.assertEqual(campaign.investigate(campaign.generate(incident=None)), [])

    def test_cash_bridge(self):
        data = finance.run()
        self.assertEqual(data["cash_change"], -22)
        self.assertEqual(data["evidence"][0]["path"], ["CFO", "AR", "N7"])

    def test_tampered_filing(self):
        p = deepcopy(finance.PERIODS)
        p[1]["cfo"] += 1
        with self.assertRaises(ValueError):
            finance.verify(p, finance.analyst(p), [])

    def test_wrong_citation(self):
        with self.assertRaises(ValueError):
            finance.verify(finance.PERIODS, finance.analyst(finance.PERIODS), [])

    def test_missing_limit(self):
        self.assertNotIn("illustrative_score", credit.review("balance: 50\ndays_late: 0"))

    def test_policy(self):
        self.assertEqual(credit.retrieve("overdue")[0]["source"], "P1")
        self.assertEqual(credit.retrieve("parking"), [])

    def test_refinement(self):
        first, second = retail.run()
        self.assertEqual(first[0]["name"], "Metro 15")
        self.assertEqual(second[0]["name"], "Rain 18")
        self.assertTrue(all(r["price"] < 2000 for r in second))

    def test_budget(self):
        s = retail.Search()
        self.assertEqual(s.turn("sport under 999"), [])
        self.assertEqual(s.turn("up to 999")[0]["price"], 999)

    def test_sql_matches_source(self):
        result = analytics.run()
        rows = [r for r in campaign.generate() if r["network"] == "network-b" and r["week"]]
        expected = sum(r["spend"] for r in rows)/sum(r["opens"] for r in rows)
        self.assertAlmostEqual(result["rows"][0][1], expected, places=5)

    def test_reject_unsupported(self):
        for q in ["show all records", "ctr by day this week plus extra text", ""]:
            with self.assertRaises(ValueError):
                analytics.ask(q)

    def test_backtest_has_no_future_inputs(self):
        data = forecast.generate()
        self.assertEqual(forecast.evaluate(data[:90]), forecast.evaluate(data)[:34])

    def test_mae(self):
        r = forecast.run()
        self.assertEqual(r["origins"], 84)
        self.assertLess(r["adjusted_mae"], r["seasonal_mae"])
