"""Conversational catalog search with persistent preferences and hard filters."""
import math
import re
from collections import Counter

CATALOG = [
    ("Trail 20", 1999, "outdoor hiking waterproof compact backpack"),
    ("Metro 15", 1499, "office laptop compact backpack"),
    ("Metro Pro", 2799, "office laptop waterproof backpack padded"),
    ("Rain 18", 1899, "waterproof backpack laptop lightweight"),
    ("Sprint", 999, "lightweight sport compact running bag"),
    ("Field 30", 3499, "hiking camera padded waterproof backpack")
]
ALIASES = {"rainproof": "waterproof", "work": "office", "trek": "hiking",
           "notebook": "laptop", "small": "compact"}


def tokens(text):
    return [ALIASES.get(t, t) for t in re.findall("[a-z]+", text.lower())]


class Search:
    def __init__(self):
        docs = [tokens(tags) for _, _, tags in CATALOG]
        self.idf = {t: 1+math.log((1+len(docs))/(1+sum(t in d for d in docs)))
                    for t in sorted(set(sum(docs, [])))}
        self.vectors = [self.embed(d) for d in docs]
        self.budget = math.inf
        self.wants = []
        self.required = set()

    def embed(self, words):
        counts = Counter(words)
        raw = [counts[k]*w for k, w in self.idf.items()]
        norm = math.sqrt(sum(v*v for v in raw)) or 1
        return [v/norm for v in raw]

    def turn(self, query):
        if query.lower() == "reset":
            self.__init__()
            return []
        price = re.search(r"(under|up to)\s*₹?([0-9,]+)", query.lower())
        if price:
            self.budget = int(price[2].replace(",", "")) - int(price[1] == "under")
        self.wants.extend(tokens(query))
        for word in re.findall(r"must (?:be |have )?([a-z]+)", query.lower()):
            self.required.update(tokens(word))
        q = self.embed(self.wants)
        matches = []
        for (name, cost, tags), v in zip(CATALOG, self.vectors):
            similarity = sum(a*b for a, b in zip(q, v))
            if cost <= self.budget and self.required <= set(tokens(tags)) and similarity > 0:
                matches.append(dict(name=name, price=cost, similarity=round(similarity, 4),
                                    matched=sorted(set(self.wants) & set(tokens(tags)))))
        return sorted(matches, key=lambda row: (-row["similarity"], row["price"]))[:3]


def run():
    session = Search()
    return [session.turn("work laptop backpack under 2000"),
            session.turn("must be rainproof")]
