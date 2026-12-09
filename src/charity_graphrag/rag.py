"""Answer questions from retrieved charities, with verifiable citations."""

from __future__ import annotations

import re
from dataclasses import dataclass

from .llm import LLM
from .retriever import GraphRetriever, Hit

SYSTEM = (
    "You answer questions about charities in England and Wales using ONLY the sources provided. "
    "Cite every charity you mention with its number in the form [CC 1234567]. "
    "If the sources do not answer the question, say so plainly. Do not invent charities or figures."
)

CITATION = re.compile(r"\[CC (\d+)\]")


@dataclass
class Answer:
    text: str
    sources: list[Hit]
    citations: list[int]
    unsupported_citations: list[int]

    @property
    def grounded(self) -> bool:
        return not self.unsupported_citations


def format_context(hits: list[Hit]) -> str:
    blocks = []
    for h in hits:
        c = h.charity
        income = f"£{c.income:,.0f}" if c.income else "not reported"
        blocks.append(
            f"[CC {c.number}] {c.name}\n"
            f"Activities: {c.activities or 'n/a'}\n"
            f"Causes: {', '.join(c.causes) or 'n/a'} | Helps: {', '.join(c.beneficiaries) or 'n/a'}\n"
            f"Areas: {', '.join(c.areas) or 'n/a'} | Latest income: {income}"
        )
    return "\n\n".join(blocks)


def answer(question: str, retriever: GraphRetriever, llm: LLM, k: int = 5) -> Answer:
    hits = retriever.search(question, k=k)
    if not hits:
        return Answer("No charities in the register matched that question.", [], [], [])
    prompt = f"Sources:\n\n{format_context(hits)}\n\nQuestion: {question}"
    text = llm.complete(SYSTEM, prompt)

    cited = [int(n) for n in CITATION.findall(text)]
    allowed = {h.charity.number for h in hits}
    # Any charity number the model cites that was not in the sources is a hallucination
    unsupported = sorted({n for n in cited if n not in allowed})
    return Answer(text, hits, sorted(set(cited)), unsupported)
