"""Extended Zero-Key Layer 01 Open-Domain Collectors for Aureon-OS.

Implements 17 verified zero-key open-source REST/Atom collectors spanning:
  - Cybersecurity & Threat Intelligence (NIST NVD CVE 2.0, CISA KEV)
  - Software Packages & Open-Source Code (PyPI, npm, GitHub Public Search, Hacker News)
  - Law, Legislation & Regulation (U.S. Federal Register, UK National Archives Legislation)
  - Chemistry & Clinical Pharmacology (NIH PubChem PUG-REST, U.S. FDA OpenFDA)
  - Geography & Sovereign Profiles (OpenStreetMap Nominatim, World Bank Countries)
  - Orbital Spaceflight & Near-Earth Asteroids (WhereTheISS, NASA/JPL SBDB CAD)
  - Linguistics, Primary Historical Texts & Fine Arts (Free Dictionary, Wikisource,
    Art Institute of Chicago, TVMaze)
  - Foreign Exchange, National Power Grid & Live Global Sports (Frankfurter ECB FX,
    UK National Grid ESO Carbon/Generation Mix, ESPN Public Scoreboards)

Every outbound HTTP request routes through `aureon_fusion.api_communion` (`get_json` /
`get_text`) preserving shared host rate-limiting, ETag caching, circuit breakers, and
fail-closed Layer 01 provenance (`stale=False`, `orders=0`, `observation_only=True`).
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from typing import Any, Optional
from urllib.parse import quote, quote_plus

from aureon_fusion.api_communion import (
    DEFAULT_TIMEOUT,
    _OPEN_WEB_WIKI_HEADERS,
    _utc_now_iso,
    get_json,
    get_text,
)

_OSM_HEADERS = {
    "User-Agent": "AureonOS-UniversalOpenSourceHub/2.2 (+https://github.com/RA-CONSULTING/Aureon-OS; observation-only)",
    "Accept": "application/json",
}


def _strip_html(raw: str) -> str:
    txt = re.sub(r"<[^>]+>", " ", raw or "")
    txt = re.sub(r"&nbsp;|&amp;|&quot;|&#39;|&lt;|&gt;", " ", txt)
    return re.sub(r"\s+", " ", txt).strip()


def _make_record(
    *,
    source: str,
    query: str,
    pinned_url: str,
    title: str,
    snippet: str,
    observed_at: str,
    retrieved_at: Optional[str] = None,
) -> dict[str, Any]:
    return {
        "layer": "Layer 01",
        "truth_status": "source_linked",
        "source": source,
        "query": query,
        "pinned_url": pinned_url,
        "title": title,
        "snippet": snippet,
        "observedAt": observed_at or _utc_now_iso(),
        "retrievedAt": retrieved_at or _utc_now_iso(),
        "stale": False,
        "orders": 0,
        "observation_only": True,
    }


def fetch_nvd_cve_layer01(
    query: str,
    *,
    max_results: int = 2,
    ttl_s: float = 900.0,
    timeout: float = DEFAULT_TIMEOUT,
) -> list[dict[str, Any]]:
    """Fetch vulnerability records & CVSS scores from NIST NVD CVE 2.0 (zero-key Layer 01)."""
    cve_match = re.search(r"\b(CVE-\d{4}-\d{4,7})\b", query or "", re.I)
    if cve_match:
        cve_id = cve_match.group(1).upper()
        url = f"https://services.nvd.nist.gov/rest/json/cves/2.0?cveId={quote_plus(cve_id)}"
    else:
        topic = re.sub(
            r"(?i)\b(lookup|check|find|nist|nvd|cve|database|cisa|known|exploited|vulnerabilit(?:y|ies)|and|in|the|for|about|on)\b",
            " ",
            query or "",
        )
        topic = re.sub(r"[^A-Za-z0-9\s._-]", " ", topic)
        topic = re.sub(r"\s+", " ", topic).strip() or "log4j"
        url = f"https://services.nvd.nist.gov/rest/json/cves/2.0?keywordSearch={quote_plus(topic[:60])}&resultsPerPage={max(1, int(max_results))}"

    observed_at = _utc_now_iso()
    data = get_json(url, ttl_s=ttl_s, timeout=max(timeout, 12.0), min_host_interval=0.8)
    retrieved_at = _utc_now_iso()
    if not isinstance(data, dict) or data.get("stale"):
        return []
    vulns = data.get("vulnerabilities") or []
    if not isinstance(vulns, list) or not vulns:
        return []

    records: list[dict[str, Any]] = []
    for item in vulns[: max(1, int(max_results))]:
        cve = (item or {}).get("cve") if isinstance(item, dict) else None
        if not isinstance(cve, dict):
            continue
        cid = str(cve.get("id") or "").strip()
        if not cid:
            continue
        pub = str(cve.get("published") or observed_at)
        if "T" in pub and not pub.endswith("Z"):
            pub = pub[:19] + "Z"
        descs = cve.get("descriptions") or []
        en_desc = next(
            (str(d.get("value") or "") for d in descs if isinstance(d, dict) and d.get("lang") == "en" and d.get("value")),
            "",
        )
        metrics = cve.get("metrics") or {}
        cvss_str = "CVSS unrated"
        for mkey in ("cvssMetricV31", "cvssMetricV30", "cvssMetricV2"):
            mlist = metrics.get(mkey)
            if isinstance(mlist, list) and mlist and isinstance(mlist[0], dict):
                cdata = mlist[0].get("cvssData") or {}
                score = cdata.get("baseScore")
                sev = cdata.get("baseSeverity") or mlist[0].get("baseSeverity") or ""
                if score is not None:
                    cvss_str = f"CVSS {score} ({sev})".strip()
                    break
        snippet = f"NIST NVD {cid} ({cvss_str}, published {pub}): {en_desc[:620]}".strip()
        records.append(
            _make_record(
                source="nist_nvd_cve_v2",
                query=query,
                pinned_url=f"https://nvd.nist.gov/vuln/detail/{cid}",
                title=f"NVD {cid} ({cvss_str})",
                snippet=snippet,
                observed_at=pub,
                retrieved_at=retrieved_at,
            )
        )
    return records


def fetch_cisa_kev_layer01(
    query: str,
    *,
    max_results: int = 1,
    ttl_s: float = 1800.0,
    timeout: float = DEFAULT_TIMEOUT,
) -> list[dict[str, Any]]:
    """Fetch CISA Known Exploited Vulnerabilities (KEV) matches (zero-key Layer 01)."""
    url = "https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json"
    observed_at = _utc_now_iso()
    data = get_json(url, ttl_s=ttl_s, timeout=max(timeout, 12.0), min_host_interval=0.5)
    retrieved_at = _utc_now_iso()
    if not isinstance(data, dict) or data.get("stale"):
        return []
    vulns = data.get("vulnerabilities") or []
    if not isinstance(vulns, list) or not vulns:
        return []

    cve_match = re.search(r"\b(CVE-\d{4}-\d{4,7})\b", query or "", re.I)
    low = (query or "").lower()
    matched: list[dict[str, Any]] = []
    if cve_match:
        target_cve = cve_match.group(1).upper()
        matched = [v for v in vulns if isinstance(v, dict) and str(v.get("cveID") or "").upper() == target_cve]
    if not matched:
        q_toks = [
            w for w in re.findall(r"[a-z0-9]{4,}", low)
            if w not in {"cisa", "known", "exploited", "vulnerabilities", "vulnerability", "check", "lookup", "nist", "database"}
        ]
        if q_toks:
            for v in vulns:
                if not isinstance(v, dict):
                    continue
                blob = f"{v.get('cveID','')} {v.get('vendorProject','')} {v.get('product','')} {v.get('vulnerabilityName','')} {v.get('shortDescription','')}".lower()
                if any(t in blob for t in q_toks):
                    matched.append(v)
                    if len(matched) >= 4:
                        break
    if not matched:
        matched = sorted(
            (v for v in vulns if isinstance(v, dict)),
            key=lambda v: str(v.get("dateAdded") or ""),
            reverse=True,
        )[:3]

    cat_ver = str(data.get("catalogVersion") or observed_at)
    total_kev = int(data.get("count") or len(vulns))
    bits = []
    lead_date = observed_at
    for idx, v in enumerate(matched[:3]):
        cid = str(v.get("cveID") or "")
        vendor = str(v.get("vendorProject") or "")
        prod = str(v.get("product") or "")
        vname = str(v.get("vulnerabilityName") or "")
        dadd = str(v.get("dateAdded") or "")
        due = str(v.get("dueDate") or "")
        req = str(v.get("requiredAction") or "")[:180]
        if idx == 0 and len(dadd) == 10:
            lead_date = f"{dadd}T00:00:00Z"
        bits.append(f"{cid} ({vendor} {prod} — {vname}, added {dadd}, due {due}): {req}")

    return [
        _make_record(
            source="cisa_kev_catalog",
            query=query,
            pinned_url="https://www.cisa.gov/known-exploited-vulnerabilities-catalog",
            title=f"CISA KEV Catalog ({total_kev} exploited CVEs, v{cat_ver})",
            snippet=f"CISA Known Exploited Vulnerabilities match ({total_kev} total catalog entries): {'; '.join(bits)}.",
            observed_at=lead_date,
            retrieved_at=retrieved_at,
        )
    ][: max(1, int(max_results))]


def fetch_software_packages_layer01(
    query: str,
    *,
    max_results: int = 2,
    ttl_s: float = 900.0,
    timeout: float = DEFAULT_TIMEOUT,
) -> list[dict[str, Any]]:
    """Fetch open-source package & repository metadata from PyPI, npm, and GitHub (zero-key Layer 01)."""
    low = (query or "").lower()
    records: list[dict[str, Any]] = []
    observed_at = _utc_now_iso()

    # 1. PyPI package lookup
    wants_pypi = any(k in low for k in ("pypi", "python package", "pip ", "fastapi", "pydantic", "numpy", "scipy", "torch", "sympy"))
    if wants_pypi and len(records) < max_results:
        pkg = ""
        m_pkg = re.search(
            r"(?i)\b(?:latest|check|version\s+of|package|pypi)\s+([a-z0-9][a-z0-9._-]{1,30})\b",
            query or "",
        )
        known_pkgs = ("fastapi", "pydantic", "numpy", "scipy", "sympy", "torch", "transformers", "requests", "pytest", "uvicorn", "flask", "django")
        for kp in known_pkgs:
            if kp in low:
                pkg = kp
                break
        if not pkg and m_pkg:
            cand = m_pkg.group(1).lower()
            if cand not in {"package", "release", "python", "version", "pypi", "library"}:
                pkg = cand
        if pkg:
            purl = f"https://pypi.org/pypi/{quote_plus(pkg)}/json"
            pdoc = get_json(purl, ttl_s=ttl_s, timeout=timeout, min_host_interval=0.35)
            retrieved_at = _utc_now_iso()
            if isinstance(pdoc, dict) and not pdoc.get("stale") and isinstance(pdoc.get("info"), dict):
                info = pdoc["info"]
                name = str(info.get("name") or pkg)
                ver = str(info.get("version") or "unknown")
                summary = str(info.get("summary") or "")[:280]
                req_py = str(info.get("requires_python") or "any")
                lic = str(info.get("license") or info.get("license_expression") or "open-source")[:80]
                records.append(
                    _make_record(
                        source="pypi_registry_json",
                        query=query,
                        pinned_url=f"https://pypi.org/project/{quote_plus(name)}/",
                        title=f"PyPI Package: {name} v{ver}",
                        snippet=(
                            f"PyPI latest release for {name} is version {ver} (requires Python {req_py}, license: {lic}). "
                            f"Summary: {summary}."
                        ),
                        observed_at=observed_at,
                        retrieved_at=retrieved_at,
                    )
                )

    # 2. npm registry lookup
    if any(k in low for k in ("npm", "javascript package", "typescript package", "vite", "react", "next.js")) and len(records) < max_results:
        ntopic = re.sub(
            r"(?i)\b(check|find|latest|npm|package|registry|javascript|typescript|version|release|on|for|the)\b",
            " ",
            query or "",
        )
        ntopic = re.sub(r"[^A-Za-z0-9@/_ -]", " ", ntopic).strip() or "vite"
        nurl = f"https://registry.npmjs.org/-/v1/search?text={quote_plus(ntopic[:50])}&size=1"
        ndoc = get_json(nurl, ttl_s=ttl_s, timeout=timeout, min_host_interval=0.35)
        retrieved_at = _utc_now_iso()
        if isinstance(ndoc, dict) and not ndoc.get("stale"):
            objs = ndoc.get("objects") or []
            if isinstance(objs, list) and objs and isinstance(objs[0], dict):
                pkg_obj = objs[0].get("package") or {}
                nname = str(pkg_obj.get("name") or ntopic)
                nver = str(pkg_obj.get("version") or "unknown")
                ndesc = str(pkg_obj.get("description") or "")[:280]
                ndate = str(pkg_obj.get("date") or observed_at)
                nlink = str(((pkg_obj.get("links") or {}).get("npm")) or f"https://www.npmjs.com/package/{nname}")
                records.append(
                    _make_record(
                        source="npm_registry_search",
                        query=query,
                        pinned_url=nlink,
                        title=f"npm Package: {nname} v{nver}",
                        snippet=f"npm registry package {nname} v{nver} (published {ndate}): {ndesc}.",
                        observed_at=ndate,
                        retrieved_at=retrieved_at,
                    )
                )

    # 3. GitHub Public Repositories search
    if (any(k in low for k in ("github", "repositor", "open-source repo", "open source repo")) or not records) and len(records) < max_results:
        gtopic = re.sub(
            r"(?i)\b(check|find|search|top|latest|github|repositor(?:y|ies)|open[- ]source|pypi|package|release|fastapi|npm|on|and|the|for)\b",
            " ",
            query or "",
        )
        gtopic = re.sub(r"[^A-Za-z0-9\s:+-]", " ", gtopic)
        gtopic = re.sub(r"\s+", " ", gtopic).strip() or "quantum computing python"
        gurl = f"https://api.github.com/search/repositories?q={quote_plus(gtopic[:70])}&sort=stars&per_page=2"
        gdoc = get_json(
            gurl,
            ttl_s=min(ttl_s, 600.0),
            timeout=timeout,
            headers={"Accept": "application/vnd.github+json", "User-Agent": _OSM_HEADERS["User-Agent"]},
            min_host_interval=0.6,
        )
        retrieved_at = _utc_now_iso()
        if isinstance(gdoc, dict) and not gdoc.get("stale"):
            items = gdoc.get("items") or []
            if isinstance(items, list) and items:
                repo_bits = []
                lead_url = "https://github.com"
                lead_upd = observed_at
                for idx, it in enumerate(items[:2]):
                    if not isinstance(it, dict):
                        continue
                    fname = str(it.get("full_name") or "")
                    stars = int(it.get("stargazers_count") or 0)
                    lang = str(it.get("language") or "multi")
                    desc = str(it.get("description") or "")[:160]
                    hurl = str(it.get("html_url") or "")
                    upd = str(it.get("updated_at") or observed_at)
                    if idx == 0:
                        lead_url = hurl or lead_url
                        lead_upd = upd
                    repo_bits.append(f"{fname} ({stars:,} stars, {lang}): {desc}")
                if repo_bits:
                    records.append(
                        _make_record(
                            source="github_public_search",
                            query=query,
                            pinned_url=lead_url,
                            title=f"GitHub Top Repositories: {gtopic[:45]}",
                            snippet=f"GitHub public repository search for '{gtopic}': {'; '.join(repo_bits)}.",
                            observed_at=lead_upd,
                            retrieved_at=retrieved_at,
                        )
                    )
    return records[: max(1, int(max_results))]


def fetch_hackernews_layer01(
    query: str,
    *,
    max_results: int = 2,
    ttl_s: float = 180.0,
    timeout: float = DEFAULT_TIMEOUT,
) -> list[dict[str, Any]]:
    """Fetch live software/engineering stories via Hacker News Algolia API (zero-key Layer 01)."""
    topic = re.sub(
        r"(?i)\b(what|are|the|latest|recent|hacker\s+news|stories|story|posts?|about|on|for|check|find)\b",
        " ",
        query or "",
    )
    topic = re.sub(r"[^A-Za-z0-9\s._-]", " ", topic)
    topic = re.sub(r"\s+", " ", topic).strip() or "rust"
    url = f"https://hn.algolia.com/api/v1/search_by_date?query={quote_plus(topic[:60])}&tags=story&hitsPerPage=4"
    observed_at = _utc_now_iso()
    data = get_json(url, ttl_s=ttl_s, timeout=timeout, min_host_interval=0.4)
    retrieved_at = _utc_now_iso()
    if not isinstance(data, dict) or data.get("stale"):
        return []
    hits = data.get("hits") or []
    if not isinstance(hits, list) or not hits:
        return []

    bits = []
    lead_url = "https://news.ycombinator.com/"
    lead_obs = observed_at
    for idx, h in enumerate(hits[:4]):
        if not isinstance(h, dict):
            continue
        htitle = str(h.get("title") or "").strip()
        if not htitle:
            continue
        author = str(h.get("author") or "user")
        pts = int(h.get("points") or 0)
        created = str(h.get("created_at") or observed_at)
        oid = str(h.get("objectID") or "")
        hurl = str(h.get("url") or (f"https://news.ycombinator.com/item?id={oid}" if oid else lead_url))
        if idx == 0:
            lead_url = hurl
            lead_obs = created
        bits.append(f"[{created} | {pts} pts by {author}] {htitle}")
    if not bits:
        return []
    return [
        _make_record(
            source="hackernews_algolia_live",
            query=query,
            pinned_url=lead_url,
            title=f"Hacker News Live Engineering Stories: {topic[:45]}",
            snippet=f"Latest Hacker News engineering stories for '{topic}': {'; '.join(bits)}.",
            observed_at=lead_obs,
            retrieved_at=retrieved_at,
        )
    ][: max(1, int(max_results))]


def fetch_law_policy_layer01(
    query: str,
    *,
    max_results: int = 2,
    ttl_s: float = 1800.0,
    timeout: float = DEFAULT_TIMEOUT,
) -> list[dict[str, Any]]:
    """Fetch official U.S. Federal Register rules and UK Legislation Atom entries (zero-key Layer 01)."""
    low = (query or "").lower()
    records: list[dict[str, Any]] = []
    observed_at = _utc_now_iso()

    # 1. U.S. Federal Register
    fr_topic = re.sub(
        r"(?i)\b(find|search|recent|u\.?s\.?|federal\s+register|regulatory|documents?|rules?|notices?|and|uk|data\s+protection|legislation|act|parliament|on|about|for|the)\b",
        " ",
        query or "",
    )
    fr_topic = re.sub(r"[^A-Za-z0-9\s-]", " ", fr_topic)
    fr_topic = re.sub(r"\s+", " ", fr_topic).strip()
    if "artificial intelligence" in low:
        fr_topic = "artificial intelligence"
    elif not fr_topic:
        fr_topic = "artificial intelligence"

    if any(k in low for k in ("federal register", "u.s.", "us ", "executive order", "regulatory", "regulation", "agency")) or "uk " not in low:
        fr_url = f"https://www.federalregister.gov/api/v1/documents.json?conditions%5Bterm%5D={quote_plus(fr_topic[:60])}&per_page=2"
        fdoc = get_json(fr_url, ttl_s=ttl_s, timeout=timeout, min_host_interval=0.5)
        retrieved_at = _utc_now_iso()
        if isinstance(fdoc, dict) and not fdoc.get("stale"):
            res = fdoc.get("results") or []
            if isinstance(res, list) and res:
                bits = []
                lead_url = "https://www.federalregister.gov/"
                lead_pub = observed_at
                for idx, d in enumerate(res[:2]):
                    if not isinstance(d, dict):
                        continue
                    dtitle = str(d.get("title") or "").strip()
                    dtype = str(d.get("type") or "Document")
                    dnum = str(d.get("document_number") or "")
                    pub = str(d.get("publication_date") or "")
                    agencies = [str(a.get("name") or "") for a in (d.get("agencies") or [])[:2] if isinstance(a, dict) and a.get("name")]
                    abstract = str(d.get("abstract") or "")[:220]
                    hurl = str(d.get("html_url") or lead_url)
                    if idx == 0:
                        lead_url = hurl
                        if len(pub) == 10:
                            lead_pub = f"{pub}T00:00:00Z"
                    ag_str = f" ({', '.join(agencies)})" if agencies else ""
                    bits.append(f"[{dtype} {dnum}, {pub}{ag_str}] {dtitle}: {abstract}")
                if bits:
                    records.append(
                        _make_record(
                            source="us_federal_register_api",
                            query=query,
                            pinned_url=lead_url,
                            title=f"U.S. Federal Register: {fr_topic.title()}",
                            snippet=f"U.S. Federal Register documents matching '{fr_topic}': {'; '.join(bits)}.",
                            observed_at=lead_pub,
                            retrieved_at=retrieved_at,
                        )
                    )

    # 2. UK Legislation Open Data Atom Feed
    if any(k in low for k in ("uk ", "united kingdom", "legislation", "parliament", "data protection", "statutory instrument")) and len(records) < max_results:
        uk_topic = "Data Protection" if "data protection" in low else re.sub(
            r"(?i)\b(find|search|recent|uk|legislation|act|of|parliament|statutory|instrument|and|federal|register|on|about|the)\b",
            " ",
            query or "",
        ).strip() or "Data Protection"
        uk_url = f"https://www.legislation.gov.uk/all/data.feed?title={quote_plus(uk_topic[:50])}"
        xml_body = get_text(uk_url, ttl_s=ttl_s, timeout=timeout, min_host_interval=0.5)
        retrieved_at = _utc_now_iso()
        if isinstance(xml_body, str) and xml_body.strip():
            try:
                root = ET.fromstring(xml_body.strip())
                ns = {"atom": "http://www.w3.org/2005/Atom"}
                entries = root.findall("atom:entry", ns) or root.findall("entry")
                uk_bits = []
                lead_link = "https://www.legislation.gov.uk/"
                lead_upd = observed_at
                for idx, e in enumerate(entries[:3]):
                    etitle = " ".join((e.findtext("atom:title", default="", namespaces=ns) or e.findtext("title") or "").split())
                    eupd = " ".join((e.findtext("atom:updated", default="", namespaces=ns) or e.findtext("updated") or "").split())
                    esum = _strip_html(e.findtext("atom:summary", default="", namespaces=ns) or e.findtext("summary") or "")[:180]
                    link_el = e.find("atom:link[@rel='alternate']", ns) or e.find("atom:link", ns) or e.find("link")
                    elink = str(link_el.attrib.get("href") or "") if link_el is not None else ""
                    if not etitle:
                        continue
                    if idx == 0:
                        if elink.startswith(("http://", "https://")):
                            lead_link = elink
                        if eupd:
                            lead_upd = eupd
                    uk_bits.append(f"{etitle} (updated {eupd[:10]}): {esum}")
                if uk_bits:
                    records.append(
                        _make_record(
                            source="uk_legislation_atom",
                            query=query,
                            pinned_url=lead_link,
                            title=f"UK Legislation: {uk_topic}",
                            snippet=f"UK National Archives Legislation records for '{uk_topic}': {'; '.join(uk_bits)}.",
                            observed_at=lead_upd,
                            retrieved_at=retrieved_at,
                        )
                    )
            except Exception:
                pass
    return records[: max(1, int(max_results))]


def _extract_compound_or_drug_name(query: str) -> str:
    low = (query or "").lower()
    common = (
        "aspirin", "ibuprofen", "acetaminophen", "paracetamol", "caffeine", "glucose",
        "ethanol", "dopamine", "serotonin", "penicillin", "metformin", "atorvastatin",
        "amoxicillin", "lisinopril", "omeprazole", "melatonin", "nicotine", "methane",
        "benzene", "water", "ozone", "adenosine", "morphine", "insulin", "warfarin",
    )
    for c in common:
        if re.search(rf"\b{re.escape(c)}\b", low):
            return c
    stripped = re.sub(
        r"(?i)\b(according\s+to|nih|pubchem|openfda|fda|drug\s+label|what\s+is|what\s+are|the|molecular\s+formula|"
        r"molecular\s+weight|iupac\s+name|indications?|warnings?|contraindications?|dosage|chemistry|pharmacology|"
        r"pull\s+the\s+thread|across\s+domains|connect|its|pubmed|cardiovascular|literature|clinical|for|of|on|and|in)\b",
        " ",
        query or "",
    )
    stripped = re.sub(r"[^A-Za-z0-9\s-]", " ", stripped)
    toks = [t for t in stripped.split() if len(t) >= 4]
    return toks[0].lower() if toks else ""


def fetch_pubchem_layer01(
    query: str,
    *,
    ttl_s: float = 3600.0,
    timeout: float = DEFAULT_TIMEOUT,
) -> list[dict[str, Any]]:
    """Fetch molecular formula, weight, IUPAC name, and description from NIH PubChem (zero-key Layer 01)."""
    compound = _extract_compound_or_drug_name(query)
    if not compound:
        return []
    observed_at = _utc_now_iso()
    prop_url = (
        f"https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name/{quote_plus(compound)}"
        "/property/MolecularFormula,MolecularWeight,IUPACName/JSON"
    )
    pdoc = get_json(prop_url, ttl_s=ttl_s, timeout=timeout, min_host_interval=0.4)
    retrieved_at = _utc_now_iso()
    if not isinstance(pdoc, dict) or pdoc.get("stale"):
        return []
    props = ((pdoc.get("PropertyTable") or {}).get("Properties")) or []
    if not isinstance(props, list) or not props or not isinstance(props[0], dict):
        return []
    p0 = props[0]
    cid = p0.get("CID")
    formula = str(p0.get("MolecularFormula") or "")
    weight = str(p0.get("MolecularWeight") or "")
    iupac = str(p0.get("IUPACName") or "")
    if not cid or not formula:
        return []

    desc_txt = ""
    desc_url = f"https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/cid/{int(cid)}/description/JSON"
    ddoc = get_json(desc_url, ttl_s=ttl_s, timeout=timeout, min_host_interval=0.4)
    if isinstance(ddoc, dict) and not ddoc.get("stale"):
        infos = ((ddoc.get("InformationList") or {}).get("Information")) or []
        for inf in infos:
            if isinstance(inf, dict) and inf.get("Description"):
                desc_txt = str(inf["Description"])[:340]
                break

    snippet = (
        f"NIH PubChem CID {cid} ({compound.title()}): Molecular Formula = {formula}, "
        f"Molecular Weight = {weight} g/mol, IUPAC Name = {iupac}."
        + (f" Description: {desc_txt}" if desc_txt else "")
    )
    return [
        _make_record(
            source="nih_pubchem_pug_rest",
            query=query,
            pinned_url=f"https://pubchem.ncbi.nlm.nih.gov/compound/{int(cid)}",
            title=f"PubChem CID {cid}: {compound.title()} ({formula})",
            snippet=snippet,
            observed_at=observed_at,
            retrieved_at=retrieved_at,
        )
    ]


def fetch_openfda_layer01(
    query: str,
    *,
    ttl_s: float = 3600.0,
    timeout: float = DEFAULT_TIMEOUT,
) -> list[dict[str, Any]]:
    """Fetch official FDA clinical drug label indications & warnings via OpenFDA (zero-key Layer 01)."""
    drug = _extract_compound_or_drug_name(query)
    if not drug:
        return []
    observed_at = _utc_now_iso()
    url = f'https://api.fda.gov/drug/label.json?search=openfda.generic_name:%22{quote_plus(drug)}%22&limit=1'
    doc = get_json(url, ttl_s=ttl_s, timeout=timeout, min_host_interval=0.5)
    if not isinstance(doc, dict) or doc.get("stale") or not doc.get("results"):
        url = f'https://api.fda.gov/drug/label.json?search=openfda.substance_name:%22{quote_plus(drug.upper())}%22&limit=1'
        doc = get_json(url, ttl_s=ttl_s, timeout=timeout, min_host_interval=0.5)
    retrieved_at = _utc_now_iso()
    if not isinstance(doc, dict) or doc.get("stale"):
        return []
    results = doc.get("results") or []
    if not isinstance(results, list) or not results or not isinstance(results[0], dict):
        return []
    lbl = results[0]
    ofda = lbl.get("openfda") or {}
    gname = ", ".join(str(x) for x in (ofda.get("generic_name") or [drug.upper()])[:2])
    bname = ", ".join(str(x) for x in (ofda.get("brand_name") or [])[:2])
    ind = " ".join(str(x) for x in (lbl.get("indications_and_usage") or lbl.get("purpose") or [])[:1])[:360]
    warn = " ".join(str(x) for x in (lbl.get("warnings") or lbl.get("boxed_warning") or lbl.get("warnings_and_cautions") or [])[:1])[:360]
    eff = str(lbl.get("effective_time") or "")
    obs_iso = f"{eff[:4]}-{eff[4:6]}-{eff[6:8]}T00:00:00Z" if len(eff) == 8 and eff.isdigit() else observed_at
    meta_upd = str(((doc.get("meta") or {}).get("last_updated")) or obs_iso)
    snippet = (
        f"U.S. FDA OpenFDA drug label for {gname}" + (f" (brand: {bname})" if bname else "")
        + f" (catalog updated {meta_upd}). Indications: {ind or 'See official FDA labeling.'} "
        + f"Warnings: {warn or 'See FDA warnings section.'}"
    )
    return [
        _make_record(
            source="us_fda_openfda_label",
            query=query,
            pinned_url=url,
            title=f"OpenFDA Drug Label: {drug.title()}",
            snippet=snippet[:1100],
            observed_at=obs_iso,
            retrieved_at=retrieved_at,
        )
    ]


_COUNTRY_ISO_MAP: dict[str, str] = {
    "ireland": "IRL",
    "united kingdom": "GBR",
    "japan": "JPN",
    "united states": "USA",
    "canada": "CAN",
    "france": "FRA",
    "germany": "DEU",
    "australia": "AUS",
    "brazil": "BRA",
    "india": "IND",
    "china": "CHN",
    "italy": "ITA",
    "spain": "ESP",
    "finland": "FIN",
    "norway": "NOR",
    "sweden": "SWE",
    "ukraine": "UKR",
    "poland": "POL",
}


def fetch_geography_osm_layer01(
    query: str,
    *,
    max_results: int = 2,
    ttl_s: float = 3600.0,
    timeout: float = DEFAULT_TIMEOUT,
) -> list[dict[str, Any]]:
    """Fetch OpenStreetMap Nominatim place coordinates & World Bank sovereign country profiles (zero-key Layer 01)."""
    low = (query or "").lower()
    records: list[dict[str, Any]] = []
    observed_at = _utc_now_iso()

    # 1. OpenStreetMap Nominatim place search
    place = ""
    if "giant's causeway" in low or "giants causeway" in low:
        place = "Giant's Causeway"
    else:
        m_of = re.search(r"\b(?:coordinates\s+of|location\s+of|nominatim\s+(?:for|of)|place\s+of)\s+([A-Z][A-Za-z'\s-]{2,40})", query or "")
        if m_of:
            place = re.split(r"\band\b|\bwith\b|\bfor\b", m_of.group(1), maxsplit=1)[0].strip(" .,?!")
    if place:
        nurl = f"https://nominatim.openstreetmap.org/search?q={quote_plus(place)}&format=json&addressdetails=1&limit=1"
        ndoc = get_json(nurl, ttl_s=ttl_s, timeout=timeout, headers=_OSM_HEADERS, min_host_interval=1.0)
        retrieved_at = _utc_now_iso()
        if isinstance(ndoc, list) and ndoc and isinstance(ndoc[0], dict):
            loc = ndoc[0]
            disp = str(loc.get("display_name") or place)
            lat = str(loc.get("lat") or "")
            lon = str(loc.get("lon") or "")
            cls = str(loc.get("class") or "place")
            typ = str(loc.get("type") or "feature")
            osm_id = loc.get("osm_id")
            osm_type = str(loc.get("osm_type") or "node")
            pinned = f"https://www.openstreetmap.org/{osm_type}/{osm_id}" if osm_id else nurl
            records.append(
                _make_record(
                    source="nominatim_osm_geocoding",
                    query=query,
                    pinned_url=pinned,
                    title=f"OpenStreetMap Nominatim: {place}",
                    snippet=(
                        f"OpenStreetMap Nominatim geocoding for {place}: latitude {lat}, longitude {lon}, "
                        f"class={cls}/{typ}, administrative hierarchy: {disp}."
                    ),
                    observed_at=observed_at,
                    retrieved_at=retrieved_at,
                )
            )

    # 2. World Bank sovereign country profile
    matched_iso = ""
    for cname, iso in _COUNTRY_ISO_MAP.items():
        if re.search(rf"\b{re.escape(cname)}\b", low):
            matched_iso = iso
            break
    if matched_iso and len(records) < max_results:
        wurl = f"https://api.worldbank.org/v2/country/{matched_iso}?format=json"
        wdoc = get_json(wurl, ttl_s=ttl_s, timeout=timeout, min_host_interval=0.4)
        retrieved_at = _utc_now_iso()
        if isinstance(wdoc, list) and len(wdoc) >= 2 and isinstance(wdoc[1], list) and wdoc[1]:
            c0 = wdoc[1][0]
            cname = str(c0.get("name") or matched_iso)
            cap = str(c0.get("capitalCity") or "n/a")
            reg = str(((c0.get("region") or {}).get("value")) or "n/a")
            inc = str(((c0.get("incomeLevel") or {}).get("value")) or "n/a")
            lat = str(c0.get("latitude") or "")
            lon = str(c0.get("longitude") or "")
            records.append(
                _make_record(
                    source="worldbank_country_profile",
                    query=query,
                    pinned_url=wurl,
                    title=f"Sovereign Country Profile: {cname} ({matched_iso})",
                    snippet=(
                        f"World Bank sovereign country profile for {cname} (ISO3={matched_iso}): "
                        f"capital city = {cap}, region = {reg}, income level = {inc}, "
                        f"capital coordinates = ({lat}N, {lon}E)."
                    ),
                    observed_at=observed_at,
                    retrieved_at=retrieved_at,
                )
            )
    return records[: max(1, int(max_results))]


def fetch_spaceflight_asteroids_layer01(
    query: str,
    *,
    max_results: int = 2,
    ttl_s: float = 30.0,
    timeout: float = DEFAULT_TIMEOUT,
) -> list[dict[str, Any]]:
    """Fetch live ISS orbital telemetry (WhereTheISS) and NASA/JPL close-approach asteroids (zero-key Layer 01)."""
    low = (query or "").lower()
    records: list[dict[str, Any]] = []
    observed_at = _utc_now_iso()

    if any(k in low for k in ("iss", "space station", "orbit")):
        iurl = "https://api.wheretheiss.at/v1/satellites/25544"
        idoc = get_json(iurl, ttl_s=min(ttl_s, 30.0), timeout=max(timeout, 10.0), min_host_interval=0.5)
        retrieved_at = _utc_now_iso()
        if isinstance(idoc, dict) and not idoc.get("stale") and idoc.get("latitude") is not None:
            ts = idoc.get("timestamp")
            obs_iso = (
                datetime.fromtimestamp(float(ts), tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
                if isinstance(ts, (int, float))
                else observed_at
            )
            lat = float(idoc["latitude"])
            lon = float(idoc["longitude"])
            alt = float(idoc.get("altitude") or 0.0)
            vel = float(idoc.get("velocity") or 0.0)
            vis = str(idoc.get("visibility") or "unknown")
            records.append(
                _make_record(
                    source="wheretheiss_live_orbital",
                    query=query,
                    pinned_url=iurl,
                    title="Live International Space Station (ISS) Orbital Telemetry",
                    snippet=(
                        f"International Space Station (NORAD 25544) live position at {obs_iso}: "
                        f"latitude {lat:.3f} deg, longitude {lon:.3f} deg, altitude {alt:.2f} km, "
                        f"orbital velocity {vel:,.1f} km/h, visibility={vis}."
                    ),
                    observed_at=obs_iso,
                    retrieved_at=retrieved_at,
                )
            )

    if any(k in low for k in ("asteroid", "comet", "close approach", "close-approach", "jpl", "cad", "near-earth")) or not records:
        jurl = "https://ssd-api.jpl.nasa.gov/cad.api?dist-max=0.05&date-min=2026-01-01&limit=4"
        jdoc = get_json(jurl, ttl_s=1800.0, timeout=timeout, min_host_interval=0.5)
        retrieved_at = _utc_now_iso()
        if isinstance(jdoc, dict) and not jdoc.get("stale"):
            fields = jdoc.get("fields") or []
            rows = jdoc.get("data") or []
            if isinstance(fields, list) and isinstance(rows, list) and rows:
                idx_map = {str(f): i for i, f in enumerate(fields)}
                bits = []
                for r in rows[:4]:
                    if not isinstance(r, list):
                        continue
                    des = r[idx_map["des"]] if "des" in idx_map and idx_map["des"] < len(r) else "NEO"
                    cd = r[idx_map["cd"]] if "cd" in idx_map and idx_map["cd"] < len(r) else ""
                    dist_au = r[idx_map["dist"]] if "dist" in idx_map and idx_map["dist"] < len(r) else ""
                    v_rel = r[idx_map["v_rel"]] if "v_rel" in idx_map and idx_map["v_rel"] < len(r) else ""
                    try:
                        dist_str = f"{float(dist_au):.4f} AU"
                        v_str = f"{float(v_rel):.2f} km/s"
                    except Exception:
                        dist_str, v_str = str(dist_au), str(v_rel)
                    bits.append(f"Object {des} on {cd} at {dist_str} (v_rel={v_str})")
                if bits:
                    records.append(
                        _make_record(
                            source="nasa_jpl_sbdb_cad",
                            query=query,
                            pinned_url=jurl,
                            title=f"NASA/JPL Near-Earth Asteroid Close Approaches ({jdoc.get('count', len(rows))} tracked)",
                            snippet=f"NASA/JPL SBDB Close-Approach Data (<=0.05 AU): {'; '.join(bits)}.",
                            observed_at=observed_at,
                            retrieved_at=retrieved_at,
                        )
                    )
    return records[: max(1, int(max_results))]


def fetch_dictionary_layer01(
    query: str,
    *,
    ttl_s: float = 86400.0,
    timeout: float = DEFAULT_TIMEOUT,
) -> list[dict[str, Any]]:
    """Fetch IPA phonetics, parts of speech, and definitions from Free Dictionary API (zero-key Layer 01)."""
    stripped = re.sub(
        r"(?i)\b(give|me|the|ipa|phonetics?|pronunciation|dictionary|definition|define|meaning|etymology|word|of|for|and|in|english)\b",
        " ",
        query or "",
    )
    stripped = re.sub(r"[^A-Za-z-]", " ", stripped)
    toks = [t.lower() for t in stripped.split() if len(t) >= 3]
    if not toks:
        return []
    word = toks[-1]
    observed_at = _utc_now_iso()
    url = f"https://api.dictionaryapi.dev/api/v2/entries/en/{quote_plus(word)}"
    data = get_json(url, ttl_s=ttl_s, timeout=timeout, min_host_interval=0.4)
    retrieved_at = _utc_now_iso()
    if not isinstance(data, list) or not data or not isinstance(data[0], dict):
        return []
    entry = data[0]
    w = str(entry.get("word") or word)
    phon = str(entry.get("phonetic") or "")
    if not phon:
        for ph in entry.get("phonetics") or []:
            if isinstance(ph, dict) and ph.get("text"):
                phon = str(ph["text"])
                break
    defs: list[str] = []
    for m in (entry.get("meanings") or [])[:2]:
        if not isinstance(m, dict):
            continue
        pos = str(m.get("partOfSpeech") or "")
        for d in (m.get("definitions") or [])[:2]:
            if isinstance(d, dict) and d.get("definition"):
                defs.append(f"({pos}) {d['definition']}")
    if not defs:
        return []
    snippet = f"Dictionary entry for '{w}' (IPA {phon or 'n/a'}): {'; '.join(defs[:3])}"
    return [
        _make_record(
            source="free_dictionary_lexicon",
            query=query,
            pinned_url=url,
            title=f"Dictionary: {w} {phon}".strip(),
            snippet=snippet[:900],
            observed_at=observed_at,
            retrieved_at=retrieved_at,
        )
    ]


def fetch_wikisource_layer01(
    query: str,
    *,
    max_results: int = 1,
    ttl_s: float = 3600.0,
    timeout: float = DEFAULT_TIMEOUT,
) -> list[dict[str, Any]]:
    """Fetch primary historical documents & charters from Wikisource (zero-key Layer 01)."""
    topic = re.sub(
        r"(?i)\b(retrieve|find|search|primary|historical|document|documents|records?|texts?|from|wikisource|for|about|on|the)\b",
        " ",
        query or "",
    )
    topic = re.sub(r"[^A-Za-z0-9\s'-]", " ", topic)
    topic = re.sub(r"\s+", " ", topic).strip() or "Magna Carta"
    observed_at = _utc_now_iso()
    surl = (
        "https://en.wikisource.org/w/api.php?action=query&list=search"
        f"&srsearch={quote_plus(topic[:70])}&srlimit=2&format=json"
    )
    sdoc = get_json(surl, ttl_s=ttl_s, timeout=timeout, headers=_OPEN_WEB_WIKI_HEADERS, min_host_interval=0.4)
    if not isinstance(sdoc, dict) or sdoc.get("stale"):
        return []
    hits = ((sdoc.get("query") or {}).get("search")) or []
    if not hits:
        return []
    records: list[dict[str, Any]] = []
    for hit in hits[: max(1, int(max_results))]:
        title = str((hit or {}).get("title") or "").strip()
        if not title:
            continue
        burl = (
            "https://en.wikisource.org/w/api.php?action=query&prop=extracts"
            f"&explaintext=1&redirects=1&titles={quote_plus(title)}&format=json"
        )
        bdoc = get_json(burl, ttl_s=ttl_s, timeout=timeout, headers=_OPEN_WEB_WIKI_HEADERS, min_host_interval=0.4)
        retrieved_at = _utc_now_iso()
        extract = ""
        resolved = title
        if isinstance(bdoc, dict) and not bdoc.get("stale"):
            for pg in (((bdoc.get("query") or {}).get("pages")) or {}).values():
                if isinstance(pg, dict) and pg.get("extract"):
                    extract = re.sub(r"\s+", " ", str(pg["extract"])).strip()[:820]
                    resolved = str(pg.get("title") or title)
                    break
        if not extract:
            extract = _strip_html(str((hit or {}).get("snippet") or ""))
        if not extract:
            continue
        pinned = f"https://en.wikisource.org/wiki/{quote(resolved.replace(' ', '_'), safe='/:')}"
        records.append(
            _make_record(
                source="wikisource_primary_archive",
                query=query,
                pinned_url=pinned,
                title=f"Wikisource Primary Text: {resolved}",
                snippet=f"Wikisource primary archival text '{resolved}': {extract}",
                observed_at=observed_at,
                retrieved_at=retrieved_at,
            )
        )
    return records


def fetch_arts_culture_layer01(
    query: str,
    *,
    max_results: int = 2,
    ttl_s: float = 3600.0,
    timeout: float = DEFAULT_TIMEOUT,
) -> list[dict[str, Any]]:
    """Fetch open-access museum records (Art Institute of Chicago) & broadcast catalog (TVMaze) (zero-key Layer 01)."""
    low = (query or "").lower()
    records: list[dict[str, Any]] = []
    observed_at = _utc_now_iso()

    # 1. Art Institute of Chicago Open-Access Collection
    if any(k in low for k in ("art institute", "museum", "painting", "artwork", "starry night", "van gogh", "monet", "sculpture")) or "tvmaze" not in low:
        art_q = "Starry Night" if "starry night" in low else re.sub(
            r"(?i)\b(search|check|art\s+institute\s+of\s+chicago|collection|museum|artwork|painting|tvmaze|broadcast|history|cosmos|for|and|the|in)\b",
            " ",
            query or "",
        ).strip() or "Starry Night"
        aurl = (
            f"https://api.artic.edu/api/v1/artworks/search?q={quote_plus(art_q[:60])}"
            "&limit=2&fields=id,title,artist_display,date_display,medium_display"
        )
        adoc = get_json(aurl, ttl_s=ttl_s, timeout=timeout, min_host_interval=0.5)
        retrieved_at = _utc_now_iso()
        if isinstance(adoc, dict) and not adoc.get("stale"):
            items = adoc.get("data") or []
            if isinstance(items, list) and items:
                bits = []
                lead_url = "https://www.artic.edu/collection"
                for idx, it in enumerate(items[:2]):
                    if not isinstance(it, dict):
                        continue
                    aid = it.get("id")
                    atitle = str(it.get("title") or "").strip()
                    artist = re.sub(r"\s+", " ", str(it.get("artist_display") or "Unknown artist")).strip()
                    adate = str(it.get("date_display") or "n.d.")
                    med = str(it.get("medium_display") or "")[:120]
                    if idx == 0 and aid:
                        lead_url = f"https://www.artic.edu/artworks/{int(aid)}"
                    bits.append(f"\"{atitle}\" by {artist} ({adate}, {med})")
                if bits:
                    records.append(
                        _make_record(
                            source="artic_museum_open_access",
                            query=query,
                            pinned_url=lead_url,
                            title=f"Art Institute of Chicago Collection: {art_q[:40]}",
                            snippet=f"Art Institute of Chicago open-access catalog matches for '{art_q}': {'; '.join(bits)}.",
                            observed_at=observed_at,
                            retrieved_at=retrieved_at,
                        )
                    )

    # 2. TVMaze Broadcast & Media Catalog
    if any(k in low for k in ("tvmaze", "broadcast", "tv ", "television", "series", "documentary", "cosmos")) and len(records) < max_results:
        tv_q = "Cosmos" if "cosmos" in low else re.sub(
            r"(?i)\b(search|check|tvmaze|broadcast|history|tv|series|show|documentary|art|institute|chicago|for|and|the)\b",
            " ",
            query or "",
        ).strip() or "Cosmos"
        turl = f"https://api.tvmaze.com/search/shows?q={quote_plus(tv_q[:50])}"
        tdoc = get_json(turl, ttl_s=ttl_s, timeout=timeout, min_host_interval=0.4)
        retrieved_at = _utc_now_iso()
        if isinstance(tdoc, list) and tdoc:
            show = (tdoc[0] or {}).get("show") if isinstance(tdoc[0], dict) else None
            if isinstance(show, dict) and show.get("name"):
                sname = str(show["name"])
                prem = str(show.get("premiered") or "n.d.")
                net = str(((show.get("network") or {}).get("name")) or ((show.get("webChannel") or {}).get("name")) or "Broadcast")
                summary = _strip_html(str(show.get("summary") or ""))[:360]
                surl = str(show.get("url") or "https://www.tvmaze.com/")
                records.append(
                    _make_record(
                        source="tvmaze_broadcast_catalog",
                        query=query,
                        pinned_url=surl,
                        title=f"TVMaze Broadcast Record: {sname} ({prem})",
                        snippet=f"TVMaze catalog: {sname} (premiered {prem}, network: {net}). {summary}",
                        observed_at=f"{prem}T00:00:00Z" if len(prem) == 10 else observed_at,
                        retrieved_at=retrieved_at,
                    )
                )
    return records[: max(1, int(max_results))]


def fetch_fx_and_grid_layer01(
    query: str,
    *,
    max_results: int = 2,
    ttl_s: float = 300.0,
    timeout: float = DEFAULT_TIMEOUT,
) -> list[dict[str, Any]]:
    """Fetch official ECB FX rates (Frankfurter) and live UK National Grid generation mix (zero-key Layer 01)."""
    low = (query or "").lower()
    records: list[dict[str, Any]] = []
    observed_at = _utc_now_iso()

    # 1. Frankfurter ECB FX rates
    if any(k in low for k in ("ecb", "frankfurter", "exchange rate", "fx ", "usd", "eur", "gbp", "currency")) or "grid" not in low:
        base = "USD"
        if re.search(r"\beur\s+to\b", low):
            base = "EUR"
        elif re.search(r"\bgbp\s+to\b", low):
            base = "GBP"
        syms = [s for s in ("USD", "EUR", "GBP", "JPY", "CHF", "CAD", "AUD") if s != base]
        fx_url = f"https://api.frankfurter.dev/v1/latest?base={base}&symbols={','.join(syms)}"
        fdoc = get_json(fx_url, ttl_s=max(ttl_s, 600.0), timeout=timeout, min_host_interval=0.4)
        retrieved_at = _utc_now_iso()
        if isinstance(fdoc, dict) and not fdoc.get("stale") and isinstance(fdoc.get("rates"), dict):
            rdate = str(fdoc.get("date") or "")
            obs_iso = f"{rdate}T00:00:00Z" if len(rdate) == 10 else observed_at
            rates_str = ", ".join(f"{k}={float(v):.4f}" for k, v in sorted(fdoc["rates"].items()))
            records.append(
                _make_record(
                    source="frankfurter_ecb_fx",
                    query=query,
                    pinned_url=fx_url,
                    title=f"ECB Official Foreign Exchange Rates (Base {base}, {rdate})",
                    snippet=f"European Central Bank (Frankfurter) reference FX rates for 1 {base} on {rdate}: {rates_str}.",
                    observed_at=obs_iso,
                    retrieved_at=retrieved_at,
                )
            )

    # 2. UK National Grid ESO Live Generation Mix
    if any(k in low for k in ("grid", "electricity", "generation mix", "carbon intensity", "national grid", "wind", "nuclear")) and len(records) < max_results:
        gurl = "https://api.carbonintensity.org.uk/generation"
        gdoc = get_json(gurl, ttl_s=min(ttl_s, 300.0), timeout=timeout, min_host_interval=0.4)
        retrieved_at = _utc_now_iso()
        if isinstance(gdoc, dict) and not gdoc.get("stale") and isinstance(gdoc.get("data"), dict):
            gd = gdoc["data"]
            gfrom = str(gd.get("from") or observed_at)
            gto = str(gd.get("to") or observed_at)
            mix = gd.get("generationmix") or []
            if isinstance(mix, list) and mix:
                ranked = sorted(
                    (m for m in mix if isinstance(m, dict) and m.get("perc") is not None),
                    key=lambda m: float(m["perc"]),
                    reverse=True,
                )
                mix_str = ", ".join(f"{m['fuel']}={float(m['perc']):.1f}%" for m in ranked[:8])
                records.append(
                    _make_record(
                        source="uk_national_grid_carbon",
                        query=query,
                        pinned_url=gurl,
                        title=f"UK National Grid Live Electricity Generation Mix ({gfrom})",
                        snippet=f"UK National Grid ESO live generation mix ({gfrom} to {gto}): {mix_str}.",
                        observed_at=gfrom,
                        retrieved_at=retrieved_at,
                    )
                )
    return records[: max(1, int(max_results))]


def fetch_espn_sports_layer01(
    query: str,
    *,
    ttl_s: float = 120.0,
    timeout: float = DEFAULT_TIMEOUT,
) -> list[dict[str, Any]]:
    """Fetch live global sports scoreboards from ESPN Public API (zero-key Layer 01)."""
    low = (query or "").lower()
    sport_path = "soccer/eng.1"
    league_label = "English Premier League"
    if "nba" in low or "basketball" in low:
        sport_path = "basketball/nba"
        league_label = "NBA"
    elif "nfl" in low:
        sport_path = "football/nfl"
        league_label = "NFL"
    elif "champions league" in low:
        sport_path = "soccer/uefa.champions"
        league_label = "UEFA Champions League"

    url = f"https://site.api.espn.com/apis/site/v2/sports/{sport_path}/scoreboard"
    observed_at = _utc_now_iso()
    data = get_json(url, ttl_s=ttl_s, timeout=timeout, min_host_interval=0.4)
    retrieved_at = _utc_now_iso()
    if not isinstance(data, dict) or data.get("stale"):
        return []
    events = data.get("events") or []
    leagues = data.get("leagues") or []
    if isinstance(leagues, list) and leagues and isinstance(leagues[0], dict) and leagues[0].get("name"):
        league_label = str(leagues[0]["name"])
    day_info = str(((data.get("day") or {}).get("date")) or observed_at[:10])
    season_yr = ((data.get("season") or {}).get("year")) or ""

    match_bits: list[str] = []
    for ev in (events if isinstance(events, list) else [])[:6]:
        if not isinstance(ev, dict):
            continue
        ename = str(ev.get("shortName") or ev.get("name") or "").strip()
        comps = ev.get("competitions") or []
        score_part = ""
        status_txt = str((((ev.get("status") or {}).get("type")) or {}).get("shortDetail") or "")
        if isinstance(comps, list) and comps and isinstance(comps[0], dict):
            teams = comps[0].get("competitors") or []
            if len(teams) >= 2:
                t_strs = [
                    f"{((t.get('team') or {}).get('abbreviation') or 'TEAM')} {t.get('score', '')}".strip()
                    for t in teams[:2]
                    if isinstance(t, dict)
                ]
                score_part = " vs ".join(t_strs)
        if ename or score_part:
            match_bits.append(f"{score_part or ename} [{status_txt}]".strip())

    snippet = (
        f"ESPN live {league_label} scoreboard (season {season_yr}, matchday {day_info}, {len(events)} fixtures): "
        + ("; ".join(match_bits) + "." if match_bits else "No active fixtures scheduled in the current scoreboard window.")
    )
    return [
        _make_record(
            source="espn_live_scoreboard",
            query=query,
            pinned_url=url,
            title=f"ESPN Live Scoreboard: {league_label} ({day_info})",
            snippet=snippet,
            observed_at=observed_at,
            retrieved_at=retrieved_at,
        )
    ]


__all__ = [
    "fetch_arts_culture_layer01",
    "fetch_cisa_kev_layer01",
    "fetch_dictionary_layer01",
    "fetch_espn_sports_layer01",
    "fetch_fx_and_grid_layer01",
    "fetch_geography_osm_layer01",
    "fetch_hackernews_layer01",
    "fetch_law_policy_layer01",
    "fetch_nvd_cve_layer01",
    "fetch_openfda_layer01",
    "fetch_pubchem_layer01",
    "fetch_software_packages_layer01",
    "fetch_spaceflight_asteroids_layer01",
    "fetch_wikisource_layer01",
]
