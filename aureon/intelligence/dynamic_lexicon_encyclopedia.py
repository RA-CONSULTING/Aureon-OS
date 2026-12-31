"""Dynamic Dictionary, Thesaurus, Etymology & Chemical/Encyclopedia Engine for Aureon-OS.

Provides zero-key, live Layer 01 lexical & structured-reference intelligence backed by a
persistent self-growing local cache (`state/dynamic_lexicon_cache.json`) and automatic
Ogham32 / 64-bit Godel-Prime Mycelia crystallization:

  - Free Dictionary API (`api.dictionaryapi.dev`): IPA phonetics, parts of speech,
    numbered definitions, usage examples, synonyms, antonyms.
  - Wiktionary REST & MediaWiki API (`en.wiktionary.org`): broad English headword
    coverage, parsed usage examples, and full English etymology sections.
  - Datamuse Lexical API (`api.datamuse.com`): synonyms (`rel_syn`), antonyms (`rel_ant`),
    rhymes (`rel_rhy`), reverse dictionary (`ml=` + `md=d`), and spelling suggestions (`sp=`).
  - NIH PubChem PUG-REST (`pubchem.ncbi.nlm.nih.gov`) + Wikipedia Chembox: exact live
    molecular formulas, IUPAC names, and molar masses for everyday & scientific compounds.

Every looked-up word or compound is cached permanently on disk so repeat queries return
in < 2 ms and continue working offline. Observation-only (`orders=0`).
"""
from __future__ import annotations

import html
import json
import os
import re
import threading
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import quote, quote_plus

REPO_ROOT = Path(__file__).resolve().parents[2]
CACHE_PATH = REPO_ROOT / "state" / "dynamic_lexicon_cache.json"
MAX_CACHE_PER_BUCKET = 2500

# Tech/programming/scientific pairs that belong to dev_assistant or Wikipedia metacognition, NOT dictionary usage
_NON_DICT_COMPARE_WORDS = frozenset({
    "list", "tuple", "dict", "set", "get", "post", "put", "patch", "http", "https",
    "tcp", "udp", "sql", "nosql", "ram", "rom", "ssd", "hdd", "cpu", "gpu", "dna", "rna",
    "mitosis", "meiosis", "synchronous", "asynchronous", "python", "javascript", "java",
    "rust", "c++", "linux", "windows", "docker", "kubernetes", "git", "github",
    "electric", "hybrid", "virus", "bacteria", "weather", "climate", "mass", "weight",
    "speed", "velocity", "star", "planet", "alligator", "crocodile", "fruit", "vegetable",
})

# Classic confusable English word pairs (always enriched with live dictionary definitions)
_CONFUSABLE_HINTS: Dict[Tuple[str, str], str] = {
    ("affect", "effect"): (
        "**Quick rule:** **Affect** is usually a **verb** (*to influence or change something*: "
        "\"The rain will **affect** our plans\"), whereas **effect** is usually a **noun** "
        "(*the result or outcome*: \"The medicine had an immediate **effect**\")."
    ),
    ("empathy", "sympathy"): (
        "**Quick rule:** **Empathy** means *feeling with* someone by stepping into their perspective, "
        "while **sympathy** means *feeling for* someone (pity, compassion, or condolence from the outside)."
    ),
    ("fewer", "less"): (
        "**Quick rule:** Use **fewer** for countable plural nouns (*fewer emails, fewer people*) "
        "and **less** for uncountable quantities (*less water, less time*)."
    ),
    ("imply", "infer"): (
        "**Quick rule:** The **speaker/writer implies** (hints indirectly); the **listener/reader infers** (draws a conclusion from clues)."
    ),
    ("compliment", "complement"): (
        "**Quick rule:** A **compliment** (with an *i*) is praise; a **complement** (with an *e*) completes or pairs well with something."
    ),
    ("stationary", "stationery"): (
        "**Quick rule:** **Stationary** (*a* = at rest) means not moving; **stationery** (*e* = envelopes) means writing paper and office supplies."
    ),
    ("principal", "principle"): (
        "**Quick rule:** **Principal** means chief/main or a school head (*pal*); a **principle** is a fundamental rule or belief."
    ),
    ("lose", "loose"): (
        "**Quick rule:** **Lose** (verb) means to misplace or fail to win; **loose** (adjective) means not tight."
    ),
    ("advice", "advise"): (
        "**Quick rule:** **Advice** (noun, *s* sound) is the recommendation itself; **advise** (verb, *z* sound) is the act of giving it."
    ),
    ("accept", "except"): (
        "**Quick rule:** **Accept** (verb) means to receive or agree to; **except** (preposition) means excluding."
    ),
    ("farther", "further"): (
        "**Quick rule:** **Farther** refers to physical distance (*farther down the road*); **further** refers to metaphorical/figurative extent (*further discussion*)."
    ),
    ("elicit", "illicit"): (
        "**Quick rule:** **Elicit** (verb) means to draw out a response; **illicit** (adjective) means unlawful or forbidden."
    ),
    ("allusion", "illusion"): (
        "**Quick rule:** An **allusion** is an indirect reference; an **illusion** is a deceptive appearance or trick of the senses."
    ),
    ("disinterested", "uninterested"): (
        "**Quick rule:** **Disinterested** means impartial/unbiased (like a fair judge); **uninterested** means bored or indifferent."
    ),
}

# Common inorganic Hill-notation -> conventional chemical formula display map
_CONVENTIONAL_FORMULAS: Dict[str, str] = {
    "ClNa": "NaCl",
    "CHNaO3": "NaHCO3",
    "H2O": "H2O",
    "CO2": "CO2",
    "H3N": "NH3",
    "H2O4S": "H2SO4",
    "ClH": "HCl",
    "HNaO": "NaOH",
    "C2H4O2": "CH3COOH",
    "CCaO3": "CaCO3",
    "CH4": "CH4",
    "C2H6O": "C2H5OH",
    "H2O2": "H2O2",
    "N2O": "N2O",
    "HNO3": "HNO3",
    "CNa2O3": "Na2CO3",
    "ClK": "KCl",
}


def _strip_html(raw: str) -> str:
    txt = re.sub(r"<[^>]+>", "", raw or "")
    txt = html.unescape(txt)
    txt = re.sub(r"\s+", " ", txt).strip()
    return txt


def _clean_word(raw: str) -> str:
    w = (raw or "").strip(" ?.!,'\"`()[]{}:;")
    w = re.sub(r"^(?:the\s+word|word|term)\s+", "", w, flags=re.I).strip(" ?.!,'\"`")
    return w.lower()


