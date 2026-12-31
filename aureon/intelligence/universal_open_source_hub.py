"""Universal Open-Source Data Source Hub & Live WebSocket/SSE Multiplexer for Aureon-OS.

Unifies 20 zero-key open-source REST APIs, RSS/Atom wires, Server-Sent Event streams,
and public WebSockets into a single Layer 01 (`source_linked`) ingestion hub:
  - Autonomous domain routing from wildfire history & cooking instructions to live
    geopolitical events happening moments ago, city weather, scholarly literature,
    biomedical studies, historical books, global macroeconomics, and live streams.
  - Real-time background & on-demand multiplexer for 5 zero-key live streams:
      1. Wikimedia Global RecentChanges SSE (`stream.wikimedia.org`)
      2. Bluesky Jetstream Public Firehose WebSocket (`jetstream2.us-east.bsky.network`)
      3. Binance Public MiniTicker WebSocket (`stream.binance.com:9443`)
      4. Kraken Public Spot/Gold WebSocket v2 (`ws.kraken.com/v2`)
      5. Coinbase Exchange Public Ticker WebSocket (`ws-feed.exchange.coinbase.com`)
  - Folds every acquired Layer 01 record through Ogham32 5-bit SWAR -> 36-channel
    Fresnel OCDM -> singleton `_chirp_bus` -> 64-bit Godel-Prime Physarum Mycelia
    and publishes receipts onto `ThoughtBus`.

Observation-only invariant enforced throughout (`orders=0`, `observation_only=True`).
"""

from __future__ import annotations

try:
    from aureon.core.aureon_baton_link import link_system as _baton_link

    _baton_link(__name__)
except Exception:
    pass

import json
import logging
import re
import threading
import time
import urllib.request
from collections import deque
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional, Sequence

logger = logging.getLogger("aureon.intelligence.universal_open_source_hub")

HUB_USER_AGENT = "AureonOS-UniversalOpenSourceHub/2.1 (+https://github.com/RA-CONSULTING/Aureon-OS; observation-only)"

