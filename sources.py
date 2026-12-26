"""Source registry. Downloads are opt-in, cached outside the source tree."""
from hashlib import sha256
from pathlib import Path
from time import sleep
from urllib.request import urlopen, Request
import json
import os

ROOT = Path(os.environ.get("LAB_CACHE", ".lab-cache"))
SOURCES = {
    "ads": "https://raw.githubusercontent.com/SusanCloy/KAG_ConversionAnalysis/main/KAG_conversion_data.csv",
    "retail": "https://archive.ics.uci.edu/static/public/352/online+retail.zip",
    "credit": "https://archive.ics.uci.edu/static/public/350/default+of+credit+card+clients.zip",
    "filings": "https://raw.githubusercontent.com/czyssrs/FinQA/main/dataset/test.json",
}


def download(name):
    url = SOURCES[name]
    path = ROOT / name
    if not path.exists():
        ROOT.mkdir(parents=True, exist_ok=True)
        for attempt in range(3):
            try:
                req = Request(url, headers={"User-Agent": "AppliedAILab/1.0 research benchmark"})
                with urlopen(req, timeout=90) as response:
                    data = response.read(50_000_001)
                if not 10000 < len(data) <= 50_000_000:
                    raise ValueError("Unexpected download length")
                if name in {"retail", "credit"} and not data.startswith(b"PK"):
                    raise ValueError("Expected an Excel archive")
                if name == "filings" and not isinstance(json.loads(data), list):
                    raise ValueError("Expected FinQA sample list")
                path.with_suffix(".part").write_bytes(data)
                path.with_suffix(".part").replace(path)
                break
            except (OSError, ValueError):
                if attempt == 2:
                    raise
                sleep(2**attempt)
    return path


def provenance(name):
    data = download(name).read_bytes()
    return {"url": SOURCES[name], "bytes": len(data), "sha256": sha256(data).hexdigest()}


def save(name, result, datasets):
    report = {"sources": {k: provenance(k) for k in datasets}, "results": result}
    target = Path("reports")
    target.mkdir(exist_ok=True)
    text = json.dumps(report, indent=2, allow_nan=False)
    (target / f"{name}.json").write_text(text, encoding="utf8")
    print(text, flush=True)
