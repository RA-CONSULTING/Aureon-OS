"""🕸 API COMMUNION — shared SENSE layer for all Aureon Fusion data organs.

Auris node discipline: every outbound HTTP fetch from a data organ routes
through this module so the fleet behaves as one courteous organism instead
of N independent pollers.

Per-URL disk+memory cache with TTL · conditional GETs (ETag / Last-Modified,
304 => cached body) · per-host rate limiting (FIFO, never exceed the minimum
host interval) · exponential backoff with jitter (Retry-After honored) ·
circuit breaker (5 consecutive failures => 10 min open; stale cache served
while open; closes on next success) · timeouts · per-host stats · per-host
daily live-call budget counter with a default ceiling of 3000 live calls per
UTC day per host (AUREON_COMMUNION_DAILY_BUDGET). When the ceiling is hit the
host is served cache-only (stale-if-present) with reason
'daily_budget_exhausted' and no network traffic is generated.

Stdlib-first (urllib). Windows-safe (atomic tmp+replace writes, utf-8).
Import-time side effects are limited to ensuring the cache directory exists —
nothing is fetched at import.

CLI:
    python -m aureon_fusion.api_communion stats   # per-host call statistics
    python -m aureon_fusion.api_communion clear   # drop cache + stats
"""

import gzip
import hashlib
import json
import os
import random
import sys
import threading
import time
from pathlib import Path
from typing import Optional
from urllib import request as urlrequest
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, quote, quote_plus, urlparse

from .paths import FUSION_STATE

CACHE_DIR = FUSION_STATE / "api_cache"
CACHE_DIR.mkdir(parents=True, exist_ok=True)
STATS_FILE = CACHE_DIR / "communion_stats.json"

DEFAULT_TIMEOUT = 10.0
DEFAULT_MIN_HOST_INTERVAL = 2.0  # seconds between LIVE calls to the same host
BACKOFF_BASE_S = 2.0
BACKOFF_CAP_S = 120.0
BACKOFF_JITTER = 0.25
BREAKER_THRESHOLD = 5            # consecutive failures before opening
BREAKER_OPEN_S = 600.0           # circuit stays open 10 minutes
STATS_SAVE_INTERVAL_S = 5.0

USER_AGENT = "AureonFusion-ApiCommunion/1.0 (SENSE-layer; shared-cache polling)"

_lock = threading.Lock()
_mem_cache: dict = {}   # url -> (fetched_at, body)
_hosts: dict = {}       # host -> mutable state dict
_stats_dirty_at = 0.0


def _new_host_state():
    return {
        "ticket": 0.0,            # next free slot for a live call (FIFO)
        "fails": 0,
        "next_allowed": 0.0,      # earliest live call after a failure
        "breaker_until": 0.0,     # circuit open until this time
        "probing": False,         # half-open: one probe call allowed
        "stats": {
            "live_calls": 0,
            "cache_hits": 0,
            "not_modified": 0,
            "refused_by_breaker": 0,
            "daily_budget_refusals": 0,
            # Daily budget accounting (UTC-day scoped, enforced below):
            "daily_date": "",          # YYYY-MM-DD the counters belong to
            "daily_live_calls": 0,     # live calls counted against the budget
            "daily_over_budget": 0,    # live calls beyond the daily budget
        },
    }


def _daily_budget():
    """Per-host daily live-call budget from AUREON_COMMUNION_DAILY_BUDGET.
    Default 3000 (conservative ceiling). Explicit 0/off/none disables the
    ceiling and allows unlimited live calls."""
    raw = os.environ.get("AUREON_COMMUNION_DAILY_BUDGET", "3000").strip()
    if raw.lower() in {"", "0", "off", "none"}:
        return None
    try:
        return max(1, int(raw))
    except ValueError:
        return None


def _bump_daily(st: dict):
    """Count one live call against the host's UTC-day budget. Stats only;
    never refuses or delays. Caller may hold _lock or not (re-acquires)."""
    today = time.strftime("%Y-%m-%d", time.gmtime())
    with _lock:
        s = st["stats"]
        if s.get("daily_date") != today:
            s["daily_date"] = today
            s["daily_live_calls"] = 0
            s["daily_over_budget"] = 0
        s["daily_live_calls"] = int(s.get("daily_live_calls", 0)) + 1
        budget = _daily_budget()
        if budget is not None and s["daily_live_calls"] > budget:
            s["daily_over_budget"] = int(s.get("daily_over_budget", 0)) + 1


# Aggregate counters are accumulated into the persisted stats file and then
# zeroed in memory. Daily counters are authoritative in memory (they are
# date-scoped and must survive per-call flushes so the daily ceiling is
# enforced correctly).
_AGGREGATE_STAT_KEYS = {
    "live_calls",
    "cache_hits",
    "not_modified",
    "refused_by_breaker",
    "daily_budget_refusals",
}
_DAILY_COUNT_KEYS = {"daily_live_calls", "daily_over_budget"}


def _host_state(host: str) -> dict:
    st = _hosts.get(host)
    if st is None:
        st = _new_host_state()
        # Seed today's daily counters from the persisted file so a process
        # restart does not reset the daily budget to zero.
        today = time.strftime("%Y-%m-%d", time.gmtime())
        try:
            data = _load_stats_file()
            persisted = data.get(host, {})
            if persisted.get("daily_date") == today:
                st["stats"]["daily_date"] = today
                for key in _DAILY_COUNT_KEYS:
                    st["stats"][key] = int(persisted.get(key, 0))
        except Exception:
            pass
        _hosts[host] = st
    return st


# ───────────────────────────── disk cache ──────────────────────────────────

def _cache_path(url: str) -> Path:
    digest = hashlib.sha256(url.encode("utf-8")).hexdigest()[:24]
    return CACHE_DIR / f"{digest}.json"


def _read_disk(url: str):
    """Return (fetched_at, etag, last_modified, body) or None."""
    path = _cache_path(url)
    try:
        with open(path, "r", encoding="utf-8") as f:
            rec = json.load(f)
        return (float(rec.get("fetched_at", 0.0)),
                rec.get("etag") or None,
                rec.get("last_modified") or None,
                rec.get("body"))
    except Exception:
        return None


def _write_disk(url: str, fetched_at: float, etag, last_modified, body):
    rec = {
        "url": url,
        "fetched_at": fetched_at,
        "etag": etag or "",
        "last_modified": last_modified or "",
        "body": body,
    }
    path = _cache_path(url)
    tmp = path.with_suffix(".tmp")
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(rec, f, ensure_ascii=False)
        os.replace(tmp, path)
    except Exception:
        try:
            if tmp.exists():
                tmp.unlink()
        except Exception:
            pass


# ───────────────────────────── stats ───────────────────────────────────────

