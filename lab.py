"""Run all six cases or one named case without external services."""
import argparse
import json
import analytics
import campaign
import credit
import finance
import forecast
import retail

CASES = {m.__name__: m.run for m in [campaign, finance, credit, retail, analytics, forecast]}


def run(case):
    if case == "all":
        return {name: fn() for name, fn in CASES.items()}
    return CASES[case]()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("case", choices=["all", *CASES], default="all", nargs="?")
    args = parser.parse_args()
    print(json.dumps(run(args.case), indent=2))
