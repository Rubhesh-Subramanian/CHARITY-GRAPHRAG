"""Hybrid retrieval: lexical similarity, re-ranked and expanded with the knowledge graph."""

from __future__ import annotations

from dataclasses import dataclass

import networkx as nx
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

from .graph import build_graph, charity_node, nodes_named_in, related_charities
from .load import Charity


@dataclass
class Hit:
    charity: Charity
    score: float
    reason: str


class GraphRetriever:
    """TF-IDF finds seed charities; the graph boosts those in a place named in the question
    and pulls in closely related charities the text search missed."""

    def __init__(self, charities: list[Charity], area_boost: float = 0.3, expand_weight: float = 0.5):
        self.charities = charities
        self.by_number = {c.number: c for c in charities}
        self.graph: nx.Graph = build_graph(charities)
        self.vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), sublinear_tf=True)
        self.matrix = self.vectorizer.fit_transform([c.document() for c in charities])
        self.area_boost = area_boost
        self.expand_weight = expand_weight

    def search(self, query: str, k: int = 5) -> list[Hit]:
        sims = (self.matrix @ self.vectorizer.transform([query]).T).toarray().ravel()
        scores = {self.charities[i].number: float(s) for i, s in enumerate(sims) if s > 0}
        reasons = {n: "text match" for n in scores}

        # Graph signal 1: the question names a place -> boost charities operating there
        areas = nodes_named_in(self.graph, query, "Area")
        for area in areas:
            for nb in self.graph.neighbors(area):
                num = int(nb.split(":", 1)[1])
                if num in scores:
                    scores[num] += self.area_boost
                    reasons[num] = f"text match + operates in {self.graph.nodes[area]['name']}"

        # If a place was named, keep only charities that operate there
        if areas:
            in_area = {int(nb.split(":", 1)[1]) for a in areas for nb in self.graph.neighbors(a)}
            scores = {n: s for n, s in scores.items() if n in in_area}

        # Graph signal 2: expand the top seeds with charities sharing several attributes
        seeds = sorted(scores, key=scores.get, reverse=True)[:k]
        for seed in seeds:
            for other, shared in related_charities(self.graph, seed, min_shared=2)[:3]:
                if areas and not any(self.graph.has_edge(charity_node(other), a) for a in areas):
                    continue
                bonus = self.expand_weight * scores[seed] * min(shared, 4) / 4
                if bonus > scores.get(other, 0):
                    scores[other] = bonus
                    reasons[other] = f"graph: shares {shared} attributes with {self.by_number[seed].name}"

        ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)[:k]
        return [Hit(self.by_number[n], round(s, 4), reasons[n]) for n, s in ranked if np.isfinite(s)]