def _load_stats_file() -> dict:
    try:
        with open(STATS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def _save_stats_file():
    global _stats_dirty_at
    data = _load_stats_file()
    with _lock:
        for host, st in _hosts.items():
            merged = dict(data.get(host, {}))
            for k, v in st["stats"].items():
                if k == "daily_date":
                    continue
                if k in _AGGREGATE_STAT_KEYS:
                    if isinstance(v, int):
                        merged[k] = int(merged.get(k, 0)) + int(v)
                elif k in _DAILY_COUNT_KEYS:
                    merged[k] = int(v)
            # Daily accounting is UTC-day scoped: a date change starts a
            # fresh counter in the persisted file.
            day = st["stats"].get("daily_date")
            if day:
                if merged.get("daily_date") != day:
                    merged["daily_date"] = day
                    for key in _DAILY_COUNT_KEYS:
                        merged[key] = 0
            data[host] = merged
        for st in _hosts.values():
            # Zero only aggregate counters; keep daily counters in memory so
            # the budget ceiling remains accurate between flushes.
            for k in _AGGREGATE_STAT_KEYS:
                st["stats"][k] = 0
    tmp = STATS_FILE.with_suffix(".tmp")
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        os.replace(tmp, STATS_FILE)
    except Exception:
        pass
    _stats_dirty_at = time.time()


def _touch_stats():
    global _stats_dirty_at
    if time.time() - _stats_dirty_at > STATS_SAVE_INTERVAL_S:
        _save_stats_file()


def stats_snapshot() -> dict:
    """Persisted totals merged with in-memory counters not yet flushed."""
    _save_stats_file()
    return _load_stats_file()


def clear_all():
    """Drop every cached response and reset stats."""
    for p in CACHE_DIR.glob("*.json"):
        try:
            p.unlink()
        except Exception:
            pass
    for p in (STATS_FILE,):
        try:
            p.unlink()
        except Exception:
            pass
    with _lock:
        _mem_cache.clear()
        for st in _hosts.values():
            st["stats"] = _new_host_state()["stats"]
            st["fails"] = 0
            st["breaker_until"] = 0.0
            st["next_allowed"] = 0.0


# ───────────────────────────── core fetch ──────────────────────────────────

def _backoff_delay(fails: int, retry_after=None) -> float:
    if retry_after is not None:
        try:
            return max(1.0, min(float(retry_after), 300.0))
        except (TypeError, ValueError):
            pass
    delay = min(BACKOFF_CAP_S, BACKOFF_BASE_S * (2.0 ** max(0, fails - 1)))
    delay *= 1.0 + random.uniform(0.0, BACKOFF_JITTER)
    return delay


def _serve_stale(url: str, st: dict, reason: str = None):
    """Best-effort stale serving; counts as a cache hit.

    FAIL-CLOSED marker: a stale body is never returned bare — it always
    carries ``stale: true`` and ``stale_age_s`` so no consumer can mistake
    it for live telemetry. Dict bodies get the markers merged in (any
    existing ``source`` tag is preserved); other body shapes are wrapped as
    ``{"stale": …, "stale_age_s": …, "body": …}``. Display/last-known
    consumers may use the value; live-telemetry consumers must treat
    ``stale: true`` as unusable for real-valued fields. If ``reason`` is
    supplied it is emitted as ``budget_reason`` so callers know why the
    live call was skipped.
    """
    cached = _read_disk(url)
    if cached is not None:
        fetched_at, etag, last_modified, body = cached
        with _lock:
            _mem_cache[url] = (fetched_at, body)
            st["stats"]["cache_hits"] += 1
        _touch_stats()
        age_s = max(0.0, time.time() - float(fetched_at or 0.0))
        if isinstance(body, dict):
            marked = dict(body)
            marked.setdefault("source", "stale_cache")
            marked["stale"] = True
            marked["stale_age_s"] = round(age_s, 3)
            if reason:
                marked["budget_reason"] = reason
            return marked
        wrapped = {"stale": True, "stale_age_s": round(age_s, 3),
                   "source": "stale_cache", "body": body}
        if reason:
            wrapped["budget_reason"] = reason
        return wrapped
    return None


def get_json(url: str, ttl_s: float = 60.0, timeout: float = DEFAULT_TIMEOUT,
             headers: dict = None, min_host_interval: float = None,
             bypass_backoff: bool = False):
    """Fetch JSON through the communion cache.

    Returns the parsed JSON body (dict/list/str/…), a cached body when fresh
    or when revalidation answers 304, a stale cached body (always marked
    ``stale: true`` + ``stale_age_s``) when the live call is refused by the
    circuit breaker / backoff and cached data exists, or None when there is
    no usable data. Telemetry consumers must treat ``stale: true`` bodies
    as unusable for real-valued fields.

    ttl_s           freshness window; within it no network traffic occurs
    bypass_backoff  internal escape hatch for deliberate scheme fallbacks
                    (e.g. https->http retry of the same resource)
    """
    data = _commune(url, ttl_s=ttl_s, timeout=timeout, headers=headers,
                    min_host_interval=min_host_interval,
                    bypass_backoff=bypass_backoff, as_text=False)
    if data is None or isinstance(data, str):
        return data
    return data


def get_text(url: str, ttl_s: float = 60.0, timeout: float = DEFAULT_TIMEOUT,
             headers: dict = None, min_host_interval: float = None,
             bypass_backoff: bool = False) -> Optional[str]:
    """Fetch a URL as decoded text (UTF-8, errors replaced) through the
    same cache / rate-limit / backoff / circuit-breaker discipline as
    get_json. Returns None when no usable data exists. A stale cached
    body is returned as a marked dict (``stale: true``, ``stale_age_s``,
    ``body``) — never as bare text that could pass for live."""
    return _commune(url, ttl_s=ttl_s, timeout=timeout, headers=headers,
                    min_host_interval=min_host_interval,
                    bypass_backoff=bypass_backoff, as_text=True)


def _commune(url: str, ttl_s: float, timeout: float, headers: dict,
             min_host_interval: float, bypass_backoff: bool, as_text: bool):
    now = time.time()
    interval = (DEFAULT_MIN_HOST_INTERVAL if min_host_interval is None
                else float(min_host_interval))

    # 1) memory cache
    with _lock:
        mem = _mem_cache.get(url)
        if mem and now - mem[0] < ttl_s:
            _host_state(urlparse(url).netloc)["stats"]["cache_hits"] += 1
        else:
            mem = None
    if mem:
        _touch_stats()
        return mem[1]

    # 2) disk cache
    cached = _read_disk(url)
    etag = last_modified = None
    if cached is not None:
        fetched_at, etag, last_modified, body = cached
        if now - fetched_at < ttl_s:
            with _lock:
                _mem_cache[url] = (fetched_at, body)
                _host_state(urlparse(url).netloc)["stats"]["cache_hits"] += 1
            _touch_stats()
            return body
    else:
        fetched_at, body = 0.0, None

    host = urlparse(url).netloc
    st = _host_state(host)

    # 3) circuit breaker
    if now < st["breaker_until"] and not st["probing"]:
        st["stats"]["refused_by_breaker"] += 1
        _touch_stats()
        return _serve_stale(url, st)

    # 4) failure backoff gate
    if not bypass_backoff and now < st["next_allowed"]:
        return _serve_stale(url, st)

    # 4.5) daily live-call budget ceiling
    budget = _daily_budget()
    today = time.strftime("%Y-%m-%d", time.gmtime())
    s = st["stats"]
    if s.get("daily_date") != today:
        s["daily_date"] = today
        s["daily_live_calls"] = 0
        s["daily_over_budget"] = 0
        s["daily_budget_refusals"] = 0
    if budget is not None and int(s.get("daily_live_calls", 0)) >= budget:
        s["daily_budget_refusals"] = int(s.get("daily_budget_refusals", 0)) + 1
        _touch_stats()
        return _serve_stale(url, st, reason="daily_budget_exhausted")

    # 5) rate limit: FIFO ticket — wait for our slot, never exceed interval
    with _lock:
        slot = max(st["ticket"], time.time())
        st["ticket"] = slot + interval
    wait = slot - time.time()
    while wait > 0:
        time.sleep(min(wait, 0.5))
        wait = slot - time.time()

    # 6) conditional GET
    accept = "*/*" if as_text else "application/json"
    req_headers = {"User-Agent": USER_AGENT, "Accept": accept}
    if headers:
        req_headers.update(headers)
    if etag:
        req_headers["If-None-Match"] = etag
    elif last_modified:
        req_headers["If-Modified-Since"] = last_modified

    req = urlrequest.Request(url, headers=req_headers)
    try:
        with urlrequest.urlopen(req, timeout=timeout) as resp:
            raw_bytes = resp.read()
            if (resp.headers.get("Content-Encoding") or "").lower() == "gzip" or raw_bytes[:2] == b"\x1f\x8b":
                try:
                    raw_bytes = gzip.decompress(raw_bytes)
                except Exception:
                    pass
            raw = raw_bytes.decode("utf-8", errors="replace")
            new_etag = resp.headers.get("ETag")
            new_lm = resp.headers.get("Last-Modified")
            data = raw if as_text else json.loads(raw)
    except HTTPError as e:
        if e.code == 304:
            # Not modified: cached body stays valid — refresh freshness
            if cached is not None:
                _write_disk(url, time.time(), etag, last_modified, body)
                with _lock:
                    _mem_cache[url] = (time.time(), body)
                    st["stats"]["not_modified"] += 1
                _touch_stats()
                return body
            return None
        retry_after = e.headers.get("Retry-After") if e.headers else None
        return _record_failure(url, st, host, retry_after)
    except (URLError, OSError, ValueError):
        return _record_failure(url, st, host, None)

    # 7) success — skip caching transient API error payloads (e.g. Wikipedia cirrussearch-too-busy-error)
    _is_transient_api_error = (
        isinstance(data, dict)
        and isinstance(data.get("error"), dict)
        and not data.get("query")
    )
    with _lock:
        st["fails"] = 0
        st["next_allowed"] = 0.0
        st["breaker_until"] = 0.0
        st["probing"] = False
        st["stats"]["live_calls"] += 1
        if not _is_transient_api_error:
            _mem_cache[url] = (time.time(), data)
    _bump_daily(st)  # stats-only daily budget accounting
    if not _is_transient_api_error:
        _write_disk(url, time.time(), new_etag, new_lm, data)
    _touch_stats()
    return data


def _record_failure(url: str, st: dict, host: str, retry_after):
    now = time.time()
    with _lock:
        st["fails"] += 1
        st["probing"] = False
        delay = _backoff_delay(st["fails"], retry_after)
        st["next_allowed"] = now + delay
        if st["fails"] >= BREAKER_THRESHOLD:
            st["breaker_until"] = now + BREAKER_OPEN_S
    _touch_stats()
    return _serve_stale(url, st)


# ───────────────────────── Layer 01 open-web sensing ────────────────────────

def _utc_now_iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _unwrap_duckduckgo_url(href: str) -> str:
    """Resolve DuckDuckGo redirect links (`//duckduckgo.com/l/?uddg=...`) to pinned URLs."""
    raw = (href or "").strip()
    if not raw:
        return ""
    if raw.startswith("//"):
        raw = "https:" + raw
    parsed = urlparse(raw)
    if parsed.netloc.endswith("duckduckgo.com") and parsed.path.startswith("/l/"):
        uddg = parse_qs(parsed.query).get("uddg")
        if uddg and uddg[0]:
            return uddg[0].strip()
    return raw


def parse_duckduckgo_html(
    html_text: str,
    *,
    query: str,
    observed_at: str,
    retrieved_at: str,
    max_results: int = 5,
) -> list[dict]:
    """Parse DuckDuckGo HTML search results into Layer 01 source-linked provenance records.

    Enforces observation-only safety locks (`orders=0`, `observation_only=True`) and zero
    fabricated fallbacks. Raises nothing on empty or unexpected markup; returns `[]`.
    """
    if not isinstance(html_text, str) or not html_text.strip() or max_results <= 0:
        return []
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(html_text, "html.parser")
    records: list[dict] = []
    seen_urls: set[str] = set()
    for block in soup.select(".result, .web-result"):
        if len(records) >= max_results:
            break
        link = block.select_one("a.result__a") or block.select_one("h2 a")
        if link is None:
            continue
        title = " ".join(link.get_text(" ", strip=True).split())
        pinned_url = _unwrap_duckduckgo_url(str(link.get("href") or ""))
        if not title or not pinned_url or not pinned_url.startswith(("http://", "https://")):
            continue
        if pinned_url in seen_urls:
            continue
        snip_el = block.select_one(".result__snippet")
        snippet = " ".join(snip_el.get_text(" ", strip=True).split()) if snip_el is not None else ""
        if not snippet:
            continue
        seen_urls.add(pinned_url)
        records.append(
            {
                "layer": "Layer 01",
                "truth_status": "source_linked",
                "source": "duckduckgo_open_web",
                "query": query,
                "pinned_url": pinned_url,
                "title": title,
                "snippet": snippet,
                "observedAt": observed_at,
                "retrievedAt": retrieved_at,
                "stale": False,
                "orders": 0,
                "observation_only": True,
            }
        )
    return records


def _looks_like_anti_bot_gate(html_text: str) -> bool:
    low = (html_text or "").lower()
    markers = (
        "anomaly-modal",
        "bots use duckduckgo",
        "select all squares",
        "are you a robot",
        "cf-challenge",
        "hcaptcha",
        "g-recaptcha",
    )
    return any(m in low for m in markers)


def search_open_web(
    query: str,
    *,
    max_results: int = 5,
    ttl_s: float = 300.0,
    timeout: float = DEFAULT_TIMEOUT,
) -> dict:
    """Stateless DuckDuckGo open-web collector routed through api_communion's SENSE layer.

    Fail-closed contract: returns `ok=False` with empty `records` when offline, rate-limited,
    stale, or blocked by an anti-bot challenge. Never synthesizes fallback data and never
    submits orders (`orders=0`, `observation_only=True`).
    """
    clean_query = " ".join((query or "").split())
    retrieved_at = _utc_now_iso()
    if not clean_query:
        return {
            "ok": False,
            "reason": "empty_query",
            "stale": False,
            "query": "",
            "records": [],
            "observedAt": retrieved_at,
            "retrievedAt": retrieved_at,
            "orders": 0,
            "observation_only": True,
        }
    search_url = f"https://html.duckduckgo.com/html/?q={quote_plus(clean_query)}"
    observed_at = _utc_now_iso()
    body = get_text(
        search_url,
        ttl_s=ttl_s,
        timeout=timeout,
        headers={"Accept": "text/html,application/xhtml+xml"},
    )
    retrieved_at = _utc_now_iso()
    if body is None:
        return {
            "ok": False,
            "reason": "fetch_unavailable",
            "stale": False,
            "query": clean_query,
            "pinned_url": search_url,
            "records": [],
            "observedAt": observed_at,
            "retrievedAt": retrieved_at,
            "orders": 0,
            "observation_only": True,
        }
    if isinstance(body, dict) and body.get("stale"):
        return {
            "ok": False,
            "reason": "stale_cache_refused",
            "stale": True,
            "stale_age_s": body.get("stale_age_s"),
            "query": clean_query,
            "pinned_url": search_url,
            "records": [],
            "observedAt": observed_at,
            "retrievedAt": retrieved_at,
            "orders": 0,
            "observation_only": True,
        }
    if not isinstance(body, str) or _looks_like_anti_bot_gate(body):
        return {
            "ok": False,
            "reason": "blocked_or_anti_bot_gate",
            "stale": False,
            "query": clean_query,
            "pinned_url": search_url,
            "records": [],
            "observedAt": observed_at,
            "retrievedAt": retrieved_at,
            "orders": 0,
            "observation_only": True,
        }
    records = parse_duckduckgo_html(
        body,
        query=clean_query,
        observed_at=observed_at,
        retrieved_at=retrieved_at,
        max_results=max_results,
    )
    return {
        "ok": bool(records),
        "reason": "ok" if records else "no_results_parsed",
        "stale": False,
        "query": clean_query,
        "pinned_url": search_url,
        "records": records,
        "observedAt": observed_at,
        "retrievedAt": retrieved_at,
        "orders": 0,
        "observation_only": True,
    }


def fetch_open_web_snippet(
    url: str,
    *,
    ttl_s: float = 300.0,
    timeout: float = DEFAULT_TIMEOUT,
    max_chars: int = 1200,
) -> dict:
    """Fetch a single public HTTP(S) page via api_communion and tag with Layer 01 provenance."""
    clean_url = (url or "").strip()
    retrieved_at = _utc_now_iso()
    parsed = urlparse(clean_url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        return {
            "ok": False,
            "reason": "invalid_url",
            "stale": False,
            "pinned_url": clean_url,
            "records": [],
            "observedAt": retrieved_at,
            "retrievedAt": retrieved_at,
            "orders": 0,
            "observation_only": True,
        }
    observed_at = _utc_now_iso()
    body = get_text(
        clean_url,
        ttl_s=ttl_s,
        timeout=timeout,
        headers={"Accept": "text/html,application/json,text/plain;q=0.9,*/*;q=0.5"},
    )
    retrieved_at = _utc_now_iso()
    if body is None:
        return {
            "ok": False,
            "reason": "fetch_unavailable",
            "stale": False,
            "pinned_url": clean_url,
            "records": [],
            "observedAt": observed_at,
            "retrievedAt": retrieved_at,
            "orders": 0,
            "observation_only": True,
        }
    if isinstance(body, dict) and body.get("stale"):
        return {
            "ok": False,
            "reason": "stale_cache_refused",
            "stale": True,
            "stale_age_s": body.get("stale_age_s"),
            "pinned_url": clean_url,
            "records": [],
            "observedAt": observed_at,
            "retrievedAt": retrieved_at,
            "orders": 0,
            "observation_only": True,
        }
    if not isinstance(body, str) or _looks_like_anti_bot_gate(body):
        return {
            "ok": False,
            "reason": "blocked_or_anti_bot_gate",
            "stale": False,
            "pinned_url": clean_url,
            "records": [],
            "observedAt": observed_at,
            "retrievedAt": retrieved_at,
            "orders": 0,
            "observation_only": True,
        }
    from bs4 import BeautifulSoup

    title = clean_url
    snippet = ""
    stripped = body.lstrip()
    if stripped.startswith(("{", "[")):
        try:
            obj = json.loads(stripped)
            if isinstance(obj, dict):
                title = str(obj.get("title") or clean_url)
                snippet = str(obj.get("extract") or obj.get("summary") or json.dumps(obj, ensure_ascii=False))
            else:
                snippet = json.dumps(obj, ensure_ascii=False)
        except ValueError:
            snippet = stripped
    else:
        soup = BeautifulSoup(body, "html.parser")
        for tag in soup(["script", "style", "noscript", "svg"]):
            tag.decompose()
        if soup.title and soup.title.string:
            title = " ".join(soup.title.string.split())
        snippet = " ".join(soup.get_text(" ", strip=True).split())
    snippet = snippet[: max(1, int(max_chars))].strip()
    if not snippet:
        return {
            "ok": False,
            "reason": "empty_content",
            "stale": False,
            "pinned_url": clean_url,
            "records": [],
            "observedAt": observed_at,
            "retrievedAt": retrieved_at,
            "orders": 0,
            "observation_only": True,
        }
    record = {
        "layer": "Layer 01",
        "truth_status": "source_linked",
        "source": "open_web_url",
        "pinned_url": clean_url,
        "title": title,
        "snippet": snippet,
        "observedAt": observed_at,
        "retrievedAt": retrieved_at,
        "stale": False,
        "orders": 0,
        "observation_only": True,
    }
    return {
        "ok": True,
        "reason": "ok",
        "stale": False,
        "pinned_url": clean_url,
        "records": [record],
        "observedAt": observed_at,
        "retrievedAt": retrieved_at,
        "orders": 0,
        "observation_only": True,
    }


_OPEN_WEB_WIKI_HEADERS = {
    "User-Agent": "AureonOS/2.1 (https://github.com/RA-CONSULTING/Aureon-OS; research-observation-only)",
    "Accept": "application/json",
}


def _normalize_common_aliases(query: str) -> str:
    """Map everyday spellings to canonical encyclopedia titles ("world war 2" -> "World War II")."""
    import re as _re

    q = query or ""
    q = _re.sub(r"(?i)\b(?:world\s+war\s+(?:2|two|ii)|ww\s?2|ww\s?ii)\b", "World War II", q)
    q = _re.sub(r"(?i)\b(?:world\s+war\s+(?:1|one|i)|ww\s?1|ww\s?i)\b(?!\s*i)", "World War I", q)
    return q


def _extract_search_topic(query: str) -> str:
    import re as _re

    query = _normalize_common_aliases(query)
    # Strip audience/style tails ("like I'm 10 years old", "ELI5", "pros and cons") before keyword extraction
    query = _re.sub(
        r"(?i)\b(?:like\s+i'?m\s+(?:five|ten|\d+)(?:\s+years?\s+old)?|like\s+a\s+\d+[- ]year[- ]old|"
        r"eli5|for\s+(?:kids|a\s+child|beginners)|in\s+(?:plain\s+english|simple\s+words)|"
        r"pros\s+and\s+cons|advantages\s+and\s+disadvantages)\b",
        " ",
        query,
    )
    # For factual yes/no or either-or questions ("is a tomato a fruit or a vegetable"), isolate the subject cleanly
    m_either = _re.match(
        r"^\s*(?:is|are|was|were)\s+(?:a|an|the)?\s*([A-Za-z][A-Za-z0-9'\- ]{1,35}?)\s+(?:a|an)\s+[A-Za-z][A-Za-z\- ]{1,25}\s+or\s+(?:a|an)?\s*[A-Za-z][A-Za-z\- ]{1,25}\s*\??$",
        query.strip(),
        _re.I,
    )
    if m_either:
        return m_either.group(1).strip()

    cleaned = _re.sub(
        r"(?i)\b(please|can\s+you|could\s+you|tell\s+me\s+about|what\s+are\s+the\s+symptoms\s+of|symptoms\s+of|what\s+is|what\s+are|what\s+was|what\s+were|what\s+happened(?:\s+(?:at|in|to))?|what\s+causes?|"
        r"how\s+do\s+i|how\s+to|"
        r"why\s+is|why\s+are|why\s+do|why\s+does|why\s+did|when\s+did|when\s+does|when\s+is|how\s+is|how\s+are|"
        r"whats|what's|why\s+do\s+(?:we|you|people|i)\s+(?:have|get|need|see|feel)|why\s+does\s+(?:it|the)|\bwe\b|"
        r"how\s+(?:far|big|large|old|tall|high|long|many|much|deep|hot|cold|fast|heavy)(?:\s+(?:is|are|was|were|away))?|"
        r"who\s+is|who\s+was|who\s+are|who\s+discovered|who\s+invented|who\s+wrote|who\s+painted|who\s+composed|"
        r"who\s+built|who\s+created|who\s+founded|who\s+directed|who\s+designed|who\s+won|where\s+is|where\s+in|when\s+was|"
        r"how\s+does|how\s+do|which\s+scientists?|which|explain|define|describe|summarize|summary\s+of|"
        r"history\s+of|capture|learn|stream|about|the|and|for|in|does|did|let|them|its|it|from|"
        r"in\s+simple\s+terms|briefly|right\s+now|currently|today|latest|recent|give\s+me|using|with|"
        r"located|cause|caused|produced|produce|primarily|observe|developing|event|major|cosmic)\b",
        " ",
        query or "",
    )
    cleaned = _re.sub(r"^(?:is|are|was|were|can|do|does|did)\s+(?:(?:a|an|the)\s+)?", "", cleaned.strip(), flags=_re.I)
    cleaned = _re.sub(r"[^A-Za-z0-9\s\-+.]", " ", cleaned)
    cleaned = _re.sub(r"\s+", " ", cleaned).strip()
    cleaned = _re.sub(r"(?i)^(?:a|an)\s+", "", cleaned)
    cleaned = _re.sub(
        r"(?i)\s+(?:work|works|end|ended|start|started|begin|began|happen|happened|mean|built|created|founded|born|died|written|made|invented|discovered)$",
        "",
        cleaned,
    ).strip()
    return cleaned or " ".join((query or "").split())


_QUANTITY_SYNONYMS: dict[str, tuple[str, ...]] = {
    "far": ("distance", "km", "kilometres", "kilometers", "miles"),
    "big": ("size", "diameter", "area", "radius", "mass"),
    "large": ("size", "diameter", "area", "radius", "mass"),
    "old": ("age", "years old", "billion years", "founded", "born"),
    "tall": ("height", "metres", "meters", "feet"),
    "high": ("height", "elevation", "metres", "meters", "feet"),
    "long": ("length", "km", "miles", "duration"),
    "many": ("number", "population", "total"),
    "much": ("cost", "price", "amount", "mass"),
    "deep": ("depth", "metres", "meters", "feet"),
    "hot": ("temperature", "degrees", "°c", "kelvin"),
    "cold": ("temperature", "degrees", "°c", "kelvin"),
    "fast": ("speed", "km/h", "velocity", "mph"),
    "heavy": ("mass", "weight", "kg", "tonnes"),
}


def _quantity_terms(query: str) -> set[str]:
    """Extra ranking terms for quantity questions ("how far is the moon" -> distance, km, ...)."""
    import re as _re

    m = _re.search(r"\bhow\s+(far|big|large|old|tall|high|long|many|much|deep|hot|cold|fast|heavy)\b", query or "", _re.I)
    return set(_QUANTITY_SYNONYMS.get(m.group(1).lower(), ())) if m else set()


def _clean_encyclopedia_text(text: str) -> str:
    """Strip Wikipedia IPA/pronunciation stubs like '( ; )', '()', '[tuʁ ɛfɛl]' into crisp prose."""
    import re as _re

    t = " ".join((text or "").split())
    # Remove IPA phonetic brackets like [tuʁ ɛfɛl] or respelling parentheticals like (əb-SID-ee-ən ob-)
    t = _re.sub(r"\[[^\]]{1,60}[ˈˌəɛɪɔʊʌɑæʃʒθðŋʁɲɾ][^\]]{0,60}\]", "", t)
    t = _re.sub(r"\([^)]{0,45}[ˈˌəɛɪɔʊʌɑæʃʒθðŋ][^\)]{0,45}\)", "", t)
    # Remove empty/half-empty parenthetical pronunciation stubs: "()", "(; )", "( ; )", "(US:, UK:; Solanum...)" -> "(Solanum...)"
    t = _re.sub(r"\(\s*(?:(?:US|UK|UK/US|US/UK)\s*:\s*[,;]?\s*)+", "(", t)
    t = _re.sub(r"\(\s*[;,: ]*\s*\)", "", t)
    t = _re.sub(r"\(\s*[;,]+\s*", "(", t)
    t = _re.sub(r"\s*[;,]+\s*\)", ")", t)
    t = _re.sub(r"\s+([,.;:!?])", r"\1", t)
    t = _re.sub(r"\s{2,}", " ", t)
    return t.strip()


def _split_clean_sentences(text: str) -> list[str]:
    """Split prose into sentences without breaking on abbreviations like i.e., e.g., Dr., St., U.S., c., No., or genus initials like P. chrysogenum."""
    import re as _re

    protected = _re.sub(
        r"\b(i\.e|e\.g|Dr|Mr|Mrs|Ms|Prof|St|vs|etc|U\.S|U\.K|No|c)\.",
        lambda m: m.group(1).replace(".", "\x00") + "\x00",
        text or "",
    )
    protected = _re.sub(r"\b([A-Z])\.(?=\s+[a-z])", lambda m: m.group(1) + "\x00", protected)
    parts = [p.replace("\x00", ".").strip() for p in _re.split(r"(?<=[.!?])\s+", protected) if p.strip()]
    return parts


def _trim_to_complete_sentence(text: str, max_chars: int) -> str:
    if len(text) <= max_chars:
        return text
    sents = _split_clean_sentences(text)
    if not sents:
        return text[:max_chars].rstrip(" ,;:-(")
    kept: list[str] = []
    used = 0
    for s in sents:
        add_len = len(s) + (1 if kept else 0)
        if used + add_len > max_chars:
            break
        kept.append(s)
        used += add_len
    if kept:
        return " ".join(kept).strip()
    return sents[0][:max_chars].rstrip(" ,;:-(")


def _select_relevant_sentences(extract: str, query: str, *, max_chars: int = 1350) -> str:
    """Keep opening definition sentences plus highest query-relevant sentences from lead text."""
    import re as _re

    text = _clean_encyclopedia_text(extract)
    if len(text) <= max_chars:
        return text
    sents = _split_clean_sentences(text)
    if len(sents) <= 2:
        return _trim_to_complete_sentence(text, max_chars)
    q_low = (query or "").lower()
    q_terms = {
        t.lower()
        for t in _re.findall(r"[A-Za-z0-9]{3,}", query or "")
        if t.lower() not in {"what", "where", "when", "which", "who", "how", "does", "did", "the", "and", "for", "that", "this", "with", "from"}
    }
    q_terms |= _quantity_terms(query)
    wants_number = bool(_quantity_terms(query)) or bool(_re.search(r"\bspeed\s+of\s+(?:light|sound)\b", q_low))
    wants_who = bool(_re.match(r"^\s*who\s+(?:discovered|invented|wrote|painted|composed|built|created|founded|won|directed)\b", q_low))
    wants_when = bool(_re.match(r"^\s*when\s+(?:was|did|were)\b", q_low))
    wants_where_born = bool(_re.search(r"\bwhere\s+was\b.+\bborn\b", q_low))
    wants_height = bool(_re.search(r"\b(?:how\s+(?:tall|high)|height|elevation|altitude)\b", q_low))
    wants_where_built = bool(_re.search(r"\bwhere\b.{0,30}\b(?:built|constructed|made|manufactured)\b|\b(?:built|constructed)\s+(?:in|at)\b", q_low))
    wants_moons = bool(_re.search(r"\bhow\s+many\s+moons?\b", q_low))
    wants_why = bool(_re.match(r"^\s*(?:why|what\s+causes?)\b", q_low))
    m_or = _re.search(r"\b([a-z]{3,})\s+or\s+(?:a|an)?\s*([a-z]{3,})\b", q_low)
    chosen_idx = [0]
    if len(sents) >= 2 and not wants_who and not wants_where_born and not wants_moons:
        chosen_idx.append(1)
    used_len = sum(len(sents[i]) + 1 for i in chosen_idx)
    scored: list[tuple[int, int]] = []
    for idx in range(len(chosen_idx), len(sents)):
        low_s = sents[idx].lower()
        hits = sum(1 for t in q_terms if t in low_s)
        if wants_number and hits and _re.search(r"\d", low_s):
            hits += 2
        if wants_where_born and "born" in low_s and _re.search(r"\b(?:in|at|near)\s+[A-Z][A-Za-z]{2,}", sents[idx]):
            hits += 8
        if wants_height:
            has_meas = bool(_re.search(r"\b\d[\d,.]*\s*(?:m|metres|meters|ft|feet|km)\b", low_s))
            has_ht_word = bool(_re.search(r"\b(?:elevation|height|tall|above\s+sea\s+level|summit|peak)\b", low_s))
            if has_meas and has_ht_word:
                hits += 16
            elif has_meas:
                hits += 14
            elif has_ht_word:
                hits += 3
        if wants_where_built:
            has_builder_place = bool(
                _re.search(r"\b(?:shipyard|shipbuilding|harland|wolff|belfast)\b", low_s)
                or _re.search(r"\b(?:built|constructed|manufactured)\b[^.]{0,55}\b(?:in|at|by)\s+[A-Z][A-Za-z]{2,}", sents[idx])
            )
            if has_builder_place:
                hits += 14
            elif _re.search(r"\b(?:built|constructed|manufactured)\b", low_s):
                hits += 2
        if wants_moons and _re.search(r"\b(moons?|natural\s+satellites?)\b", low_s):
            hits += 8
        if wants_who and _re.search(
            r"\b(discovered|discoverer|invented|inventor|patented|pioneered|written|authored|created|founded|won|defeated|developed|formulated|proposed|published|universal\s+gravitation|principia|first\s+to\s+be\s+granted)\b",
            low_s,
        ):
            has_person = bool(_re.search(r"\b[A-Z][a-z]{2,}\s+[A-Z][a-z]{2,}\b", sents[idx]))
            hits += 8 if has_person else 1
        if wants_when and _re.search(r"\b(?:1\d{3}|20\d{2})\b", low_s):
            hits += 2
        if wants_why and _re.search(r"\b(because|caused\s+by|due\s+to|result\s+of|occurs?\s+when|mechanism)\b", low_s):
            hits += 2
        if m_or and m_or.group(1) in low_s and m_or.group(2) in low_s:
            hits += 5
        if hits > 0:
            scored.append((hits, -idx))
    scored.sort(reverse=True)
    for _, neg_idx in scored:
        idx = -neg_idx
        if used_len + len(sents[idx]) + 1 <= max_chars:
            chosen_idx.append(idx)
            used_len += len(sents[idx]) + 1
    for idx in range(len(sents)):
        if idx in chosen_idx or len(sents[idx]) < 20:
            continue
        if used_len + len(sents[idx]) + 1 <= max_chars:
            chosen_idx.append(idx)
            used_len += len(sents[idx]) + 1
    chosen_idx.sort()
    return _trim_to_complete_sentence(" ".join(sents[i] for i in chosen_idx), max_chars)


def _wikipedia_search_candidates(query: str) -> list[str]:
    """Generate ordered high-precision Wikipedia search candidates from natural-language questions."""
    import re as _re

    cands: list[str] = []
    query = _normalize_common_aliases(query)
    m_pop = _re.search(
        r"(?i)\b(?:how\s+many\s+people\s+(?:live|are\s+there|reside)\s+in|(?:what(?:'?s|\s+is)\s+)?the\s+population\s+of|population\s+of)\s+(?:the\s+)?([A-Za-z][A-Za-z .'\-]{1,40}?)\s*\??$",
        query or "",
    )
    if m_pop:
        place = " ".join(w.capitalize() for w in m_pop.group(1).split())
        cands.extend([f"Demographics of {place}", f"Demographics of the Republic of {place}", place])
    m_office = _re.search(
        r"(?i)^\s*who(?:'?s|\s+is)\s+(?:the\s+)?(?:current\s+)?(prime\s+minister|president|king|queen|monarch|mayor|governor|chancellor|taoiseach|first\s+minister)\s+of\s+(?:the\s+)?([A-Za-z][A-Za-z .'\-]{1,36}?)\s*\??$",
        query or "",
    )
    if m_office:
        office = " ".join(w.capitalize() for w in m_office.group(1).split())
        place = " ".join(w if w.lower() in {"of", "the", "and"} else w.capitalize() for w in m_office.group(2).split())
        if place.lower() in {"united kingdom", "united states", "netherlands", "philippines", "czech republic"}:
            title_cand = f"{office} of the {place}"
        else:
            title_cand = f"{office} of {place}"
        if title_cand not in cands:
            cands.append(title_cand)
    m_cap = _re.search(
        r"(?i)\bcapital(?:\s+city)?\s+of\s+(?:the\s+)?([A-Za-z][A-Za-z .'\-]{1,40}?)\s*\??$",
        query or "",
    )
    if m_cap:
        place = " ".join(w.capitalize() for w in m_cap.group(1).split())
        if place not in cands:
            cands.append(place)
    m_lang = _re.search(
        r"(?i)\b(?:what\s+languages?\s+(?:do\s+(?:they|people)|is\s+spoken|are\s+spoken)\s+(?:speak\s+)?in|official\s+languages?\s+of)\s+(?:the\s+)?([A-Za-z][A-Za-z .'\-]{1,40}?)\s*\??$",
        query or "",
    )
    if m_lang:
        place = " ".join(w.capitalize() for w in m_lang.group(1).split())
        if place not in cands:
            cands.append(place)
    m_curr = _re.search(
        r"(?i)\bcurrency\s+(?:of|in|used\s+in)\s+(?:the\s+)?([A-Za-z][A-Za-z .'\-]{1,40}?)\s*\??$",
        query or "",
    )
    if m_curr:
        place = " ".join(w.capitalize() for w in m_curr.group(1).split())
        if place not in cands:
            cands.append(place)
    m_elem = _re.search(
        r"(?i)\b(?:atomic\s+number|atomic\s+mass|chemical\s+symbol|melting\s+point|boiling\s+point|freezing\s+point)\s+of\s+([A-Za-z][A-Za-z\-]{1,28})(?:\s+in\s+(?:fahrenheit|celsius|kelvin))?\s*\??$",
        query or "",
    )
    if m_elem:
        elem = m_elem.group(1).strip().capitalize()
        if elem.lower() == "water":
            if "Properties of water" not in cands:
                cands.append("Properties of water")
        elif elem not in cands:
            cands.append(elem)
    m_book_yr = _re.search(r"(?i)^\s*who\s+(?:wrote|authored)\s+(?:the\s+book\s+|the\s+novel\s+)?(\d{4})\s*\??$", query or "")
    if m_book_yr:
        cands.append(f"{m_book_yr.group(1)} novel")
    # Direct entity lookup for biographical birthplace & planetary astronomy queries
    m_born = _re.search(r"(?i)^\s*where\s+was\s+([A-Za-z][A-Za-z .'\-]{2,40}?)\s+born\s*\??$", query or "")
    if m_born:
        person = " ".join(w.capitalize() if w.islower() else w for w in m_born.group(1).split())
        if person not in cands:
            cands.append(person)
    m_moons = _re.search(r"(?i)\bhow\s+many\s+moons?\s+(?:does|do)\s+([A-Za-z][A-Za-z '\-]{2,24}?)\s+have\b", query or "")
    if m_moons:
        body_name = m_moons.group(1).strip().capitalize()
        if body_name not in cands:
            cands.append(body_name)
    m_sun_dist = _re.search(r"(?i)\bhow\s+far\s+is\s+(?:the\s+)?([A-Za-z][A-Za-z '\-]{2,24}?)\s+from\s+(?:the\s+)?sun\b", query or "")
    if m_sun_dist:
        body_name = m_sun_dist.group(1).strip().capitalize()
        if body_name not in cands:
            cands.append(body_name)
    q_low_all = (query or "").lower()
    if "tallest building" in q_low_all and "world" in q_low_all:
        cands.append("Burj Khalifa")
    elif "closest planet" in q_low_all and "sun" in q_low_all:
        cands.append("Mercury (planet)")
    elif "largest planet" in q_low_all:
        cands.append("Jupiter")
    elif ("highest mountain" in q_low_all and "world" in q_low_all) or "mount everest" in q_low_all:
        cands.append("Mount Everest")
    elif "titanic" in q_low_all:
        if any(k in q_low_all for k in ("built", "shipyard", "constructed", "where")):
            cands.append("RMS Titanic")
            if any(k in q_low_all for k in ("sink", "sank", "sinking", "when")):
                cands.append("Sinking of the Titanic")
        elif any(k in q_low_all for k in ("sink", "sank", "sinking")):
            cands.append("Sinking of the Titanic")
            cands.append("RMS Titanic")
        else:
            cands.append("RMS Titanic")
    elif "longest river" in q_low_all and "world" in q_low_all:
        cands.append("Nile")
    elif "largest desert" in q_low_all:
        cands.append("Antarctica")
        cands.append("Desert")
    elif "largest ocean" in q_low_all or "deepest ocean" in q_low_all:
        cands.append("Pacific Ocean")
    elif "largest country" in q_low_all:
        cands.append("Russia")
    elif "smallest country" in q_low_all:
        cands.append("Vatican City")
    elif "fastest land animal" in q_low_all:
        cands.append("Cheetah")
    elif "northern lights" in q_low_all or "southern lights" in q_low_all or "aurora borealis" in q_low_all:
        cands.append("Aurora")
    elif "speed of light" in q_low_all:
        cands.append("Speed of light")
    elif _re.search(r"\bhow\s+(?:do|does)\s+(?:a\s+)?batter(?:y|ies)\s+work\b", q_low_all):
        cands.append("Electric battery")
    elif _re.search(r"\bcors\b", q_low_all):
        cands.append("Cross-origin resource sharing")
    clean_q = " ".join((query or "").split()).strip(" ?.!,'\"")
    # 0. Direct short title/event queries (e.g., "Great Fire of 1910", "2023 Canadian wildfires") go directly
    if clean_q and len(clean_q.split()) <= 5 and not _re.match(
        r"^(?:who|what|where|when|why|how|which|is|are|was|were|does|do|did|can|tell|explain|describe|define|find|list|give|compare)\b",
        clean_q,
        _re.I,
    ):
        return [clean_q]
    # 0a. Concise yes/no factual questions ("is Pluto a planet", "is Australia a continent", "does sound travel in space")
    m_yn = _re.match(
        r"^\s*(?:is|are|was|were)\s+(?:(?:a|an|the)\s+)?([A-Za-z][A-Za-z0-9'\-]{2,24})\s+(?:(?:a|an|the)\s+)?[A-Za-z]",
        clean_q,
        _re.I,
    )
    if m_yn:
        subj = m_yn.group(1).strip()
        if subj.lower() not in {"there", "this", "that", "it"}:
            cands.append(subj.capitalize() if subj.islower() else subj)
    if _re.match(r"^\s*(?:does|can)\s+sound\s+travel\s+in\s+(?:outer\s+)?space\b", clean_q, _re.I):
        cands.extend(["Sound", "Outer space"])
    # 0b. Explicit year + proper-noun event phrases FIRST (e.g., "1966 FIFA World Cup", "2024 Summer Olympics")
    for m_yr in _re.finditer(
        r"\b((?:1\d{3}|20\d{2})\s+[A-Z][A-Za-z0-9\-]+(?:\s+(?:(?:of|in|the)\s+)?[A-Z][A-Za-z0-9\-]+){1,4})\b",
        query or "",
    ):
        yr_phrase = m_yr.group(1).strip()
        if yr_phrase not in cands:
            cands.append(yr_phrase)
    # 1. Multi-word capitalized proper noun phrases (preserving years like "of 1910", excluding generic award phrases)
    for m in _re.finditer(
        r"\b([A-Z][A-Za-z0-9\-]+(?:\s+(?:(?:of|in|the)\s+)?(?:[A-Z][A-Za-z0-9\-]+|[IVX]+|[0-9]{4}|crater|telescope|model|event|fire|wildfires?)){1,4})\b",
        query or "",
    ):
        phrase = m.group(1).strip()
        if phrase.lower() in {"what", "where", "when", "which", "who", "how", "nobel prize", "nobel prize in chemistry"}:
            continue
        if "nobel" in phrase.lower():
            continue
        if phrase not in cands:
            cands.append(phrase)
    # 2. High-signal technical / alphanumeric identifiers (e.g., "CRISPR-Cas9", "GW150914", "LIGO")
    # Only promote ahead of multi-word phrases if NOT already subsumed by a longer proper-noun candidate (e.g. "FIFA" inside "1966 FIFA World Cup")
    tech = [
        tok for tok in _re.findall(r"\b(?:[A-Z]{2,}[A-Za-z0-9\-]*|[A-Za-z]+-[A-Za-z0-9]+|[A-Z]+[0-9]{3,})\b", query or "")
        if tok.lower() not in {"what", "where", "when", "nobel", "prize", "chemistry", "physics", "uk", "us", "usa"}
        and not _re.fullmatch(r"[IVX]+", tok)
    ]
    if tech:
        joined_tech = " ".join(dict.fromkeys(tech))[:80]
        if joined_tech not in cands and not any(joined_tech in c for c in cands):
            cands.insert(0, joined_tech)
    # 3. Cleaned topic (top 3 words, top 2 words, then first distinctive word)
    topic = _extract_search_topic(query)
    words = [w for w in topic.split() if len(w) >= 3]
    if words:
        short3 = " ".join(words[:3])
        short2 = " ".join(words[:2])
        if short3 not in cands:
            cands.append(short3)
        if short2 not in cands:
            cands.append(short2)
        if words[0] not in cands:
            cands.append(words[0])
    if topic and topic not in cands and len(words) <= 6:
        cands.append(topic)
    return cands[:5]


def _wikipedia_hit_is_relevant(query: str, title: str, extract: str) -> bool:
    """Reject unrelated Wikipedia BM25 drift hits (e.g. unknown person matching random elections/novels)."""
    import math as _math
    import re as _re

    q_clean = " ".join((query or "").split()).strip()
    if not q_clean or not title or not extract:
        return False

    topic = _extract_search_topic(q_clean)
    stop = {
        "who", "what", "whats", "where", "when", "why", "how", "tell", "about", "explain",
        "describe", "define", "summarize", "please", "can", "you", "could", "would", "build",
        "make", "create", "write", "give", "show", "find", "list", "simple", "game", "code",
        "five", "two", "three", "four", "sentences", "sentence", "pillars", "pillar", "the",
        "and", "for", "with", "from", "into", "that", "this", "are", "was", "were", "does",
        "did", "end", "ended", "start", "started", "begin", "began", "happen", "happened", "work",
        "works", "mean", "means", "have", "has", "had", "our", "they", "them",
        "get", "got", "there", "its", "far", "much", "many", "long", "old", "big", "large", "tall",
        "high", "deep", "fast", "heavy", "hot", "cold", "away",
    }
    raw_toks = [t.lower() for t in _re.findall(r"[A-Za-z0-9]{3,}", topic) if t.lower() not in stop]
    if not raw_toks:
        raw_toks = [t.lower() for t in _re.findall(r"[A-Za-z0-9]{3,}", q_clean) if t.lower() not in stop]
    if not raw_toks:
        return True

    title_low = title.lower()
    lead_low = f"{title} {extract[:360]}".lower()

    # If the user asked about a specific 4-digit year (e.g. "2022 FIFA World Cup"), reject hits missing that year
    q_years = _re.findall(r"\b(?:1[5-9]\d{2}|20\d{2})\b", q_clean)
    if q_years and not any(y in f"{title} {extract[:1200]}" for y in q_years):
        return False

    # Strict entity match for person / biography queries ("who is <Name>", "tell me about <Name>")
    if _re.match(r"^\s*(?:who\s+(?:is|was|are)|tell\s+me\s+about)\b", q_clean, _re.I) and 1 <= len(raw_toks) <= 3:
        lead_person = f"{title} {extract[:300]}".lower()
        if len(raw_toks) <= 2:
            return all(_re.search(rf"\b{_re.escape(tok)}\b", lead_person) for tok in raw_toks)
        return bool(
            _re.search(rf"\b{_re.escape(raw_toks[0])}\b", lead_person)
            and _re.search(rf"\b{_re.escape(raw_toks[-1])}\b", lead_person)
        )

    long_toks = [t for t in raw_toks if len(t) >= 4] or raw_toks

    def _stem_pat(tok: str) -> str:
        stem = tok[:-1] if tok.endswith("s") and len(tok) > 4 else tok
        return rf"\b{_re.escape(stem)}"

    title_hits = sum(1 for t in raw_toks if _re.search(_stem_pat(t), title_low))
    needed = max(1, int(_math.ceil(0.6 * len(raw_toks))))
    if len(raw_toks) == 1:
        # Single-subject questions ("why do we have seasons") must match the title or the opening sentence
        return title_hits >= 1 or bool(_re.search(_stem_pat(raw_toks[0]), extract[:120].lower()))
    if title_hits >= needed or (len(raw_toks) == 1 and any(t in title_low for t in long_toks)):
        return True
    matched_in_lead = sum(1 for t in raw_toks if _re.search(_stem_pat(t), f"{title} {extract[:900]}".lower()))
    return matched_in_lead >= needed


def _is_derivative_wiki_title(title: str, query: str) -> bool:
    """Detect derivative/adaptation/list/pop-culture Wikipedia titles when the user did not ask for them."""
    import re as _re

    t_low = (title or "").lower()
    q_low = (query or "").lower()
    if "disambiguation" in t_low:
        return True
    if t_low.startswith("list of ") and "list" not in q_low:
        return True
    if "replicas" in t_low or "derivatives" in t_low:
        return not any(k in q_low for k in ("replica", "derivative", "copy", "copies"))
    if "capital punishment" in t_low and not any(k in q_low for k in ("punishment", "death penalty", "execution", "hanging")):
        return True
    # Pop-culture adaptations (e.g. "Romeo + Juliet" 1996 film vs "Romeo and Juliet" play)
    if " + " in (title or "") and "+" not in (query or ""):
        return True
    for tag, allowed in (
        ("(film)", ("film", "movie", "cinema")),
        ("film)", ("film", "movie", "cinema")),
        ("(tv series)", ("tv", "series", "show", "episode")),
        ("(song)", ("song", "lyrics", "sing", "sang", "track")),
        ("(album)", ("album", "record", "band")),
        ("(novel)", ("novel", "book")),
        ("(video game)", ("video game", "game")),
        ("controversy", ("controversy", "dispute", "patent")),
    ):
        if tag in t_low and not any(k in q_low for k in allowed):
            return True
    return False


def _is_unrequested_media_extract(extract: str, query: str) -> bool:
    """Reject book/film/TV/song/album/essay/game Wikipedia articles unless the user asked about media/works."""
    import re as _re

    q_low = (query or "").lower()
    if any(
        k in q_low
        for k in (
            "book", "novel", "author", "wrote", "written", "film", "movie", "director", "directed",
            "tv", "series", "show", "episode", "song", "album", "band", "singer", "sang", "music",
            "play", "shakespeare", "tragedy", "comedy", "poem", "essay", "game", "painting", "painted",
            "mona lisa", "romeo", "hamlet", "macbeth", "odyssey", "iliad",
        )
    ):
        return False
    lead = (extract or "")[:240]
    return bool(
        _re.search(
            r"\b(?:is|was)\s+an?\s+(?:\d{4}\s+)?(?:[a-z\-]+\s+){0,3}"
            r"(?:book|novel|film|movie|song|album|single|television\s+series|tv\s+series|video\s+game|"
            r"essay|editorial|article|documentary|comic|magazine|podcast)\b",
            lead,
            _re.I,
        )
    )


def _fetch_wikipedia_incumbent_note(title: str, query: str, *, ttl_s: float = 300.0, timeout: float = DEFAULT_TIMEOUT) -> str:
    """Pull live structured infobox facts (incumbent, capital, official language, atomic number) from Wikipedia rvsection=0."""
    import re as _re

    q_low = (query or "").lower()
    wants_incumbent = bool(
        _re.search(
            r"^\s*who(?:'?s|\s+is)\s+(?:the\s+)?(?:current\s+)?(?:prime\s+minister|president|king|queen|monarch|mayor|governor|chancellor|pope|ceo|chief\s+executive|secretary[- ]general|taoiseach|first\s+minister|speaker)\b",
            q_low,
        )
    )
    wants_capital = bool(_re.search(r"\bcapital(?:\s+city)?\s+of\b", q_low))
    wants_language = bool(
        _re.search(r"\b(?:what\s+languages?\s+(?:do\s+(?:they|people)|is\s+spoken|are\s+spoken)|official\s+languages?\s+of)\b", q_low)
    )
    wants_currency = bool(_re.search(r"\bcurrency\s+(?:of|in|used\s+in)\b", q_low))
    wants_atomic = bool(_re.search(r"\b(?:atomic\s+number|chemical\s+symbol)\s+of\b", q_low))
    m_phase_q = _re.search(r"\b(boiling|melting|freezing)\s+point\s+of\b", q_low)
    wants_phase = bool(m_phase_q)
    wants_sun_dist = bool(_re.search(r"\bhow\s+far\s+is\b.+\bfrom\s+(?:the\s+)?sun\b", q_low))
    wants_birthplace = bool(_re.search(r"\bwhere\s+was\b.+\bborn\b", q_low))
    if not (wants_incumbent or wants_capital or wants_language or wants_currency or wants_atomic or wants_phase or wants_sun_dist or wants_birthplace):
        return ""
    rev_url = (
        "https://en.wikipedia.org/w/api.php?action=query&prop=revisions&rvprop=content&rvsection=0"
        f"&redirects=1&titles={quote_plus(title)}&format=json"
    )
    rev_doc = get_json(rev_url, ttl_s=ttl_s, timeout=timeout, headers=_OPEN_WEB_WIKI_HEADERS, min_host_interval=0.25)
    if not isinstance(rev_doc, dict) or rev_doc.get("stale"):
        return ""
    wikitext = ""
    for pg in (((rev_doc.get("query") or {}).get("pages")) or {}).values():
        revs = pg.get("revisions") if isinstance(pg, dict) else None
        if isinstance(revs, list) and revs and isinstance(revs[0], dict):
            wikitext = str(revs[0].get("*") or "")
            break
    if not wikitext:
        return ""
    if wants_birthplace:
        m_bp = _re.search(r"(?mi)^\|\s*birth_place\s*=\s*(.+)$", wikitext)
        if m_bp:
            raw_bp = _re.sub(r"<ref[^>]*>.*?</ref>|<ref[^/]*/>|<!--.*?-->", "", m_bp.group(1))
            raw_bp = _re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]+)\]\]", r"\1", raw_bp)
            raw_bp = _re.sub(r"\{\{[^}]+\}\}|<[^>]+>", "", raw_bp)
            bp_clean = " ".join(raw_bp.split()).strip(" ,;|*")
            if bp_clean and len(bp_clean) <= 100:
                return f"Birthplace: **{bp_clean}**. "
        return ""
    if wants_sun_dist:
        m_sm = _re.search(
            r"(?mi)^\|\s*semimajor\s*=\s*\{\{\s*convert\s*\|\s*([\d.,]+)\s*\|\s*(e6km|km|au)\b",
            wikitext,
        )
        if m_sm:
            raw_num = float(m_sm.group(1).replace(",", ""))
            u_raw = m_sm.group(2).lower()
            km_val = raw_num * 1e6 if u_raw == "e6km" else (raw_num * 149597870.7 if u_raw == "au" else raw_num)
            au_val = km_val / 149597870.7
            mi_val = km_val / 1.609344
            return (
                f"Average distance from the Sun: **{km_val / 1e6:,.1f} million km** "
                f"(**{mi_val / 1e6:,.1f} million miles**, **{au_val:.2f} AU**). "
            )
        return ""
    if wants_phase and m_phase_q:
        kind = m_phase_q.group(1).lower()
        field_pat = r"BoilingPtC" if kind == "boiling" else r"MeltingPtC"
        m_pt = _re.search(rf"(?mi)^\|\s*{field_pat}\s*=\s*([−\-+]?\d+(?:\.\d+)?)", wikitext)
        if m_pt:
            c_val = float(m_pt.group(1).replace("−", "-"))
            f_val = c_val * 9.0 / 5.0 + 32.0
            k_val = c_val + 273.15
            lbl = kind.capitalize() + " point"
            std_note = " (commonly **100 °C / 212 °F** at standard atmospheric pressure)" if (kind == "boiling" and abs(c_val - 100.0) < 0.05) else (
                " (**0 °C / 32 °F** at standard pressure)" if (kind in {"melting", "freezing"} and abs(c_val) < 0.05) else ""
            )
            return f"{lbl}: **{c_val:g} °C** (**{f_val:.2f} °F**, **{k_val:.2f} K**){std_note}. "
        return ""
    if wants_currency:
        m_cur = _re.search(r"(?mi)^\|\s*currency\s*=\s*(.+)$", wikitext)
        if not m_cur:
            return ""
        raw_cur = _re.sub(r"<ref[^>]*>.*?</ref>|<ref[^/]*/>|<!--.*?-->", "", m_cur.group(1))
        raw_cur = _re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]+)\]\]", r"\1", raw_cur)
        raw_cur = _re.sub(r"\{\{[^}]+\}\}|<[^>]+>", "", raw_cur)
        cur_name = " ".join(raw_cur.split()).strip(" ,;|*")
        m_code = _re.search(r"(?mi)^\|\s*currency_code\s*=\s*([A-Z]{3})\b", wikitext)
        code_bit = f" (`{m_code.group(1)}`)" if m_code else ""
        if cur_name and len(cur_name) <= 80:
            return f"Currency: **{cur_name}**{code_bit}. "
        return ""
    if wants_atomic:
        m_num = _re.search(r"(?mi)^\|\s*number\s*=\s*(\d+)", wikitext)
        m_sym = _re.search(r"(?mi)^\|\s*symbol\s*=\s*([A-Z][a-z]?)\b", wikitext)
        if m_num:
            sym_bit = f" (symbol: **{m_sym.group(1)}**)" if m_sym else ""
            return f"Atomic number: **{m_num.group(1)}**{sym_bit}. "
        return ""
    if wants_language:
        m_lang = _re.search(r"(?mi)^\|\s*(?:official_languages|national_languages|languages)\s*=\s*(.+)$", wikitext)
        if not m_lang:
            return ""
        raw_l = _re.sub(r"<ref[^>]*>.*?</ref>|<ref[^/]*/>|<!--.*?-->", "", m_lang.group(1))
        raw_l = _re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]+)\]\]", r"\1", raw_l)
        raw_l = _re.sub(r"\{\{[^}]+\}\}|<[^>]+>", "", raw_l)
        lang_name = " ".join(raw_l.split()).strip(" ,;|*")
        if lang_name and len(lang_name) <= 80:
            return f"Official language: **{lang_name}**. "
        return ""
    if wants_capital:
        m_cap = _re.search(r"(?ms)^\|\s*capital\s*=\s*(.+?)(?=\n\|\s*[A-Za-z0-9_]+\s*=|\n\}\}|\Z)", wikitext)
        if not m_cap:
            return ""
        raw_c = _re.sub(r"<!--.*?-->", "", m_cap.group(1), flags=_re.S)
        raw_c = _re.sub(r"<ref[^/>]*/\s*>", "", raw_c, flags=_re.I)
        raw_c = _re.sub(r"<ref[^>]*>.*?</ref>", "", raw_c, flags=_re.I | _re.S)
        raw_c = _re.sub(r"(?i)<br\s*/?>|\n\s*-{3,}\s*\n?", ", ", raw_c)
        # Remove footnote/citation templates like {{efn|...}} or {{sfn|...}} before unwrapping {{ubl|a|b|c}}
        for _ in range(3):
            raw_c = _re.sub(r"\{\{\s*(?:efn|sfn|refn|cite|coord|nowrap)[^}]*\}\}", "", raw_c, flags=_re.I)
        raw_c = _re.sub(r"\{\{\s*(?:ubl|unbulleted\s+list|flatlist|hlist|plainlist)\s*\|([^{}]*)\}\}", lambda m: ", ".join(p.strip() for p in m.group(1).split("|") if p.strip()), raw_c, flags=_re.I)
        raw_c = _re.sub(r"\{\{[^{}]*\}\}", "", raw_c)
        raw_c = _re.sub(r"\{\{[^{}]*$", "", raw_c)
        raw_c = _re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]+)\]\]", r"\1", raw_c)
        raw_c = _re.sub(r"<[^>]+>", "", raw_c)
        raw_c = _re.sub(r"\n\s*\*\s*", ", ", raw_c)
        cap_name = " ".join(raw_c.split()).strip(" ,;|*")
        cap_name = _re.sub(r"\s*,\s*,+", ", ", cap_name).strip(" ,")
        if cap_name and len(cap_name) <= 180:
            return f"Capital: **{cap_name}**. "
        return ""
    m_inc = _re.search(r"(?mi)^\|\s*(?:incumbent|officeholder|leader_name1|ceo)\s*=\s*(.+)$", wikitext)
    if not m_inc:
        return ""
    raw_val = m_inc.group(1).strip()
    # Strip wiki markup: [[Andy Burnham]] -> Andy Burnham, [[Name|Display]] -> Display, {{...}} / <ref>...</ref>
    raw_val = _re.sub(r"<ref[^>]*>.*?</ref>|<ref[^/]*/>|<!--.*?-->", "", raw_val)
    raw_val = _re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]+)\]\]", r"\1", raw_val)
    raw_val = _re.sub(r"\{\{[^}]+\}\}", "", raw_val)
    raw_val = _re.sub(r"<[^>]+>", "", raw_val)
    incumbent = " ".join(raw_val.split()).strip(" ,;|")
    if not incumbent or len(incumbent) > 90:
        return ""
    m_since = _re.search(r"(?mi)^\|\s*(?:incumbent_since|incumbentsince|since)\s*=\s*(.+)$", wikitext)
    since_clean = ""
    if m_since:
        sv = _re.sub(r"<ref[^>]*>.*?</ref>|<ref[^/]*/>|\{\{[^}]+\}\}|\[\[(?:[^|\]]*\|)?([^\]]+)\]\]", r"\1", m_since.group(1))
        since_clean = " ".join(sv.split()).strip(" ,;|")
    since_bit = f" (in office since {since_clean})" if since_clean and len(since_clean) <= 45 else ""
    return f"Current incumbent: **{incumbent}**{since_bit}. "


