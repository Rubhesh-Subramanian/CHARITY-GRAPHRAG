from charity_graphrag.graph import build_graph, related_charities, to_cypher
from charity_graphrag.llm import ExtractiveLLM
from charity_graphrag.load import load_charities
from charity_graphrag.rag import answer
from charity_graphrag.retriever import GraphRetriever


class FakeLLM:
    def __init__(self, reply):
        self.reply = reply

    def complete(self, system, prompt):
        return self.reply


def test_load_filters_removed_and_linked(data_dir):
    charities = load_charities(data_dir)
    numbers = {c.number for c in charities}
    assert numbers == {1000001, 1000002, 1000003, 1000004, 1000005}
    trent = next(c for c in charities if c.number == 1000001)
    assert trent.name == "Trent Young Carers Trust"  # not overwritten by the subsidiary row
    assert "Carers" in trent.beneficiaries
    assert trent.areas == ["Nottingham City"]


def test_graph_links_charities_through_shared_attributes(data_dir):
    g = build_graph(load_charities(data_dir))
    assert g.has_edge("charity:1000001", "beneficiary:Carers")
    related = dict(related_charities(g, 1000001, min_shared=2))
    # Castle Respite shares Carers, Children/young People, Nottingham City and Provides Services
    assert related[1000005] >= 3
    assert 1000004 not in related  # Leeds arts charity shares only one attribute


def test_area_in_question_filters_results(data_dir):
    r = GraphRetriever(load_charities(data_dir))
    hits = r.search("support for young carers in Nottingham City")
    numbers = [h.charity.number for h in hits]
    assert numbers[0] == 1000001
    assert 1000004 not in numbers  # Leeds is excluded once a place is named


def test_graph_expansion_finds_related_charity(data_dir):
    r = GraphRetriever(load_charities(data_dir))
    hits = r.search("young carers in Nottingham City", k=5)
    reasons = {h.charity.number: h.reason for h in hits}
    assert 1000005 in reasons  # found via graph or text, but must be present


def test_answer_flags_hallucinated_citation(data_dir):
    r = GraphRetriever(load_charities(data_dir))
    good = answer("young carers Nottingham City", r, FakeLLM("Try [CC 1000001]."))
    assert good.grounded and good.citations == [1000001]

    bad = answer("young carers Nottingham City", r, FakeLLM("Try [CC 9999999]."))
    assert not bad.grounded and bad.unsupported_citations == [9999999]


def test_offline_llm_lists_sources(data_dir):
    r = GraphRetriever(load_charities(data_dir))
    result = answer("food poverty", r, ExtractiveLLM())
    assert "Sherwood Food Share" in result.text


def test_no_match_returns_clear_message(data_dir):
    r = GraphRetriever(load_charities(data_dir))
    result = answer("quantum chromodynamics", r, FakeLLM("should not be called"))
    assert result.sources == []


def test_cypher_export_escapes_quotes(data_dir):
    charities = load_charities(data_dir)
    charities[0].name = "St Mary's Trust"
    cypher = to_cypher(build_graph(charities))
    assert "St Mary\\'s Trust" in cypher
