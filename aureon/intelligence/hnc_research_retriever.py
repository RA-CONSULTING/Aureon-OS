"""Deterministic in-house BM25 + DOI/Title retriever over the 6-Volume HNC Master Research Compendiums.

Indexes all 81 published Zenodo records, 20 local `.docx` whitepapers, 9 Google Drive research
monographs, `5BIT_OGHAM_HNC_LLM_INTEGRATION.md`, `HNC_UNIFIED_WHITE_PAPER.md`, and `RESEARCH.md`
locally in <50 ms with zero external vector database or cloud calls.
"""

from __future__ import annotations

import json
import math
import re
import threading
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
COMP_DIR = REPO_ROOT / "docs" / "research" / "compendiums"

_STOPWORDS = frozenset(
    {
        "a", "an", "and", "are", "as", "at", "be", "by", "can", "do", "does", "for", "from",
        "give", "how", "i", "in", "into", "is", "it", "its", "me", "my", "of", "on", "or",
        "summarize", "tell", "that", "the", "their", "this", "to", "was", "what", "when",
        "where", "which", "who", "why", "with", "you", "your", "about", "explain", "describe",
        "et", "al", "al.",
    }
)

RESEARCH_TRIGGER_TERMS = frozenset(
    {
        "hnc", "harmonic", "ogham", "ogham32", "gpnc", "ocdm", "chirpbus", "fresnel",
        "godel", "rns", "vogel", "wavepacket", "wavepackets", "qgita", "ftcp", "lhe",
        "lighthouse", "auris", "mycelium", "pefcphis", "pefc", "lssp", "eeg", "meg",
        "itpc", "openneuro", "biomolecule", "phenolic", "blackthorn", "redox", "epas",
        "druid", "alfie", "luminacell", "lumina", "dwc", "diffractive", "illumination",
        "lidar", "dealgan", "maeshowe", "futhork", "seaboard", "atlantic", "arctic",
        "substrate", "doorbell", "sagittarius", "zenodo", "doi", "orcid", "isambard",
        "airr", "ukri", "substack", "leckey", "fipam", "mtp001", "barons", "grail",
        "scemda", "neutrino", "utre", "five-gate", "epistemic", "preprint", "whitepaper",
        "rf", "x-band", "falsification", "observatory", "monograph", "systechdev",
        "farnham", "megalithic", "quaternionic", "kuramoto", "polarquant", "qjl", "zorza",
        "pagnoni", "blt", "byt5", "sennrich", "panphon", "mortensen", "fant",
        "miyato", "akorn", "parcollet", "roformer", "bodnar", "simplicial", "chinchilla",
        "diloco", "douillard", "tseng", "quip", "bitnet", "aqlm", "egiazarian",
        "baker", "besicovitch", "garner", "samimi", "ouyang", "klauder", "almeida",
        "strogatz", "shechtman", "steinhardt", "quasicrystals", "quasicrystal", "coldea",
        "ozcan", "d2nn", "clements", "reck", "vellekoop", "rotter", "yariv", "breeze",
        "maser", "casimir", "lamoreaux", "bressi", "decca", "tero", "physarum",
        "adamatzky", "danninger", "olsson", "gramfort", "wakeman", "pernet", "dehaene",
        "tononi", "harnad", "libet", "polich", "p300", "zurek", "einselection",
        "baumgratz", "barbour", "koditschek", "rietdijk", "schumann", "balser",
        "purcell", "ewen", "hellwig", "kleppner", "enriquez", "lebofsky", "vazza",
        "scagel", "vershinina", "hamblin", "photobiomodulation", "depmap",
        "cassidy", "olalde", "margaryan", "barnes", "urton", "khipu", "jahn",
        "popper", "ioannidis", "nosek", "camerers", "preregistration",
        "peer-reviewed", "parallels", "citations",
        "ldlq", "humaneval", "nvrtc", "cuda", "fused", "25798666", "wikitext", "nf4",
        "4d-lattice", "1.750-bit", "1.75-bit",
    }
)


def _tokenize(text: str) -> list[str]:
    norm = (text or "").replace("φ", "phi").replace("Φ", "phi").lower()
    return [
        tok
        for tok in re.findall(r"[a-z0-9_.-]{2,}", norm)
        if tok not in _STOPWORDS
    ]