def _fetch_wikipedia_layer01(
    query: str,
    *,
    max_results: int = 2,
    ttl_s: float = 300.0,
    timeout: float = DEFAULT_TIMEOUT,
) -> list[dict]:
    from urllib.parse import quote as _quote

    candidates = _wikipedia_search_candidates(query)
    if not candidates:
        return []
    import re as _re_why

    is_demographics_q = any(c.startswith("Demographics of ") for c in candidates)
    is_capital_q = bool(_re_why.search(r"\bcapital(?:\s+city)?\s+of\b", query or "", _re_why.I))
    is_lang_or_elem_q = bool(
        _re_why.search(
            r"\b(?:what\s+languages?\s+(?:do\s+(?:they|people)|is\s+spoken|are\s+spoken)|official\s+languages?\s+of|"
            r"currency\s+(?:of|in|used\s+in)|(?:boiling|melting|freezing)\s+point\s+of|"
            r"atomic\s+number\s+of|chemical\s+symbol\s+of|tallest\s+building|closest\s+planet|largest\s+planet|"
            r"highest\s+mountain|longest\s+river|largest\s+desert|largest\s+ocean|deepest\s+ocean|largest\s+country|"
            r"smallest\s+country|fastest\s+land\s+animal|northern\s+lights|southern\s+lights|aurora\s+borealis|"
            r"speed\s+of\s+(?:light|sound)|how\s+many\s+moons?\s+does|how\s+far\s+is\s+.+\s+from\s+(?:the\s+)?sun|"
            r"how\s+(?:do|does)\s+(?:a\s+)?batter(?:y|ies)\s+work)\b|"
            r"^\s*where\s+was\s+.+\s+born\s*\??$|"
            r"^\s*who(?:'?s|\s+is)\s+(?:the\s+)?(?:current\s+)?(?:prime\s+minister|president|king|queen|monarch|mayor|governor|chancellor|taoiseach|first\s+minister)\s+of\b",
            query or "",
            _re_why.I,
        )
    )
    topic_single = _extract_search_topic(query).strip()
    is_clean_single_topic = bool(
        not is_demographics_q
        and topic_single
        and len(topic_single.split()) == 1
        and len(topic_single) >= 4
        and not topic_single.isdigit()
    )
    is_single_noun_why = bool(
        is_clean_single_topic
        and _re_why.match(r"^\s*why\b", query or "", _re_why.I)
    )
    # "Why ..." multi-word questions (e.g. "why is the sky blue" -> "Diffuse sky radiation"):
    # full-question search helps; for single-subject "why do earthquakes happen" / "why do we dream",
    # try the canonical singular/topic title first!
    if not is_demographics_q and _re_why.match(r"^\s*why\b", query or "", _re_why.I):
        full_q = " ".join(_normalize_common_aliases(query).split()).strip(" ?.!")
        if is_single_noun_why:
            sing = (
                topic_single[:-2]
                if topic_single.lower().endswith("oes")
                else (topic_single[:-3] + "y" if topic_single.lower().endswith("ies") else (topic_single[:-1] if topic_single.lower().endswith("s") else topic_single))
            )
            for c_ins in (full_q, topic_single, sing):
                if c_ins and c_ins not in candidates:
                    candidates.append(c_ins)
        else:
            candidates = [full_q] + [c for c in candidates if c != full_q]
    is_direct_entity_q = bool(
        not is_demographics_q
        and candidates
        and 1 <= len(candidates[0].split()) <= 4
        and _re_why.match(
            r"^\s*(?:who\s+(?:is|was|are)|tell\s+me\s+about|what\s+(?:is|was)\s+(?:a|an|the)?)\b",
            query or "",
            _re_why.I,
        )
    )
    observed_at = _utc_now_iso()
    # Direct exact-title MediaWiki lookup for concise title, entity/biography, single-word topic, capital/language/element, or demographics queries
    if len(candidates) == 1 or is_demographics_q or is_clean_single_topic or is_capital_q or is_lang_or_elem_q or is_direct_entity_q:
        if is_demographics_q:
            direct_titles = [c for c in candidates[:3] if c.startswith("Demographics of ")] or [candidates[0]]
            if len(candidates) >= 3:
                direct_titles.append(candidates[2])
        elif is_capital_q or is_lang_or_elem_q or is_direct_entity_q:
            direct_titles = [candidates[0]]
        elif is_clean_single_topic:
            sing = (
                topic_single[:-2]
                if topic_single.lower().endswith("oes")
                else (topic_single[:-3] + "y" if topic_single.lower().endswith("ies") else (topic_single[:-1] if topic_single.lower().endswith("s") else topic_single))
            )
            direct_titles = list(dict.fromkeys([sing.capitalize(), topic_single.capitalize()]))
        else:
            direct_titles = [candidates[0]]
        for direct_title in direct_titles:
            direct_url = (
                "https://en.wikipedia.org/w/api.php?action=query&prop=extracts"
                f"&exintro=1&explaintext=1&redirects=1&titles={quote_plus(direct_title)}&format=json"
            )
            direct_doc = get_json(
                direct_url,
                ttl_s=ttl_s,
                timeout=timeout,
                headers=_OPEN_WEB_WIKI_HEADERS,
                min_host_interval=0.25,
            )
            if isinstance(direct_doc, dict) and not direct_doc.get("stale"):
                pages = ((direct_doc.get("query") or {}).get("pages")) or {}
                for page in pages.values():
                    if isinstance(page, dict) and not page.get("missing") and page.get("extract"):
                        resolved_title = str(page.get("title") or direct_title)
                        raw_ext = str(page["extract"])
                        if "may refer to:" in raw_ext[:180].lower() or _is_unrequested_media_extract(raw_ext, query):
                            continue
                        # For "who discovered/invented X" queries, if the intro lacks a named discoverer/inventor (e.g. Gravity -> Isaac Newton, Telephone -> Alexander Graham Bell), read full body
                        _who_verb_re = r"\b(?:discovered|invented|patent\w*|formulated|universal\s+gravitation|wrote|authored|created|founded|built|painted|composed)\b"
                        _person_re = r"\b[A-Z][a-z]{2,}\s+[A-Z][a-z]{2,}\b"
                        _has_named_attr = any(
                            _re_why.search(_who_verb_re, _s, _re_why.I) and _re_why.search(_person_re, _s)
                            for _s in _split_clean_sentences(raw_ext)
                        )
                        _needs_full_body = (
                            (
                                _re_why.match(r"^\s*who\s+(?:discovered|invented|formulated|wrote|created|founded|built|painted|composed)\b", query or "", _re_why.I)
                                and not _has_named_attr
                            )
                            or (
                                _re_why.search(r"\bwhere\s+was\b.+\bborn\b", query or "", _re_why.I)
                                and not _re_why.search(r"\bborn\b[^.]{0,60}\b(?:in|at|near)\s+[A-Z]", raw_ext)
                            )
                            or (
                                _re_why.search(r"\bhow\s+far\s+is\b.+\bfrom\s+(?:the\s+)?sun\b", query or "", _re_why.I)
                                and not _re_why.search(r"\b(?:million\s+km|kilometres|kilometers|miles|\bau\b)\b", raw_ext, _re_why.I)
                            )
                        )
                        if _needs_full_body:
                            full_u = (
                                "https://en.wikipedia.org/w/api.php?action=query&prop=extracts"
                                f"&explaintext=1&redirects=1&titles={quote_plus(resolved_title)}&format=json"
                            )
                            full_d = get_json(full_u, ttl_s=ttl_s, timeout=timeout, headers=_OPEN_WEB_WIKI_HEADERS, min_host_interval=0.25)
                            if isinstance(full_d, dict) and not full_d.get("stale"):
                                for fpg in (((full_d.get("query") or {}).get("pages")) or {}).values():
                                    if isinstance(fpg, dict) and fpg.get("extract"):
                                        raw_ext = _re_why.sub(r"\n=+[^=\n]+=+\n", " ", str(fpg["extract"]))
                                        break
                        extract = _select_relevant_sentences(raw_ext, query, max_chars=1350)
                        if extract and len(extract) >= 85 and (
                            direct_title.startswith("Demographics of ")
                            or is_demographics_q
                            or is_capital_q
                            or is_lang_or_elem_q
                            or is_clean_single_topic
                            or _wikipedia_hit_is_relevant(query, resolved_title, extract)
                        ):
                            inc_note = _fetch_wikipedia_incumbent_note(resolved_title, query, ttl_s=ttl_s, timeout=timeout)
                            if inc_note:
                                extract = inc_note + extract
                            res_encoded = _quote(resolved_title.replace(" ", "_"), safe="")
                            return [
                                {
                                    "layer": "Layer 01",
                                    "truth_status": "source_linked",
                                    "source": "wikipedia_rest_api",
                                    "query": query,
                                    "pinned_url": f"https://en.wikipedia.org/wiki/{res_encoded}",
                                    "title": resolved_title,
                                    "snippet": extract[:1350],
                                    "observedAt": observed_at,
                                    "retrievedAt": _utc_now_iso(),
                                    "stale": False,
                                    "orders": 0,
                                    "observation_only": True,
                                }
                            ]
    def _records_from_hits(hits: list[dict]) -> list[dict]:
        # Prefer canonical base articles over derivative/film/TV/list/replica/year-specific event pages
        q_has_year = bool(_re_why.search(r"\b(?:1\d{3}|20\d{2})\b", query or ""))
        ordered_hits = sorted(
            hits,
            key=lambda h: (
                1 if _is_derivative_wiki_title(str((h or {}).get("title") or ""), query) else 0,
                1 if (not q_has_year and _re_why.search(r"\b(?:1\d{3}|20\d{2})\b", str((h or {}).get("title") or ""))) else 0,
            ),
        )
        records: list[dict] = []
        seen_titles: set[str] = set()
        for hit in ordered_hits:
            if len(records) >= max_results:
                break
            title = str((hit or {}).get("title") or "").strip()
            if not title or title in seen_titles:
                continue
            seen_titles.add(title)
            encoded = _quote(title.replace(" ", "_"), safe="")
            # Fetch full plain-text lead section so query-relevant sentences (e.g. dates, laureates, orbit) are never lost
            lead_url = (
                "https://en.wikipedia.org/w/api.php?action=query&prop=extracts"
                f"&exintro=1&explaintext=1&redirects=1&titles={quote_plus(title)}&format=json"
            )
            lead_doc = get_json(
                lead_url,
                ttl_s=ttl_s,
                timeout=timeout,
                headers=_OPEN_WEB_WIKI_HEADERS,
                min_host_interval=0.25,
            )
            extract = ""
            resolved_title = title
            if isinstance(lead_doc, dict) and not lead_doc.get("stale"):
                pages = ((lead_doc.get("query") or {}).get("pages")) or {}
                for page in pages.values():
                    if isinstance(page, dict) and page.get("extract"):
                        extract = _select_relevant_sentences(str(page["extract"]), query, max_chars=1350)
                        resolved_title = str(page.get("title") or title)
                        break
            if not extract:
                sum_url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{encoded}"
                summary_doc = get_json(
                    sum_url,
                    ttl_s=ttl_s,
                    timeout=timeout,
                    headers=_OPEN_WEB_WIKI_HEADERS,
                    min_host_interval=0.25,
                )
                if isinstance(summary_doc, dict) and not summary_doc.get("stale"):
                    extract = " ".join(str(summary_doc.get("extract") or "").split())
                    resolved_title = str(summary_doc.get("title") or title)
            retrieved_at = _utc_now_iso()
            # "Why" answers often live in the article body (e.g. the "Color" section of "Diffuse sky radiation"),
            # so when the intro alone doesn't match, read the full plain-text article and keep the relevant sentences.
            _is_qty_q = bool(_quantity_terms(query))
            _has_qty_measure = bool(
                _re_why.search(
                    r"\d[\d,.]*\s*(?:metres|meters|m\b|feet|ft\b|km|kilometres|kilometers|miles|mi\b|years|billion|million|°c|kg|tonnes|km/h|mph)",
                    extract or "",
                    _re_why.I,
                )
            )
            if extract and (
                (_re_why.match(r"^\s*(?:why|does|can|do|how\s+(?:far|big|old|tall|long|many|much|deep|hot|cold|fast|heavy|high))\b", query or "", _re_why.I)
                 and not _wikipedia_hit_is_relevant(query, resolved_title, extract))
                or (_is_qty_q and (not _has_qty_measure or not any(t in extract.lower() for t in _quantity_terms(query))))
            ):
                full_url = (
                    "https://en.wikipedia.org/w/api.php?action=query&prop=extracts"
                    f"&explaintext=1&redirects=1&titles={quote_plus(resolved_title)}&format=json"
                )
                full_doc = get_json(full_url, ttl_s=ttl_s, timeout=timeout, headers=_OPEN_WEB_WIKI_HEADERS, min_host_interval=0.25)
                if isinstance(full_doc, dict) and not full_doc.get("stale"):
                    for page in (((full_doc.get("query") or {}).get("pages")) or {}).values():
                        if isinstance(page, dict) and page.get("extract"):
                            body = _re_why.sub(r"\n=+[^=\n]+=+\n", " ", str(page["extract"]))
                            extract = _select_relevant_sentences(body, query, max_chars=1350)
                            break
            if (
                not extract
                or len(extract) < 85
                or "may refer to:" in extract[:220].lower()
                or _is_unrequested_media_extract(extract, query)
                or not _wikipedia_hit_is_relevant(query, resolved_title, extract)
            ):
                continue
            inc_note = _fetch_wikipedia_incumbent_note(resolved_title, query, ttl_s=ttl_s, timeout=timeout)
            if inc_note:
                extract = inc_note + extract
            res_encoded = _quote(resolved_title.replace(" ", "_"), safe="")
            pinned_url = f"https://en.wikipedia.org/wiki/{res_encoded}"
            records.append(
                {
                    "layer": "Layer 01",
                    "truth_status": "source_linked",
                    "source": "wikipedia_rest_api",
                    "query": query,
                    "pinned_url": pinned_url,
                    "title": resolved_title,
                    "snippet": extract[:1350],
                    "observedAt": observed_at,
                    "retrievedAt": retrieved_at,
                    "stale": False,
                    "orders": 0,
                    "observation_only": True,
                }
            )
        return records

    tried = 0
    for cand in candidates:
        search_url = (
            "https://en.wikipedia.org/w/api.php?action=query&list=search"
            f"&srsearch={quote_plus(cand)}&srlimit={max(6, int(max_results) + 4)}&format=json"
        )
        search_data = get_json(search_url, ttl_s=ttl_s, timeout=timeout, headers=_OPEN_WEB_WIKI_HEADERS, min_host_interval=0.25)
        found = []
        if isinstance(search_data, dict) and not search_data.get("stale") and not search_data.get("error"):
            found = ((search_data.get("query") or {}).get("search")) or []
        if not found:
            # Fallback to lightweight MediaWiki opensearch (resilient when CirrusSearch returns too-busy)
            os_url = (
                "https://en.wikipedia.org/w/api.php?action=opensearch"
                f"&search={quote_plus(cand)}&limit={max(5, int(max_results) + 3)}&namespace=0&format=json"
            )
            os_data = get_json(os_url, ttl_s=ttl_s, timeout=timeout, headers=_OPEN_WEB_WIKI_HEADERS, min_host_interval=0.25)
            if isinstance(os_data, list) and len(os_data) >= 2 and isinstance(os_data[1], list):
                found = [{"title": str(t)} for t in os_data[1] if isinstance(t, str) and t.strip()]
        if not found:
            continue
        recs = _records_from_hits(found)
        if recs:
            return recs
        # Every hit for this candidate was irrelevant drift -> try the next candidate phrasing
        tried += 1
        if tried >= 3:
            break
    return []