OPEN_SOURCE_PROVIDER_CATALOG: list[dict[str, Any]] = [
    # 15 Zero-Key REST / RSS / Atom Layer 01 APIs
    {
        "id": "wikipedia",
        "registry_id": "wikipedia_rest",
        "name": "Wikipedia Encyclopedia & History API",
        "protocol": "REST_JSON",
        "domain": "encyclopedia_history",
        "endpoint": "https://en.wikipedia.org/w/api.php",
        "zero_key": True,
    },
    {
        "id": "wikidata",
        "registry_id": "wikidata_entities",
        "name": "Wikidata Structured Knowledge Graph",
        "protocol": "REST_JSON",
        "domain": "knowledge_graph",
        "endpoint": "https://www.wikidata.org/w/api.php",
        "zero_key": True,
    },
    {
        "id": "wikibooks",
        "registry_id": "wikibooks_howto",
        "name": "Wikibooks Cookbook & Procedural Manuals",
        "protocol": "REST_JSON",
        "domain": "cooking_howto",
        "endpoint": "https://en.wikibooks.org/w/api.php",
        "zero_key": True,
    },
    {
        "id": "cooking",
        "registry_id": "themealdb_open",
        "name": "TheMealDB Open Culinary Recipe Database",
        "protocol": "REST_JSON",
        "domain": "cooking_howto",
        "endpoint": "https://www.themealdb.com/api/json/v1/1/search.php",
        "zero_key": True,
    },
    {
        "id": "breaking_news",
        "registry_id": "breaking_world_rss",
        "name": "Multi-Wire Breaking Geopolitical RSS (Google News, BBC, UN, Guardian, Al Jazeera, NPR)",
        "protocol": "RSS_XML",
        "domain": "geopolitics_breaking",
        "endpoint": "https://feeds.bbci.co.uk/news/world/rss.xml",
        "zero_key": True,
    },
    {
        "id": "eonet",
        "registry_id": "nasa_eonet_v3",
        "name": "NASA EONET v3 Natural Events (Open & Historical Wildfires/Volcanoes/Storms)",
        "protocol": "REST_JSON",
        "domain": "wildfire_hazard_history",
        "endpoint": "https://eonet.gsfc.nasa.gov/api/v3/events",
        "zero_key": True,
    },
    {
        "id": "weather",
        "registry_id": "open_meteo",
        "name": "Open-Meteo Global Geocoding & Live Weather Forecast",
        "protocol": "REST_JSON",
        "domain": "weather_live",
        "endpoint": "https://api.open-meteo.com/v1/forecast",
        "zero_key": True,
    },
    {
        "id": "openalex",
        "registry_id": "openalex_works",
        "name": "OpenAlex Global Scholarly Works (250M+ Papers)",
        "protocol": "REST_JSON",
        "domain": "scholarly_openalex",
        "endpoint": "https://api.openalex.org/works",
        "zero_key": True,
    },
    {
        "id": "pubmed",
        "registry_id": "pubmed_ncbi",
        "name": "NCBI PubMed Biomedical Literature (E-utilities)",
        "protocol": "REST_JSON",
        "domain": "biomedical_pubmed",
        "endpoint": "https://eutils.ncbi.nlm.nih.gov/entrez/eutils",
        "zero_key": True,
    },
    {
        "id": "openlibrary",
        "registry_id": "openlibrary_books",
        "name": "Internet Archive Open Library Book Catalog",
        "protocol": "REST_JSON",
        "domain": "books_bibliography",
        "endpoint": "https://openlibrary.org/search.json",
        "zero_key": True,
    },
    {
        "id": "worldbank",
        "registry_id": "worldbank_open",
        "name": "World Bank Open Macroeconomic Indicators",
        "protocol": "REST_JSON",
        "domain": "macro_worldbank",
        "endpoint": "https://api.worldbank.org/v2",
        "zero_key": True,
    },
    {
        "id": "arxiv",
        "registry_id": "arxiv_atom",
        "name": "arXiv Open-Access Scientific Preprints",
        "protocol": "ATOM_XML",
        "domain": "scholarly_openalex",
        "endpoint": "https://export.arxiv.org/api/query",
        "zero_key": True,
    },
    {
        "id": "gbif",
        "registry_id": "gbif_species",
        "name": "GBIF Global Biodiversity Taxonomy API",
        "protocol": "REST_JSON",
        "domain": "biodiversity_gbif",
        "endpoint": "https://api.gbif.org/v1/species/match",
        "zero_key": True,
    },
    {
        "id": "usgs",
        "registry_id": "usgs_earthquake",
        "name": "USGS Live Earthquake Hazards GeoJSON",
        "protocol": "REST_JSON",
        "domain": "seismic_usgs",
        "endpoint": "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/4.5_day.geojson",
        "zero_key": True,
    },
    {
        "id": "noaa",
        "registry_id": "noaa_swpc",
        "name": "NOAA SWPC Space Weather & Solar Wind JSON",
        "protocol": "REST_JSON",
        "domain": "space_weather_noaa",
        "endpoint": "https://services.swpc.noaa.gov/products/noaa-planetary-k-index.json",
        "zero_key": True,
    },
    # +20 Extended Zero-Key REST & Atom Layer 01 APIs (Full 24-Domain Coverage)
    {
        "id": "nvd_cve",
        "registry_id": "nvd_cve",
        "name": "NIST National Vulnerability Database CVE 2.0",
        "protocol": "REST_JSON",
        "domain": "cybersecurity_cve",
        "endpoint": "https://services.nvd.nist.gov/rest/json/cves/2.0",
        "zero_key": True,
    },
    {
        "id": "cisa_kev",
        "registry_id": "cisa_kev",
        "name": "CISA Known Exploited Vulnerabilities Catalog",
        "protocol": "REST_JSON",
        "domain": "cybersecurity_cve",
        "endpoint": "https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json",
        "zero_key": True,
    },
    {
        "id": "github_repos",
        "registry_id": "github_public",
        "name": "GitHub Public Repositories Search API",
        "protocol": "REST_JSON",
        "domain": "software_packages_tech",
        "endpoint": "https://api.github.com/search/repositories",
        "zero_key": True,
    },
    {
        "id": "pypi_packages",
        "registry_id": "pypi_registry",
        "name": "Python Package Index (PyPI) JSON API",
        "protocol": "REST_JSON",
        "domain": "software_packages_tech",
        "endpoint": "https://pypi.org/pypi",
        "zero_key": True,
    },
    {
        "id": "npm_packages",
        "registry_id": "npm_registry",
        "name": "npm Open Package Registry Search API",
        "protocol": "REST_JSON",
        "domain": "software_packages_tech",
        "endpoint": "https://registry.npmjs.org/-/v1/search",
        "zero_key": True,
    },
    {
        "id": "hackernews",
        "registry_id": "hackernews_algolia",
        "name": "Hacker News Algolia Live Tech & Engineering API",
        "protocol": "REST_JSON",
        "domain": "software_packages_tech",
        "endpoint": "https://hn.algolia.com/api/v1/search_by_date",
        "zero_key": True,
    },
    {
        "id": "federal_register",
        "registry_id": "us_federal_register",
        "name": "U.S. Federal Register Legal & Regulatory API",
        "protocol": "REST_JSON",
        "domain": "law_legislation_policy",
        "endpoint": "https://www.federalregister.gov/api/v1/documents.json",
        "zero_key": True,
    },
    {
        "id": "uk_legislation",
        "registry_id": "uk_legislation",
        "name": "UK National Archives Legislation Atom API",
        "protocol": "ATOM_XML",
        "domain": "law_legislation_policy",
        "endpoint": "https://www.legislation.gov.uk/all/data.feed",
        "zero_key": True,
    },
    {
        "id": "pubchem",
        "registry_id": "nih_pubchem",
        "name": "NIH PubChem PUG-REST Chemical Compound API",
        "protocol": "REST_JSON",
        "domain": "chemistry_molecules",
        "endpoint": "https://pubchem.ncbi.nlm.nih.gov/rest/pug",
        "zero_key": True,
    },
    {
        "id": "openfda",
        "registry_id": "us_openfda",
        "name": "U.S. FDA OpenFDA Clinical Drug Labeling API",
        "protocol": "REST_JSON",
        "domain": "pharmacology_fda",
        "endpoint": "https://api.fda.gov/drug/label.json",
        "zero_key": True,
    },
    {
        "id": "nominatim_osm",
        "registry_id": "nominatim_osm",
        "name": "OpenStreetMap Nominatim Global Geocoding API",
        "protocol": "REST_JSON",
        "domain": "geography_cartography",
        "endpoint": "https://nominatim.openstreetmap.org/search",
        "zero_key": True,
    },
    {
        "id": "iss_tracker",
        "registry_id": "wheretheiss",
        "name": "WhereTheISS Live Orbital Satellite Telemetry",
        "protocol": "REST_JSON",
        "domain": "spaceflight_asteroids",
        "endpoint": "https://api.wheretheiss.at/v1/satellites/25544",
        "zero_key": True,
    },
    {
        "id": "jpl_asteroids",
        "registry_id": "nasa_jpl_cad",
        "name": "NASA/JPL Small-Body Close-Approach Data (CAD) API",
        "protocol": "REST_JSON",
        "domain": "spaceflight_asteroids",
        "endpoint": "https://ssd-api.jpl.nasa.gov/cad.api",
        "zero_key": True,
    },
    {
        "id": "dictionary",
        "registry_id": "free_dictionary",
        "name": "Free Dictionary English Lexicon & Phonetics API",
        "protocol": "REST_JSON",
        "domain": "linguistics_dictionary",
        "endpoint": "https://api.dictionaryapi.dev/api/v2/entries/en",
        "zero_key": True,
    },
    {
        "id": "wiktionary",
        "registry_id": "wiktionary_rest",
        "name": "Wiktionary Open Multilingual Dictionary & Etymology API",
        "protocol": "REST_JSON",
        "domain": "linguistics_dictionary",
        "endpoint": "https://en.wiktionary.org/api/rest_v1/page/definition",
        "zero_key": True,
    },
    {
        "id": "datamuse",
        "registry_id": "datamuse_lexicon",
        "name": "Datamuse Synonyms, Antonyms, Rhymes & Reverse Dictionary API",
        "protocol": "REST_JSON",
        "domain": "linguistics_dictionary",
        "endpoint": "https://api.datamuse.com/words",
        "zero_key": True,
    },
    {
        "id": "wikisource",
        "registry_id": "wikisource_texts",
        "name": "Wikisource Primary Historical Documents API",
        "protocol": "REST_JSON",
        "domain": "primary_texts_wikisource",
        "endpoint": "https://en.wikisource.org/w/api.php",
        "zero_key": True,
    },
    {
        "id": "artic_museum",
        "registry_id": "artic_museum",
        "name": "Art Institute of Chicago Open-Access Artworks API",
        "protocol": "REST_JSON",
        "domain": "arts_culture_media",
        "endpoint": "https://api.artic.edu/api/v1/artworks/search",
        "zero_key": True,
    },
    {
        "id": "tvmaze_media",
        "registry_id": "tvmaze_open",
        "name": "TVMaze Open Broadcast & Media Encyclopedia API",
        "protocol": "REST_JSON",
        "domain": "arts_culture_media",
        "endpoint": "https://api.tvmaze.com/search/shows",
        "zero_key": True,
    },
    {
        "id": "ecb_fx",
        "registry_id": "frankfurter_ecb_fx",
        "name": "Frankfurter European Central Bank FX Rates API",
        "protocol": "REST_JSON",
        "domain": "fx_and_energy_grid",
        "endpoint": "https://api.frankfurter.dev/v1/latest",
        "zero_key": True,
    },
    {
        "id": "grid_carbon",
        "registry_id": "uk_grid_carbon",
        "name": "UK National Grid ESO Live Generation & Carbon Mix API",
        "protocol": "REST_JSON",
        "domain": "fx_and_energy_grid",
        "endpoint": "https://api.carbonintensity.org.uk/generation",
        "zero_key": True,
    },
    {
        "id": "espn_sports",
        "registry_id": "espn_public_sports",
        "name": "ESPN Public Global Sports Scoreboard API",
        "protocol": "REST_JSON",
        "domain": "live_sports",
        "endpoint": "https://site.api.espn.com/apis/site/v2/sports",
        "zero_key": True,
    },
    # 8 Live Zero-Key Real-Time Streams & WebSockets
    {
        "id": "wikimedia_recentchange",
        "registry_id": "wikimedia_eventstreams",
        "name": "Wikimedia Global RecentChanges Live SSE Stream",
        "protocol": "SSE_STREAM",
        "domain": "live_streams_ws",
        "endpoint": "https://stream.wikimedia.org/v2/stream/recentchange",
        "zero_key": True,
    },
    {
        "id": "bluesky_jetstream",
        "registry_id": "bluesky_jetstream_ws",
        "name": "Bluesky Jetstream Public Global Firehose WebSocket",
        "protocol": "WEBSOCKET",
        "domain": "live_streams_ws",
        "endpoint": "wss://jetstream2.us-east.bsky.network/subscribe?wantedCollections=app.bsky.feed.post",
        "zero_key": True,
    },
    {
        "id": "nostr_primal_ws",
        "registry_id": "nostr_primal_ws",
        "name": "Nostr Decentralized Signed Global Relay WebSocket",
        "protocol": "WEBSOCKET",
        "domain": "live_streams_ws",
        "endpoint": "wss://relay.primal.net",
        "zero_key": True,
    },
    {
        "id": "mempool_btc_ws",
        "registry_id": "mempool_space_ws",
        "name": "Mempool.space Live Bitcoin Blockchain & Fee WebSocket",
        "protocol": "WEBSOCKET",
        "domain": "live_market_ws",
        "endpoint": "wss://mempool.space/api/v1/ws",
        "zero_key": True,
    },
    {
        "id": "binance_ws",
        "registry_id": "binance_public_ws",
        "name": "Binance Public Market MiniTicker WebSocket",
        "protocol": "WEBSOCKET",
        "domain": "live_market_ws",
        "endpoint": "wss://stream.binance.com:9443/ws/btcusdt@miniTicker",
        "zero_key": True,
    },
    {
        "id": "kraken_ws_v2",
        "registry_id": "kraken_public_ws_v2",
        "name": "Kraken Public Spot WebSocket v2",
        "protocol": "WEBSOCKET",
        "domain": "live_market_ws",
        "endpoint": "wss://ws.kraken.com/v2",
        "zero_key": True,
    },
    {
        "id": "coinbase_ws",
        "registry_id": "coinbase_public_ws",
        "name": "Coinbase Exchange Public Ticker WebSocket",
        "protocol": "WEBSOCKET",
        "domain": "live_market_ws",
        "endpoint": "wss://ws-feed.exchange.coinbase.com",
        "zero_key": True,
    },
    {
        "id": "deribit_index_ws",
        "registry_id": "deribit_public_ws",
        "name": "Deribit Public Derivatives Index WebSocket v2",
        "protocol": "WEBSOCKET",
        "domain": "live_market_ws",
        "endpoint": "wss://www.deribit.com/ws/api/v2",
        "zero_key": True,
    },
]

