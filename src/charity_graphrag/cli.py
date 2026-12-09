"""Command line: download data, build the graph, ask questions."""

from __future__ import annotations

import argparse
import pickle
from pathlib import Path

from .download import download
from .graph import to_cypher
from .llm import get_llm
from .load import load_charities
from .rag import answer
from .retriever import GraphRetriever

INDEX = Path("data/index.pkl")


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(prog="charity-rag")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("download", help="Download the register extract into data/raw")
    b = sub.add_parser("build", help="Build the graph and search index")
    b.add_argument("--data", default="data/raw")
    b.add_argument("--limit", type=int, default=None, help="Use only the first N charities")
    b.add_argument("--cypher", help="Also write a Neo4j Cypher export to this path")
    a = sub.add_parser("ask", help="Ask a question")
    a.add_argument("question")
    a.add_argument("-k", type=int, default=5)
    args = p.parse_args(argv)

    if args.cmd == "download":
        for path in download(Path("data/raw")):
            print("wrote", path)
    elif args.cmd == "build":
        charities = load_charities(Path(args.data), limit=args.limit)
        retriever = GraphRetriever(charities)
        INDEX.parent.mkdir(parents=True, exist_ok=True)
        INDEX.write_bytes(pickle.dumps(retriever))
        g = retriever.graph
        print(f"Indexed {len(charities):,} charities; graph has {g.number_of_nodes():,} nodes, "
              f"{g.number_of_edges():,} edges")
        if args.cypher:
            Path(args.cypher).write_text(to_cypher(g), encoding="utf-8")
            print("wrote", args.cypher)
    elif args.cmd == "ask":
        if not INDEX.exists():
            raise SystemExit("No index found. Run `charity-rag build` first.")
        retriever = pickle.loads(INDEX.read_bytes())  # local file this tool wrote itself
        result = answer(args.question, retriever, get_llm(), k=args.k)
        print(result.text)
        print("\nSources:")
        for h in result.sources:
            print(f"  CC {h.charity.number}  {h.charity.name}  ({h.reason}, score {h.score})")
        if not result.grounded:
            print(f"\nWARNING: answer cites charities not in the sources: {result.unsupported_citations}")


if __name__ == "__main__":
    main()
