"""Knowledge graph: Charity -[:SUPPORTS]-> Cause, -[:HELPS]-> Beneficiary, -[:OPERATES_IN]-> Area."""

from __future__ import annotations

from collections import Counter

import networkx as nx

from .load import Charity

RELATIONS = {
    "causes": ("Cause", "SUPPORTS"),
    "beneficiaries": ("Beneficiary", "HELPS"),
    "operations": ("Operation", "WORKS_BY"),
    "areas": ("Area", "OPERATES_IN"),
}


def charity_node(number: int) -> str:
    return f"charity:{number}"


def build_graph(charities: list[Charity]) -> nx.Graph:
    g = nx.Graph()
    for c in charities:
        g.add_node(charity_node(c.number), kind="Charity", name=c.name, income=c.income)
        for attr, (label, rel) in RELATIONS.items():
            for value in getattr(c, attr):
                node = f"{label.lower()}:{value}"
                g.add_node(node, kind=label, name=value)
                g.add_edge(charity_node(c.number), node, rel=rel)
    return g


def related_charities(g: nx.Graph, number: int, min_shared: int = 2) -> list[tuple[int, int]]:
    """Charities sharing at least `min_shared` causes/beneficiaries/areas with the given one.

    Returns (charity_number, shared_count), most similar first.
    """
    start = charity_node(number)
    if start not in g:
        return []
    shared: Counter[str] = Counter()
    for attr_node in g.neighbors(start):
        for other in g.neighbors(attr_node):
            if other != start:
                shared[other] += 1
    return [(int(n.split(":", 1)[1]), k) for n, k in shared.most_common() if k >= min_shared]


def nodes_named_in(g: nx.Graph, text: str, kind: str) -> list[str]:
    """Attribute nodes of a given kind whose name appears in the text (e.g. an area in the question)."""
    lowered = text.lower()
    return [n for n, d in g.nodes(data=True)
            if d.get("kind") == kind and len(d["name"]) > 3 and d["name"].lower() in lowered]


def to_cypher(g: nx.Graph) -> str:
    """Export as Cypher statements to load into Neo4j (`cypher-shell < graph.cypher`)."""
    def q(s: str) -> str:
        return s.replace("\\", "\\\\").replace("'", "\\'")

    lines = []
    for n, d in g.nodes(data=True):
        lines.append(f"MERGE (:{d['kind']} {{id: '{q(n)}', name: '{q(str(d['name']))}'}});")
    for a, b, d in g.edges(data=True):
        src, dst = (a, b) if a.startswith("charity:") else (b, a)
        lines.append(f"MATCH (x {{id: '{q(src)}'}}), (y {{id: '{q(dst)}'}}) MERGE (x)-[:{d['rel']}]->(y);")
    return "\n".join(lines)