CANONICAL_24_DOMAINS: dict[str, list[str]] = {
    "encyclopedia_history": ["wikipedia"],
    "knowledge_graph": ["wikidata"],
    "cooking_howto": ["cooking", "wikibooks"],
    "geopolitics_breaking": ["breaking_news", "wikimedia_recentchange", "bluesky_jetstream"],
    "wildfire_hazard_history": ["eonet", "wikipedia"],
    "weather_live": ["weather"],
    "scholarly_openalex": ["openalex", "arxiv"],
    "biomedical_pubmed": ["pubmed"],
    "books_bibliography": ["openlibrary"],
    "macro_worldbank": ["worldbank"],
    "biodiversity_gbif": ["gbif"],
    "seismic_usgs": ["usgs"],
    "space_weather_noaa": ["noaa"],
    "cybersecurity_cve": ["nvd_cve", "cisa_kev"],
    "software_packages_tech": ["github_repos", "pypi_packages", "npm_packages", "hackernews"],
    "law_legislation_policy": ["federal_register", "uk_legislation"],
    "chemistry_molecules": ["pubchem"],
    "pharmacology_fda": ["openfda"],
    "geography_cartography": ["nominatim_osm", "worldbank"],
    "spaceflight_asteroids": ["iss_tracker", "jpl_asteroids"],
    "linguistics_dictionary": ["dictionary"],
    "primary_texts_wikisource": ["wikisource"],
    "arts_culture_media": ["artic_museum", "tvmaze_media"],
    "fx_and_energy_grid": ["ecb_fx", "grid_carbon"],
    "live_sports": ["espn_sports"],
    "live_streams_ws": ["wikimedia_recentchange", "bluesky_jetstream", "nostr_primal_ws"],
    "live_market_ws": ["binance_ws", "kraken_ws_v2", "coinbase_ws", "mempool_btc_ws", "deribit_index_ws"],
}