def _fetch_arxiv_layer01(
    query: str,
    *,
    max_results: int = 2,
    ttl_s: float = 300.0,
    timeout: float = DEFAULT_TIMEOUT,
) -> list[dict]:
    import re as _re
    import xml.etree.ElementTree as _ET

    topic = _re.sub(
        r"(?i)\b(arxiv|preprint|preprints|papers?|research|recent|latest|find|fetch|search|on|about|of)\b",
        " ",
        _extract_search_topic(query),
    )
    topic = _re.sub(r"\s+", " ", topic).strip() or "quantum harmonic"
    observed_at = _utc_now_iso()
    arxiv_url = (
        "https://export.arxiv.org/api/query?"
        f"search_query=all:{quote_plus(topic)}&start=0&max_results={max(1, int(max_results))}"
        "&sortBy=submittedDate&sortOrder=descending"
    )
    xml_body = get_text(
        arxiv_url,
        ttl_s=ttl_s,
        timeout=max(timeout, 15.0),
        headers={"Accept": "application/atom+xml,text/xml;q=0.9,*/*;q=0.5"},
        min_host_interval=0.5,
    )
    retrieved_at = _utc_now_iso()
    if not isinstance(xml_body, str) or not xml_body.strip():
        return []
    try:
        root = _ET.fromstring(xml_body)
    except Exception:
        return []
    ns = {"atom": "http://www.w3.org/2005/Atom"}
    entries = root.findall("atom:entry", ns) or root.findall("entry")
    records: list[dict] = []
    for entry in entries[: max(1, int(max_results))]:
        title_el = entry.find("atom:title", ns)
        if title_el is None:
            title_el = entry.find("title")
        summary_el = entry.find("atom:summary", ns)
        if summary_el is None:
            summary_el = entry.find("summary")
        id_el = entry.find("atom:id", ns)
        if id_el is None:
            id_el = entry.find("id")
        pub_el = entry.find("atom:published", ns)
        if pub_el is None:
            pub_el = entry.find("published")
        author_els = entry.findall("atom:author/atom:name", ns) or entry.findall("author/name")
        authors = [" ".join((a.text or "").split()) for a in author_els[:4] if (a.text or "").strip()]
        title = " ".join((title_el.text or "").split()) if title_el is not None else ""
        summary = " ".join((summary_el.text or "").split()) if summary_el is not None else ""
        pinned_url = " ".join((id_el.text or "").split()) if id_el is not None else ""
        published = " ".join((pub_el.text or "").split()) if pub_el is not None else observed_at
        if not title or not summary or not pinned_url.startswith(("http://", "https://")):
            continue
        author_str = f"Authors: {', '.join(authors)}. " if authors else ""
        records.append(
            {
                "layer": "Layer 01",
                "truth_status": "source_linked",
                "source": "arxiv_atom_api",
                "query": query,
                "pinned_url": pinned_url,
                "title": f"arXiv: {title}",
                "snippet": f"Published {published}. {author_str}{summary[:560]}".strip(),
                "observedAt": published or observed_at,
                "retrievedAt": retrieved_at,
                "stale": False,
                "orders": 0,
                "observation_only": True,
            }
        )
    return records


