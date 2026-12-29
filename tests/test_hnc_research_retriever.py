"""Unit tests for the in-house 6-Volume HNC Research Compendium Retriever."""

from __future__ import annotations

from aureon.intelligence.hnc_research_retriever import HNCResearchRetriever, get_hnc_research_retriever


def test_retriever_indexes_six_compendium_volumes() -> None:
    retriever = get_hnc_research_retriever()
    assert isinstance(retriever, HNCResearchRetriever)
    assert len(retriever.chunks) >= 140


def test_exact_zenodo_doi_and_record_id_lookup() -> None:
    retriever = get_hnc_research_retriever()
    hits = retriever.search("Tell me about 10.5281/zenodo.21540072", top_k=2)
    assert hits
    assert hits[0]["exact_match"] is True
    assert hits[0]["doi"] == "10.5281/zenodo.21540072"
    assert "Illumination Chip" in hits[0]["title"]

    ev = retriever.format_tool_evidence("What is Zenodo record 25732746?", top_k=1)
    assert "[TOOL_EVIDENCE] hnc_research_corpus_matches:" in ev
    assert "10.5281/zenodo.25732746" in ev


def test_greek_phi_normalization_matches_pefcphis() -> None:
    retriever = get_hnc_research_retriever()
    hits = retriever.search("PEFCphiS four-layer architecture", top_k=3)
    assert any(h.get("doi") == "10.5281/zenodo.21530780" for h in hits)


def test_unpublished_monographs_retrieve_high_confidence_evidence() -> None:
    retriever = get_hnc_research_retriever()
    ev_rf = retriever.format_tool_evidence("What did the C/X-Band RF Falsification Pipeline test?", top_k=2)
    assert "C/X-Band RF Falsification Pipeline" in ev_rf

    ev_redox = retriever.format_tool_evidence("Summarize the Weed and Blackthorn Phenolic Redox white paper", top_k=2)
    assert "Phenolic Redox" in ev_redox


def test_non_research_queries_do_not_emit_evidence() -> None:
    retriever = get_hnc_research_retriever()
    assert retriever.is_research_query("hello how are you today?") is False
    assert retriever.format_tool_evidence("what is the current price of bitcoin?") == ""


def test_peer_reviewed_citation_parallels_indexed_from_vol7() -> None:
    retriever = get_hnc_research_retriever()
    assert len(retriever.chunks) >= 190
    ev_baker = retriever.format_tool_evidence("How does Alan Baker 1966 linear forms in logarithms parallel GPNC?", top_k=2)
    assert "Baker" in ev_baker
    assert "GPNC" in ev_baker or "spectral-gap" in ev_baker

    ev_ozcan = retriever.format_tool_evidence("How does Ozcan 2018 diffractive deep neural networks D2NN parallel HNC DWC?", top_k=2)
    assert "Ozcan" in ev_ozcan or "D2NN" in ev_ozcan

    ev_tero = retriever.format_tool_evidence("How does Tero 2010 Physarum adaptive network design parallel Aureon Mycelium?", top_k=2)
    assert "Tero" in ev_tero or "Physarum" in ev_tero

