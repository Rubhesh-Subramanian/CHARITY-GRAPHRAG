# Charity GraphRAG

![CI](https://github.com/USERNAME/charity-graphrag/actions/workflows/ci.yml/badge.svg)

Ask plain-English questions about the ~170,000 registered charities in England and Wales and get answers that cite real charity numbers. A **knowledge graph** links each charity to its causes, the people it helps and the places it works, and **retrieval-augmented generation (RAG)** answers from the charities it finds.

> *"Which charities support young carers in Nottingham City?"*
> → ranked charities, each with a reason ("text match + operates in Nottingham City" or "graph: shares 3 attributes with …") and a `[CC 1234567]` citation.

**Stack:** Python · NetworkX · scikit-learn · Neo4j export · Anthropic / OpenAI APIs · pytest · GitHub Actions
**Data:** [Charity Commission register extract](https://register-of-charities.charitycommission.gov.uk/en/register/full-register-download), Open Government Licence v3.0

## How it works
```
register extract ──► load & join ──► knowledge graph ──────────┐
 (charity, classification,          Charity ─SUPPORTS─► Cause  │
  area of operation)                Charity ─HELPS─► Beneficiary
                                    Charity ─OPERATES_IN─► Area
                                                               ▼
question ──► TF-IDF seeds ──► graph re-rank & expand ──► LLM ──► answer + citation check
```
1. **Retrieve:** TF-IDF over name, activities and classifications finds seed charities.
2. **Use the graph:**
   - If the question names a place in the graph ("Nottingham City"), results are limited to charities operating there.
   - Seeds are expanded with charities that share 2 or more causes, beneficiary groups or areas. This finds relevant charities whose wording doesn't match the question.
3. **Generate:** the LLM must answer only from the sources and cite them as `[CC number]`.
4. **Verify:** every cited number is checked against the retrieved sources. Any citation the model invented is flagged as ungrounded.

## Run it
```bash
pip install -e ".[dev,anthropic]"     # or [openai]
charity-rag download                  # ~100 MB of public JSON
charity-rag build --cypher graph.cypher
export LLM_PROVIDER=anthropic ANTHROPIC_API_KEY=...
charity-rag ask "Which charities help young carers in Nottingham City?"
```
With no `LLM_PROVIDER` set, the tool runs offline and lists the retrieved charities instead of generating prose.

To explore the graph in Neo4j: `cypher-shell -u neo4j -p <password> < graph.cypher`

## Privacy and responsible design
- **No personal data:** trustee files are never downloaded or loaded. The graph contains organisations, causes and places, not people. This follows UK GDPR data minimisation.
- **Grounded answers only:** the system prompt forbids figures from outside the sources, and the citation check catches charity numbers the model invents.
- **Clear licensing:** the data is Crown copyright under the OGL.

## Tests
```bash
pytest -q
```
The tests run on a small synthetic extract in the real file format. They cover filtering of removed charities and subsidiaries, graph links, place filtering, graph expansion, hallucinated-citation detection, and Cypher escaping.

## Background
This project grew out of my MSc industry project on organisational profiling of the VCSE sector. That project went further: custom NER models, fine-tuned LLMs and annual-report parsing. This repo is a clean, public-data-only version of the retrieval and graph ideas.

## What I'd do next
- Swap TF-IDF for sentence embeddings in a vector database and compare retrieval quality
- Add an evaluation set of 50 questions with known answers (see my `rag-eval-harness` repo)
- Parse annual-report PDFs with NER to add funders and partner organisations to the graph