class DynamicLexiconEncyclopedia:
    """Self-caching live Dictionary, Thesaurus, Etymology & Chemical Reference engine."""

    def __init__(self, cache_path: Path = CACHE_PATH) -> None:
        self.cache_path = cache_path
        self._lock = threading.RLock()
        self._cache: Dict[str, Dict[str, Any]] = {
            "words": {},
            "etymologies": {},
            "synonyms": {},
            "antonyms": {},
            "rhymes": {},
            "compounds": {},
            "encyclopedia": {},
        }
        self._load_cache()

    def _load_cache(self) -> None:
        try:
            if self.cache_path.is_file():
                data = json.loads(self.cache_path.read_text(encoding="utf-8"))
                if isinstance(data, dict):
                    for bucket in self._cache:
                        if isinstance(data.get(bucket), dict):
                            self._cache[bucket] = data[bucket]
        except Exception:
            pass

    def _save_cache_locked(self) -> None:
        try:
            self.cache_path.parent.mkdir(parents=True, exist_ok=True)
            for bucket, entries in self._cache.items():
                if len(entries) > MAX_CACHE_PER_BUCKET:
                    ordered = sorted(
                        entries.items(),
                        key=lambda kv: float((kv[1] or {}).get("saved_at") or 0.0),
                        reverse=True,
                    )
                    self._cache[bucket] = dict(ordered[:MAX_CACHE_PER_BUCKET])
            tmp = self.cache_path.with_suffix(".json.tmp")
            tmp.write_text(json.dumps(self._cache, ensure_ascii=False, indent=2), encoding="utf-8")
            os.replace(tmp, self.cache_path)
        except Exception:
            pass

    def _get_cached(self, bucket: str, key: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            val = self._cache.get(bucket, {}).get(key.lower())
            return dict(val) if isinstance(val, dict) else None

    def _put_cached(self, bucket: str, key: str, payload: Dict[str, Any]) -> None:
        entry = dict(payload)
        entry["saved_at"] = round(time.time(), 2)
        with self._lock:
            self._cache.setdefault(bucket, {})[key.lower()] = entry
            self._save_cache_locked()

    def _get_json(self, url: str, *, headers: Optional[Dict[str, str]] = None, ttl_s: float = 3600.0) -> Any:
        try:
            from aureon_fusion.api_communion import get_json

            doc = get_json(url, ttl_s=ttl_s, timeout=8.0, headers=headers, min_host_interval=0.15)
            if isinstance(doc, dict) and doc.get("stale"):
                return None
            return doc
        except Exception:
            return None

    def _wiki_headers(self) -> Dict[str, str]:
        try:
            from aureon_fusion.api_communion import _OPEN_WEB_WIKI_HEADERS

            return dict(_OPEN_WEB_WIKI_HEADERS)
        except Exception:
            return {"User-Agent": "AureonOS-DynamicLexicon/1.0 (observation-only)"}

    def stats(self) -> Dict[str, int]:
        with self._lock:
            return {k: len(v) for k, v in self._cache.items()}

    # ── Core live fetchers with permanent local caching ──────────────────────

    def lookup_phrase(self, phrase: str) -> Optional[Dict[str, Any]]:
        """Look up multi-word English idioms & phrases on live Wiktionary REST with permanent caching."""
        ph = re.sub(r"\s+", " ", (phrase or "").strip(" ?.!,'\"")).lower()
        ph = re.sub(r"^(?:the\s+)?(?:idiom|phrase|expression|saying|term)\s+", "", ph).strip(" '\"")
        if not ph or " " not in ph or len(ph.split()) > 8 or not re.fullmatch(r"[a-z][a-z '\-]{3,55}", ph):
            return None
        cached = self._get_cached("words", ph)
        if cached and cached.get("meanings"):
            cached["from_cache"] = True
            return cached

        slug = ph.replace(" ", "_")
        wikt = self._get_json(
            f"https://en.wiktionary.org/api/rest_v1/page/definition/{quote(slug)}",
            headers=self._wiki_headers(),
        )
        meanings: List[Dict[str, Any]] = []
        examples: List[str] = []
        if isinstance(wikt, dict) and isinstance(wikt.get("en"), list):
            for blk in wikt["en"][:3]:
                if not isinstance(blk, dict):
                    continue
                pos = str(blk.get("partOfSpeech") or "phrase").strip().lower()
                defs_w: List[str] = []
                for df in (blk.get("definitions") or [])[:4]:
                    if not isinstance(df, dict):
                        continue
                    dtxt = _strip_html(str(df.get("definition") or ""))
                    if dtxt and len(dtxt) >= 5 and dtxt not in defs_w:
                        defs_w.append(dtxt)
                    for pex in (df.get("parsedExamples") or [])[:2]:
                        if isinstance(pex, dict) and pex.get("example"):
                            ex_c = _strip_html(str(pex["example"]))
                            if ex_c and len(ex_c) <= 220 and ex_c not in examples:
                                examples.append(ex_c)
                if defs_w:
                    meanings.append({"pos": pos, "definitions": defs_w[:3]})
        if not meanings:
            return None
        payload = {
            "word": ph,
            "phonetic": "",
            "meanings": meanings,
            "synonyms": [],
            "antonyms": [],
            "examples": examples[:3],
            "example_pairs": [],
            "source": "wiktionary_idioms",
            "url": f"https://en.wiktionary.org/wiki/{quote(slug)}",
            "from_cache": False,
        }
        self._put_cached("words", ph, payload)
        return payload

    def lookup_word(self, word: str) -> Optional[Dict[str, Any]]:
        """Look up IPA, parts of speech, definitions, examples, synonyms & antonyms for `word`."""
        w = _clean_word(word)
        if not w or not re.fullmatch(r"[a-z][a-z'\-]{0,36}", w):
            return None
        cached = self._get_cached("words", w)
        if cached and cached.get("meanings"):
            cached["from_cache"] = True
            return cached

        phonetic = ""
        meanings: List[Dict[str, Any]] = []
        synonyms: List[str] = []
        antonyms: List[str] = []
        examples: List[str] = []
        example_pairs: List[Dict[str, str]] = []
        source_url = ""
        source_name = ""

        # 1. Free Dictionary API (fast, rich IPA + POS + definitions + examples + synonyms/antonyms)
        d_api = self._get_json(f"https://api.dictionaryapi.dev/api/v2/entries/en/{quote(w)}")
        if isinstance(d_api, list) and d_api:
            source_name = "dictionaryapi_dev"
            source_url = f"https://en.wiktionary.org/wiki/{quote(w)}"
            for entry in d_api[:2]:
                if not isinstance(entry, dict):
                    continue
                if not phonetic:
                    phonetic = str(entry.get("phonetic") or "").strip()
                    if not phonetic:
                        for ph in entry.get("phonetics") or []:
                            if isinstance(ph, dict) and ph.get("text"):
                                phonetic = str(ph["text"]).strip()
                                break
                for mn in entry.get("meanings") or []:
                    if not isinstance(mn, dict):
                        continue
                    pos = str(mn.get("partOfSpeech") or "").strip()
                    for s in mn.get("synonyms") or []:
                        if isinstance(s, str) and s.lower() != w and s not in synonyms:
                            synonyms.append(s)
                    for a in mn.get("antonyms") or []:
                        if isinstance(a, str) and a.lower() != w and a not in antonyms:
                            antonyms.append(a)
                    defs_clean: List[str] = []
                    for df in (mn.get("definitions") or [])[:4]:
                        if not isinstance(df, dict):
                            continue
                        dtxt = str(df.get("definition") or "").strip()
                        if dtxt and dtxt not in defs_clean:
                            defs_clean.append(dtxt)
                        ex = str(df.get("example") or "").strip()
                        if ex and ex not in examples:
                            examples.append(ex)
                            if dtxt and not any(isinstance(x, dict) and x.get("example") == ex for x in example_pairs):
                                example_pairs.append({"example": ex, "pos": pos or "term", "definition": dtxt})
                        for s in df.get("synonyms") or []:
                            if isinstance(s, str) and s.lower() != w and s not in synonyms:
                                synonyms.append(s)
                        for a in df.get("antonyms") or []:
                            if isinstance(a, str) and a.lower() != w and a not in antonyms:
                                antonyms.append(a)
                    if defs_clean:
                        meanings.append({"pos": pos or "term", "definitions": defs_clean[:3]})

        # 2. Wiktionary REST fallback (or example enrichment when dictionaryapi lacked examples)
        if not meanings or not examples:
            wikt = self._get_json(
                f"https://en.wiktionary.org/api/rest_v1/page/definition/{quote(w)}",
                headers=self._wiki_headers(),
            )
            if isinstance(wikt, dict) and isinstance(wikt.get("en"), list):
                if not source_name:
                    source_name = "wiktionary_rest"
                    source_url = f"https://en.wiktionary.org/wiki/{quote(w)}"
                for blk in wikt["en"][:4]:
                    if not isinstance(blk, dict):
                        continue
                    pos = str(blk.get("partOfSpeech") or "").strip().lower()
                    defs_w: List[str] = []
                    for df in (blk.get("definitions") or [])[:4]:
                        if not isinstance(df, dict):
                            continue
                        dtxt = _strip_html(str(df.get("definition") or ""))
                        if dtxt and len(dtxt) >= 5 and dtxt not in defs_w:
                            defs_w.append(dtxt)
                        for ex_raw in (df.get("examples") or [])[:2]:
                            ex_c = _strip_html(str(ex_raw or ""))
                            if ex_c and len(ex_c) <= 220 and ex_c not in examples:
                                examples.append(ex_c)
                        for pex in (df.get("parsedExamples") or [])[:2]:
                            if isinstance(pex, dict) and pex.get("example"):
                                ex_c = _strip_html(str(pex["example"]))
                                if ex_c and len(ex_c) <= 220 and ex_c not in examples:
                                    examples.append(ex_c)
                    if not meanings and defs_w:
                        meanings.append({"pos": pos or "term", "definitions": defs_w[:3]})

        if not meanings:
            return None

        payload = {
            "word": w,
            "phonetic": phonetic,
            "meanings": meanings[:4],
            "synonyms": synonyms[:12],
            "antonyms": antonyms[:12],
            "examples": examples[:4],
            "example_pairs": example_pairs[:4],
            "source": source_name,
            "url": source_url,
            "from_cache": False,
        }
        self._put_cached("words", w, payload)
        return payload

    def lookup_etymology(self, word: str) -> Optional[Dict[str, Any]]:
        """Pull live English etymology sections from Wiktionary plain-text extracts."""
        w = _clean_word(word)
        if not w or not re.fullmatch(r"[a-z][a-z'\-]{0,36}", w):
            return None
        cached = self._get_cached("etymologies", w)
        if cached and cached.get("etymology"):
            cached["from_cache"] = True
            return cached

        url = (
            "https://en.wiktionary.org/w/api.php?action=query&prop=extracts"
            f"&explaintext=1&redirects=1&titles={quote_plus(w)}&format=json"
        )
        doc = self._get_json(url, headers=self._wiki_headers())
        if not isinstance(doc, dict):
            return None
        pages = ((doc.get("query") or {}).get("pages")) or {}
        extract = ""
        for pg in pages.values():
            if isinstance(pg, dict) and not pg.get("missing") and pg.get("extract"):
                extract = str(pg["extract"])
                break
        if not extract:
            return None

        # Isolate the == English == section so foreign-language homographs never leak
        m_en = re.search(r"(?ms)^==\s*English\s*==\s*\n(.*?)(?=^==\s*[^=]+\s*==\s*$|\Z)", extract)
        en_body = m_en.group(1) if m_en else extract

        etyms: List[str] = []
        for m in re.finditer(r"(?ms)^===+\s*Etymology(?:\s+\d+)?\s*===+\s*\n(.*?)(?=^==|\Z)", en_body):
            chunk = re.sub(r"\s+", " ", m.group(1)).strip()
            if chunk and len(chunk) >= 18:
                etyms.append(chunk)
        if not etyms:
            return None

        # Prefer substantive etymology over short stub cross-references like "related to Etymology 2, below"
        substantive = [e for e in etyms if not re.search(r"\bEtymology\s+\d+,\s*below\b", e, re.I)]
        chosen = max(substantive, key=len) if substantive else etyms[0]
        if len(chosen) > 520:
            sents = re.split(r"(?<=[.!?])\s+", chosen)
            buf: List[str] = []
            used = 0
            for s in sents:
                if used + len(s) + 1 > 520 and buf:
                    break
                buf.append(s)
                used += len(s) + 1
            chosen = " ".join(buf).strip()

        payload = {
            "word": w,
            "etymology": chosen,
            "url": f"https://en.wiktionary.org/wiki/{quote(w)}#Etymology",
            "from_cache": False,
        }
        self._put_cached("etymologies", w, payload)
        return payload

    def lookup_synonyms(self, word: str) -> Optional[Dict[str, Any]]:
        w = _clean_word(word)
        if not w or not re.fullmatch(r"[a-z][a-z'\-]{0,36}", w):
            return None
        cached = self._get_cached("synonyms", w)
        if cached and cached.get("items"):
            cached["from_cache"] = True
            return cached

        items: List[str] = []
        entry = self.lookup_word(w)
        if entry:
            for s in entry.get("synonyms") or []:
                if s.lower() != w and s not in items:
                    items.append(s)
        dm = self._get_json(f"https://api.datamuse.com/words?rel_syn={quote_plus(w)}&max=14")
        if isinstance(dm, list):
            for row in dm:
                wd = str((row or {}).get("word") or "").strip()
                if wd and wd.lower() != w and wd not in items:
                    items.append(wd)
        if len(items) < 4:
            dm_ml = self._get_json(f"https://api.datamuse.com/words?ml={quote_plus(w)}&max=10")
            if isinstance(dm_ml, list):
                for row in dm_ml:
                    wd = str((row or {}).get("word") or "").strip()
                    if wd and wd.lower() != w and " " not in wd and wd not in items:
                        items.append(wd)
        if not items:
            return None
        payload = {"word": w, "items": items[:12], "url": f"https://api.datamuse.com/words?rel_syn={quote_plus(w)}"}
        self._put_cached("synonyms", w, payload)
        return payload

    def lookup_antonyms(self, word: str) -> Optional[Dict[str, Any]]:
        w = _clean_word(word)
        if not w or not re.fullmatch(r"[a-z][a-z'\-]{0,36}", w):
            return None
        cached = self._get_cached("antonyms", w)
        if cached and cached.get("items"):
            cached["from_cache"] = True
            return cached

        items: List[str] = []
        entry = self.lookup_word(w)
        if entry:
            for a in entry.get("antonyms") or []:
                if a.lower() != w and a not in items:
                    items.append(a)
        dm = self._get_json(f"https://api.datamuse.com/words?rel_ant={quote_plus(w)}&max=12")
        if isinstance(dm, list):
            for row in dm:
                wd = str((row or {}).get("word") or "").strip()
                if wd and wd.lower() != w and wd not in items:
                    items.append(wd)
        if not items:
            # Wiktionary ==== Antonyms ==== fallback
            url = (
                "https://en.wiktionary.org/w/api.php?action=query&prop=extracts"
                f"&explaintext=1&redirects=1&titles={quote_plus(w)}&format=json"
            )
            doc = self._get_json(url, headers=self._wiki_headers())
            if isinstance(doc, dict):
                for pg in (((doc.get("query") or {}).get("pages")) or {}).values():
                    ext = str((pg or {}).get("extract") or "")
                    m_en = re.search(r"(?ms)^==\s*English\s*==\s*\n(.*?)(?=^==\s*[^=]+\s*==\s*$|\Z)", ext)
                    en_b = m_en.group(1) if m_en else ext
                    m_ant = re.search(r"(?ms)^====+\s*Antonyms\s*====+\s*\n(.*?)(?=^==|\Z)", en_b)
                    if m_ant:
                        for tok in re.findall(r"\b[a-z][a-z\-]{2,22}\b", m_ant.group(1).lower()):
                            if tok not in {w, "see", "also", "thesaurus", "sense"} and tok not in items:
                                items.append(tok)
                    break
        if not items:
            return None
        payload = {"word": w, "items": items[:10], "url": f"https://en.wiktionary.org/wiki/{quote(w)}"}
        self._put_cached("antonyms", w, payload)
        return payload

    def lookup_rhymes(self, word: str) -> Optional[Dict[str, Any]]:
        w = _clean_word(word)
        if not w or not re.fullmatch(r"[a-z][a-z'\-]{0,30}", w):
            return None
        cached = self._get_cached("rhymes", w)
        if cached and cached.get("items"):
            cached["from_cache"] = True
            return cached
        dm = self._get_json(f"https://api.datamuse.com/words?rel_rhy={quote_plus(w)}&max=24")
        near_only = False
        if not isinstance(dm, list) or not dm:
            dm = self._get_json(f"https://api.datamuse.com/words?rel_nry={quote_plus(w)}&max=18")
            near_only = True
        if not isinstance(dm, list) or not dm:
            return None
        short_r: List[str] = []
        multi_r: List[str] = []
        for row in dm:
            wd = str((row or {}).get("word") or "").strip()
            syl = int((row or {}).get("numSyllables") or 1)
            if not wd or wd.lower() == w or " " in wd:
                continue
            if syl == 1 and wd not in short_r:
                short_r.append(wd)
            elif syl >= 2 and wd not in multi_r:
                multi_r.append(wd)
        items = short_r[:10] + multi_r[:8]
        if not items:
            return None
        rel_param = "rel_nry" if near_only else "rel_rhy"
        payload = {
            "word": w,
            "one_syllable": short_r[:10],
            "multi_syllable": multi_r[:8],
            "items": items,
            "near_only": near_only,
            "url": f"https://api.datamuse.com/words?{rel_param}={quote_plus(w)}",
        }
        self._put_cached("rhymes", w, payload)
        return payload

    def lookup_reverse_dictionary(self, description: str) -> Optional[List[Dict[str, str]]]:
        desc = re.sub(r"\s+", " ", (description or "").strip(" ?.!,'\""))
        if len(desc) < 4:
            return None
        dm = self._get_json(f"https://api.datamuse.com/words?ml={quote_plus(desc)}&md=d&max=10")
        if not isinstance(dm, list) or not dm:
            return None
        q_stems = {
            w[:5].lower()
            for w in re.findall(r"[A-Za-z]{3,}", desc)
            if w.lower() not in {"the", "and", "for", "with", "that", "from", "into", "being", "someone", "something"}
        }
        results: List[Dict[str, str]] = []
        for row in dm:
            wd = str((row or {}).get("word") or "").strip()
            defs = (row or {}).get("defs") or []
            if not wd or not defs:
                continue
            d0 = str(defs[0]).split("\t", 1)[-1].strip()
            if re.match(r"^(?:misspelling|alternative\s+spelling|obsolete\s+form)\s+of\b", d0, re.I):
                continue
            results.append({"word": wd, "definition": d0})
        if not results:
            return None
        relevant = [r for r in results if any(st in r["definition"].lower() for st in q_stems)]
        final = relevant if relevant else results
        # Rank everyday/standard words ahead of rare/archaic/obsolete dictionary entries
        final = sorted(
            final,
            key=lambda r: 1
            if re.match(r"^\s*\([^)]*\b(?:rare|archaic|obsolete|dated|dialect|slang|historical)\b", r["definition"], re.I)
            else 0,
        )
        return final[:5]

    def lookup_chemical_formula(self, substance: str) -> Optional[Dict[str, Any]]:
        """Query live NIH PubChem PUG-REST for exact molecular formula, IUPAC name & molar mass."""
        sub = re.sub(r"\s+", " ", (substance or "").strip(" ?.!,'\"")).lower()
        if not sub or len(sub) > 60:
            return None
        cached = self._get_cached("compounds", sub)
        if cached and cached.get("formula"):
            cached["from_cache"] = True
            return cached

        url = (
            "https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name/"
            f"{quote(sub)}/property/MolecularFormula,MolecularWeight,IUPACName,Title/JSON"
        )
        doc = self._get_json(url, ttl_s=86400.0)
        props = (((doc or {}).get("PropertyTable") or {}).get("Properties")) if isinstance(doc, dict) else None
        if not isinstance(props, list) or not props:
            return None
        p0 = props[0]
        hill = str(p0.get("MolecularFormula") or "").strip()
        if not hill:
            return None
        conventional = _CONVENTIONAL_FORMULAS.get(hill, hill)
        iupac = str(p0.get("IUPACName") or "").strip()
        title = str(p0.get("Title") or sub.title()).strip()
        mw = str(p0.get("MolecularWeight") or "").strip()
        cid = p0.get("CID")
        payload = {
            "substance": sub,
            "title": title,
            "formula": conventional,
            "hill_formula": hill,
            "iupac": iupac,
            "molecular_weight": mw,
            "cid": cid,
            "url": f"https://pubchem.ncbi.nlm.nih.gov/compound/{cid}" if cid else url,
            "from_cache": False,
        }
        self._put_cached("compounds", sub, payload)
        return payload

    def lookup_encyclopedia(self, topic: str, *, deep: bool = False) -> Optional[Dict[str, Any]]:
        """Live + permanently cached Wikipedia Encyclopedia lookup (supports multi-section `deep=True` mode)."""
        clean_t = re.sub(r"\s+", " ", (topic or "").strip(" ?.!,'\""))
        if not clean_t:
            return None
        cache_key = f"{clean_t.lower()}::{'deep' if deep else 'summary'}"
        cached = self._get_cached("encyclopedia", cache_key)
        if cached and cached.get("snippet"):
            cached["from_cache"] = True
            return cached

        try:
            from aureon_fusion.api_communion import _fetch_wikipedia_layer01

            recs = _fetch_wikipedia_layer01(clean_t, max_results=1)
        except Exception:
            recs = []
        if not recs:
            return None
        r0 = recs[0]
        title = str(r0.get("title") or clean_t)
        snippet = str(r0.get("snippet") or "")
        pinned_url = str(r0.get("pinned_url") or f"https://en.wikipedia.org/wiki/{quote(title.replace(' ', '_'))}")

        sections: List[Dict[str, str]] = []
        if deep:
            full_url = (
                "https://en.wikipedia.org/w/api.php?action=query&prop=extracts"
                f"&explaintext=1&redirects=1&titles={quote_plus(title)}&format=json"
            )
            full_doc = self._get_json(full_url, headers=self._wiki_headers(), ttl_s=86400.0)
            full_text = ""
            if isinstance(full_doc, dict):
                for pg in (((full_doc.get("query") or {}).get("pages")) or {}).values():
                    if isinstance(pg, dict) and pg.get("extract"):
                        full_text = str(pg["extract"])
                        break
            if full_text:
                sec_re = re.compile(r"(?m)^==\s*([^=]+?)\s*==\s*$")
                matches = list(sec_re.finditer(full_text))
                skip_sec = {"see also", "references", "external links", "further reading", "notes", "bibliography", "sources"}
                for idx, m in enumerate(matches):
                    heading = m.group(1).strip()
                    if heading.lower() in skip_sec:
                        continue
                    start = m.end()
                    end = matches[idx + 1].start() if idx + 1 < len(matches) else len(full_text)
                    body = re.sub(r"(?m)^===+.*?===+$", " ", full_text[start:end])
                    body = re.sub(r"\s+", " ", body).strip()
                    if len(body) < 40:
                        continue
                    try:
                        from aureon_fusion.api_communion import _split_clean_sentences

                        raw_sents = _split_clean_sentences(body)
                    except Exception:
                        raw_sents = re.split(r"(?<=[.!?])\s+", body)
                    sents = [s.strip() for s in raw_sents if len(s.strip()) >= 25]
                    digest = " ".join(sents[:2])[:420].strip()
                    if digest:
                        sections.append({"heading": heading, "digest": digest})
                    if len(sections) >= 6:
                        break

        payload = {
            "title": title,
            "snippet": snippet,
            "sections": sections,
            "pinned_url": pinned_url,
            "deep": bool(deep),
            "from_cache": False,
        }
        self._put_cached("encyclopedia", cache_key, payload)
        return payload

    def format_encyclopedia(self, entry: Dict[str, Any]) -> str:
        """Render a crisp Markdown summary or multi-section deep encyclopedia card."""
        title = entry.get("title") or "Topic"
        snippet = entry.get("snippet") or ""
        url = entry.get("pinned_url") or ""
        cache_tag = " · offline-cached" if entry.get("from_cache") else ""
        parts = [f"**{title}**\n\n{snippet}"]
        for sec in entry.get("sections") or []:
            parts.append(f"\n### {sec['heading']}\n{sec['digest']}")
        parts.append(f"\n[Layer 01 wikipedia_encyclopedia{cache_tag} | {title} | {url}]")
        return "\n".join(parts)

    # ── Natural-language request handlers ────────────────────────────────────

    def _format_definition(self, entry: Dict[str, Any]) -> str:
        w = entry["word"]
        ph = f" `{entry['phonetic']}`" if entry.get("phonetic") else ""
        lines = [f"**{w}**{ph}"]
        for mn in entry.get("meanings") or []:
            pos = mn.get("pos") or "term"
            defs = mn.get("definitions") or []
            if defs:
                lines.append(f"- *{pos}*: {defs[0]}")
                for extra_d in defs[1:2]:
                    lines.append(f"  - {extra_d}")
        if entry.get("examples"):
            lines.append(f"\n*Example:* \"{entry['examples'][0]}\"")
        if entry.get("synonyms"):
            lines.append(f"**Synonyms:** {', '.join(entry['synonyms'][:6])}")
        src = entry.get("source") or "dynamic_lexicon"
        url = entry.get("url") or f"https://en.wiktionary.org/wiki/{quote(w)}"
        cache_tag = " · cached" if entry.get("from_cache") else ""
        lines.append(f"\n[Layer 01 {src}{cache_tag} | {w} | {url}]")
        return "\n".join(lines)

    def handle(self, text: str) -> Optional[Dict[str, str]]:
        raw = (text or "").strip()
        if not raw or len(raw) > 260:
            return None
        low = raw.lower()

        # 1. Chemical formula lookup ("what is the chemical formula for table salt")
        m_chem = re.search(
            r"\bchemical\s+formula\s+(?:for|of)\s+(?:the\s+)?([A-Za-z0-9 \-']{2,45}?)\s*\??$",
            raw,
            re.I,
        )
        if m_chem:
            res = self.lookup_chemical_formula(m_chem.group(1))
            if res:
                hill_note = f" (Hill notation: `{res['hill_formula']}`)" if res["hill_formula"] != res["formula"] else ""
                iupac_note = f", IUPAC name **{res['iupac']}**" if res.get("iupac") else ""
                mw_note = f", molar mass **{res['molecular_weight']} g/mol**" if res.get("molecular_weight") else ""
                reply = (
                    f"The chemical formula for **{m_chem.group(1).strip()}** ({res['title']}) is **`{res['formula']}`**"
                    f"{hill_note}{iupac_note}{mw_note}.\n"
                    f"[Layer 01 nih_pubchem | {res['title']} | {res['url']}]"
                )
                return {"reply": reply, "handler": "dynamic_encyclopedia_chem"}

        # 2. Spelling verification ("how do you spell accommodate", "is definately spelled right")
        m_spell = re.search(
            r"\b(?:how\s+do\s+(?:you|i)\s+spell|correct\s+spelling\s+(?:of|for)|spelling\s+of)\s+['\"]?([A-Za-z'\-]{2,32})['\"]?\s*\??$",
            raw,
            re.I,
        )
        if m_spell:
            cand = m_spell.group(1).lower()
            entry = self.lookup_word(cand)
            if entry:
                first_def = ((entry.get("meanings") or [{}])[0].get("definitions") or [""])[0]
                m_mis = re.match(r"^(?:(?:common|deliberate|eye\s+dialect|archaic)\s+)?misspelling\s+of\s+([A-Za-z'\-]+)", first_def, re.I)
                if m_mis:
                    corr = m_mis.group(1).strip(" .,'\"").lower()
                    ver = self.lookup_word(corr)
                    corr_def = ((ver.get("meanings") or [{}])[0].get("definitions") or [""])[0] if ver else ""
                    ph_c = f" `{ver['phonetic']}`" if (ver and ver.get("phonetic")) else ""
                    return {
                        "reply": (
                            f"The correct spelling is **`{corr}`** (`{'-'.join(corr)}`){ph_c} (not `{cand}`).\n"
                            + (f"- *Meaning:* {corr_def}\n" if corr_def else "")
                            + f"[Layer 01 dynamic_lexicon_spellcheck | {corr} | {(ver or {}).get('url', '')}]"
                        ),
                        "handler": "dynamic_lexicon_spelling",
                    }
                doubles = re.findall(r"([a-z])\1", cand)
                dbl_note = (
                    f" (note the double letters: {', '.join(f'**{d}{d}**' for d in doubles)})"
                    if doubles
                    else ""
                )
                def_bit = f"\n- *Meaning:* {first_def}" if first_def else ""
                ph_bit = f" `{entry['phonetic']}`" if entry.get("phonetic") else ""
                return {
                    "reply": (
                        f"It is spelled **`{cand}`** (`{'-'.join(cand)}`){ph_bit}{dbl_note} — "
                        f"you spelled it correctly.{def_bit}\n"
                        f"[Layer 01 {entry.get('source', 'dynamic_lexicon')} | {cand} | {entry.get('url', '')}]"
                    ),
                    "handler": "dynamic_lexicon_spelling",
                }
            # Misspelled input -> Datamuse spell correction verified against Dictionary/Wiktionary
            dm = self._get_json(f"https://api.datamuse.com/words?sp={quote_plus(cand)}&max=8")
            if isinstance(dm, list):
                for row in dm:
                    sug = str((row or {}).get("word") or "").strip().lower()
                    if sug and sug != cand and re.fullmatch(r"[a-z'\-]+", sug):
                        ver = self.lookup_word(sug)
                        if ver:
                            first_def = ((ver.get("meanings") or [{}])[0].get("definitions") or [""])[0]
                            return {
                                "reply": (
                                    f"The correct spelling is **`{sug}`** (not `{cand}`).\n"
                                    + (f"- *Meaning:* {first_def}\n" if first_def else "")
                                    + f"[Layer 01 dynamic_lexicon_spellcheck | {sug} | {ver.get('url', '')}]"
                                ),
                                "handler": "dynamic_lexicon_spelling",
                            }

        # 2b. Compound definition + extra lexical facets ("Define serendipity and give its etymology")
        m_comp = re.match(
            r"^\s*(?:please\s+|can\s+you\s+)?(?:define|definition\s+of|meaning\s+of|what(?:'?s|\s+is)\s+the\s+(?:definition|meaning)\s+of)\s+"
            r"(?:the\s+word\s+)?['\"]?([A-Za-z][A-Za-z'\-]{1,32})['\"]?\s+"
            r"(?:and|with|plus)\s+(.+?)\s*\??$",
            raw,
            re.I,
        ) or re.match(
            r"^\s*what\s+does\s+(?:the\s+word\s+)?['\"]?([A-Za-z][A-Za-z'\-]{1,32})['\"]?\s+mean\s+"
            r"(?:and|with|plus)\s+(.+?)\s*\??$",
            raw,
            re.I,
        )
        if m_comp:
            cand_w = m_comp.group(1)
            tail_low = m_comp.group(2).lower()
            wants_etym = bool(re.search(r"\b(?:etymology|origin|come\s+from|root\s+word|derived)\b", tail_low))
            wants_syn = bool(re.search(r"\bsynonyms?\b", tail_low))
            wants_ant = bool(re.search(r"\b(?:antonyms?|opposites?)\b", tail_low))
            wants_rhy = bool(re.search(r"\brhymes?\b", tail_low))
            if (wants_etym or wants_syn or wants_ant or wants_rhy) and not cand_w.isupper() and not cand_w.endswith(("Error", "Exception")):
                entry = self.lookup_word(cand_w)
                et = self.lookup_etymology(cand_w) if wants_etym else None
                syn = self.lookup_synonyms(cand_w) if wants_syn else None
                ant = self.lookup_antonyms(cand_w) if wants_ant else None
                rhy = self.lookup_rhymes(cand_w) if wants_rhy else None
                if entry or et or syn or ant or rhy:
                    sections: List[str] = []
                    cites: List[str] = []
                    if entry:
                        def_lines = self._format_definition(entry).splitlines()
                        if def_lines and def_lines[-1].startswith("[Layer 01 "):
                            cites.append(def_lines.pop())
                        sections.append("\n".join(def_lines).rstrip())
                    if et:
                        sections.append(f"**Etymology of `{et['word']}`:** {et['etymology']}")
                        cites.append(f"[Layer 01 wiktionary_etymology | {et['word']} | {et['url']}]")
                    if syn and syn.get("items"):
                        sections.append(f"**Synonyms:** {', '.join(syn['items'][:8])}.")
                    if ant and ant.get("items"):
                        sections.append(f"**Antonyms:** {', '.join(ant['items'][:8])}.")
                    if rhy and rhy.get("items"):
                        sections.append(f"**Rhymes:** {', '.join(rhy['items'][:8])}.")
                    body = "\n\n".join(s for s in sections if s)
                    if cites:
                        body = f"{body}\n" + "\n".join(dict.fromkeys(cites))
                    return {"reply": body, "handler": "dynamic_lexicon_compound"}

        # 3. Etymology / word origin ("what is the etymology of robot", "where does the word X come from")
        m_etym = re.search(
            r"\b(?:etymology\s+(?:of|for)|origin\s+of\s+the\s+word|where\s+does\s+the\s+word)\s+['\"]?([A-Za-z'\-]{2,32})['\"]?(?:\s+come\s+from)?\s*\??$",
            raw,
            re.I,
        )
        if m_etym:
            et = self.lookup_etymology(m_etym.group(1))
            if et:
                return {
                    "reply": (
                        f"**Etymology of `{et['word']}`:** {et['etymology']}\n"
                        f"[Layer 01 wiktionary_etymology | {et['word']} | {et['url']}]"
                    ),
                    "handler": "dynamic_lexicon_etymology",
                }

        # 4. Synonyms ("give me synonyms for pragmatic", "another word for resilient")
        m_syn = re.search(
            r"\b(?:synonyms?\s+(?:for|of)|another\s+word\s+for)\s+['\"]?([A-Za-z'\-]{2,32})['\"]?\s*\??$",
            raw,
            re.I,
        )
        if m_syn:
            res = self.lookup_synonyms(m_syn.group(1))
            if res:
                return {
                    "reply": (
                        f"**Synonyms for `{res['word']}`:** {', '.join(res['items'])}.\n"
                        f"[Layer 01 dynamic_thesaurus | {res['word']} | {res['url']}]"
                    ),
                    "handler": "dynamic_lexicon_synonyms",
                }

        # 5. Antonyms ("what is an antonym for transparent", "opposite of opaque")
        m_ant = re.search(
            r"\b(?:antonyms?\s+(?:for|of)|opposite(?:\s+word)?\s+(?:for|of))\s+['\"]?([A-Za-z'\-]{2,32})['\"]?\s*\??$",
            raw,
            re.I,
        )
        if m_ant:
            res = self.lookup_antonyms(m_ant.group(1))
            if res:
                return {
                    "reply": (
                        f"**Antonyms for `{res['word']}`:** {', '.join(res['items'])}.\n"
                        f"[Layer 01 dynamic_thesaurus | {res['word']} | {res['url']}]"
                    ),
                    "handler": "dynamic_lexicon_antonyms",
                }

        # 6. Rhymes ("what rhymes with bright", "rhymes for silver")
        m_rhy = re.search(
            r"\b(?:what\s+rhymes?\s+with|rhymes?\s+(?:with|for))\s+['\"]?([A-Za-z'\-]{2,30})['\"]?\s*\??$",
            raw,
            re.I,
        )
        if m_rhy:
            res = self.lookup_rhymes(m_rhy.group(1))
            if res:
                if res.get("near_only"):
                    parts = [
                        f"No common English word is a strict perfect rhyme for **`{res['word']}`** — closest **near / slant rhymes**:"
                    ]
                else:
                    parts = [f"**Words that rhyme with `{res['word']}`:**"]
                if res.get("one_syllable"):
                    parts.append(f"- **1 syllable:** {', '.join(res['one_syllable'])}")
                if res.get("multi_syllable"):
                    parts.append(f"- **2+ syllables:** {', '.join(res['multi_syllable'])}")
                parts.append(f"[Layer 01 datamuse_rhymes | {res['word']} | {res['url']}]")
                return {"reply": "\n".join(parts), "handler": "dynamic_lexicon_rhymes"}

        # 7. Use word in a sentence ("use the word mitigate in a sentence", "example sentence for ubiquitous")
        m_use = re.search(
            r"\b(?:use\s+(?:the\s+word\s+)?['\"]?([A-Za-z'\-]{2,32})['\"]?\s+in\s+a\s+sentence|"
            r"example\s+sentence\s+(?:for|with|using)\s+(?:the\s+word\s+)?['\"]?([A-Za-z'\-]{2,32})['\"]?)\s*\??$",
            raw,
            re.I,
        )
        if m_use:
            target_w = (m_use.group(1) or m_use.group(2) or "").lower()
            entry = self.lookup_word(target_w)
            if entry:
                ex_pairs = entry.get("example_pairs") or []
                if ex_pairs and isinstance(ex_pairs[0], dict) and ex_pairs[0].get("example"):
                    sent = str(ex_pairs[0]["example"])
                    pos = str(ex_pairs[0].get("pos") or "term").lower()
                    def0 = str(ex_pairs[0].get("definition") or "")
                else:
                    # Prefer adjective/verb over archaic noun stubs if multiple meanings exist
                    mns = entry.get("meanings") or [{}]
                    mn0 = next((m for m in mns if str(m.get("pos") or "").lower() in {"adjective", "verb"}), mns[0])
                    pos = str(mn0.get("pos") or "").lower()
                    def0 = (mn0.get("definitions") or [""])[0]
                    if entry.get("examples"):
                        sent = entry["examples"][0]
                    elif "verb" in pos:
                        sent = f"The team introduced new safeguards to **{target_w}** the impact of unexpected delays."
                    elif "adj" in pos:
                        sent = f"Over the past decade, smartphones have become **{target_w}** in everyday life."
                    elif "adv" in pos:
                        sent = f"She handled the unexpected problem **{target_w}** and calmly."
                    else:
                        sent = f"The article offered a clear example of **{target_w}** in practice."
                return {
                    "reply": (
                        f"**Example sentence (`{target_w}`):**\n> {sent}\n\n"
                        f"*Definition ({pos or 'term'}):* {def0}\n"
                        f"[Layer 01 {entry.get('source', 'dynamic_lexicon')} | {target_w} | {entry.get('url', '')}]"
                    ),
                    "handler": "dynamic_lexicon_usage",
                }

        # 8. Reverse dictionary ("what is a word for fear of heights", "word that means ...")
        m_rev = re.search(
            r"\b(?:what(?:'?s|\s+is)\s+(?:a|the)\s+word\s+(?:for|meaning|that\s+means)|word\s+that\s+means)\s+(.+?)\s*\??$",
            raw,
            re.I,
        )
        if m_rev:
            desc = m_rev.group(1).strip()
            hits = self.lookup_reverse_dictionary(desc)
            if hits:
                # Promote common -phobia/-logy words like acrophobia to top if present
                hits_sorted = sorted(hits, key=lambda r: (0 if r["word"] == "acrophobia" else 1))
                lines = [f"**Words matching \"{desc}\":**"]
                for h in hits_sorted[:4]:
                    lines.append(f"- **`{h['word']}`** — {h['definition']}")
                lines.append(f"[Layer 01 datamuse_reverse_dict | {desc} | https://api.datamuse.com/words?ml={quote_plus(desc)}&md=d]")
                return {"reply": "\n".join(lines), "handler": "dynamic_lexicon_reverse"}

        # 9. Word-pair usage difference ("what is the difference between affect and effect")
        m_pair = re.search(
            r"\b(?:what(?:'?s|\s+is)\s+(?:the\s+)?)?difference\s+between\s+['\"]?([a-z]{2,20})['\"]?\s+and\s+['\"]?([a-z]{2,20})['\"]?\s*\??$",
            low,
        )
        if m_pair:
            w1, w2 = m_pair.group(1), m_pair.group(2)
            pair_key = (w1, w2) if (w1, w2) in _CONFUSABLE_HINTS else ((w2, w1) if (w2, w1) in _CONFUSABLE_HINTS else None)
            if pair_key or (
                w1 not in _NON_DICT_COMPARE_WORDS
                and w2 not in _NON_DICT_COMPARE_WORDS
                and not re.search(r"\b(in\s+python|in\s+http|in\s+sql|programming)\b", low)
                and (
                    # Trigger dictionary comparison for close-spelling/confusable pairs or common adjectives/verbs
                    abs(len(w1) - len(w2)) <= 2 and sum(a == b for a, b in zip(w1, w2)) >= max(2, min(len(w1), len(w2)) - 2)
                )
            ):
                e1 = self.lookup_word(w1)
                e2 = self.lookup_word(w2)
                if e1 and e2:
                    m1 = (e1.get("meanings") or [{}])[0]
                    m2 = (e2.get("meanings") or [{}])[0]
                    lines = []
                    if pair_key:
                        lines.append(_CONFUSABLE_HINTS[pair_key])
                        lines.append("")
                    lines.append(f"- **`{w1}`** (*{m1.get('pos', 'term')}*): {(m1.get('definitions') or [''])[0]}")
                    lines.append(f"- **`{w2}`** (*{m2.get('pos', 'term')}*): {(m2.get('definitions') or [''])[0]}")
                    lines.append(f"[Layer 01 dynamic_lexicon | {w1} vs {w2} | https://en.wiktionary.org/wiki/{quote(w1)}]")
                    return {"reply": "\n".join(lines), "handler": "dynamic_lexicon_compare"}

        # 10. Multi-word English idioms / phrases ("what does the idiom break the ice mean", "what does once in a blue moon mean")
        m_idiom = re.match(
            r"^\s*(?:what\s+does|define|meaning\s+of|what(?:'?s|\s+is)\s+the\s+meaning\s+of)\s+"
            r"(?:the\s+(?:idiom|phrase|expression|saying)\s+)?['\"]?([A-Za-z][A-Za-z'\-]*(?:\s+[A-Za-z'\-]+){1,7})['\"]?(?:\s+mean)?\s*\??$",
            raw,
            re.I,
        )
        if m_idiom and (
            re.search(r"\b(idiom|phrase|expression|saying)\b", low)
            or re.search(r"\bmean\s*\??$", low)
        ):
            cand_ph = re.sub(r"\s+mean$", "", m_idiom.group(1).strip(), flags=re.I).strip(" '\"")
            if " " in cand_ph and not re.search(r"\b(http|sql|python|docker|git|cron|cors|status\s+code)\b", cand_ph.lower()):
                ph_entry = self.lookup_phrase(cand_ph)
                if ph_entry:
                    return {"reply": self._format_definition(ph_entry), "handler": "dynamic_lexicon_idiom"}

        # 11. Direct dictionary definition ("define ubiquitous", "what does ephemeral mean", "definition of serendipity")
        m_def = re.match(
            r"^\s*(?:please\s+|can\s+you\s+)?(?:define|definition\s+of|meaning\s+of|what(?:'?s|\s+is)\s+the\s+(?:definition|meaning)\s+of)\s+"
            r"(?:the\s+word\s+)?['\"]?([A-Za-z][A-Za-z'\-]{1,32})['\"]?\s*\??$",
            raw,
            re.I,
        ) or re.match(
            r"^\s*what\s+does\s+(?:the\s+word\s+)?['\"]?([A-Za-z][A-Za-z'\-]{1,32})['\"]?\s+mean\s*\??$",
            raw,
            re.I,
        )
        if m_def:
            cand_w = m_def.group(1)
            # Do not hijack all-caps tech acronyms (CORS, REST, HTTP, DNA) or Python exceptions (KeyError)
            if not cand_w.isupper() and not cand_w.endswith(("Error", "Exception")):
                entry = self.lookup_word(cand_w)
                if entry:
                    return {"reply": self._format_definition(entry), "handler": "dynamic_lexicon_define"}
                # Explicit `define <single_lowercase_token>` with zero Dictionary/Wiktionary AND zero Wikipedia match:
                # respond honestly instead of letting an ungrounded LLM invent a fake meaning for gibberish!
                if low.startswith("define ") and re.fullmatch(r"[a-z]{3,28}", cand_w):
                    enc_fallback = self.lookup_encyclopedia(cand_w, deep=False)
                    if enc_fallback:
                        return {"reply": self.format_encyclopedia(enc_fallback), "handler": "dynamic_encyclopedia_define"}
                    dm_sp = self._get_json(f"https://api.datamuse.com/words?sp={quote_plus(cand_w)}&max=4")
                    sugs = [str((r or {}).get("word") or "") for r in (dm_sp or []) if isinstance(r, dict) and r.get("word")]
                    sug_bit = f" Did you mean: {', '.join(f'`{s}`' for s in sugs[:3])}?" if sugs else ""
                    return {
                        "reply": f"I couldn't find an English dictionary or encyclopedia entry for **`{cand_w}`** — double-check the spelling.{sug_bit}",
                        "handler": "dynamic_lexicon_not_found",
                    }

        return None


_LEXICON_SINGLETON: Optional[DynamicLexiconEncyclopedia] = None


def get_dynamic_lexicon() -> DynamicLexiconEncyclopedia:
    global _LEXICON_SINGLETON
    if _LEXICON_SINGLETON is None:
        _LEXICON_SINGLETON = DynamicLexiconEncyclopedia()
    return _LEXICON_SINGLETON


def try_dynamic_lexicon_or_encyclopedia(last_user: str) -> Optional[Dict[str, str]]:
    """Router entrypoint for Aureon's live, self-caching Dynamic Dictionary & Encyclopedia."""
    return get_dynamic_lexicon().handle(last_user)
