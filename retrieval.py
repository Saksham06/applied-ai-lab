"""Document-scoped financial evidence retrieval and paired evaluation."""
import json
import math
import random
import re
import time
from collections import Counter
from statistics import mean
from sources import download, save

EMBED = "sentence-transformers/all-MiniLM-L6-v2"
RERANK = "cross-encoder/ms-marco-TinyBERT-L2-v2"


def samples(n=100):
    rows = json.loads(download("filings").read_text(encoding="utf8"))
    return random.Random(42).sample(rows, n)


def passages(row):
    # Do not expose gold_inds, the program or the answer to any retriever.
    docs = {f"text_{i}": text for i, text in enumerate(row["pre_text"]+row["post_text"])}
    header = row["table"][0]
    for i, cells in enumerate(row["table"]):
        docs[f"table_{i}"] = " | ".join(f"{col} {cell}" for col, cell in zip(header, cells))
    return docs


def variants(question):
    q = question.lower()
    replacements = {"revenue": "sales", "income": "earnings", "increase": "growth",
                    "decline": "decrease", "cost": "expense", "total": "aggregate"}
    q2 = " ".join(replacements.get(w, w) for w in re.findall(r"[a-z0-9]+", q))
    q3 = re.sub(r"\b(what|was|the|of|is|in|for|how|much|from|to|percentage|change)\b", "", q)
    return list(dict.fromkeys(t for t in (question, q2, " ".join(q3.split())) if t.strip()))


def lexical(q, docs):
    from rank_bm25 import BM25Okapi
    tokenize = lambda s: re.findall("[a-z0-9]+", s.lower()) or ["_"]
    scores = BM25Okapi([tokenize(x) for x in docs.values()]).get_scores(tokenize(q))
    return [k for k, v in sorted(zip(docs, scores), key=lambda p: -p[1])]


def fuse(rankings):
    votes = Counter()
    for ranking in rankings:
        for pos, key in enumerate(ranking[:10], 1):
            votes[key] += 1/(60+pos)
    return [k for k, _ in votes.most_common()]


def grade(ranked, gold):
    top = ranked[:5]
    overlap = set(top) & set(gold)
    return {"recall5": len(overlap)/len(gold),
            "all_evidence5": int(len(overlap) == len(gold)),
            "mrr5": next((1/i for i, k in enumerate(top, 1) if k in gold), 0.)}


class Search:
    def __init__(self):
        import torch
        from sentence_transformers import SentenceTransformer, CrossEncoder
        from qdrant_client import QdrantClient
        torch.set_num_threads(2)
        self.encoder = SentenceTransformer(EMBED, device="cpu")
        self.ranker = CrossEncoder(RERANK, device="cpu", max_length=256)
        self.db = QdrantClient(":memory:")

    def rank(self, question, docs):
        from qdrant_client import models
        keys = list(docs)
        queries = variants(question)
        vectors = self.encoder.encode(list(docs.values())+queries, batch_size=32,
                                      normalize_embeddings=True, show_progress_bar=False)
        self.db.create_collection("filing", vectors_config=models.VectorParams(
            size=vectors.shape[1], distance=models.Distance.COSINE))
        try:
            self.db.upsert("filing", points=[models.PointStruct(id=i, vector=vectors[i].tolist())
                                             for i in range(len(keys))])
            dense = [[keys[p.id] for p in self.db.query_points(
                collection_name="filing", query=v.tolist(), limit=10).points]
                     for v in vectors[len(keys):]]
        finally:
            self.db.delete_collection("filing")
        sparse = [lexical(q, docs) for q in queries]
        candidates = fuse(sparse+dense)[:10]
        scores = self.ranker.predict([(question, docs[k]) for k in candidates],
                                     show_progress_bar=False)
        reranked = sorted(zip(candidates, scores), key=lambda p: -p[1])
        return {"bm25": sparse[0], "dense": dense[0], "rrf": candidates,
                "cross_encoder": [key for key, _ in reranked]}


def benchmark():
    search = Search()
    results, times = [], []
    rows = samples()
    for i, row in enumerate(rows):
        q, docs = row["qa"]["question"], passages(row)
        start = time.monotonic()
        ranks = search.rank(q, docs)
        times.append(time.monotonic()-start)
        gold = set(row["qa"]["gold_inds"])
        if not gold or not gold <= docs.keys():
            raise ValueError(f"Invalid evidence IDs in {row['id']}")
        results.append({k: grade(v, gold) for k, v in ranks.items()})
        if i % 10 == 0:
            print("Completed", i+1, flush=True)
    agg = {m: {metric: round(mean(r[m][metric] for r in results), 4)
               for metric in results[0][m]} for m in results[0]}
    delta = [r["cross_encoder"]["recall5"]-r["bm25"]["recall5"] for r in results]
    rng = random.Random(42)
    boot = sorted(mean(rng.choices(delta, k=len(delta))) for _ in range(1000))
    return {"questions": len(rows), "metrics": agg, "embedding": EMBED, "reranker": RERANK,
            "p95_seconds_with_indexing": round(sorted(times)[math.ceil(.95*len(times))-1], 3),
            "paired_recall_delta_95pct": [round(boot[i], 4) for i in (24, 974)]}


if __name__ == "__main__":
    save("retrieval", benchmark(), ["filings"])