LIVE_STREAM_IDS: tuple[str, ...] = (
    "wikimedia_recentchange",
    "bluesky_jetstream",
    "nostr_primal_ws",
    "mempool_btc_ws",
    "binance_ws",
    "kraken_ws_v2",
    "coinbase_ws",
    "deribit_index_ws",
)


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _unix_to_utc_iso(ts: float) -> str:
    return datetime.fromtimestamp(float(ts), tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def normalize_stream_frame_to_layer01(stream_id: str, payload: Any) -> Optional[dict[str, Any]]:
    """Convert a raw live WebSocket or SSE frame into a strict Layer 01 record (orders=0)."""
    retrieved_at = _utc_now_iso()

    if stream_id == "nostr_primal_ws":
        if not isinstance(payload, list) or len(payload) < 3 or payload[0] != "EVENT" or not isinstance(payload[2], dict):
            return None
        ev = payload[2]
        if ev.get("kind") != 1:
            return None
        content = " ".join(str(ev.get("content") or "").split())
        if len(content) < 35:
            return None
        ev_id = str(ev.get("id") or "").strip()
        if not ev_id:
            return None
        ts = ev.get("created_at")
        obs_iso = _unix_to_utc_iso(float(ts)) if isinstance(ts, (int, float)) and ts > 0 else retrieved_at
        return {
            "layer": "Layer 01",
            "truth_status": "source_linked",
            "source": "nostr_primal_ws",
            "stream_id": stream_id,
            "pinned_url": f"https://njump.me/{ev_id}",
            "title": f"Nostr Decentralized Live Note ({obs_iso})",
            "snippet": f"Signed Nostr global note at {obs_iso}: {content[:260]}",
            "observedAt": obs_iso,
            "retrievedAt": retrieved_at,
            "stale": False,
            "orders": 0,
            "observation_only": True,
        }

    if not isinstance(payload, dict):
        return None

    if stream_id == "wikimedia_recentchange":
        wiki = str(payload.get("wiki") or "")
        if wiki not in ("enwiki", "enwikinews", "wikidatawiki"):
            return None
        if payload.get("bot") is True:
            return None
        title = str(payload.get("title") or "").strip()
        server_url = str(payload.get("server_url") or "https://en.wikipedia.org").rstrip("/")
        if not title or title.startswith(("User:", "Talk:", "Wikipedia:", "File:", "Template:", "Category:", "Special:")):
            return None
        comment = " ".join(str(payload.get("comment") or "").split())[:240]
        ts = payload.get("timestamp")
        obs_iso = _unix_to_utc_iso(float(ts)) if isinstance(ts, (int, float)) and ts > 0 else retrieved_at
        pinned_url = str(payload.get("title_url") or f"{server_url}/wiki/{title.replace(' ', '_')}")
        if not pinned_url.startswith(("http://", "https://")):
            return None
        return {
            "layer": "Layer 01",
            "truth_status": "source_linked",
            "source": "wikimedia_eventstreams_sse",
            "stream_id": stream_id,
            "pinned_url": pinned_url,
            "title": f"Wikimedia Live ({wiki}): {title}",
            "snippet": f"Live {wiki} update on '{title}' at {obs_iso}: {comment or 'article revision recorded'}.",
            "observedAt": obs_iso,
            "retrievedAt": retrieved_at,
            "stale": False,
            "orders": 0,
            "observation_only": True,
        }

    if stream_id == "bluesky_jetstream":
        if payload.get("kind") != "commit":
            return None
        commit = payload.get("commit") or {}
        if commit.get("operation") != "create" or commit.get("collection") != "app.bsky.feed.post":
            return None
        record = commit.get("record") or {}
        if record.get("reply"):
            return None
        langs = record.get("langs") or []
        if langs and not any(str(l).lower().startswith("en") for l in langs):
            return None
        text = " ".join(str(record.get("text") or "").split())
        if len(text) < 40:
            return None
        did = str(payload.get("did") or "").strip()
        rkey = str(commit.get("rkey") or "").strip()
        if not did or not rkey:
            return None
        time_us = payload.get("time_us")
        obs_iso = _unix_to_utc_iso(float(time_us) / 1e6) if isinstance(time_us, (int, float)) and time_us > 0 else retrieved_at
        pinned_url = f"https://bsky.app/profile/{did}/post/{rkey}"
        return {
            "layer": "Layer 01",
            "truth_status": "source_linked",
            "source": "bluesky_jetstream_ws",
            "stream_id": stream_id,
            "pinned_url": pinned_url,
            "title": f"Bluesky Live Firehose ({obs_iso})",
            "snippet": f"Live public post at {obs_iso}: {text[:280]}",
            "observedAt": obs_iso,
            "retrievedAt": retrieved_at,
            "stale": False,
            "orders": 0,
            "observation_only": True,
        }

    if stream_id == "binance_ws":
        sym = str(payload.get("s") or "").strip()
        close_p = payload.get("c")
        if not sym or close_p is None:
            return None
        ev_ms = payload.get("E")
        obs_iso = _unix_to_utc_iso(float(ev_ms) / 1000.0) if isinstance(ev_ms, (int, float)) and ev_ms > 0 else retrieved_at
        return {
            "layer": "Layer 01",
            "truth_status": "source_linked",
            "source": "binance_public_ws",
            "stream_id": stream_id,
            "pinned_url": f"https://api.binance.com/api/v3/ticker/24hr?symbol={sym}",
            "title": f"Binance WS Live Tick: {sym}",
            "snippet": (
                f"Binance live WebSocket tick for {sym} at {obs_iso}: last={float(close_p):,.2f}, "
                f"24h high={float(payload.get('h') or close_p):,.2f}, low={float(payload.get('l') or close_p):,.2f}, "
                f"volume={float(payload.get('v') or 0.0):,.2f}."
            ),
            "observedAt": obs_iso,
            "retrievedAt": retrieved_at,
            "stale": False,
            "orders": 0,
            "observation_only": True,
        }

    if stream_id == "kraken_ws_v2":
        if payload.get("channel") != "ticker":
            return None
        rows = payload.get("data") or []
        if not isinstance(rows, list) or not rows:
            return None
        row = rows[0] if isinstance(rows[0], dict) else {}
        sym = str(row.get("symbol") or "").strip()
        last_p = row.get("last")
        if not sym or last_p is None:
            return None
        return {
            "layer": "Layer 01",
            "truth_status": "source_linked",
            "source": "kraken_public_ws_v2",
            "stream_id": stream_id,
            "pinned_url": "https://api.kraken.com/0/public/Ticker",
            "title": f"Kraken WS v2 Live Tick: {sym}",
            "snippet": (
                f"Kraken WebSocket v2 live tick for {sym} at {retrieved_at}: last={float(last_p):,.2f}, "
                f"bid={float(row.get('bid') or last_p):,.2f}, ask={float(row.get('ask') or last_p):,.2f}, "
                f"24h volume={float(row.get('volume') or 0.0):,.2f}."
            ),
            "observedAt": retrieved_at,
            "retrievedAt": retrieved_at,
            "stale": False,
            "orders": 0,
            "observation_only": True,
        }

    if stream_id == "coinbase_ws":
        if payload.get("type") != "ticker":
            return None
        pid = str(payload.get("product_id") or "").strip()
        price = payload.get("price")
        if not pid or price is None:
            return None
        obs_iso = str(payload.get("time") or retrieved_at)
        return {
            "layer": "Layer 01",
            "truth_status": "source_linked",
            "source": "coinbase_public_ws",
            "stream_id": stream_id,
            "pinned_url": f"https://api.exchange.coinbase.com/products/{pid}/ticker",
            "title": f"Coinbase WS Live Tick: {pid}",
            "snippet": (
                f"Coinbase Exchange WebSocket live tick for {pid} at {obs_iso}: price={float(price):,.2f}, "
                f"best_bid={float(payload.get('best_bid') or price):,.2f}, "
                f"best_ask={float(payload.get('best_ask') or price):,.2f}."
            ),
            "observedAt": obs_iso,
            "retrievedAt": retrieved_at,
            "stale": False,
            "orders": 0,
            "observation_only": True,
        }

    if stream_id == "mempool_btc_ws":
        minfo = payload.get("mempoolInfo")
        blocks = payload.get("blocks")
        if isinstance(minfo, dict) and minfo.get("size") is not None:
            tx_cnt = int(minfo.get("size") or 0)
            vbytes = int(minfo.get("bytes") or 0)
            tot_fee = float(minfo.get("total_fee") or 0.0)
            blk_str = ""
            if isinstance(blocks, list) and blocks and isinstance(blocks[0], dict) and blocks[0].get("height"):
                blk_str = f", tip block height={int(blocks[0]['height'])}"
            return {
                "layer": "Layer 01",
                "truth_status": "source_linked",
                "source": "mempool_space_ws",
                "stream_id": stream_id,
                "pinned_url": "https://mempool.space/api/v1/fees/recommended",
                "title": f"Mempool.space Bitcoin Live Network ({tx_cnt:,} unconfirmed txs)",
                "snippet": (
                    f"Bitcoin global mempool WebSocket snapshot at {retrieved_at}: "
                    f"{tx_cnt:,} unconfirmed transactions ({vbytes:,} bytes, total fees {tot_fee:.4f} BTC{blk_str})."
                ),
                "observedAt": retrieved_at,
                "retrievedAt": retrieved_at,
                "stale": False,
                "orders": 0,
                "observation_only": True,
            }
        return None

    if stream_id == "deribit_index_ws":
        res = payload.get("result")
        if not isinstance(res, dict) or res.get("index_price") is None:
            return None
        idx_val = float(res["index_price"])
        est_val = float(res.get("estimated_delivery_price") or idx_val)
        us_in = payload.get("usIn")
        obs_iso = _unix_to_utc_iso(float(us_in) / 1e6) if isinstance(us_in, (int, float)) and us_in > 0 else retrieved_at
        return {
            "layer": "Layer 01",
            "truth_status": "source_linked",
            "source": "deribit_public_ws",
            "stream_id": stream_id,
            "pinned_url": "https://www.deribit.com/api/v2/public/get_index_price?index_name=btc_usd",
            "title": "Deribit WS Live BTC/USD Index",
            "snippet": (
                f"Deribit derivatives WebSocket live BTC/USD index at {obs_iso}: "
                f"index={idx_val:,.2f} USD, estimated delivery={est_val:,.2f} USD."
            ),
            "observedAt": obs_iso,
            "retrievedAt": retrieved_at,
            "stale": False,
            "orders": 0,
            "observation_only": True,
        }

    return None


class LiveOpenWebSocketMultiplexer:
    """Zero-key background & on-demand multiplexer for 5 live public WebSockets and SSE streams."""

    def __init__(self, *, buffer_size: int = 50) -> None:
        self._lock = threading.RLock()
        self._stop_event = threading.Event()
        self._threads: dict[str, threading.Thread] = {}
        self._started = False
        self._buffers: dict[str, deque[dict[str, Any]]] = {
            sid: deque(maxlen=buffer_size) for sid in LIVE_STREAM_IDS
        }
        self._state: dict[str, dict[str, Any]] = {
            sid: {
                "connected": False,
                "total_received": 0,
                "last_event_utc": None,
                "last_error": None,
            }
            for sid in LIVE_STREAM_IDS
        }

    def _record_event(self, stream_id: str, rec: dict[str, Any]) -> None:
        with self._lock:
            self._buffers[stream_id].append(rec)
            st = self._state[stream_id]
            st["connected"] = True
            st["total_received"] = int(st["total_received"]) + 1
            st["last_event_utc"] = rec.get("observedAt") or _utc_now_iso()
            st["last_error"] = None

    def _mark_error(self, stream_id: str, err: str) -> None:
        with self._lock:
            st = self._state[stream_id]
            st["connected"] = False
            st["last_error"] = err[:160]

    def sample_stream_once(self, stream_id: str, *, timeout: float = 6.0, max_events: int = 2) -> list[dict[str, Any]]:
        """Open a single short-lived connection to `stream_id`, collect live Layer 01 frames, and close."""
        captured: list[dict[str, Any]] = []
        deadline = time.monotonic() + max(1.5, float(timeout))

        if stream_id == "wikimedia_recentchange":
            try:
                req = urllib.request.Request(
                    "https://stream.wikimedia.org/v2/stream/recentchange",
                    headers={"User-Agent": HUB_USER_AGENT, "Accept": "text/event-stream"},
                )
                with urllib.request.urlopen(req, timeout=min(timeout, 6.0)) as resp:
                    while time.monotonic() < deadline and len(captured) < max_events:
                        line_b = resp.readline()
                        if not line_b:
                            break
                        line = line_b.decode("utf-8", errors="replace").strip()
                        if not line.startswith("data: "):
                            continue
                        try:
                            obj = json.loads(line[6:])
                        except Exception:
                            continue
                        rec = normalize_stream_frame_to_layer01(stream_id, obj)
                        if rec is not None:
                            self._record_event(stream_id, rec)
                            captured.append(rec)
            except Exception as exc:
                self._mark_error(stream_id, f"{type(exc).__name__}: {exc}")
            return captured

        ws_specs: dict[str, tuple[str, Optional[str]]] = {
            "bluesky_jetstream": (
                "wss://jetstream2.us-east.bsky.network/subscribe?wantedCollections=app.bsky.feed.post",
                None,
            ),
            "nostr_primal_ws": (
                "wss://relay.primal.net",
                json.dumps(["REQ", "aureon1", {"kinds": [1], "limit": 3}]),
            ),
            "mempool_btc_ws": (
                "wss://mempool.space/api/v1/ws",
                json.dumps({"action": "init"}),
            ),
            "binance_ws": (
                "wss://stream.binance.com:9443/ws/btcusdt@miniTicker",
                None,
            ),
            "kraken_ws_v2": (
                "wss://ws.kraken.com/v2",
                json.dumps({"method": "subscribe", "params": {"channel": "ticker", "symbol": ["BTC/USD", "ETH/USD"]}}),
            ),
            "coinbase_ws": (
                "wss://ws-feed.exchange.coinbase.com",
                json.dumps({"type": "subscribe", "product_ids": ["BTC-USD", "ETH-USD"], "channels": ["ticker"]}),
            ),
            "deribit_index_ws": (
                "wss://www.deribit.com/ws/api/v2",
                json.dumps({"jsonrpc": "2.0", "id": 1, "method": "public/get_index_price", "params": {"index_name": "btc_usd"}}),
            ),
        }
        spec = ws_specs.get(stream_id)
        if spec is None:
            return []
        ws_url, sub_msg = spec
        try:
            import websocket

            ws = websocket.create_connection(ws_url, timeout=min(timeout, 6.0), header=[f"User-Agent: {HUB_USER_AGENT}"])
            try:
                if sub_msg:
                    ws.send(sub_msg)
                ws.settimeout(min(3.5, timeout))
                attempts = 0
                while time.monotonic() < deadline and len(captured) < max_events and attempts < 45:
                    attempts += 1
                    raw = ws.recv()
                    if not raw:
                        continue
                    try:
                        obj = json.loads(raw)
                    except Exception:
                        continue
                    rec = normalize_stream_frame_to_layer01(stream_id, obj)
                    if rec is not None:
                        self._record_event(stream_id, rec)
                        captured.append(rec)
            finally:
                try:
                    ws.close()
                except Exception:
                    pass
        except Exception as exc:
            if not captured:
                self._mark_error(stream_id, f"{type(exc).__name__}: {exc}")
        return captured

    def _run_stream_loop(self, stream_id: str) -> None:
        backoff_s = 5.0
        while not self._stop_event.is_set():
            got = self.sample_stream_once(stream_id, timeout=6.0, max_events=3)
            if got:
                backoff_s = 5.0
                # Polite periodic refresh interval so 5 live streams stay warm without flooding CPU/network
                wait_s = 12.0 if stream_id in ("binance_ws", "kraken_ws_v2", "coinbase_ws") else 15.0
                self._stop_event.wait(wait_s)
            else:
                self._stop_event.wait(backoff_s)
                backoff_s = min(30.0, backoff_s * 1.5)

    def start_background_streams(self, streams: Optional[Sequence[str]] = None) -> dict[str, Any]:
        """Start lightweight daemon refresh workers for all 5 zero-key live WebSockets & SSE streams."""
        target_ids = [s for s in (streams or LIVE_STREAM_IDS) if s in LIVE_STREAM_IDS]
        with self._lock:
            self._stop_event.clear()
            for sid in target_ids:
                th = self._threads.get(sid)
                if th is not None and th.is_alive():
                    continue
                t = threading.Thread(
                    target=self._run_stream_loop,
                    args=(sid,),
                    name=f"aureon-ws-{sid}",
                    daemon=True,
                )
                t.start()
                self._threads[sid] = t
            self._started = True
        return {"ok": True, "started_streams": target_ids, "orders": 0, "observation_only": True}

    def stop_background_streams(self) -> None:
        with self._lock:
            self._stop_event.set()
            self._started = False

    def recent_events_as_layer01(
        self,
        query: str = "",
        *,
        streams: Optional[Sequence[str]] = None,
        limit: int = 3,
        sample_if_empty: bool = False,
    ) -> list[dict[str, Any]]:
        """Return matching live buffered WebSocket/SSE Layer 01 records (sampling on demand if empty)."""
        target_ids = [s for s in (streams or LIVE_STREAM_IDS) if s in LIVE_STREAM_IDS]
        if sample_if_empty:
            for sid in target_ids:
                with self._lock:
                    empty = len(self._buffers[sid]) == 0
                if empty:
                    self.sample_stream_once(sid, timeout=5.5, max_events=2)

        q_terms = {
            w.lower()
            for w in re.findall(r"[A-Za-z]{4,}", query or "")
            if w.lower() not in {"what", "live", "happening", "right", "moments", "events", "world", "stream", "news"}
        }
        pool: list[dict[str, Any]] = []
        with self._lock:
            for sid in target_ids:
                pool.extend(list(self._buffers[sid]))
        if not pool:
            return []

        def _score(rec: dict[str, Any]) -> tuple[int, str]:
            txt = f"{rec.get('title', '')} {rec.get('snippet', '')}".lower()
            hits = sum(1 for t in q_terms if t in txt) if q_terms else 0
            return (hits, str(rec.get("observedAt") or ""))

        pool.sort(key=_score, reverse=True)
        return pool[: max(1, int(limit))]

    def streams_status(self, *, sample_empty: bool = False) -> dict[str, Any]:
        """Return live telemetry & latest frame preview across all 5 WebSockets and EventStreams."""
        if sample_empty:
            for sid in LIVE_STREAM_IDS:
                with self._lock:
                    empty = len(self._buffers[sid]) == 0
                if empty:
                    self.sample_stream_once(sid, timeout=6.0, max_events=1)

        out: dict[str, Any] = {}
        live_count = 0
        with self._lock:
            for sid in LIVE_STREAM_IDS:
                buf = self._buffers[sid]
                st = dict(self._state[sid])
                latest = buf[-1] if buf else None
                if buf:
                    live_count += 1
                out[sid] = {
                    "connected": bool(st["connected"] or bool(buf)),
                    "events_buffered": len(buf),
                    "total_received": int(st["total_received"]),
                    "last_event_utc": st["last_event_utc"],
                    "last_error": st["last_error"],
                    "latest_title": latest.get("title") if latest else None,
                    "latest_snippet": str(latest.get("snippet") or "")[:180] if latest else None,
                    "latest_url": latest.get("pinned_url") if latest else None,
                }
        return {
            "background_running": self._started,
            "streams_with_live_frames": live_count,
            "streams_total": len(LIVE_STREAM_IDS),
            "streams": out,
            "orders": 0,
            "observation_only": True,
        }


class UniversalOpenSourceHub:
    """Autonomous multi-source planner, Layer 01 collector, and Origami/Mycelia feeder."""

    def __init__(self, multiplexer: Optional[LiveOpenWebSocketMultiplexer] = None) -> None:
        self.multiplexer = multiplexer or LiveOpenWebSocketMultiplexer()

    def start_background_streams(self) -> dict[str, Any]:
        return self.multiplexer.start_background_streams()

    def stop_background_streams(self) -> None:
        self.multiplexer.stop_background_streams()

    def catalog_summary(self, *, sample_empty_streams: bool = False) -> dict[str, Any]:
        from aureon_fusion.api_communion import stats_snapshot

        rest_count = sum(1 for p in OPEN_SOURCE_PROVIDER_CATALOG if p["protocol"] not in ("WEBSOCKET", "SSE_STREAM"))
        ws_count = sum(1 for p in OPEN_SOURCE_PROVIDER_CATALOG if p["protocol"] in ("WEBSOCKET", "SSE_STREAM"))
        return {
            "ok": True,
            "total_providers": len(OPEN_SOURCE_PROVIDER_CATALOG),
            "rest_rss_providers": rest_count,
            "websocket_sse_providers": ws_count,
            "providers": list(OPEN_SOURCE_PROVIDER_CATALOG),
            "live_streams": self.multiplexer.streams_status(sample_empty=sample_empty_streams),
            "communion_hosts": len(stats_snapshot()),
            "orders": 0,
            "observation_only": True,
        }

    def plan_sources_for_query(self, query: str) -> dict[str, Any]:
        """Autonomously classify any user query across all 27 canonical domains and pick optimal REST + WS sources."""
        low = " ".join((query or "").lower().split())

        if re.search(r"\b(cve-\d{4}-\d+|cisa|known\s+exploited|nvd|cvss|zero[- ]day|log4j|vulnerabilit(?:y|ies))\b", low):
            return {
                "domain": "cybersecurity_cve",
                "rest_sources": ["nvd_cve", "cisa_kev"],
                "live_streams": [],
                "multi_perspective": True,
            }
        if re.search(r"\b(hacker\s+news|hn\s+stories|ycombinator)\b", low):
            return {
                "domain": "software_packages_tech",
                "rest_sources": ["hackernews"],
                "live_streams": [],
                "multi_perspective": False,
            }
        if re.search(r"\b(pypi|npm\s+package|npm\s+registry|github\s+repositor(?:y|ies)|latest\s+fastapi|python\s+package)\b", low):
            return {
                "domain": "software_packages_tech",
                "rest_sources": ["software"],
                "live_streams": [],
                "multi_perspective": False,
            }
        if re.search(r"\b(federal\s+register|uk\s+legislation|act\s+of\s+parliament|executive\s+orders?|statutory\s+instrument|regulatory\s+documents?)\b", low):
            return {
                "domain": "law_legislation_policy",
                "rest_sources": ["law_policy"],
                "live_streams": [],
                "multi_perspective": False,
            }
        if re.search(r"\b(pubchem|iupac|molecular\s+formula|molecular\s+weight)\b", low):
            rest = ["pubchem", "openfda"] if any(k in low for k in ("fda", "openfda", "drug label", "warnings")) else ["pubchem"]
            return {
                "domain": "chemistry_molecules",
                "rest_sources": rest,
                "live_streams": [],
                "multi_perspective": len(rest) > 1,
            }
        if re.search(r"\b(openfda|fda\s+drug\s+label|drug\s+label\s+indications|contraindications?|ibuprofen)\b", low):
            return {
                "domain": "pharmacology_fda",
                "rest_sources": ["openfda", "pubchem"],
                "live_streams": [],
                "multi_perspective": True,
            }
        if re.search(r"\b(nominatim|openstreetmap|giant'?s\s+causeway|country\s+profile)\b", low):
            return {
                "domain": "geography_cartography",
                "rest_sources": ["geography"],
                "live_streams": [],
                "multi_perspective": False,
            }
        if re.search(r"\b(where\s+is\s+the\s+iss|international\s+space\s+station|close[- ]approach\s+asteroids?|jpl\s+cad|near[- ]earth\s+asteroid)\b", low):
            return {
                "domain": "spaceflight_asteroids",
                "rest_sources": ["spaceflight"],
                "live_streams": [],
                "multi_perspective": False,
            }
        if re.search(r"\b(ipa\s+phonetics?|dictionary\s+definition|define\s+epistemology|phonetics?\s+and\s+dictionary)\b", low):
            return {
                "domain": "linguistics_dictionary",
                "rest_sources": ["dictionary"],
                "live_streams": [],
                "multi_perspective": False,
            }
        if re.search(r"\b(wikisource|magna\s+carta|primary\s+historical\s+document)\b", low):
            return {
                "domain": "primary_texts_wikisource",
                "rest_sources": ["wikisource", "wikipedia"],
                "live_streams": [],
                "multi_perspective": True,
            }
        if re.search(r"\b(art\s+institute\s+of\s+chicago|tvmaze|broadcast\s+history)\b", low):
            return {
                "domain": "arts_culture_media",
                "rest_sources": ["arts_culture"],
                "live_streams": [],
                "multi_perspective": False,
            }
        if re.search(r"\b(ecb\s+exchange|ecb\s+frankfurter|frankfurter|usd\s+to\s+eur|national\s+grid|carbon\s+intensity|generation\s+mix)\b", low):
            return {
                "domain": "fx_and_energy_grid",
                "rest_sources": ["fx_grid"],
                "live_streams": [],
                "multi_perspective": False,
            }
        if re.search(r"\b(premier\s+league\s+scoreboard|espn\s+scoreboard|espn\s+english|nba\s+scoreboard|nfl\s+scoreboard)\b", low):
            return {
                "domain": "live_sports",
                "rest_sources": ["sports"],
                "live_streams": [],
                "multi_perspective": False,
            }
        if re.search(
            r"\b(recipe|recipes|cook|cooking|ingredients?|bake|baking|arrabiata|lasagn[ae]|bourguignon|sourdough|simmer|saute|preheat)\b",
            low,
        ):
            return {
                "domain": "cooking_howto",
                "rest_sources": ["cooking", "wikibooks", "wikipedia"],
                "live_streams": [],
                "multi_perspective": True,
            }
        if re.search(
            r"\b(geopolitic\w*|diploma\w*|breaking\s+news|moments?\s+ago|happening\s+(?:right\s+now|moments?\s+ago|in\s+the\s+world)|"
            r"ceasefire|sanctions|united\s+nations|summit|world\s+news\s+wires|international\s+news)\b",
            low,
        ):
            return {
                "domain": "geopolitics_breaking",
                "rest_sources": ["breaking_news"],
                "live_streams": ["wikimedia_recentchange", "bluesky_jetstream"],
                "multi_perspective": True,
            }
        if re.search(r"\b(weather|forecast|temperature|wind\s+speed|humidity|raining|snowing)\b", low) and not re.search(
            r"\b(space\s+weather|solar\s+wind|geomagnetic|noaa|swpc|kp\s+index)\b", low
        ):
            return {
                "domain": "weather_live",
                "rest_sources": ["weather"],
                "live_streams": [],
                "multi_perspective": False,
            }
        if re.search(r"\b(wildfires?|bushfires?|forest\s+fires?|great\s+fire\s+of|fire\s+history|fire\s+regime|disaster\s+history)\b", low):
            if re.search(r"\b(pubmed|pm2\.5|cardiovascular|respiratory|biomedical|clinical|smoke\s+inhalation)\b", low):
                return {
                    "domain": "biomedical_pubmed",
                    "rest_sources": ["pubmed", "openalex", "wikipedia"],
                    "live_streams": [],
                    "multi_perspective": True,
                }
            if re.search(r"\b(books?|stephen\s+j\.?\s*pyne|bibliography|open\s+library)\b", low):
                return {
                    "domain": "books_bibliography",
                    "rest_sources": ["openlibrary", "wikipedia"],
                    "live_streams": [],
                    "multi_perspective": True,
                }
            if re.search(r"\b(scholarly|papers?|openalex|carbon\s+emissions)\b", low):
                return {
                    "domain": "scholarly_openalex",
                    "rest_sources": ["openalex", "wikipedia"],
                    "live_streams": [],
                    "multi_perspective": True,
                }
            return {
                "domain": "wildfire_hazard_history",
                "rest_sources": ["wikipedia", "eonet", "openalex"],
                "live_streams": [],
                "multi_perspective": True,
            }
        if re.search(r"\b(pubmed|biomedical|clinical\s+stud(?:y|ies)|pm2\.5|cardiovascular|respiratory|pathology|vaccine\s+(?:trial|study|efficacy))\b", low):
            return {
                "domain": "biomedical_pubmed",
                "rest_sources": ["pubmed", "openalex", "wikipedia"],
                "live_streams": [],
                "multi_perspective": True,
            }
        if re.search(r"\b(open\s+library|books?\s+(?:on|about|by)|notable\s+books?|bibliography|stephen\s+j\.?\s*pyne)\b", low):
            return {
                "domain": "books_bibliography",
                "rest_sources": ["openlibrary", "wikipedia"],
                "live_streams": [],
                "multi_perspective": True,
            }
        if re.search(r"\b(world\s+bank|global\s+world\s+gdp|world\s+gdp|gdp\s+of|inflation\s+rate\s+in|population\s+of)\b", low):
            return {
                "domain": "macro_worldbank",
                "rest_sources": ["worldbank", "wikipedia"],
                "live_streams": [],
                "multi_perspective": False,
            }
        if re.search(r"\b(openalex|scholarly|peer[- ]reviewed|literature\s+on|academic\s+papers?)\b", low):
            return {
                "domain": "scholarly_openalex",
                "rest_sources": ["openalex", "arxiv", "wikipedia"],
                "live_streams": [],
                "multi_perspective": True,
            }
        if re.search(r"\b(gbif|taxonomic|taxonomy|binomial|species\s+match)\b", low):
            return {
                "domain": "biodiversity_gbif",
                "rest_sources": ["gbif", "wikipedia"],
                "live_streams": [],
                "multi_perspective": True,
            }
        if re.search(r"\b(eonet|active\s+volcan|natural\s+events?|tropical\s+cyclones?)\b", low):
            return {
                "domain": "wildfire_hazard_history",
                "rest_sources": ["eonet"],
                "live_streams": [],
                "multi_perspective": False,
            }
        if re.search(
            r"\b(usgs|m4\.5|(?:recent|latest|today'?s|live|current)\s+(?:earthquakes?|seismic)|earthquakes?\s+(?:today|right\s+now|this\s+week))\b",
            low,
        ):
            return {
                "domain": "seismic_usgs",
                "rest_sources": ["usgs"],
                "live_streams": [],
                "multi_perspective": False,
            }
        if re.search(r"\b(noaa|swpc|kp\s+index|solar\s+wind)\b", low):
            return {
                "domain": "space_weather_noaa",
                "rest_sources": ["noaa"],
                "live_streams": [],
                "multi_perspective": False,
            }
        if re.search(r"\b(websocket|firehose|bluesky|wikimedia\s+stream|live\s+streams?)\b", low):
            return {
                "domain": "live_streams_ws",
                "rest_sources": [],
                "live_streams": list(LIVE_STREAM_IDS),
                "multi_perspective": True,
            }
        if re.search(r"\b(how\s+to\s+(?:tie|build|make|repair|install)|step[- ]by[- ]step\s+guide|wikibooks)\b", low):
            return {
                "domain": "cooking_howto",
                "rest_sources": ["wikibooks", "wikipedia"],
                "live_streams": [],
                "multi_perspective": True,
            }
        return {
            "domain": "general_knowledge",
            "rest_sources": ["wikipedia", "wikidata"],
            "live_streams": [],
            "multi_perspective": False,
        }

    def _extract_historical_subqueries(self, query: str) -> list[str]:
        """Extract distinct named historical events from compound history queries (e.g. wildfire history)."""
        cands: list[str] = []
        low = (query or "").lower()
        for pattern, canonical in (
            (r"great\s+fire\s+of\s+1910", "Great Fire of 1910"),
            (r"2023\s+canadian\s+wildfires?", "2023 Canadian wildfires"),
            (r"peshtigo\s+fire", "Peshtigo fire"),
            (r"australian\s+bushfire", "2019-20 Australian bushfire season"),
            (r"black\s+saturday", "Black Saturday bushfires"),
            (r"yellowstone\s+fires?", "Yellowstone fires of 1988"),
        ):
            if re.search(pattern, low):
                cands.append(canonical)
        return cands

    def gather_for_intent(
        self,
        query: str,
        *,
        max_results: int = 3,
        include_live_streams: bool = True,
        fold_into_mycelia: bool = True,
        acquire_fn: Optional[Callable[..., dict[str, Any]]] = None,
    ) -> dict[str, Any]:
        """Autonomously plan, gather Layer 01 records across REST/RSS/WS, and fold into Origami/Mycelia."""
        from aureon.intelligence.live_knowledge_streamer import get_live_topological_world_memory
        from aureon_fusion.api_communion import acquire_open_web_layer01

        fetcher = acquire_fn or acquire_open_web_layer01
        plan = self.plan_sources_for_query(query)
        records: list[dict[str, Any]] = []
        seen_urls: set[str] = set()
        sources_used: list[str] = []

        def _append_batch(batch: Sequence[dict[str, Any]], src_tag: str) -> None:
            added_any = False
            for rec in batch:
                url = str(rec.get("pinned_url") or "")
                if not url or url in seen_urls:
                    continue
                seen_urls.add(url)
                records.append(dict(rec))
                added_any = True
                if len(records) >= max_results:
                    break
            if added_any and src_tag not in sources_used:
                sources_used.append(src_tag)

        # For multi-perspective queries (e.g., wildfire history, cooking, breaking geopolitics),
        # blend top records across EACH planned primary source rather than exhausting max_results on source #1.
        rest_sources = list(plan["rest_sources"])
        if plan["domain"] == "wildfire_hazard_history" and "wikipedia" in rest_sources:
            hist_subs = self._extract_historical_subqueries(query)
            for hq in hist_subs[:2]:
                if len(records) >= max(2, max_results - 1):
                    break
                res = fetcher(hq, max_results=1, sources=("wikipedia",))
                _append_batch(res.get("records") or [], "wikipedia")
            remaining_sources = [s for s in rest_sources if s != "wikipedia"] if records else rest_sources
            for src in remaining_sources:
                if len(records) >= max_results:
                    break
                res = fetcher(query, max_results=1, sources=(src,))
                _append_batch(res.get("records") or [], src)
        elif plan.get("multi_perspective") and len(rest_sources) > 1:
            for src in rest_sources:
                if len(records) >= max_results:
                    break
                per_src = 2 if (src == "cooking" and len(records) == 0) else 1
                res = fetcher(query, max_results=min(per_src, max_results - len(records)), sources=(src,))
                _append_batch(res.get("records") or [], src)
        elif rest_sources:
            res = fetcher(query, max_results=max_results, sources=tuple(rest_sources))
            for rec in res.get("records") or []:
                _append_batch([rec], str(rec.get("source") or rest_sources[0]))

        # Attach live WebSocket / Wikimedia EventStream pulse when planned
        if include_live_streams and plan["live_streams"] and len(records) < max_results:
            rem_ws = max_results - len(records)
            ws_recs = self.multiplexer.recent_events_as_layer01(
                query,
                streams=plan["live_streams"],
                limit=rem_ws,
                sample_if_empty=True,
            )
            for rec in ws_recs:
                _append_batch([rec], str(rec.get("stream_id") or "live_stream"))

        ingested: list[dict[str, Any]] = []
        if fold_into_mycelia and records:
            lwm = get_live_topological_world_memory()
            for rec in records:
                fold_out = lwm.ingest_layer01_record(rec)
                if fold_out.get("ok"):
                    rec["godel_id"] = fold_out["godel_id"]
                    rec["conductance"] = fold_out["conductance"]
                    ingested.append(fold_out)

        # Publish ThoughtBus receipt for organism-wide observability
        thought_published = False
        if records:
            try:
                from aureon.core.aureon_thought_bus import Thought, get_thought_bus

                get_thought_bus().publish(
                    Thought(
                        source="universal_open_source_hub",
                        topic="universal_hub.knowledge.ingested",
                        payload={
                            "domain": plan["domain"],
                            "query": query[:200],
                            "sources_used": sources_used,
                            "records_count": len(records),
                            "ingested_count": len(ingested),
                            "orders": 0,
                            "observation_only": True,
                        },
                    )
                )
                thought_published = True
            except Exception:
                pass

        return {
            "ok": bool(records),
            "domain": plan["domain"],
            "planned_sources": rest_sources + list(plan["live_streams"]),
            "sources_used": sources_used,
            "records": records,
            "ingested_count": len(ingested),
            "ingested": ingested,
            "thought_published": thought_published,
            "orders": 0,
            "observation_only": True,
        }

    def pull_the_thread(
        self,
        query: str,
        *,
        depth: int = 2,
        max_total_records: int = 5,
        acquire_fn: Optional[Callable[..., dict[str, Any]]] = None,
    ) -> dict[str, Any]:
        """Autonomous cross-domain investigative chaining ('pulling the thread').

        Hop 1 gathers primary Layer 01 sources and folds them into 64-bit Godel-Prime
        Physarum Mycelia. Subsequent hops pivot into complementary domains (e.g.
        PubChem molecule -> OpenFDA drug label -> PubMed clinical literature, or
        NVD CVE -> PyPI/GitHub -> Federal Register) and measure shared prime faces.
        """
        from aureon.intelligence.live_knowledge_streamer import get_live_topological_world_memory
        from aureon_fusion.api_communion import acquire_open_web_layer01

        fetcher = acquire_fn or acquire_open_web_layer01
        lwm = get_live_topological_world_memory()

        hop1 = self.gather_for_intent(
            query,
            max_results=1,
            include_live_streams=False,
            fold_into_mycelia=True,
            acquire_fn=fetcher,
        )
        all_records: list[dict[str, Any]] = list(hop1.get("records") or [])
        all_ingested: list[dict[str, Any]] = list(hop1.get("ingested") or [])
        seen_urls = {str(r.get("pinned_url") or "") for r in all_records}
        domains_covered: list[str] = [str(hop1.get("domain") or "general_knowledge")]
        sources_used: list[str] = list(hop1.get("sources_used") or [])
        hops_trace: list[dict[str, Any]] = [
            {
                "hop": 1,
                "domain": domains_covered[0],
                "query": query,
                "records_added": len(all_records),
                "sources": list(sources_used),
            }
        ]

        # Build complementary cross-domain pivot plan based on Hop 1 domain & extracted focus entity
        primary_domain = domains_covered[0]
        pivot_plan: list[tuple[str, str, str]] = []
        if primary_domain == "chemistry_molecules":
            pivot_plan = [
                ("pharmacology_fda", "openfda", query),
                ("biomedical_pubmed", "pubmed", query),
            ]
        elif primary_domain == "pharmacology_fda":
            pivot_plan = [
                ("chemistry_molecules", "pubchem", query),
                ("biomedical_pubmed", "pubmed", query),
            ]
        elif primary_domain == "cybersecurity_cve":
            pivot_plan = [
                ("software_packages_tech", "hackernews", query),
                ("law_legislation_policy", "law_policy", query),
            ]
        elif primary_domain == "wildfire_hazard_history":
            pivot_plan = [
                ("biomedical_pubmed", "pubmed", f"{query} wildfire smoke PM2.5"),
                ("scholarly_openalex", "openalex", query),
            ]
        elif primary_domain == "geopolitics_breaking":
            pivot_plan = [
                ("fx_and_energy_grid", "fx_grid", "ECB USD EUR GBP exchange rates"),
                ("macro_worldbank", "worldbank", "global world GDP"),
            ]
        else:
            pivot_plan = [
                ("scholarly_openalex", "openalex", query),
                ("knowledge_graph", "wikidata", query),
            ]

        hop_num = 1
        max_hops_allowed = max(1, min(4, int(depth) + 1))
        for p_domain, p_source, p_query in pivot_plan:
            if hop_num >= max_hops_allowed or len(all_records) >= max_total_records:
                break
            res = fetcher(p_query, max_results=1, sources=(p_source,))
            added = 0
            for rec in res.get("records") or []:
                url = str(rec.get("pinned_url") or "")
                if not url or url in seen_urls:
                    continue
                seen_urls.add(url)
                rec_copy = dict(rec)
                fold_out = lwm.ingest_layer01_record(rec_copy)
                if fold_out.get("ok"):
                    rec_copy["godel_id"] = fold_out["godel_id"]
                    rec_copy["conductance"] = fold_out["conductance"]
                    all_ingested.append(fold_out)
                all_records.append(rec_copy)
                added += 1
                if len(all_records) >= max_total_records:
                    break
            if added > 0:
                hop_num += 1
                if p_domain not in domains_covered:
                    domains_covered.append(p_domain)
                if p_source not in sources_used:
                    sources_used.append(p_source)
                hops_trace.append(
                    {
                        "hop": hop_num,
                        "domain": p_domain,
                        "source": p_source,
                        "records_added": added,
                    }
                )

        # Compute pairwise shared Godel-Prime faces across chained simplices
        godels = [int(r["godel_id"]) for r in all_records if r.get("godel_id")]
        shared_faces: list[dict[str, Any]] = []
        for i in range(len(godels)):
            for j in range(i + 1, len(godels)):
                face_gcd = lwm.index.shared_face(godels[i], godels[j])
                if face_gcd > 1:
                    shared_faces.append(
                        {
                            "hop_a": i,
                            "hop_b": j,
                            "godel_a": godels[i],
                            "godel_b": godels[j],
                            "shared_godel_gcd": int(face_gcd),
                        }
                    )

        try:
            from aureon.core.aureon_thought_bus import Thought, get_thought_bus

            get_thought_bus().publish(
                Thought(
                    source="universal_open_source_hub",
                    topic="universal_hub.thread.pulled",
                    payload={
                        "query": query[:200],
                        "domains_covered": domains_covered,
                        "sources_used": sources_used,
                        "records_count": len(all_records),
                        "shared_faces_count": len(shared_faces),
                        "orders": 0,
                        "observation_only": True,
                    },
                )
            )
        except Exception:
            pass

        return {
            "ok": bool(all_records),
            "domain": "pull_the_thread_multidomain",
            "domains_covered": domains_covered,
            "hops_trace": hops_trace,
            "sources_used": sources_used,
            "records": all_records,
            "ingested_count": len(all_ingested),
            "ingested": all_ingested,
            "shared_faces": shared_faces,
            "orders": 0,
            "observation_only": True,
        }

    def domain_coverage_audit(self, *, sample_streams: bool = False) -> dict[str, Any]:
        """Return a machine-verifiable coverage ledger across all canonical domains, providers, and live streams."""
        cat_ids = {p["id"] for p in OPEN_SOURCE_PROVIDER_CATALOG}
        domain_rows: dict[str, dict[str, Any]] = {}
        covered = 0
        for dom, prov_ids in CANONICAL_24_DOMAINS.items():
            active = [pid for pid in prov_ids if pid in cat_ids]
            is_cov = len(active) > 0
            if is_cov:
                covered += 1
            domain_rows[dom] = {
                "covered": is_cov,
                "provider_ids": active,
                "provider_count": len(active),
            }
        total_domains = len(CANONICAL_24_DOMAINS)
        rest_count = sum(1 for p in OPEN_SOURCE_PROVIDER_CATALOG if p["protocol"] not in ("WEBSOCKET", "SSE_STREAM"))
        ws_count = sum(1 for p in OPEN_SOURCE_PROVIDER_CATALOG if p["protocol"] in ("WEBSOCKET", "SSE_STREAM"))
        return {
            "ok": covered == total_domains,
            "domains_covered": covered,
            "domains_total": total_domains,
            "coverage_ratio": round(covered / max(total_domains, 1), 4),
            "providers_total": len(OPEN_SOURCE_PROVIDER_CATALOG),
            "rest_rss_atom_providers": rest_count,
            "websocket_sse_providers": ws_count,
            "zero_key_all": all(bool(p.get("zero_key")) for p in OPEN_SOURCE_PROVIDER_CATALOG),
            "domains": domain_rows,
            "live_streams": self.multiplexer.streams_status(sample_empty=sample_streams),
            "orders": 0,
            "observation_only": True,
        }


_HUB_LOCK = threading.Lock()
_HUB_SINGLETON: Optional[UniversalOpenSourceHub] = None


def get_universal_open_source_hub() -> UniversalOpenSourceHub:
    global _HUB_SINGLETON
    if _HUB_SINGLETON is None:
        with _HUB_LOCK:
            if _HUB_SINGLETON is None:
                _HUB_SINGLETON = UniversalOpenSourceHub()
    return _HUB_SINGLETON


__all__ = [
    "CANONICAL_24_DOMAINS",
    "LIVE_STREAM_IDS",
    "LiveOpenWebSocketMultiplexer",
    "OPEN_SOURCE_PROVIDER_CATALOG",
    "UniversalOpenSourceHub",
    "get_universal_open_source_hub",
    "normalize_stream_frame_to_layer01",
]