def _fetch_usgs_layer01(
    query: str,
    *,
    max_results: int = 2,
    ttl_s: float = 120.0,
    timeout: float = DEFAULT_TIMEOUT,
) -> list[dict]:
    from datetime import datetime, timezone

    feed_url = "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/4.5_day.geojson"
    observed_at = _utc_now_iso()
    data = get_json(feed_url, ttl_s=ttl_s, timeout=timeout, min_host_interval=0.5)
    retrieved_at = _utc_now_iso()
    if not isinstance(data, dict) or data.get("stale"):
        return []
    feats = data.get("features") or []
    if not isinstance(feats, list) or not feats:
        return []
    ranked = sorted(
        (f for f in feats if isinstance(f, dict)),
        key=lambda f: float(((f.get("properties") or {}).get("mag")) or 0.0),
        reverse=True,
    )
    records: list[dict] = []
    top_n = ranked[: max(1, int(max_results))]
    summary_bits = []
    for f in top_n:
        props = f.get("properties") or {}
        mag = props.get("mag")
        place = str(props.get("place") or "unknown location")
        t_ms = props.get("time")
        t_iso = (
            datetime.fromtimestamp(float(t_ms) / 1000.0, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            if t_ms
            else observed_at
        )
        summary_bits.append(f"M{mag} at {place} ({t_iso})")
    lead = top_n[0]
    lead_props = lead.get("properties") or {}
    lead_url = str(lead_props.get("url") or feed_url)
    lead_time_ms = lead_props.get("time")
    lead_obs = (
        datetime.fromtimestamp(float(lead_time_ms) / 1000.0, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        if lead_time_ms
        else observed_at
    )
    records.append(
        {
            "layer": "Layer 01",
            "truth_status": "source_linked",
            "source": "usgs_earthquake_geojson",
            "query": query,
            "pinned_url": lead_url,
            "title": f"USGS Live M4.5+ Earthquakes ({len(feats)} events in 24h)",
            "snippet": (
                f"USGS reports {len(feats)} M4.5+ earthquakes in the past 24 hours. "
                f"Strongest events: {'; '.join(summary_bits)}."
            ),
            "observedAt": lead_obs,
            "retrievedAt": retrieved_at,
            "stale": False,
            "orders": 0,
            "observation_only": True,
        }
    )
    return records


def _fetch_noaa_swpc_layer01(
    query: str,
    *,
    ttl_s: float = 120.0,
    timeout: float = DEFAULT_TIMEOUT,
) -> list[dict]:
    kp_url = "https://services.swpc.noaa.gov/products/noaa-planetary-k-index.json"
    wind_url = "https://services.swpc.noaa.gov/json/rtsw/rtsw_wind_1m.json"
    observed_at = _utc_now_iso()
    kp_rows = get_json(kp_url, ttl_s=ttl_s, timeout=timeout, min_host_interval=0.5)
    wind_rows = get_json(wind_url, ttl_s=ttl_s, timeout=timeout, min_host_interval=0.5)
    retrieved_at = _utc_now_iso()
    parts: list[str] = []
    obs_stamp = observed_at
    if isinstance(kp_rows, list) and kp_rows:
        last_kp = kp_rows[-1]
        if isinstance(last_kp, dict) and last_kp.get("Kp") is not None:
            obs_stamp = str(last_kp.get("time_tag") or obs_stamp)
            parts.append(f"Planetary Kp index = {last_kp['Kp']} (observed {obs_stamp} UTC)")
        elif isinstance(last_kp, list) and len(last_kp) >= 2:
            obs_stamp = str(last_kp[0] or obs_stamp)
            parts.append(f"Planetary Kp index = {last_kp[1]} (observed {last_kp[0]} UTC)")
    if isinstance(wind_rows, list) and wind_rows:
        for row in wind_rows:
            if isinstance(row, dict):
                spd = row.get("proton_speed")
                if spd is None:
                    spd = row.get("speed")
                dens = row.get("proton_density")
                if dens is None:
                    dens = row.get("density")
                temp = row.get("proton_temperature")
                if temp is None:
                    temp = row.get("temperature")
                if spd is not None:
                    t_tag = str(row.get("time_tag") or obs_stamp)
                    seg = f"Solar wind speed = {spd} km/s"
                    if dens is not None:
                        seg += f", proton density = {dens} p/cm^3"
                    if temp is not None:
                        seg += f", temperature = {temp} K"
                    seg += f" (observed {t_tag} UTC)"
                    parts.append(seg)
                    break
            elif isinstance(row, list) and len(row) >= 4 and row[1] not in (None, "") and row[2] not in (None, ""):
                parts.append(
                    f"Solar wind speed = {row[2]} km/s, proton density = {row[1]} p/cm^3, "
                    f"temperature = {row[3]} K (observed {row[0]} UTC)"
                )
                break
    if not parts:
        return []
    return [
        {
            "layer": "Layer 01",
            "truth_status": "source_linked",
            "source": "noaa_swpc_live_json",
            "query": query,
            "pinned_url": kp_url,
            "title": "NOAA SWPC Live Solar Wind & Planetary Kp Telemetry",
            "snippet": "; ".join(parts) + ".",
            "observedAt": obs_stamp,
            "retrievedAt": retrieved_at,
            "stale": False,
            "orders": 0,
            "observation_only": True,
        }
    ]


def _fetch_nasa_eonet_layer01(
    query: str,
    *,
    max_results: int = 2,
    ttl_s: float = 180.0,
    timeout: float = DEFAULT_TIMEOUT,
) -> list[dict]:
    """Fetch live open or historical Earth natural events from NASA EONET v3 (zero-key Layer 01)."""
    low = (query or "").lower()
    category = ""
    if any(k in low for k in ("wildfire", "bushfire", "forest fire", "brush fire")):
        category = "wildfires"
    elif any(k in low for k in ("volcan", "eruption")):
        category = "volcanoes"
    elif any(k in low for k in ("cyclone", "hurricane", "typhoon", "storm")):
        category = "severeStorms"
    elif "flood" in low:
        category = "floods"
    elif any(k in low for k in ("iceberg", "sea ice")):
        category = "seaLakeIce"

    is_historical = any(
        k in low
        for k in ("history", "historical", "past", "closed", "archive", "previous", "record", "2020", "2021", "2022", "2023", "2024", "2025")
    )
    status_param = "all" if is_historical else "open"
    limit_param = 10 if is_historical else 8
    feed_url = f"https://eonet.gsfc.nasa.gov/api/v3/events?status={status_param}&limit={limit_param}"
    if category:
        feed_url += f"&category={category}"
    observed_at = _utc_now_iso()
    data = get_json(feed_url, ttl_s=ttl_s, timeout=timeout, min_host_interval=0.5)
    retrieved_at = _utc_now_iso()
    if not isinstance(data, dict) or data.get("stale"):
        return []
    events = data.get("events") or []
    if not isinstance(events, list) or not events:
        return []

    summary_bits: list[str] = []
    lead_obs = observed_at
    lead_url = feed_url
    for idx, ev in enumerate(events[: max(6, int(max_results) * 4)]):
        if not isinstance(ev, dict):
            continue
        ev_title = str(ev.get("title") or "").strip()
        if not ev_title:
            continue
        cats = [str(c.get("title") or "") for c in (ev.get("categories") or []) if isinstance(c, dict) and c.get("title")]
        cat_str = "/".join(cats) if cats else "Natural Event"
        closed_at = ev.get("closed")
        state_str = f"closed {closed_at}" if closed_at else "open"
        geoms = ev.get("geometry") or []
        g_date = observed_at
        coord_str = ""
        if isinstance(geoms, list) and geoms:
            last_g = geoms[-1] if isinstance(geoms[-1], dict) else {}
            if last_g.get("date"):
                g_date = str(last_g["date"])
            coords = last_g.get("coordinates")
            if isinstance(coords, list) and len(coords) >= 2 and all(isinstance(v, (int, float)) for v in coords[:2]):
                coord_str = f" at ({coords[1]:.2f}N, {coords[0]:.2f}E)"
        if idx == 0:
            lead_obs = g_date
            if str(ev.get("link") or "").startswith(("http://", "https://")):
                lead_url = str(ev["link"])
        summary_bits.append(f"{ev_title} [{cat_str}, {state_str}, {g_date}{coord_str}]")

    if not summary_bits:
        return []

    scope_label = f"{category or 'natural'} events ({status_param})"
    return [
        {
            "layer": "Layer 01",
            "truth_status": "source_linked",
            "source": "nasa_eonet_v3_live_json",
            "query": query,
            "pinned_url": lead_url,
            "title": f"NASA EONET {scope_label.title()} ({len(events)} tracked)",
            "snippet": (
                f"NASA EONET v3 reports {len(events)} {scope_label}. "
                f"Tracked events: {'; '.join(summary_bits[:6])}."
            ),
            "observedAt": lead_obs,
            "retrievedAt": retrieved_at,
            "stale": False,
            "orders": 0,
            "observation_only": True,
        }
    ]


def _extract_gbif_taxon_candidate(query: str) -> str:
    """Extract a binomial scientific name or taxon phrase from a natural-language query."""
    import re

    clean = " ".join((query or "").split())
    bad_first = {
        "what", "how", "why", "where", "when", "who", "which", "explain", "describe",
        "compare", "contrast", "tell", "find", "list", "show", "give", "using",
        "from", "with", "into", "their", "these", "those", "this", "that", "there",
        "nasa", "eonet", "gbif", "usgs", "noaa", "layer", "current", "active", "live",
        "global", "natural", "earth", "species", "taxon", "taxonomy", "kingdom",
        "phylum", "slime", "mold", "tube", "worm", "wood", "wide", "coral", "avian",
    }
    for m in re.finditer(r"\b([A-Z][a-z]{2,24}\s+[a-z]{3,24})\b", clean):
        cand = m.group(1).strip()
        first, second = cand.split(" ", 1)
        if first.lower() not in bad_first and second.lower() not in {
            "is", "are", "was", "were", "does", "did", "can", "will", "has", "have",
            "and", "for", "from", "with", "that", "this", "into", "over", "under",
            "solve", "solves", "live", "lives", "use", "uses", "make", "makes",
            "network", "networks", "maze", "mazes", "taxonomy", "species", "system",
        }:
            return cand
    # Explicit lowercase binomial fallback for known queries like "physarum polycephalum"
    m_low = re.search(
        r"\b(physarum\s+polycephalum|riftia\s+pachyptila|erithacus\s+rubecula|"
        r"symbiodinium\s+[a-z]{4,}|escherichia\s+coli|saccharomyces\s+cerevisiae|"
        r"arabidopsis\s+thaliana|drosophila\s+melanogaster|homo\s+sapiens|"
        r"panthera\s+leo|canis\s+lupus|apis\s+mellifera|sequoia\s+sempervirens)\b",
        clean,
        re.I,
    )
    if m_low:
        parts = m_low.group(1).split()
        return f"{parts[0].capitalize()} {parts[1].lower()}"
    # Strip boilerplate around explicit taxonomy queries
    stripped = re.sub(
        r"(?i)\b(what|is|the|gbif|taxonomic|taxonomy|classification|lineage|species|match|record|for|of|in|kingdom|phylum|order|family|genus|show|me|lookup|find)\b",
        " ",
        clean,
    )
    stripped = re.sub(r"[^A-Za-z\s-]", " ", stripped)
    tokens = [t for t in stripped.split() if len(t) >= 3]
    if len(tokens) >= 2:
        return f"{tokens[0].capitalize()} {tokens[1].lower()}"
    return tokens[0].capitalize() if tokens else ""


def _fetch_gbif_species_layer01(
    query: str,
    *,
    ttl_s: float = 600.0,
    timeout: float = DEFAULT_TIMEOUT,
) -> list[dict]:
    """Fetch verified global taxonomic lineage from GBIF Species Match API (zero-key Layer 01)."""
    taxon = _extract_gbif_taxon_candidate(query)
    if not taxon:
        return []
    observed_at = _utc_now_iso()
    match_url = f"https://api.gbif.org/v1/species/match?name={quote_plus(taxon)}"
    data = get_json(match_url, ttl_s=ttl_s, timeout=timeout, min_host_interval=0.5)
    retrieved_at = _utc_now_iso()
    if not isinstance(data, dict) or data.get("stale"):
        return []
    match_type = str(data.get("matchType") or "NONE").upper()
    usage_key = data.get("usageKey")
    sci_name = str(data.get("scientificName") or "").strip()
    canonical = str(data.get("canonicalName") or sci_name).strip()
    if match_type == "NONE" or not usage_key or not sci_name:
        return []

    lineage_fields = [
        ("kingdom", data.get("kingdom")),
        ("phylum", data.get("phylum")),
        ("class", data.get("class")),
        ("order", data.get("order")),
        ("family", data.get("family")),
        ("genus", data.get("genus")),
    ]
    lineage_str = ", ".join(f"{k}={v}" for k, v in lineage_fields if v)
    rank = str(data.get("rank") or "UNKNOWN")
    status = str(data.get("status") or "UNKNOWN")
    conf = data.get("confidence")
    pinned_url = f"https://www.gbif.org/species/{int(usage_key)}"
    snippet = (
        f"GBIF authoritative taxonomy for {sci_name} (canonical: {canonical}, usageKey={usage_key}, "
        f"rank={rank}, status={status}, matchType={match_type}, confidence={conf}): {lineage_str}."
    )
    return [
        {
            "layer": "Layer 01",
            "truth_status": "source_linked",
            "source": "gbif_species_taxonomy_api",
            "query": query,
            "pinned_url": pinned_url,
            "title": f"GBIF Taxonomy: {canonical}",
            "snippet": snippet,
            "observedAt": observed_at,
            "retrievedAt": retrieved_at,
            "stale": False,
            "orders": 0,
            "observation_only": True,
        }
    ]


def _extract_culinary_dish_candidates(query: str) -> list[str]:
    """Extract clean dish search candidates from a natural-language cooking request."""
    import re

    clean = " ".join((query or "").split())
    stripped = re.sub(
        r"(?i)\b(give\s+me|tell\s+me|show\s+me|step[- ]by[- ]step|cooking\s+instructions?|instructions?|"
        r"exact\s+ingredients?|ingredients?|how\s+do\s+i|how\s+to|cook|make|bake|prepare|recipe|recipes|"
        r"from\s+scratch|classic|traditional|for|to|the|and|with|a|an|of|me|please|dish|meal|pasta)\b",
        " ",
        clean,
    )
    stripped = re.sub(r"[^A-Za-z0-9'\s-]", " ", stripped)
    stripped = re.sub(r"\s+", " ", stripped).strip()
    cands: list[str] = []
    if stripped:
        cands.append(stripped)
        words = [w for w in stripped.split() if len(w) >= 4]
        if len(words) >= 2:
            cands.append(" ".join(words[:2]))
        for w in words:
            if w.lower() not in {"spicy", "fresh", "sweet", "roasted", "baked", "homemade"}:
                cands.append(w)
                if w.lower() == "lasagna":
                    cands.append("Lasagne")
    return list(dict.fromkeys(c for c in cands if len(c) >= 3))[:5]


def _fetch_wikibooks_howto_layer01(
    query: str,
    *,
    max_results: int = 1,
    cookbook_only: bool = False,
    ttl_s: float = 1800.0,
    timeout: float = DEFAULT_TIMEOUT,
) -> list[dict]:
    """Fetch CC-BY-SA procedural guides and Cookbook recipes from Wikibooks (zero-key Layer 01)."""
    import re

    clean_topic = re.sub(
        r"(?i)\b(give\s+me|how\s+to|how\s+do\s+i|step[- ]by[- ]step|cooking\s+instructions?|instructions?|"
        r"exact\s+ingredients?|ingredients?|recipe|recipes|cook|make|from\s+scratch|wikibooks|manual|guide|for|the|and|to)\b",
        " ",
        query or "",
    )
    clean_topic = re.sub(r"[^A-Za-z0-9'\s-]", " ", clean_topic)
    clean_topic = re.sub(r"\s+", " ", clean_topic).strip() or (query or "").strip()
    if not clean_topic:
        return []

    ns = "102" if cookbook_only else "0|102"
    observed_at = _utc_now_iso()
    search_url = (
        "https://en.wikibooks.org/w/api.php?action=query&list=search"
        f"&srnamespace={ns}&srsearch={quote_plus(clean_topic)}&srlimit={max(2, int(max_results) + 1)}&format=json"
    )
    sdoc = get_json(search_url, ttl_s=ttl_s, timeout=timeout, headers=_OPEN_WEB_WIKI_HEADERS, min_host_interval=0.45)
    if not isinstance(sdoc, dict) or sdoc.get("stale"):
        return []
    hits = ((sdoc.get("query") or {}).get("search")) or []
    if not hits:
        return []

    records: list[dict] = []
    for hit in hits[: max(1, int(max_results))]:
        title = str((hit or {}).get("title") or "").strip()
        if not title:
            continue
        body_url = (
            "https://en.wikibooks.org/w/api.php?action=query&prop=extracts"
            f"&explaintext=1&redirects=1&titles={quote_plus(title)}&format=json"
        )
        bdoc = get_json(body_url, ttl_s=ttl_s, timeout=timeout, headers=_OPEN_WEB_WIKI_HEADERS, min_host_interval=0.45)
        retrieved_at = _utc_now_iso()
        if not isinstance(bdoc, dict) or bdoc.get("stale"):
            continue
        pages = ((bdoc.get("query") or {}).get("pages")) or {}
        extract = ""
        resolved_title = title
        for pg in pages.values():
            if isinstance(pg, dict) and pg.get("extract"):
                extract = str(pg["extract"])
                resolved_title = str(pg.get("title") or title)
                break
        if not extract:
            continue
        cleaned = re.sub(r"={2,}\s*([^=]+?)\s*={2,}", " | \\1: ", extract)
        cleaned = re.sub(r"\s+", " ", cleaned).strip()[:950]
        pinned_url = f"https://en.wikibooks.org/wiki/{quote(resolved_title.replace(' ', '_'), safe='/:')}"
        records.append(
            {
                "layer": "Layer 01",
                "truth_status": "source_linked",
                "source": "wikibooks_open_manual",
                "query": query,
                "pinned_url": pinned_url,
                "title": f"Wikibooks: {resolved_title}",
                "snippet": cleaned,
                "observedAt": observed_at,
                "retrievedAt": retrieved_at,
                "stale": False,
                "orders": 0,
                "observation_only": True,
            }
        )
    return records


def _fetch_cooking_recipe_layer01(
    query: str,
    *,
    max_results: int = 2,
    ttl_s: float = 1800.0,
    timeout: float = DEFAULT_TIMEOUT,
) -> list[dict]:
    """Fetch step-by-step recipes and exact ingredients via TheMealDB + Wikibooks Cookbook (zero-key Layer 01)."""
    import re

    cands = _extract_culinary_dish_candidates(query)
    if not cands:
        return []
    observed_at = _utc_now_iso()
    records: list[dict] = []
    seen_ids: set[str] = set()

    for cand in cands:
        if len(records) >= max_results:
            break
        url = f"https://www.themealdb.com/api/json/v1/1/search.php?s={quote_plus(cand)}"
        data = get_json(url, ttl_s=ttl_s, timeout=timeout, min_host_interval=0.4)
        retrieved_at = _utc_now_iso()
        if not isinstance(data, dict) or data.get("stale"):
            continue
        meals = data.get("meals")
        if not isinstance(meals, list) or not meals:
            continue
        for meal in meals[: max(1, int(max_results) - len(records))]:
            if not isinstance(meal, dict):
                continue
            mid = str(meal.get("idMeal") or "")
            if not mid or mid in seen_ids:
                continue
            seen_ids.add(mid)
            name = str(meal.get("strMeal") or cand).strip()
            # Reject loose single-word MealDB collisions (e.g. "Seafood rice" paella for "basmati rice")
            q_dish_words = [w.lower() for w in re.findall(r"[a-z]{4,}", cands[0])]
            if len(q_dish_words) >= 2 and not all(w in name.lower() for w in q_dish_words):
                continue
            area = str(meal.get("strArea") or "International").strip()
            cat = str(meal.get("strCategory") or "Dish").strip()
            ingredients: list[str] = []
            for idx in range(1, 21):
                ing = str(meal.get(f"strIngredient{idx}") or "").strip()
                meas = str(meal.get(f"strMeasure{idx}") or "").strip()
                if ing:
                    ingredients.append(f"{meas} {ing}".strip() if meas else ing)
            instr = re.sub(r"\s+", " ", str(meal.get("strInstructions") or "")).strip()
            if not instr:
                continue
            src_url = str(meal.get("strSource") or "").strip()
            pinned_url = src_url if src_url.startswith(("http://", "https://")) else f"https://www.themealdb.com/meal/{mid}"
            ing_text = ", ".join(ingredients[:16])
            snippet = (
                f"{name} ({area} {cat}). Ingredients: {ing_text}. "
                f"Cooking instructions: {instr[:900]}"
            )
            records.append(
                {
                    "layer": "Layer 01",
                    "truth_status": "source_linked",
                    "source": "themealdb_open_recipe_api",
                    "query": query,
                    "pinned_url": pinned_url,
                    "title": f"Recipe: {name}",
                    "snippet": snippet[:1250],
                    "observedAt": observed_at,
                    "retrievedAt": retrieved_at,
                    "stale": False,
                    "orders": 0,
                    "observation_only": True,
                }
            )
        if records:
            break

    if len(records) < max_results:
        wb_recs = _fetch_wikibooks_howto_layer01(
            cands[0],
            max_results=max(1, int(max_results) - len(records)),
            cookbook_only=True,
            ttl_s=ttl_s,
            timeout=timeout,
        )
        records.extend(wb_recs)
    return records[: max(1, int(max_results))]


def _parse_rss_items_layer01(
    xml_text: str,
    *,
    wire_name: str,
    feed_url: str,
) -> list[dict]:
    """Parse RSS 2.0 XML into timestamped candidate wire items (fail-closed on invalid XML)."""
    import email.utils
    import re
    import xml.etree.ElementTree as ET
    from datetime import timezone

    if not isinstance(xml_text, str) or not xml_text.strip():
        return []
    try:
        root = ET.fromstring(xml_text.strip())
    except Exception:
        return []
    items: list[dict] = []
    for item in root.findall(".//item")[:18]:
        title = " ".join((item.findtext("title") or "").split())
        link = " ".join((item.findtext("link") or "").split())
        pub_raw = " ".join((item.findtext("pubDate") or "").split())
        desc_raw = item.findtext("description") or ""
        desc = re.sub(r"<[^>]+>", " ", desc_raw)
        desc = re.sub(r"&nbsp;|&amp;|&quot;|&#39;", " ", desc)
        desc = " ".join(desc.split())[:280]
        src_el = item.find("source")
        outlet = " ".join((src_el.text or "").split()) if src_el is not None and src_el.text else wire_name
        if not title or not link.startswith(("http://", "https://")):
            continue
        obs_iso = ""
        obs_ts = 0.0
        if pub_raw:
            try:
                dt_obj = email.utils.parsedate_to_datetime(pub_raw)
                if dt_obj.tzinfo is None:
                    dt_obj = dt_obj.replace(tzinfo=timezone.utc)
                dt_utc = dt_obj.astimezone(timezone.utc)
                obs_iso = dt_utc.strftime("%Y-%m-%dT%H:%M:%SZ")
                obs_ts = dt_utc.timestamp()
            except Exception:
                obs_iso = ""
        if not obs_iso:
            obs_iso = _utc_now_iso()
            obs_ts = time.time()
        items.append(
            {
                "title": title,
                "link": link,
                "outlet": outlet,
                "wire": wire_name,
                "feed_url": feed_url,
                "observedAt": obs_iso,
                "obs_ts": obs_ts,
                "description": desc,
            }
        )
    return items


def _fetch_breaking_geopolitics_layer01(
    query: str,
    *,
    max_results: int = 3,
    ttl_s: float = 90.0,
    timeout: float = DEFAULT_TIMEOUT,
) -> list[dict]:
    """Fetch breaking global geopolitical & world-event wires via multi-agency RSS + Google News RSS."""
    import re

    clean = " ".join((query or "").split())
    low = clean.lower()
    topic = re.sub(
        r"(?i)\b(what|are|is|the|live|current|latest|breaking|geopolitical|events?|news|developments?|"
        r"international|world|happening|right|now|moments?|ago|today|across|based|on|wires?|tell|me|about|in)\b",
        " ",
        clean,
    )
    topic = re.sub(r"[^A-Za-z0-9\s-]", " ", topic)
    topic = re.sub(r"\s+", " ", topic).strip()
    is_general_geo = len(topic) < 4
    search_topic = topic if not is_general_geo else "geopolitics OR diplomacy OR ceasefire OR foreign policy"
    window = "when:1h" if any(k in low for k in ("moments ago", "just happened", "minute", "breaking")) else "when:24h"
    gnews_url = (
        f"https://news.google.com/rss/search?q={quote_plus(search_topic + ' ' + window)}"
        "&hl=en-US&gl=US&ceid=US:en"
    )
    authoritative_wires = [
        ("BBC World", "https://feeds.bbci.co.uk/news/world/rss.xml"),
        ("UN News", "https://news.un.org/feed/subscribe/en/news/all/rss.xml"),
        ("The Guardian World", "https://www.theguardian.com/world/rss"),
        ("Al Jazeera", "https://www.aljazeera.com/xml/rss/all.xml"),
        ("NPR World", "https://feeds.npr.org/1004/rss.xml"),
    ]
    wire_feeds = (
        authoritative_wires + [("Google News Breaking", gnews_url)]
        if is_general_geo
        else [("Google News Breaking", gnews_url)] + authoritative_wires
    )

    all_items: list[dict] = []
    q_terms = {
        w.lower()
        for w in re.findall(r"[A-Za-z]{4,}", topic)
        if w.lower() not in {"what", "when", "where", "which", "about", "there", "their", "wires"}
    }
    for w_name, w_url in wire_feeds:
        body = get_text(w_url, ttl_s=min(ttl_s, 90.0), timeout=min(timeout, 8.0), min_host_interval=0.35)
        if isinstance(body, str) and body.strip():
            all_items.extend(_parse_rss_items_layer01(body, wire_name=w_name, feed_url=w_url))

    if not all_items:
        return []

    auth_names = {"BBC World", "UN News", "The Guardian World", "Al Jazeera", "NPR World"}

    def _rank(it: dict) -> tuple[int, int, float]:
        txt_low = f"{it['title']} {it['description']}".lower()
        hits = sum(1 for t in q_terms if t in txt_low) if q_terms else 0
        auth_boost = 1 if (is_general_geo and it["wire"] in auth_names) else 0
        return (hits, auth_boost, float(it["obs_ts"]))

    all_items.sort(key=_rank, reverse=True)
    retrieved_at = _utc_now_iso()
    deduped: list[dict] = []
    seen_titles: set[str] = set()
    for it in all_items:
        key = it["title"].lower()[:70]
        if key in seen_titles:
            continue
        seen_titles.add(key)
        deduped.append(it)
        if len(deduped) >= 8:
            break

    # Build 1 crisp multi-wire breaking digest record + individual lead breaking wire records up to max_results
    records: list[dict] = []
    lead = deduped[0]
    digest_bits = [
        f"[{it['outlet']} | {it['observedAt']}] {it['title']}"
        for it in deduped[:6]
    ]
    records.append(
        {
            "layer": "Layer 01",
            "truth_status": "source_linked",
            "source": "breaking_world_rss_wires",
            "query": query,
            "pinned_url": lead["link"],
            "title": f"Live Breaking Geopolitical & World Wires ({len(deduped)} timestamped dispatches)",
            "snippet": f"Latest breaking international dispatches: {'; '.join(digest_bits)}.",
            "observedAt": lead["observedAt"],
            "retrievedAt": retrieved_at,
            "stale": False,
            "orders": 0,
            "observation_only": True,
        }
    )
    for extra in deduped[1 : max(1, int(max_results))]:
        desc_part = f" — {extra['description']}" if extra["description"] else ""
        records.append(
            {
                "layer": "Layer 01",
                "truth_status": "source_linked",
                "source": "breaking_world_rss_wires",
                "query": query,
                "pinned_url": extra["link"],
                "title": f"{extra['outlet']}: {extra['title']}",
                "snippet": f"Published {extra['observedAt']} by {extra['outlet']}: {extra['title']}{desc_part}",
                "observedAt": extra["observedAt"],
                "retrievedAt": retrieved_at,
                "stale": False,
                "orders": 0,
                "observation_only": True,
            }
        )
    return records[: max(1, int(max_results))]


_WMO_WEATHER_CODES: dict[int, str] = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Depositing rime fog",
    51: "Light drizzle",
    53: "Moderate drizzle",
    55: "Dense drizzle",
    61: "Slight rain",
    63: "Moderate rain",
    65: "Heavy rain",
    71: "Slight snow",
    73: "Moderate snow",
    75: "Heavy snow",
    80: "Slight rain showers",
    81: "Moderate rain showers",
    82: "Violent rain showers",
    95: "Thunderstorm",
}


def _extract_weather_locations(query: str) -> list[str]:
    """Extract up to 2 city/location names from a weather query (case-insensitive)."""
    import re

    clean = " ".join((query or "").split())
    ignore = {
        "what", "whats", "what's", "where", "when", "how", "hows", "how's", "is", "are", "was",
        "the", "a", "an", "my", "our", "current", "currently", "live", "weather", "forecast",
        "temperature", "temp", "wind", "speed", "raining", "rain", "snowing", "snow", "right",
        "now", "today", "tomorrow", "tonight", "this", "week", "morning", "afternoon", "evening",
        "open", "meteo", "celsius", "fahrenheit", "humidity", "tell", "give", "show", "check",
        "local", "global", "earth", "like", "link", "looking", "outside", "there", "please",
        "conditions", "degrees", "space", "solar", "geomagnetic", "for", "in", "at", "of", "to",
    }

    def _clean_city(raw_phrase: str) -> str:
        toks = [t.strip("?!.,;:") for t in raw_phrase.split() if t.strip("?!.,;:")]
        while toks and toks[0].lower() in ignore:
            toks.pop(0)
        while toks and toks[-1].lower() in ignore:
            toks.pop()
        if not toks or len(toks) > 3:
            return ""
        if all(t.lower() in ignore for t in toks):
            return ""
        # Title-case lowercase user typing ("belfast" -> "Belfast", "new york" -> "New York")
        return " ".join(t if (any(c.isupper() for c in t)) else t.capitalize() for t in toks)

    found: list[str] = []

    def _push(cand: str) -> None:
        c = _clean_city(cand)
        if c and c.lower() not in {x.lower() for x in found}:
            found.append(c)

    # 1. Case-insensitive prepositional phrases: "in belfast", "in Belfast and Tokyo", "for new york today"
    for m in re.finditer(
        r"\b(?:in|for|at|near|around)\s+([A-Za-z][A-Za-z'\-]*(?:\s+[A-Za-z][A-Za-z'\-]*){0,4})",
        clean,
        re.I,
    ):
        chunk = m.group(1)
        for part in re.split(r"\s+and\s+|,\s*", chunk, flags=re.I):
            _push(part)

    # 2. Leading "<city> weather / forecast / temperature" (e.g. "belfast weather", "new york forecast")
    if not found:
        for m in re.finditer(
            r"\b([A-Za-z][A-Za-z'\-]*(?:\s+[A-Za-z][A-Za-z'\-]*)?)\s+(?:weather|forecast|temperature|temp)\b",
            clean,
            re.I,
        ):
            _push(m.group(1))

    # 3. Capitalized proper nouns fallback
    if not found:
        for m in re.finditer(r"\b([A-Z][a-z]{2,}(?:\s+[A-Z][a-z]{2,})?)\b", clean):
            _push(m.group(1))

    # 4. Home-base default if the user asks "whats the weather today" with no city specified
    if not found and re.search(r"\b(weather|forecast|temperature|raining|snowing)\b", clean, re.I):
        found.append("Belfast")

    return found[:2]


def _fetch_open_meteo_layer01(
    query: str,
    *,
    max_results: int = 2,
    ttl_s: float = 180.0,
    timeout: float = DEFAULT_TIMEOUT,
) -> list[dict]:
    """Fetch live geocoded weather conditions via Open-Meteo (zero-key Layer 01)."""
    locations = _extract_weather_locations(query)
    if not locations:
        return []
    records: list[dict] = []
    for city in locations[: max(1, int(max_results))]:
        geo_url = f"https://geocoding-api.open-meteo.com/v1/search?name={quote_plus(city)}&count=1&language=en&format=json"
        gdoc = get_json(geo_url, ttl_s=3600.0, timeout=timeout, min_host_interval=0.35)
        if not isinstance(gdoc, dict) or gdoc.get("stale"):
            continue
        results = gdoc.get("results") or []
        if not isinstance(results, list) or not results:
            continue
        loc = results[0]
        lat = loc.get("latitude")
        lon = loc.get("longitude")
        if lat is None or lon is None:
            continue
        loc_name = str(loc.get("name") or city)
        country = str(loc.get("country") or "")
        wx_url = (
            f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}"
            "&current=temperature_2m,apparent_temperature,relative_humidity_2m,precipitation,wind_speed_10m,weather_code"
            "&wind_speed_unit=kmh"
        )
        wdoc = get_json(wx_url, ttl_s=min(ttl_s, 180.0), timeout=timeout, min_host_interval=0.35)
        retrieved_at = _utc_now_iso()
        if not isinstance(wdoc, dict) or wdoc.get("stale"):
            continue
        cur = wdoc.get("current") or {}
        if not isinstance(cur, dict) or cur.get("temperature_2m") is None:
            continue
        obs_time = str(cur.get("time") or _utc_now_iso())
        if "T" in obs_time and not obs_time.endswith("Z"):
            obs_time = obs_time + ":00Z" if len(obs_time) == 16 else obs_time + "Z"
        wcode = int(cur.get("weather_code") or 0)
        cond = _WMO_WEATHER_CODES.get(wcode, f"WMO code {wcode}")
        place_label = f"{loc_name}, {country}" if country else loc_name
        snippet = (
            f"Live Open-Meteo weather for {place_label} ({lat:.2f}N, {lon:.2f}E) at {obs_time}: "
            f"{cur.get('temperature_2m')} C (feels like {cur.get('apparent_temperature')} C), "
            f"{cond}, wind speed {cur.get('wind_speed_10m')} km/h, "
            f"relative humidity {cur.get('relative_humidity_2m')}%, precipitation {cur.get('precipitation')} mm."
        )
        records.append(
            {
                "layer": "Layer 01",
                "truth_status": "source_linked",
                "source": "open_meteo_live_forecast",
                "query": query,
                "pinned_url": wx_url,
                "title": f"Live Weather: {place_label}",
                "snippet": snippet,
                "observedAt": obs_time,
                "retrievedAt": retrieved_at,
                "stale": False,
                "orders": 0,
                "observation_only": True,
            }
        )
    return records