class HNCResearchRetriever:
    """Fast local BM25 + exact-DOI/record-ID index across the 6 HNC Master Compendiums."""

    def __init__(self, comp_dir: Path | None = None) -> None:
        self.comp_dir = comp_dir or COMP_DIR
        self.chunks: list[dict[str, Any]] = []
        self.df: dict[str, int] = {}
        self.avg_dl: float = 1.0
        self._by_doi: dict[str, int] = {}
        self._by_rid: dict[str, int] = {}
        self._build_index()

    def _add_chunk(
        self,
        *,
        cid: str,
        title: str,
        source: str,
        doi: str = "",
        record_id: str = "",
        pub_date: str = "",
        cluster: str = "",
        summary: str,
    ) -> None:
        clean_sum = re.sub(r"\s+", " ", summary).strip()
        if len(clean_sum) < 40:
            return
        if len(clean_sum) > 1350:
            clean_sum = clean_sum[:1347].rsplit(" ", 1)[0] + "..."
        search_blob = f"{title} {title} {doi} {record_id} {cluster} {clean_sum}"
        toks = _tokenize(search_blob)
        if not toks:
            return
        tf: dict[str, int] = {}
        for t in toks:
            tf[t] = tf.get(t, 0) + 1
        idx = len(self.chunks)
        for t in tf:
            self.df[t] = self.df.get(t, 0) + 1
        self.chunks.append(
            {
                "id": cid,
                "title": title.strip(),
                "source": source,
                "doi": doi.strip(),
                "record_id": record_id.strip(),
                "publication_date": pub_date.strip(),
                "cluster": cluster.strip(),
                "summary": clean_sum,
                "tf": tf,
                "dl": len(toks),
            }
        )
        if doi:
            self._by_doi[doi.lower()] = idx
        if record_id:
            self._by_rid[record_id] = idx

    def _build_index(self) -> None:
        if not self.comp_dir.is_dir():
            return

        z_re = re.compile(
            r"## Zenodo Record (\d+) — ([^\n]+)\n(.*?)(?=\n## Zenodo Record \d+ — |\Z)",
            flags=re.DOTALL,
        )
        seen_rids: set[str] = set()

        for vp in sorted(self.comp_dir.glob("HNC_Compendium_Vol*.md")):
            text = vp.read_text(encoding="utf-8", errors="replace")
            for m in z_re.finditer(text):
                rid, title, body = m.group(1).strip(), m.group(2).strip(), m.group(3)
                if rid in seen_rids:
                    continue
                seen_rids.add(rid)
                doi_m = re.search(r"`(10\.5281/zenodo\.\d+)`", body)
                doi = doi_m.group(1) if doi_m else f"10.5281/zenodo.{rid}"
                date_m = re.search(r"\*\*Publication Date\*\*:\s*`([^`]+)`", body)
                pdate = date_m.group(1) if date_m else "2026"
                clust_m = re.search(r"\*\*Domain Cluster\*\*:\s*`([^`]+)`", body)
                cluster = clust_m.group(1) if clust_m else "hnc_research"
                abs_m = re.search(
                    r"### Curated Abstract & Summary\s*\n(.*?)(?=\n### Extracted Full-Text|\n---|\Z)",
                    body,
                    flags=re.DOTALL,
                )
                abstract = (abs_m.group(1) if abs_m else "").strip()
                ft_m = re.search(r"### Extracted Full-Text Document & Equations\s*\n(.*)", body, flags=re.DOTALL)
                ft_snip = ""
                if ft_m:
                    ft_clean = re.sub(r"#### Primary Attachment[^\n]+\n|<!-- Page \d+ -->", " ", ft_m.group(1))
                    ft_words = ft_clean.split()
                    if len(ft_words) > 40:
                        ft_snip = " ".join(ft_words[:120])
                combined = f"{abstract} {ft_snip}".strip()
                self._add_chunk(
                    cid=f"zenodo:{rid}",
                    title=title,
                    source=vp.name,
                    doi=doi,
                    record_id=rid,
                    pub_date=pdate,
                    cluster=cluster,
                    summary=combined,
                )

            # Also index Vol 5 and Vol 6 standalone monographs (skipping volume-level TOC headers)
            if "Vol5" in vp.name or "Vol6" in vp.name:
                for idx, m2 in enumerate(
                    re.finditer(r"\n## ([^\n(`]+)(?:\(`([^`]+)`\))?\n\n(.*?)(?=\n---\n|\n## |\Z)", text, flags=re.DOTALL),
                    1,
                ):
                    mtitle = m2.group(1).strip()
                    if mtitle.startswith(("Google Drive Unpublished", "Local Aureon", "Complete 81-Record")):
                        continue
                    mfile = (m2.group(2) or vp.name).strip()
                    raw_mbody = m2.group(3)
                    raw_mbody = re.sub(r"<!--\s*Page\s*\d+\s*-->", " ", raw_mbody)
                    raw_mbody = re.sub(r"(?m)^\s*#+\s*", "", raw_mbody)
                    raw_mbody = re.sub(r"\*\*Author:?\*\*[^\n]+", " ", raw_mbody)
                    raw_mbody = re.sub(r"ORCID\s*iD:\s*\S+", " ", raw_mbody, flags=re.IGNORECASE)
                    raw_mbody = re.sub(r"R&A Consulting[^\n]+", " ", raw_mbody)
                    raw_mbody = re.sub(r"—\s*page\s+of\b", " ", raw_mbody, flags=re.IGNORECASE)
                    mwords = raw_mbody.replace("*", "").split()
                    if len(mwords) < 25:
                        continue
                    mbody = " ".join(mwords[:160])
                    self._add_chunk(
                        cid=f"{vp.stem}:{idx}",
                        title=mtitle,
                        source=mfile,
                        cluster="monograph",
                        summary=mbody,
                    )

            # Index Vol 7 individual peer-reviewed citation parallels (44 citation clusters across 12 lineages)
            if "Vol7" in vp.name:
                for c_idx, cm in enumerate(
                    re.finditer(
                        r"#### (L\d+\.\d+)\s+([^\n]+)\n(.*?)(?=\n#### L\d+\.\d+|\n---\n|\n## |\Z)",
                        text,
                        flags=re.DOTALL,
                    ),
                    1,
                ):
                    ccode, ctitle, cbody = cm.group(1).strip(), cm.group(2).replace("*", "").strip(), cm.group(3)
                    id_m = re.search(r"-\s*\*\*Identifier\*\*:\s*`([^`]+)`", cbody)
                    ext_id = id_m.group(1).strip() if id_m else ""
                    find_m = re.search(r"-\s*\*\*Peer-Reviewed Finding\*\*:\s*([^\n]+)", cbody)
                    par_m = re.search(r"-\s*\*\*HNC Structural Parallel\*\*:\s*([^\n]+)", cbody)
                    ven_m = re.search(r"-\s*\*\*Peer-Reviewed Venue\*\*:\s*([^\n]+)", cbody)
                    csum = (
                        f"Venue: {ven_m.group(1).strip() if ven_m else ''}. "
                        f"Finding: {find_m.group(1).strip() if find_m else ''} "
                        f"HNC Parallel: {par_m.group(1).strip() if par_m else ''}"
                    ).strip()
                    self._add_chunk(
                        cid=f"peer_cite:{ccode}",
                        title=ctitle,
                        source=vp.name,
                        doi=ext_id,
                        cluster="peer_reviewed_parallel",
                        summary=csum,
                    )

        # Index latest published Zenodo arXiv preprint (DOI 10.5281/zenodo.25798666)
        z_preprint_json = REPO_ROOT / "papers" / "aureon_gpnc_v2_ldlq_humaneval_arxiv" / ".zenodo.json"
        if z_preprint_json.is_file() and "25798666" not in seen_rids:
            try:
                zmeta = json.loads(z_preprint_json.read_text(encoding="utf-8", errors="replace"))
                desc_plain = re.sub(r"<[^>]+>", " ", str(zmeta.get("description") or ""))
                desc_plain = (
                    desc_plain.replace("&gt;", ">")
                    .replace("&lt;", "<")
                    .replace("&amp;", "&")
                )
                kw_str = ", ".join(str(k) for k in (zmeta.get("keywords") or []))
                self._add_chunk(
                    cid="zenodo:25798666",
                    title=str(zmeta.get("title") or "Exact 1.750-Bit 4D-Lattice Quantization with Hessian-Cholesky LDLQ"),
                    source="papers/aureon_gpnc_v2_ldlq_humaneval_arxiv/.zenodo.json",
                    doi="10.5281/zenodo.25798666",
                    record_id="25798666",
                    pub_date=str(zmeta.get("publication_date") or "2026-12-30"),
                    cluster="gpnc_v2_ldlq_humaneval_preprint",
                    summary=f"{desc_plain} Keywords: {kw_str}",
                )
                seen_rids.add("25798666")
            except Exception:
                pass

        # Index 5BIT_OGHAM_HNC_LLM_INTEGRATION.md, HNC_UNIFIED_WHITE_PAPER.md, and Wave 1-4 benchmarks/skeptic_killer/README.md
        for extra_rel in (
            "docs/whitepapers/5BIT_OGHAM_HNC_LLM_INTEGRATION.md",
            "docs/whitepapers/HNC_UNIFIED_WHITE_PAPER.md",
            "benchmarks/skeptic_killer/README.md",
        ):
            ep = REPO_ROOT / extra_rel
            if ep.is_file():
                etxt = ep.read_text(encoding="utf-8", errors="replace")
                for idx, sec in enumerate(re.split(r"\n##+ ", etxt)[1:15], 1):
                    lines = sec.strip().splitlines()
                    if not lines:
                        continue
                    stitle = f"{ep.stem}: {lines[0].strip()}"
                    sbody = " ".join(" ".join(lines[1:]).split()[:170])
                    self._add_chunk(
                        cid=f"{ep.stem}:{idx}",
                        title=stitle,
                        source=extra_rel,
                        cluster="foundation_model",
                        summary=sbody,
                    )

        if self.chunks:
            self.avg_dl = sum(c["dl"] for c in self.chunks) / float(len(self.chunks))

    def is_research_query(self, query: str) -> bool:
        low = (query or "").lower()
        if "10.5281/zenodo." in low or "0009-0004-2792-4649" in low:
            return True
        toks = set(_tokenize(low))
        return bool(toks & RESEARCH_TRIGGER_TERMS)

    def search(self, query: str, top_k: int = 3) -> list[dict[str, Any]]:
        if not self.chunks or not query:
            return []
        low = query.lower()
        exact_hits: list[dict[str, Any]] = []

        # 1. Exact Zenodo DOI or record ID match
        for m in re.finditer(r"10\.5281/zenodo\.(\d+)", low):
            rid = m.group(1)
            if rid in self._by_rid:
                exact_hits.append(self.chunks[self._by_rid[rid]])
        for m in re.finditer(r"\b(17\d{6}|2[1-5]\d{6})\b", low):
            rid = m.group(1)
            if rid in self._by_rid and self.chunks[self._by_rid[rid]] not in exact_hits:
                exact_hits.append(self.chunks[self._by_rid[rid]])

        q_toks = _tokenize(low)
        n_docs = len(self.chunks)
        k1 = 1.5
        b = 0.75
        scored: list[tuple[float, int]] = []
        for idx, ch in enumerate(self.chunks):
            tf = ch["tf"]
            dl = ch["dl"]
            score = 0.0
            for qt in q_toks:
                f = tf.get(qt, 0)
                if f == 0:
                    continue
                df = self.df.get(qt, 1)
                idf = math.log(1.0 + (n_docs - df + 0.5) / (df + 0.5))
                denom = f + k1 * (1.0 - b + b * (dl / max(self.avg_dl, 1.0)))
                score += idf * (f * (k1 + 1.0)) / max(denom, 1e-9)
            if score > 0.0:
                scored.append((score, idx))

        scored.sort(key=lambda x: x[0], reverse=True)
        results: list[dict[str, Any]] = []
        for eh in exact_hits:
            eh_copy = {k: v for k, v in eh.items() if k not in ("tf", "dl")}
            eh_copy["exact_match"] = True
            eh_copy["score"] = 100.0
            results.append(eh_copy)
        seen_ids = {r["id"] for r in results}
        for score, idx in scored:
            if len(results) >= top_k:
                break
            cand = self.chunks[idx]
            if cand["id"] not in seen_ids and score >= 2.2:
                seen_ids.add(cand["id"])
                out = {k: v for k, v in cand.items() if k not in ("tf", "dl")}
                out["exact_match"] = False
                out["score"] = round(score, 3)
                results.append(out)
        return [
            {k: v for k, v in r.items() if k not in ("tf", "dl")}
            for r in results[:top_k]
        ]

    def format_tool_evidence(self, query: str, top_k: int = 2, min_score: float = 10.5) -> str:
        if not self.is_research_query(query):
            return ""
        raw_hits = self.search(query, top_k=top_k)
        hits = [
            h
            for h in raw_hits
            if h.get("exact_match") or float(h.get("score") or 0.0) >= min_score
        ]
        if not hits:
            return ""
        # Keep secondary hit only when genuinely co-relevant (>= 75% of top hit score) so recency tokens stay focused
        top_score = float(hits[0].get("score") or 0.0)
        if len(hits) > 1 and top_score > 0:
            hits = [hits[0]] + [
                h for h in hits[1:] if h.get("exact_match") or float(h.get("score") or 0.0) >= 0.75 * top_score
            ]
        lines = ["[TOOL_EVIDENCE] hnc_research_corpus_matches:"]
        for i, h in enumerate(hits, 1):
            raw_doi = str(h.get("doi") or "").strip()
            if raw_doi.upper().startswith(("DOI:", "ARXIV:")):
                doi_part = f" | {raw_doi}"
            elif raw_doi:
                doi_part = f" | DOI: {raw_doi}"
            else:
                doi_part = ""
            date_part = f" ({h['publication_date']})" if h.get("publication_date") else ""
            snip = h["summary"]
            if len(snip) > 520:
                snip = snip[:520].rsplit(" ", 1)[0].rstrip(".,;:") + "."
            lines.append(
                f"{i}. \"{h['title']}\"{date_part}{doi_part} [{h.get('cluster') or h.get('source')}]: "
                f"{snip}"
            )
        return "\n".join(lines)


_SINGLETON_LOCK = threading.Lock()
_SINGLETON: HNCResearchRetriever | None = None


def get_hnc_research_retriever() -> HNCResearchRetriever:
    global _SINGLETON
    if _SINGLETON is None:
        with _SINGLETON_LOCK:
            if _SINGLETON is None:
                _SINGLETON = HNCResearchRetriever()
    return _SINGLETON