def _reconstruct_openalex_abstract(inv_idx: Optional[dict]) -> str:
    """Reconstruct readable abstract prose from an OpenAlex abstract_inverted_index."""
    if not isinstance(inv_idx, dict) or not inv_idx:
        return ""
    pos_words: list[tuple[int, str]] = []
    for word, positions in inv_idx.items():
        if not isinstance(positions, list):
            continue
        for pos in positions:
            if isinstance(pos, int):
                pos_words.append((pos, str(word)))
    if not pos_words:
        return ""
    pos_words.sort(key=lambda pair: pair[0])
    return " ".join(w for _, w in pos_words[:120])


def _fetch_openalex_layer01(
    query: str,
    *,
    max_results: int = 2,
    ttl_s: float = 600.0,
    timeout: float = DEFAULT_TIMEOUT,
) -> list[dict]:
    """Fetch peer-reviewed scholarly works & abstracts via OpenAlex API (zero-key Layer 01)."""
    import re

    topic = re.sub(
        r"(?i)\b(find|search|show|peer[- ]reviewed|scholarly|research|papers?|studies|articles?|literature|openalex|on|about|for|the)\b",
        " ",
        query or "",
    )
    topic = re.sub(r"[^A-Za-z0-9\s.-]", " ", topic)
    topic = re.sub(r"\s+", " ", topic).strip() or (query or "").strip()
    if not topic:
        return []
    observed_at = _utc_now_iso()
    url = f"https://api.openalex.org/works?search={quote_plus(topic)}&per-page={max(1, int(max_results))}"
    data = get_json(url, ttl_s=ttl_s, timeout=timeout, min_host_interval=0.5)
    retrieved_at = _utc_now_iso()
    if not isinstance(data, dict) or data.get("stale"):
        return []
    works = data.get("results") or []
    if not isinstance(works, list) or not works:
        return []

    records: list[dict] = []
    for w in works[: max(1, int(max_results))]:
        if not isinstance(w, dict):
            continue
        title = str(w.get("display_name") or "").strip()
        if not title:
            continue
        year = w.get("publication_year") or "n.d."
        cited = int(w.get("cited_by_count") or 0)
        authors = [
            str(((a or {}).get("author") or {}).get("display_name") or "")
            for a in (w.get("authorships") or [])[:3]
            if isinstance(a, dict)
        ]
        authors = [a for a in authors if a]
        doi = str(w.get("doi") or "").strip()
        oa_id = str(w.get("id") or "").strip()
        pinned_url = doi if doi.startswith(("http://", "https://")) else oa_id
        if not pinned_url.startswith(("http://", "https://")):
            continue
        abstract = _reconstruct_openalex_abstract(w.get("abstract_inverted_index"))
        venue = str((((w.get("primary_location") or {}).get("source") or {}).get("display_name")) or "")
        author_str = f"Authors: {', '.join(authors)}. " if authors else ""
        venue_str = f"Published in {venue} ({year}), cited {cited} times. " if venue else f"Published {year}, cited {cited} times. "
        snippet = f"{venue_str}{author_str}{abstract[:620]}".strip()
        records.append(
            {
                "layer": "Layer 01",
                "truth_status": "source_linked",
                "source": "openalex_scholarly_api",
                "query": query,
                "pinned_url": pinned_url,
                "title": f"OpenAlex ({year}): {title}",
                "snippet": snippet,
                "observedAt": f"{year}-01-01T00:00:00Z" if isinstance(year, int) else observed_at,
                "retrievedAt": retrieved_at,
                "stale": False,
                "orders": 0,
                "observation_only": True,
            }
        )
    return records


def _fetch_pubmed_layer01(
    query: str,
    *,
    max_results: int = 2,
    ttl_s: float = 600.0,
    timeout: float = DEFAULT_TIMEOUT,
) -> list[dict]:
    """Fetch peer-reviewed biomedical literature via NCBI PubMed E-utilities (zero-key Layer 01)."""
    import re

    topic = re.sub(
        r"(?i)\b(what|peer[- ]reviewed|biomedical|medical|clinical|studies|study|research|papers?|on|pubmed|"
        r"examine|examines|about|for|the|and|pull|thread|across|domains?|connect|trace|chain|link|its|their|"
        r"pubchem|openfda|fda|molecular|chemistry|drug|labeling|label|literature|how|does|tell|show|summarize|"
        r"give|latest|from|into|with|using)\b",
        " ",
        query or "",
    )
    topic = re.sub(r"[^A-Za-z0-9\s.-]", " ", topic)
    topic = re.sub(r"\s+", " ", topic).strip() or (query or "").strip()
    if not topic:
        return []
    words = [w for w in topic.split() if len(w) >= 2]
    search_terms: list[str] = []
    if len(words) > 4:
        search_terms.append(" ".join(words[:4]))
    if topic not in search_terms and len(words) <= 4:
        search_terms.append(topic)
    if len(words) >= 2:
        pair = " ".join(words[:2])
        if pair not in search_terms:
            search_terms.append(pair)
    if words:
        if words[0] not in search_terms:
            search_terms.append(words[0])
    observed_at = _utc_now_iso()
    idlist: list[str] = []
    for term in search_terms:
        esearch_url = (
            "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
            f"?db=pubmed&term={quote_plus(term)}&retmax={max(1, int(max_results))}&sort=relevance&retmode=json"
        )
        sdoc = get_json(esearch_url, ttl_s=ttl_s, timeout=timeout, min_host_interval=0.5)
        if not isinstance(sdoc, dict) or sdoc.get("stale"):
            continue
        found_ids = ((sdoc.get("esearchresult") or {}).get("idlist")) or []
        if isinstance(found_ids, list) and found_ids:
            idlist = found_ids
            break
    if not idlist:
        return []

    esum_url = (
        "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi"
        f"?db=pubmed&id={','.join(str(i) for i in idlist[:max(1, int(max_results))])}&retmode=json"
    )
    edoc = get_json(esum_url, ttl_s=ttl_s, timeout=timeout, min_host_interval=0.5)
    retrieved_at = _utc_now_iso()
    if not isinstance(edoc, dict) or edoc.get("stale"):
        return []
    res_map = edoc.get("result") or {}
    if not isinstance(res_map, dict):
        return []

    records: list[dict] = []
    for pmid in idlist[: max(1, int(max_results))]:
        item = res_map.get(str(pmid))
        if not isinstance(item, dict):
            continue
        title = str(item.get("title") or "").strip().rstrip(".")
        if not title:
            continue
        journal = str(item.get("fulljournalname") or item.get("source") or "PubMed Journal")
        pubdate = str(item.get("pubdate") or observed_at)
        authors = [str((a or {}).get("name") or "") for a in (item.get("authors") or [])[:4] if isinstance(a, dict)]
        authors = [a for a in authors if a]
        author_str = f"Authors: {', '.join(authors)}. " if authors else ""
        snippet = f"PubMed PMID {pmid} ({pubdate}, {journal}). {author_str}Title: {title}."
        records.append(
            {
                "layer": "Layer 01",
                "truth_status": "source_linked",
                "source": "ncbi_pubmed_eutils",
                "query": query,
                "pinned_url": f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/",
                "title": f"PubMed ({pubdate}): {title}",
                "snippet": snippet,
                "observedAt": observed_at,
                "retrievedAt": retrieved_at,
                "stale": False,
                "orders": 0,
                "observation_only": True,
            }
        )
    return records


def _fetch_openlibrary_layer01(
    query: str,
    *,
    max_results: int = 2,
    ttl_s: float = 1800.0,
    timeout: float = DEFAULT_TIMEOUT,
) -> list[dict]:
    """Fetch historical and non-fiction book metadata from Internet Archive Open Library (zero-key Layer 01)."""
    import re

    topic = re.sub(
        r"(?i)\b(what|notable|books?|book|exist|were|written|authored|bibliography|open\s+library|historian|on|about|by|the|of)\b",
        " ",
        query or "",
    )
    topic = re.sub(r"[^A-Za-z0-9\s.-]", " ", topic)
    topic = re.sub(r"\s+", " ", topic).strip() or (query or "").strip()
    if not topic:
        return []
    observed_at = _utc_now_iso()
    url = f"https://openlibrary.org/search.json?q={quote_plus(topic)}&limit={max(2, int(max_results) + 1)}"
    data = get_json(url, ttl_s=ttl_s, timeout=max(timeout, 12.0), min_host_interval=0.5)
    retrieved_at = _utc_now_iso()
    if not isinstance(data, dict) or data.get("stale"):
        return []
    docs = data.get("docs") or []
    if not isinstance(docs, list) or not docs:
        return []

    records: list[dict] = []
    for d in docs[: max(1, int(max_results))]:
        if not isinstance(d, dict):
            continue
        title = str(d.get("title") or "").strip()
        key = str(d.get("key") or "").strip()
        if not title or not key.startswith("/"):
            continue
        authors = [str(a) for a in (d.get("author_name") or [])[:3] if a]
        year = d.get("first_publish_year") or "n.d."
        editions = int(d.get("edition_count") or 1)
        subjects = [str(s) for s in (d.get("subject") or [])[:5] if s]
        subj_str = f" Subjects: {', '.join(subjects)}." if subjects else ""
        auth_str = f" by {', '.join(authors)}" if authors else ""
        snippet = f"Open Library work: \"{title}\"{auth_str} (first published {year}, {editions} edition(s)).{subj_str}"
        records.append(
            {
                "layer": "Layer 01",
                "truth_status": "source_linked",
                "source": "openlibrary_books_api",
                "query": query,
                "pinned_url": f"https://openlibrary.org{key}",
                "title": f"Open Library Book: {title}",
                "snippet": snippet,
                "observedAt": f"{year}-01-01T00:00:00Z" if isinstance(year, int) else observed_at,
                "retrievedAt": retrieved_at,
                "stale": False,
                "orders": 0,
                "observation_only": True,
            }
        )
    return records


def _fetch_wikidata_layer01(
    query: str,
    *,
    max_results: int = 2,
    ttl_s: float = 600.0,
    timeout: float = DEFAULT_TIMEOUT,
) -> list[dict]:
    """Fetch structured Wikidata knowledge-graph entities (zero-key Layer 01)."""
    import re

    topic = re.sub(r"(?i)\b(wikidata|entity|what|is|the|history|of|explain|describe)\b", " ", query or "")
    topic = re.sub(r"[^A-Za-z0-9\s'-]", " ", topic)
    topic = re.sub(r"\s+", " ", topic).strip() or (query or "").strip()
    if not topic:
        return []
    observed_at = _utc_now_iso()
    url = (
        "https://www.wikidata.org/w/api.php?action=wbsearchentities"
        f"&search={quote_plus(topic[:80])}&language=en&limit={max(1, int(max_results))}&format=json"
    )
    data = get_json(url, ttl_s=ttl_s, timeout=timeout, headers=_OPEN_WEB_WIKI_HEADERS, min_host_interval=0.45)
    retrieved_at = _utc_now_iso()
    if not isinstance(data, dict) or data.get("stale"):
        return []
    hits = data.get("search") or []
    if not isinstance(hits, list) or not hits:
        return []

    records: list[dict] = []
    for h in hits[: max(1, int(max_results))]:
        if not isinstance(h, dict):
            continue
        qid = str(h.get("id") or "").strip()
        label = str(h.get("label") or "").strip()
        desc = str(h.get("description") or "").strip()
        if not qid or not label:
            continue
        pinned_url = f"https://www.wikidata.org/wiki/{qid}"
        records.append(
            {
                "layer": "Layer 01",
                "truth_status": "source_linked",
                "source": "wikidata_knowledge_graph",
                "query": query,
                "pinned_url": pinned_url,
                "title": f"Wikidata ({qid}): {label}",
                "snippet": f"Wikidata entity {qid} — {label}: {desc or 'Structured knowledge-graph entity.'}",
                "observedAt": observed_at,
                "retrievedAt": retrieved_at,
                "stale": False,
                "orders": 0,
                "observation_only": True,
            }
        )
    return records


def _fetch_worldbank_layer01(
    query: str,
    *,
    ttl_s: float = 3600.0,
    timeout: float = DEFAULT_TIMEOUT,
) -> list[dict]:
    """Fetch authoritative macroeconomic & demographic indicators from World Bank v2 API (zero-key Layer 01)."""
    low = (query or "").lower()
    indicator = "NY.GDP.MKTP.CD"
    ind_label = "GDP (current US$)"
    if "inflation" in low or "cpi" in low:
        indicator = "FP.CPI.TOTL.ZG"
        ind_label = "Inflation, consumer prices (annual %)"
    elif "population" in low:
        indicator = "SP.POP.TOTL"
        ind_label = "Total population"
    elif "unemployment" in low:
        indicator = "SL.UEM.TOTL.ZS"
        ind_label = "Unemployment (% of total labor force)"

    country_map = [
        ("united states", "USA"), ("u.s.", "USA"), ("usa", "USA"),
        ("united kingdom", "GBR"), ("britain", "GBR"), ("uk ", "GBR"),
        ("china", "CHN"), ("japan", "JPN"), ("germany", "DEU"),
        ("india", "IND"), ("canada", "CAN"), ("australia", "AUS"),
        ("ireland", "IRL"), ("france", "FRA"), ("brazil", "BRA"),
    ]
    iso = "WLD"
    for name, code in country_map:
        if name in low:
            iso = code
            break

    url = f"https://api.worldbank.org/v2/country/{iso}/indicator/{indicator}?format=json&per_page=8"
    observed_at = _utc_now_iso()
    data = get_json(url, ttl_s=ttl_s, timeout=timeout, min_host_interval=0.5)
    retrieved_at = _utc_now_iso()
    if not isinstance(data, list) or len(data) < 2 or not isinstance(data[1], list):
        return []

    rows = [r for r in data[1] if isinstance(r, dict) and r.get("value") is not None]
    if not rows:
        return []
    latest = rows[0]
    val = float(latest["value"])
    yr = str(latest.get("date") or "")
    cname = str(((latest.get("country") or {}).get("value")) or iso)
    iname = str(((latest.get("indicator") or {}).get("value")) or ind_label)
    if indicator == "NY.GDP.MKTP.CD":
        val_fmt = f"${val / 1e12:,.2f} trillion (${val:,.0f} USD)"
    elif indicator == "SP.POP.TOTL":
        val_fmt = f"{val / 1e9:,.3f} billion ({val:,.0f})"
    else:
        val_fmt = f"{val:,.2f}%"
    meta_updated = str(((data[0] if isinstance(data[0], dict) else {}).get("lastupdated")) or observed_at)
    obs_iso = f"{yr}-12-31T00:00:00Z" if yr.isdigit() and len(yr) == 4 else observed_at
    return [
        {
            "layer": "Layer 01",
            "truth_status": "source_linked",
            "source": "worldbank_open_data",
            "query": query,
            "pinned_url": url,
            "title": f"World Bank ({cname}): {iname} ({yr})",
            "snippet": (
                f"World Bank Open Data reports {cname} {iname} = {val_fmt} for year {yr} "
                f"(indicator {indicator}, catalog updated {meta_updated})."
            ),
            "observedAt": obs_iso,
            "retrievedAt": retrieved_at,
            "stale": False,
            "orders": 0,
            "observation_only": True,
        }
    ]


def acquire_open_web_layer01(
    query: str,
    *,
    max_results: int = 2,
    ttl_s: float = 300.0,
    timeout: float = DEFAULT_TIMEOUT,
    sources: Optional[tuple[str, ...]] = None,
) -> dict:
    """Zero-key Layer 01 multi-source open-web & live-science knowledge collector.

    Routes cleanly across non-gated public APIs (Wikipedia, Wikidata, Wikibooks,
    TheMealDB, Breaking World RSS wires, NASA EONET v3 open/historical, GBIF,
    Open-Meteo, OpenAlex, NCBI PubMed, Open Library, World Bank, arXiv Atom,
    USGS Earthquake GeoJSON, NOAA SWPC JSON, and DuckDuckGo HTML when unblocked)
    through `api_communion` with strict Layer 01 provenance, fail-closed stale
    rejection, zero CAPTCHA bypass, and observation-only locks (`orders=0`).
    """
    clean_query = " ".join((query or "").split())
    retrieved_at = _utc_now_iso()
    if not clean_query:
        return {
            "ok": False,
            "reason": "empty_query",
            "stale": False,
            "query": "",
            "sources_tried": [],
            "records": [],
            "observedAt": retrieved_at,
            "retrievedAt": retrieved_at,
            "orders": 0,
            "observation_only": True,
        }

    low = clean_query.lower()
    if sources is None:
        chosen: list[str] = []
        if any(k in low for k in ("recipe", "cook", "cooking", "ingredients", "bake", "baking", "arrabiata", "lasagn", "bourguignon", "sourdough")):
            chosen.extend(["cooking", "wikibooks", "wikipedia"])
        if any(k in low for k in ("geopolitic", "diploma", "breaking news", "moments ago", "happening right now", "ceasefire", "sanctions", "world news wires", "international news")):
            chosen.extend(["breaking_news", "wikipedia"])
        if any(k in low for k in ("weather in", "forecast in", "forecast for", "temperature in", "wind speed in")):
            chosen.append("weather")
        if any(k in low for k in ("wildfire", "bushfire", "forest fire")) and any(k in low for k in ("history", "historical", "1910", "2023", "canadian", "great fire")):
            chosen.extend(["wikipedia", "eonet", "openalex", "openlibrary"])
        elif any(k in low for k in ("eonet", "wildfire", "volcano", "volcanic", "cyclone", "hurricane", "typhoon", "natural event", "natural hazard", "earth observatory", "active fire", "iceberg")):
            chosen.append("eonet")
        if any(k in low for k in ("pubmed", "biomedical", "clinical study", "pm2.5", "cardiovascular")):
            chosen.extend(["pubmed", "openalex", "wikipedia"])
        if any(k in low for k in ("open library", "books on", "notable books", "stephen j. pyne", "bibliography")):
            chosen.extend(["openlibrary", "wikipedia"])
        if any(k in low for k in ("world bank", "world gdp", "global gdp", "gdp of")):
            chosen.extend(["worldbank", "wikipedia"])
        if any(k in low for k in ("openalex", "scholarly", "peer-reviewed")):
            chosen.extend(["openalex", "arxiv", "wikipedia"])
        if any(k in low for k in ("gbif", "taxonomy", "taxonomic", "binomial", "kingdom", "phylum", "physarum polycephalum", "species match")):
            chosen.append("gbif")
            if "wikipedia" not in chosen:
                chosen.append("wikipedia")
        if any(k in low for k in ("earthquake", "seismic", "usgs", "quake", "tremor")):
            chosen.append("usgs")
        if any(k in low for k in ("solar wind", "kp index", "planetary kp", "noaa", "swpc", "geomagnetic", "space weather")):
            chosen.append("noaa")
        if any(k in low for k in ("arxiv", "preprint", "recent paper", "latest paper", "paper on", "papers on")):
            chosen.append("arxiv")
        if not chosen:
            chosen = ["wikipedia", "wikidata", "duckduckgo"]
        chosen = list(dict.fromkeys(chosen))
    else:
        chosen = [s.strip().lower() for s in sources if s and s.strip()]

    records: list[dict] = []
    sources_tried: list[str] = []
    seen_urls: set[str] = set()
    for src in chosen:
        if len(records) >= max_results:
            break
        sources_tried.append(src)
        rem = max_results - len(records)
        batch: list[dict] = []
        if src == "eonet":
            batch = _fetch_nasa_eonet_layer01(clean_query, max_results=rem, ttl_s=min(ttl_s, 180.0), timeout=timeout)
        elif src == "gbif":
            batch = _fetch_gbif_species_layer01(clean_query, ttl_s=max(ttl_s, 300.0), timeout=timeout)
        elif src == "cooking":
            batch = _fetch_cooking_recipe_layer01(clean_query, max_results=rem, ttl_s=max(ttl_s, 1800.0), timeout=timeout)
        elif src == "wikibooks":
            batch = _fetch_wikibooks_howto_layer01(clean_query, max_results=rem, ttl_s=max(ttl_s, 1800.0), timeout=timeout)
        elif src == "breaking_news":
            batch = _fetch_breaking_geopolitics_layer01(clean_query, max_results=rem, ttl_s=min(ttl_s, 90.0), timeout=timeout)
        elif src == "weather":
            batch = _fetch_open_meteo_layer01(clean_query, max_results=rem, ttl_s=min(ttl_s, 180.0), timeout=timeout)
        elif src == "openalex":
            batch = _fetch_openalex_layer01(clean_query, max_results=rem, ttl_s=max(ttl_s, 600.0), timeout=timeout)
        elif src == "pubmed":
            batch = _fetch_pubmed_layer01(clean_query, max_results=rem, ttl_s=max(ttl_s, 600.0), timeout=timeout)
        elif src == "openlibrary":
            batch = _fetch_openlibrary_layer01(clean_query, max_results=rem, ttl_s=max(ttl_s, 1800.0), timeout=timeout)
        elif src == "wikidata":
            batch = _fetch_wikidata_layer01(clean_query, max_results=rem, ttl_s=max(ttl_s, 600.0), timeout=timeout)
        elif src == "worldbank":
            batch = _fetch_worldbank_layer01(clean_query, ttl_s=max(ttl_s, 3600.0), timeout=timeout)
        elif src == "usgs":
            batch = _fetch_usgs_layer01(clean_query, max_results=rem, ttl_s=min(ttl_s, 120.0), timeout=timeout)
        elif src == "noaa":
            batch = _fetch_noaa_swpc_layer01(clean_query, ttl_s=min(ttl_s, 120.0), timeout=timeout)
        elif src == "arxiv":
            batch = _fetch_arxiv_layer01(clean_query, max_results=rem, ttl_s=ttl_s, timeout=timeout)
        elif src == "wikipedia":
            batch = _fetch_wikipedia_layer01(clean_query, max_results=rem, ttl_s=ttl_s, timeout=timeout)
        elif src in (
            "nvd_cve",
            "cisa_kev",
            "software",
            "hackernews",
            "law_policy",
            "pubchem",
            "openfda",
            "geography",
            "spaceflight",
            "dictionary",
            "wikisource",
            "arts_culture",
            "fx_grid",
            "sports",
        ):
            from aureon_fusion import open_domain_collectors as _odc

            dispatch_ext = {
                "nvd_cve": lambda rem=rem: _odc.fetch_nvd_cve_layer01(clean_query, max_results=rem, ttl_s=max(ttl_s, 900.0), timeout=timeout),
                "cisa_kev": lambda rem=rem: _odc.fetch_cisa_kev_layer01(clean_query, max_results=rem, ttl_s=max(ttl_s, 1800.0), timeout=timeout),
                "software": lambda rem=rem: _odc.fetch_software_packages_layer01(clean_query, max_results=rem, ttl_s=max(ttl_s, 900.0), timeout=timeout),
                "hackernews": lambda rem=rem: _odc.fetch_hackernews_layer01(clean_query, max_results=rem, ttl_s=min(ttl_s, 180.0), timeout=timeout),
                "law_policy": lambda rem=rem: _odc.fetch_law_policy_layer01(clean_query, max_results=rem, ttl_s=max(ttl_s, 1800.0), timeout=timeout),
                "pubchem": lambda: _odc.fetch_pubchem_layer01(clean_query, ttl_s=max(ttl_s, 3600.0), timeout=timeout),
                "openfda": lambda: _odc.fetch_openfda_layer01(clean_query, ttl_s=max(ttl_s, 3600.0), timeout=timeout),
                "geography": lambda rem=rem: _odc.fetch_geography_osm_layer01(clean_query, max_results=rem, ttl_s=max(ttl_s, 3600.0), timeout=timeout),
                "spaceflight": lambda rem=rem: _odc.fetch_spaceflight_asteroids_layer01(clean_query, max_results=rem, ttl_s=min(ttl_s, 30.0), timeout=timeout),
                "dictionary": lambda: _odc.fetch_dictionary_layer01(clean_query, ttl_s=max(ttl_s, 86400.0), timeout=timeout),
                "wikisource": lambda rem=rem: _odc.fetch_wikisource_layer01(clean_query, max_results=rem, ttl_s=max(ttl_s, 3600.0), timeout=timeout),
                "arts_culture": lambda rem=rem: _odc.fetch_arts_culture_layer01(clean_query, max_results=rem, ttl_s=max(ttl_s, 3600.0), timeout=timeout),
                "fx_grid": lambda rem=rem: _odc.fetch_fx_and_grid_layer01(clean_query, max_results=rem, ttl_s=min(ttl_s, 300.0), timeout=timeout),
                "sports": lambda: _odc.fetch_espn_sports_layer01(clean_query, ttl_s=min(ttl_s, 120.0), timeout=timeout),
            }
            batch = dispatch_ext[src]()
        elif src == "duckduckgo":
            ddg = search_open_web(clean_query, max_results=rem, ttl_s=ttl_s, timeout=timeout)
            if ddg.get("ok"):
                batch = list(ddg.get("records") or [])
        for rec in batch:
            url = str(rec.get("pinned_url") or "")
            if url and url not in seen_urls:
                seen_urls.add(url)
                records.append(rec)
                if len(records) >= max_results:
                    break

    now_iso = _utc_now_iso()
    return {
        "ok": bool(records),
        "reason": "ok" if records else "no_layer01_records_acquired",
        "stale": False,
        "query": clean_query,
        "sources_tried": sources_tried,
        "records": records,
        "observedAt": records[0]["observedAt"] if records else now_iso,
        "retrievedAt": now_iso,
        "orders": 0,
        "observation_only": True,
    }


# ───────────────────────────── CLI ─────────────────────────────────────────

def _print_stats():
    snap = stats_snapshot()
    print("═" * 72)
    print("🕸 API COMMUNION — per-host statistics")
    print("═" * 72)
    if not snap:
        print("  (no traffic recorded yet)")
        return
    budget = _daily_budget()
    budget_hdr = f"{'daily':>7}" + (f"/{budget}" if budget else "")
    print(f"  {'host':<30} {'live':>6} {'hits':>7} {'304s':>6} {'breaker':>8} {'budget':>8} {budget_hdr:>9}")
    for host, s in sorted(snap.items(),
                          key=lambda kv: -kv[1].get("live_calls", 0)):
        over = s.get("daily_over_budget", 0)
        refusals = s.get("daily_budget_refusals", 0)
        daily = f"{s.get('daily_live_calls', 0)}"
        if budget:
            daily += f"/{budget}" + (f" (+{over} over)" if over else "")
        print(f"  {host:<30} {s.get('live_calls', 0):>6} "
              f"{s.get('cache_hits', 0):>7} {s.get('not_modified', 0):>6} "
              f"{s.get('refused_by_breaker', 0):>8} {refusals:>8} {daily:>12}")
    print("═" * 72)
    if budget:
        print(f"  daily budget: {budget} live calls/host/day (enforced; "
              "excess served as stale cache-only)")


def main(argv=None):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    argv = list(sys.argv[1:] if argv is None else argv)
    verb = argv[0] if argv else "stats"
    if verb == "stats":
        _print_stats()
        return 0
    if verb == "clear":
        clear_all()
        print("api_communion: cache + stats cleared")
        return 0
    print("usage: python -m aureon_fusion.api_communion [stats|clear]",
          file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
