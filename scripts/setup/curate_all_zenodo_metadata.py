#!/usr/bin/env python3
"""Curate and publish rich disciplinary metadata across all Aureon / Gary Leckey Zenodo records.

Upgrades every Zenodo record via the InvenioRDM v1 REST API without altering uploaded files or DOIs:
  - Standardizes Gary Anthony Leckey's creator block + ORCID (`0009-0004-2792-4649`) + dual
    institutional affiliations while preserving all co-authors verbatim.
  - Attaches official controlled disciplinary taxonomies (`EuroSciVoc` + `MeSH`) so OpenAIRE,
    EOSC, PubMed/EuropePMC harvesters, DataCite Commons, and Zenodo facet filters route each
    paper to its target research community.
  - Attaches 14-22 high-intent domain search keywords + arXiv subject classes (`cs.CL`, `cs.LG`,
    `physics.optics`, `quant-ph`, `q-bio.NC`, `physics.plasm-ph`, `astro-ph.EP`, `eess.SP`,
    `q-fin.TR`, `math-ph`, etc.) while preserving existing unique author tags.
  - Sets `languages: [{"id": "eng"}]`, fixes missing `publication-preprint` subtypes, polishes
    raw ALL-CAPS/filename titles, links `code:codeRepository` (`RA-CONSULTING/Aureon-OS`) and
    domain-specific DataCite `related_identifiers`, and enrolls missing published records into
    the `aureon-institute` Zenodo community (`7375f9e9-226d-4db6-89a5-49f487d705b7`).
  - Never publishes records that are currently unpublished drafts (`is_published == False`),
    updating their draft metadata safely in place.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Tuple

AUREON_COMMUNITY_ID = "7375f9e9-226d-4db6-89a5-49f487d705b7"
GARY_ORCID = "0009-0004-2792-4649"
REPO_URL = "https://github.com/RA-CONSULTING/Aureon-OS"
HF_7B_URL = "https://huggingface.co/GaryLeckey/aureon-7b"

# Clean human-readable titles ONLY for records originally uploaded with raw filenames or ALL-CAPS headers
TITLE_POLISH: Dict[str, str] = {
    "21526368": "The HNC Mycelium White Paper: Distributed Bio-Inspired Network Topology and Simplicial Memory in the Harmonic Nexus Core",
    "21526360": "The Harmonic Nexus Core Grand Unified Framework (v4): Primary-Source Mathematical Formulation and Empirical Bounds",
    "21526354": "The HNC-Aureon Unified White Paper: Coupled Delay-Differential Field Dynamics and Autonomous Cognitive Architecture",
    "21526433": "Electro-Plasma-Acoustic Shield (EPAS) Vacuum-Coupled Energy Architecture: Theoretical White Paper (2026)",
    "21526443": "Harmonic Solar System Survey: Orbital Resonance Ratios and Multi-Body Coherence Analysis",
    "21526470": "The Doorbell Hypothesis: Resonant Threshold Triggering and Phase-Locked Attractor Transitions in Coupled Oscillatory Fields",
    "21526542": "HNC Matrix Verification: Computational Audit and Algebraic Consistency Protocol",
    "21526547": "Multi-Laboratory Testing Procedures (UTRE): Standardized Cross-Lab Replication Protocol for the HNC Program",
    "21526512": "Experimental Validation Plan (UTRE): Pre-Registered Test Matrix and Acceptance Thresholds",
    "21526482": "Complete Evidence Synthesis: Cross-Domain Verification Ledger for the Harmonic Nexus Core Program",
    "21526480": "Aureon White Paper Research Hub: Master Index and Epistemic Architecture of the HNC Corpus",
}

CLUSTER_PROFILES: Dict[str, Dict[str, Any]] = {
    "llm_gpnc_ocdm": {
        "controlled_subjects": [
            "euroscivoc:297",
            "euroscivoc:933",
            "euroscivoc:939",
            "euroscivoc:1589",
            "euroscivoc:1215",
            "euroscivoc:455",
            "mesh:D000069550",
            "mesh:D009323",
        ],
        "keywords": [
            "Large Language Models",
            "Token-Free Language Models",
            "Byte Latent Transformer",
            "Ogham32",
            "Model Quantization",
            "Sub-2-Bit Quantization",
            "Geometric Prime Number Compression",
            "Walsh-Hadamard Transform",
            "Residue Number System",
            "KV Cache Compression",
            "Orthogonal Chirp Division Multiplexing",
            "Quaternion Neural Networks",
            "Edge AI",
            "Harmonic Nexus Core",
            "Aureon OS",
            "cs.CL",
            "cs.LG",
            "cs.DC",
            "math-ph",
        ],
        "anchor_doi": "10.5281/zenodo.25732746",
        "extra_links": [
            ("10.5281/zenodo.25199672", "doi", "references", "publication-preprint"),
            (HF_7B_URL, "url", "references", "other"),
        ],
    },
    "optics_dwc_lumina": {
        "controlled_subjects": [
            "euroscivoc:251",
            "euroscivoc:44406885",
            "euroscivoc:1545",
            "euroscivoc:1207",
            "euroscivoc:793",
            "euroscivoc:1727",
            "mesh:D055095",
            "mesh:D010825",
        ],
        "keywords": [
            "Diffractive Optical Neural Networks",
            "Optical Computing",
            "Wave Computing",
            "Nonlinear Optics",
            "Four-Wave Mixing",
            "Phase Conjugation",
            "Photonic Computing",
            "Coherent Light Source",
            "Quantum Benchmarking",
            "Stochastic Parallel Gradient Descent",
            "LIDAR",
            "Quantum Interference",
            "Harmonic Nexus Core",
            "physics.optics",
            "quant-ph",
            "cs.ET",
        ],
        "anchor_doi": "10.5281/zenodo.24781297",
        "extra_links": [
            ("10.5281/zenodo.17573586", "doi", "references", "publication-technicalnote"),
        ],
    },
    "neuro_eeg_lssp": {
        "controlled_subjects": [
            "mesh:D009488",
            "mesh:D004569",
            "mesh:D015225",
            "euroscivoc:1215",
            "euroscivoc:329",
            "euroscivoc:297",
        ],
        "keywords": [
            "Computational Neuroscience",
            "Electroencephalography",
            "Magnetoencephalography",
            "EEG",
            "MEG",
            "Inter-Trial Phase Coherence",
            "Neural Oscillations",
            "Phase-Amplitude Coupling",
            "OpenNeuro",
            "Pre-Registration",
            "Golden Ratio",
            "Cognitive Architecture",
            "PEFCphiS",
            "Leckey Substrate Scaling Protocol",
            "Harmonic Nexus Core",
            "q-bio.NC",
            "eess.SP",
        ],
        "anchor_doi": "10.5281/zenodo.23977992",
        "extra_links": [
            ("10.5281/zenodo.21530644", "doi", "references", "publication-preprint"),
            ("10.5281/zenodo.21530780", "doi", "references", "publication-preprint"),
        ],
    },
    "biophysics_biomolecule": {
        "controlled_subjects": [
            "euroscivoc:329",
            "euroscivoc:315",
            "euroscivoc:53",
            "mesh:D001703",
            "mesh:D001671",
            "mesh:D012815",
        ],
        "keywords": [
            "Biophysics",
            "Molecular Biophysics",
            "Biomolecular Resonance",
            "Vibrational Spectroscopy",
            "Phenolic Compounds",
            "Frequency Packet Modeling",
            "Bioelectromagnetics",
            "Computational Biochemistry",
            "Harmonic Nexus Core",
            "q-bio.BM",
            "physics.bio-ph",
        ],
        "anchor_doi": "10.5281/zenodo.21530783",
        "extra_links": [
            ("10.5281/zenodo.21529341", "doi", "references", "publication-preprint"),
        ],
    },
    "auris_mycelium_agents": {
        "controlled_subjects": [
            "euroscivoc:297",
            "euroscivoc:933",
            "euroscivoc:1055",
            "euroscivoc:329",
            "mesh:D001185",
            "mesh:D008962",
        ],
        "keywords": [
            "Autonomous Agents",
            "Multi-Agent Systems",
            "Complex Adaptive Systems",
            "Bio-Inspired Computing",
            "Physarum Polycephalum",
            "Mycelial Networks",
            "Simplicial Complexes",
            "Topological Deep Learning",
            "Kuramoto Synchronization",
            "Symbolic AI",
            "Artificial Life",
            "Auris System",
            "Harmonic Nexus Core",
            "Aureon OS",
            "cs.AI",
            "cs.MA",
            "nlin.AO",
        ],
        "anchor_doi": "10.5281/zenodo.21526368",
        "extra_links": [
            ("10.5281/zenodo.25732746", "doi", "isreferencedby", "publication-preprint"),
        ],
    },
    "aerospace_epas_druid": {
        "controlled_subjects": [
            "euroscivoc:271",
            "euroscivoc:273",
            "euroscivoc:259",
            "euroscivoc:44406885",
            "mesh:D000162",
            "mesh:D010825",
        ],
        "keywords": [
            "Spacecraft Shielding",
            "Orbital Debris Mitigation",
            "Micrometeoroid Protection",
            "Plasma Physics",
            "Electro-Plasma-Acoustic Shield",
            "EPAS",
            "Acoustic Radiation Force",
            "Magnetohydrodynamics",
            "Four-Wave Mixing",
            "Electromagnetic Propulsion",
            "Aerospace Engineering",
            "Project Druid",
            "Harmonic Nexus Core",
            "physics.plasm-ph",
            "physics.space-ph",
            "physics.app-ph",
        ],
        "anchor_doi": "10.5281/zenodo.21540051",
        "extra_links": [
            ("10.5281/zenodo.17548802", "doi", "references", "publication-technicalnote"),
        ],
    },
    "astro_solar_spaceweather": {
        "controlled_subjects": [
            "euroscivoc:257",
            "euroscivoc:759",
            "euroscivoc:763",
            "euroscivoc:30019",
            "mesh:D001256",
            "mesh:D010825",
        ],
        "keywords": [
            "Astrophysics",
            "Radio Astronomy",
            "21-cm Hydrogen Hyperfine Line",
            "Wow! Signal",
            "Sagittarius A*",
            "Galactic Center",
            "Orbital Resonance",
            "Celestial Mechanics",
            "Heliophysics",
            "Space Weather",
            "Schumann Resonance",
            "Planetary Harmonics",
            "Harmonic Nexus Core",
            "astro-ph.GA",
            "astro-ph.EP",
            "physics.space-ph",
        ],
        "anchor_doi": "10.5281/zenodo.21526476",
        "extra_links": [
            ("10.5281/zenodo.17529554", "doi", "references", "publication-technicalnote"),
        ],
    },
    "qgita_signal_detection": {
        "controlled_subjects": [
            "euroscivoc:1215",
            "euroscivoc:1053",
            "euroscivoc:1055",
            "euroscivoc:793",
            "mesh:D012815",
            "mesh:D010825",
        ],
        "keywords": [
            "Signal Processing",
            "Structural Event Detection",
            "Changepoint Detection",
            "Anomaly Detection",
            "Nonlinear Time-Series Analysis",
            "Phase Coherence",
            "Consensus Algorithms",
            "Quantum Gravity",
            "QGITA",
            "Lighthouse Protocol",
            "Quantum Metrology",
            "Harmonic Nexus Core",
            "eess.SP",
            "stat.ME",
            "gr-qc",
        ],
        "anchor_doi": "10.5281/zenodo.21526408",
        "extra_links": [
            ("10.5281/zenodo.17531249", "doi", "references", "publication-preprint"),
        ],
    },
    "quant_finance_trading": {
        "controlled_subjects": [
            "euroscivoc:521",
            "euroscivoc:933",
            "euroscivoc:307",
            "euroscivoc:355",
            "mesh:D004467",
            "mesh:D012984",
        ],
        "keywords": [
            "Quantitative Finance",
            "Algorithmic Trading",
            "Market Microstructure",
            "Financial Time Series",
            "Limit Order Book",
            "High-Frequency Trading",
            "Computational Economics",
            "Risk Management",
            "Backtesting",
            "Reproducible Research",
            "Aureon Quantum Trading System",
            "Aureon OS",
            "Harmonic Nexus Core",
            "q-fin.TR",
            "q-fin.ST",
            "q-fin.CP",
        ],
        "anchor_doi": "10.5281/zenodo.21526494",
        "extra_links": [
            ("10.5281/zenodo.17666082", "doi", "references", "software"),
        ],
    },
    "archaeology_ogham_substrate": {
        "controlled_subjects": [
            "euroscivoc:611",
            "euroscivoc:613",
            "euroscivoc:587",
            "euroscivoc:561",
            "mesh:D001106",
            "mesh:D008037",
        ],
        "keywords": [
            "Computational Archaeology",
            "Digital Humanities",
            "Epigraphy",
            "Celtic Ogham",
            "Runic Futhork",
            "Maeshowe",
            "Orkney Neolithic",
            "Atlantic Seaboard",
            "Prehistoric Cultural Transmission",
            "Historical Metrology",
            "Comparative Linguistics",
            "Provenance Ledger",
            "Pattern Recognition",
            "physics.hist-ph",
            "cs.CL",
        ],
        "anchor_doi": "10.5281/zenodo.21529333",
        "extra_links": [
            ("10.5281/zenodo.21529306", "doi", "references", "publication-preprint"),
            ("10.5281/zenodo.25732746", "doi", "isreferencedby", "publication-preprint"),
        ],
    },
    "verification_metrology_audit": {
        "controlled_subjects": [
            "euroscivoc:355",
            "euroscivoc:941",
            "euroscivoc:307",
            "mesh:D012586Q000295",
            "mesh:D010825Q000379",
            "mesh:D012984Q000592",
        ],
        "keywords": [
            "Reproducible Research",
            "Verification and Validation",
            "Open Science",
            "Experimental Design",
            "Metrology",
            "Inter-Laboratory Replication",
            "Falsifiability",
            "Data Provenance",
            "Scientific Audit",
            "Uncertainty Quantification",
            "Epistemic Governance",
            "Harmonic Nexus Core",
            "Aureon OS",
            "physics.data-an",
            "stat.ME",
            "cs.SE",
        ],
        "anchor_doi": "10.5281/zenodo.21529341",
        "extra_links": [
            ("10.5281/zenodo.21529345", "doi", "references", "publication-preprint"),
        ],
    },
    "math_physics_hnc_theory": {
        "controlled_subjects": [
            "euroscivoc:1053",
            "euroscivoc:261",
            "euroscivoc:1055",
            "euroscivoc:793",
            "mesh:D010825",
            "mesh:D008962",
        ],
        "keywords": [
            "Mathematical Physics",
            "Nonlinear Dynamics",
            "Delay-Differential Equations",
            "Coupled Oscillators",
            "Kuramoto Synchronization",
            "Phase Coherence",
            "Complex Systems",
            "Emergent Spacetime",
            "Information Geometry",
            "Resonant Field Theory",
            "Harmonic Nexus Core",
            "math-ph",
            "nlin.AO",
            "nlin.CD",
            "quant-ph",
        ],
        "anchor_doi": "10.5281/zenodo.21526360",
        "extra_links": [
            ("10.5281/zenodo.21529341", "doi", "isreferencedby", "publication-preprint"),
        ],
    },
}


EXACT_RECORD_CLUSTERS: Dict[str, str] = {
    # 1. Foundation Models, Ogham32, GPNC & Fresnel OCDM (2)
    "25732746": "llm_gpnc_ocdm",
    "25199672": "llm_gpnc_ocdm",
    # 2. Diffractive Wave Computing, Nonlinear Optics, LIDAR & Coherent Light (5)
    "24781297": "optics_dwc_lumina",
    "21540072": "optics_dwc_lumina",
    "21526488": "optics_dwc_lumina",
    "21526406": "optics_dwc_lumina",
    "17573586": "optics_dwc_lumina",
    # 3. Computational Neuroscience, Open EEG/MEG (LSSP) & PEFCphiS (3)
    "23977992": "neuro_eeg_lssp",
    "21530780": "neuro_eeg_lssp",
    "21530644": "neuro_eeg_lssp",
    # 4. Biophysics & Biomolecular Frequency Packets (1)
    "21530783": "biophysics_biomolecule",
    # 5. Autonomous Agents, Auris Symbolic Life & Simplicial Mycelium (4)
    "21526486": "auris_mycelium_agents",
    "21526368": "auris_mycelium_agents",
    "21526350": "auris_mycelium_agents",
    "21526346": "auris_mycelium_agents",
    # 6. Aerospace, Plasma-Acoustic Spacecraft Shielding (EPAS / Druid / Alfie) (10)
    "22207880": "aerospace_epas_druid",
    "21540051": "aerospace_epas_druid",
    "21526449": "aerospace_epas_druid",
    "21526447": "aerospace_epas_druid",
    "21526441": "aerospace_epas_druid",
    "21526435": "aerospace_epas_druid",
    "21526433": "aerospace_epas_druid",
    "21526427": "aerospace_epas_druid",
    "21526423": "aerospace_epas_druid",
    "17548802": "aerospace_epas_druid",
    # 7. Astrophysics, Radio Astronomy, Solar Harmonics & Astronomical Coherence (5)
    "21526476": "astro_solar_spaceweather",
    "21526443": "astro_solar_spaceweather",
    "21526439": "astro_solar_spaceweather",
    "17529554": "astro_solar_spaceweather",
    "17529232": "astro_solar_spaceweather",
    # 8. QGITA Structural Signal Detection & Quantum Transmission Protocols (4)
    "21526408": "qgita_signal_detection",
    "21526382": "qgita_signal_detection",
    "17531249": "qgita_signal_detection",
    "17531133": "qgita_signal_detection",
    # 9. Quantitative Finance, Algorithmic Trading & Market Microstructure (4)
    "21526540": "quant_finance_trading",
    "21526494": "quant_finance_trading",
    "21526372": "quant_finance_trading",
    "17666082": "quant_finance_trading",
    # 10. Computational Archaeology, Ogham-Futhork Epigraphy & Atlantic Substrate (12)
    "21529333": "archaeology_ogham_substrate",
    "21529317": "archaeology_ogham_substrate",
    "21529306": "archaeology_ogham_substrate",
    "21529300": "archaeology_ogham_substrate",
    "21529291": "archaeology_ogham_substrate",
    "21529286": "archaeology_ogham_substrate",
    "21529284": "archaeology_ogham_substrate",
    "21529282": "archaeology_ogham_substrate",
    "21526472": "archaeology_ogham_substrate",
    "21526445": "archaeology_ogham_substrate",
    "21526412": "archaeology_ogham_substrate",
    "17529246": "archaeology_ogham_substrate",
    # 11. Verification, Metrology, UTRE Replication & Epistemic Governance (18)
    "21529345": "verification_metrology_audit",
    "21529341": "verification_metrology_audit",
    "21526555": "verification_metrology_audit",
    "21526551": "verification_metrology_audit",
    "21526549": "verification_metrology_audit",
    "21526547": "verification_metrology_audit",
    "21526544": "verification_metrology_audit",
    "21526542": "verification_metrology_audit",
    "21526538": "verification_metrology_audit",
    "21526518": "verification_metrology_audit",
    "21526514": "verification_metrology_audit",
    "21526512": "verification_metrology_audit",
    "21526508": "verification_metrology_audit",
    "21526504": "verification_metrology_audit",
    "21526502": "verification_metrology_audit",
    "21526500": "verification_metrology_audit",
    "21526482": "verification_metrology_audit",
    "21526480": "verification_metrology_audit",
    # 12. Mathematical Physics, Nonlinear Delay-Differential Oscillators & HNC Theory (14)
    "21539997": "math_physics_hnc_theory",
    "21526470": "math_physics_hnc_theory",
    "21526418": "math_physics_hnc_theory",
    "21526414": "math_physics_hnc_theory",
    "21526386": "math_physics_hnc_theory",
    "21526378": "math_physics_hnc_theory",
    "21526374": "math_physics_hnc_theory",
    "21526360": "math_physics_hnc_theory",
    "21526354": "math_physics_hnc_theory",
    "17546501": "math_physics_hnc_theory",
    "17546413": "math_physics_hnc_theory",
    "17546276": "math_physics_hnc_theory",
    "17531331": "math_physics_hnc_theory",
    "17527831": "math_physics_hnc_theory",
}


def classify_record(rec_id: str, title: str, desc: str) -> str:
    rid = str(rec_id)
    if rid in EXACT_RECORD_CLUSTERS:
        return EXACT_RECORD_CLUSTERS[rid]
    import re
    t = title.lower()
    if "harmonic llm" in t or "gpnc" in t or "ogham32" in t:
        return "llm_gpnc_ocdm"
    if any(k in t for k in ("diffractive", "luminacell", "illumination chip", "lidar", "quantum amplifier")):
        return "optics_dwc_lumina"
    if re.search(r"\b(eeg|meg|lssp|openneuro)\b", t) or "pefc" in t:
        return "neuro_eeg_lssp"
    if "biomolecule" in t:
        return "biophysics_biomolecule"
    if any(k in t for k in ("mycelium", "algorithmic life", "lifelike behavior", "mirror entity")):
        return "auris_mycelium_agents"
    if any(k in t for k in ("epas", "electro-plasma-acoustic", "project druid", "project alfie", "micrometeoroid")):
        return "aerospace_epas_druid"
    if any(k in t for k in ("sagittarius", "wow signal", "solar system", "astronomical")):
        return "astro_solar_spaceweather"
    if any(k in t for k in ("qgita", "quantum gravity in the act", "lambda materialization")):
        return "qgita_signal_detection"
    if any(k in t for k in ("trading", "aqts")):
        return "quant_finance_trading"
    if any(k in t for k in ("maeshowe", "atlantic", "arctic threshold", "threshold", "substrate", "sumerian", "barons")):
        return "archaeology_ogham_substrate"
    if any(k in t for k in ("utre", "replication", "verification", "validation", "methodology", "protocol", "audit", "hub")):
        return "verification_metrology_audit"
    return "math_physics_hnc_theory"


def _load_token(repo_root: Path) -> str:
    for key in ("ZENODO_TOKEN", "ZENODO_ACCESS_TOKEN", "ZENODO_API_TOKEN"):
        val = os.environ.get(key, "").strip()
        if val:
            return val
    env_file = repo_root / ".env"
    if env_file.is_file():
        for line in env_file.read_text(encoding="utf-8", errors="ignore").splitlines():
            s = line.strip()
            if s.startswith("ZENODO_TOKEN="):
                return s.split("=", 1)[1].strip().strip('"').strip("'")
    raise RuntimeError("ZENODO_TOKEN not found in environment or .env")


def _api_call(
    url: str,
    token: str,
    *,
    method: str = "GET",
    payload: Dict[str, Any] | None = None,
    rdm_accept: bool = True,
) -> Tuple[int, Any]:
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.inveniordm.v1+json" if rdm_accept else "application/json",
        "User-Agent": "aureon-os-zenodo-curator/2.1",
    }
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    if data is not None:
        headers["Content-Type"] = "application/json"

    for attempt in range(5):
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=90) as resp:
                raw = resp.read().decode("utf-8")
                return resp.status, (json.loads(raw) if raw.strip() else {})
        except urllib.error.HTTPError as exc:
            if exc.code in (429, 502, 503, 504) and attempt < 4:
                retry_after = float(exc.headers.get("Retry-After") or (4 * (attempt + 1)))
                time.sleep(max(2.0, retry_after))
                continue
            return exc.code, exc.read().decode("utf-8", errors="replace")[:900]
        except Exception as exc:
            if attempt < 4:
                time.sleep(3.0 * (attempt + 1))
                continue
            return 599, repr(exc)
    return 599, "retries_exhausted"


def _normalize_creators(existing_creators: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    gary_added = False
    for c in existing_creators or []:
        po = dict(c.get("person_or_org") or {})
        raw_name = str(po.get("name") or f"{po.get('family_name', '')}, {po.get('given_name', '')}").lower()
        is_gary = ("leckey" in raw_name) or ("gary" in raw_name) or ("quantum frequency" in raw_name)
        if is_gary:
            if gary_added:
                continue
            entry: Dict[str, Any] = {
                "person_or_org": {
                    "type": "personal",
                    "given_name": "Gary Anthony",
                    "family_name": "Leckey",
                    "identifiers": [{"scheme": "orcid", "identifier": GARY_ORCID}],
                },
                "affiliations": [
                    {"name": "Aureon Institute"},
                    {"name": "Aureon Zorza Technologies (R&A Consulting and Brokerage Services Ltd)"},
                ],
            }
            if c.get("role") and isinstance(c["role"], dict) and c["role"].get("id"):
                entry["role"] = {"id": c["role"]["id"]}
            out.append(entry)
            gary_added = True
        else:
            clean_po: Dict[str, Any] = {"type": po.get("type", "personal")}
            if po.get("family_name"):
                clean_po["family_name"] = po["family_name"]
            if po.get("given_name"):
                clean_po["given_name"] = po["given_name"]
            if not clean_po.get("family_name") and po.get("name"):
                clean_po["name"] = po["name"]
            if po.get("identifiers"):
                clean_po["identifiers"] = [
                    {"scheme": i["scheme"], "identifier": i["identifier"]}
                    for i in po["identifiers"]
                    if i.get("scheme") and i.get("identifier")
                ]
            co_entry: Dict[str, Any] = {"person_or_org": clean_po}
            affs = [
                {"name": a["name"]}
                for a in (c.get("affiliations") or [])
                if isinstance(a, dict) and a.get("name")
            ]
            if affs:
                co_entry["affiliations"] = affs
            if c.get("role") and isinstance(c["role"], dict) and c["role"].get("id"):
                co_entry["role"] = {"id": c["role"]["id"]}
            out.append(co_entry)

    if not gary_added:
        out.insert(
            0,
            {
                "person_or_org": {
                    "type": "personal",
                    "given_name": "Gary Anthony",
                    "family_name": "Leckey",
                    "identifiers": [{"scheme": "orcid", "identifier": GARY_ORCID}],
                },
                "affiliations": [
                    {"name": "Aureon Institute"},
                    {"name": "Aureon Zorza Technologies (R&A Consulting and Brokerage Services Ltd)"},
                ],
            },
        )
    return out


def _build_subjects(existing_subjects: List[Dict[str, Any]], profile: Dict[str, Any]) -> List[Dict[str, str]]:
    out: List[Dict[str, str]] = []
    seen_ids: set[str] = set()
    seen_terms: set[str] = set()

    for cid in profile["controlled_subjects"]:
        if cid not in seen_ids:
            seen_ids.add(cid)
            out.append({"id": cid})

    for kw in profile["keywords"]:
        low = kw.strip().lower()
        if low and low not in seen_terms:
            seen_terms.add(low)
            out.append({"subject": kw.strip()})

    # Preserve any existing unique domain keywords (skipping generic 1-word filler if already covered)
    skip_generic = {"engineering", "applied physics", "validation", "verification", "replication"}
    for s in existing_subjects or []:
        if not isinstance(s, dict):
            continue
        if s.get("id"):
            sid = str(s["id"])
            if sid not in seen_ids:
                seen_ids.add(sid)
                out.append({"id": sid})
        elif s.get("subject"):
            term = str(s["subject"]).strip()
            low = term.lower()
            if term and low not in seen_terms and low not in skip_generic:
                seen_terms.add(low)
                out.append({"subject": term})
    return out


def _build_related_identifiers(
    rec_doi: str,
    existing_rels: List[Dict[str, Any]],
    profile: Dict[str, Any],
) -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    seen: set[str] = set()

    for r in existing_rels or []:
        ident = str(r.get("identifier") or "").strip()
        if not ident or ident == rec_doi:
            continue
        key = ident.lower()
        if key in seen:
            continue
        seen.add(key)
        entry: Dict[str, Any] = {
            "identifier": ident,
            "scheme": r.get("scheme") or ("doi" if ident.startswith("10.") else "url"),
            "relation_type": {"id": (r.get("relation_type") or {}).get("id", "references")},
        }
        rt_id = (r.get("resource_type") or {}).get("id")
        if rt_id:
            entry["resource_type"] = {"id": rt_id}
        out.append(entry)

    # Ensure Aureon-OS software supplement link is present
    if REPO_URL.lower() not in seen:
        seen.add(REPO_URL.lower())
        out.append(
            {
                "identifier": REPO_URL,
                "scheme": "url",
                "relation_type": {"id": "issupplementedby"},
                "resource_type": {"id": "software"},
            }
        )

    anchor = profile.get("anchor_doi", "")
    if anchor and anchor != rec_doi and anchor.lower() not in seen:
        seen.add(anchor.lower())
        out.append(
            {
                "identifier": anchor,
                "scheme": "doi",
                "relation_type": {"id": "ispartof" if anchor.endswith("21529341") else "references"},
                "resource_type": {"id": "publication-preprint"},
            }
        )

    for ident, scheme, rel_id, res_id in profile.get("extra_links", []):
        if ident == rec_doi or ident.lower() in seen:
            continue
        seen.add(ident.lower())
        item: Dict[str, Any] = {
            "identifier": ident,
            "scheme": scheme,
            "relation_type": {"id": rel_id},
        }
        if res_id != "other":
            item["resource_type"] = {"id": res_id}
        out.append(item)

    return out


def _clean_metadata_for_put(md: Dict[str, Any]) -> Dict[str, Any]:
    clean = dict(md)
    # Strip read-only expanded UI subfields on resource_type, rights, languages, dates
    if isinstance(clean.get("resource_type"), dict) and "id" in clean["resource_type"]:
        rt_id = clean["resource_type"]["id"]
        if rt_id == "publication":
            rt_id = "publication-preprint"
        clean["resource_type"] = {"id": rt_id}

    if isinstance(clean.get("rights"), list):
        new_rights = []
        for r in clean["rights"]:
            if isinstance(r, dict) and r.get("id"):
                new_rights.append({"id": r["id"]})
            elif isinstance(r, dict):
                new_rights.append({k: v for k, v in r.items() if k in ("title", "description", "link")})
        clean["rights"] = new_rights or [{"id": "cc-by-4.0"}]
    else:
        clean["rights"] = [{"id": "cc-by-4.0"}]

    clean["languages"] = [{"id": "eng"}]

    if isinstance(clean.get("dates"), list):
        clean_dates = []
        for d in clean["dates"]:
            if isinstance(d, dict) and d.get("date") and isinstance(d.get("type"), dict) and d["type"].get("id"):
                item = {"date": d["date"], "type": {"id": d["type"]["id"]}}
                if d.get("description"):
                    item["description"] = d["description"]
                clean_dates.append(item)
        if clean_dates:
            clean["dates"] = clean_dates
        else:
            clean.pop("dates", None)

    return clean


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--report-out", default="reports/benchmarks/zenodo_portfolio_metadata_audit.json")
    args = ap.parse_args()

    repo_root = Path(__file__).resolve().parents[2]
    token = _load_token(repo_root)

    # 1. Fetch all user records (published + drafts) via InvenioRDM /api/user/records
    records: List[Dict[str, Any]] = []
    page = 1
    while True:
        st, body = _api_call(
            f"https://zenodo.org/api/user/records?size=25&page={page}&allversions=true",
            token,
            rdm_accept=True,
        )
        if st >= 400 or not isinstance(body, dict):
            print(f"Failed listing user/records page={page}: {st} {body}", file=sys.stderr)
            return 1
        hits = (body.get("hits") or {}).get("hits") or []
        if not hits:
            break
        records.extend(hits)
        if len(hits) < 25:
            break
        page += 1

    print(f"[zenodo-curator] Discovered {len(records)} user records on Zenodo.", flush=True)

    summary_rows: List[Dict[str, Any]] = []
    cluster_counts: Dict[str, int] = {}
    updated_published = 0
    updated_drafts = 0
    communities_added = 0
    failures: List[Dict[str, Any]] = []

    for idx, rec in enumerate(records, 1):
        rid = str(rec.get("id"))
        was_published = bool(rec.get("is_published", True)) and rec.get("status") != "draft"
        md_orig = rec.get("metadata") or {}
        orig_title = str(md_orig.get("title") or "").strip()
        desc_orig = str(md_orig.get("description") or "")
        rec_doi = ((rec.get("pids") or {}).get("doi") or {}).get("identifier") or f"10.5281/zenodo.{rid}"

        cluster = classify_record(rid, orig_title, desc_orig)
        cluster_counts[cluster] = cluster_counts.get(cluster, 0) + 1
        profile = CLUSTER_PROFILES[cluster]

        if args.dry_run:
            summary_rows.append({"id": rid, "cluster": cluster, "title": TITLE_POLISH.get(rid, orig_title), "dry_run": True})
            continue

        # Open or fetch draft
        if was_published:
            st_d, draft = _api_call(f"https://zenodo.org/api/records/{rid}/draft", token, method="POST", rdm_accept=True)
            if st_d >= 400 or not isinstance(draft, dict):
                st_d, draft = _api_call(f"https://zenodo.org/api/records/{rid}/draft", token, method="GET", rdm_accept=True)
        else:
            st_d, draft = _api_call(f"https://zenodo.org/api/records/{rid}/draft", token, method="GET", rdm_accept=True)

        if st_d >= 400 or not isinstance(draft, dict) or "metadata" not in draft:
            failures.append({"id": rid, "stage": "open_draft", "status": st_d, "detail": str(draft)[:300]})
            print(f"[{idx:02d}/{len(records)}] ERROR open_draft {rid}: {st_d}", flush=True)
            continue

        md_new = _clean_metadata_for_put(draft["metadata"])
        if rid in TITLE_POLISH:
            md_new["title"] = TITLE_POLISH[rid]
        md_new["creators"] = _normalize_creators(md_new.get("creators") or [])
        md_new["subjects"] = _build_subjects(md_new.get("subjects") or [], profile)
        md_new["related_identifiers"] = _build_related_identifiers(
            rec_doi,
            md_new.get("related_identifiers") or [],
            profile,
        )

        custom_fields = dict(draft.get("custom_fields") or {})
        custom_fields["code:codeRepository"] = REPO_URL

        put_body = {
            "access": draft["access"],
            "files": draft["files"],
            "metadata": md_new,
            "custom_fields": custom_fields,
        }

        st_put, upd = _api_call(
            f"https://zenodo.org/api/records/{rid}/draft",
            token,
            method="PUT",
            payload=put_body,
            rdm_accept=True,
        )
        val_errs = upd.get("errors") if isinstance(upd, dict) else None
        if st_put >= 400 or not isinstance(upd, dict) or val_errs:
            failures.append({"id": rid, "stage": "put_draft", "status": st_put, "errors": val_errs or str(upd)[:300]})
            print(f"[{idx:02d}/{len(records)}] ERROR put_draft {rid}: {st_put} errs={val_errs}", flush=True)
            continue

        comm_linked = AUREON_COMMUNITY_ID in (((rec.get("parent") or {}).get("communities") or {}).get("ids") or [])

        if was_published:
            st_pub, pub = _api_call(
                f"https://zenodo.org/api/records/{rid}/draft/actions/publish",
                token,
                method="POST",
                rdm_accept=True,
            )
            if st_pub >= 400:
                failures.append({"id": rid, "stage": "publish", "status": st_pub, "detail": str(pub)[:300]})
                print(f"[{idx:02d}/{len(records)}] ERROR publish {rid}: {st_pub}", flush=True)
                continue
            updated_published += 1

            # Enroll in aureon-institute community if missing
            if not comm_linked:
                st_c, c_res = _api_call(
                    f"https://zenodo.org/api/records/{rid}/communities",
                    token,
                    method="POST",
                    payload={"communities": [{"id": AUREON_COMMUNITY_ID}]},
                    rdm_accept=False,
                )
                if st_c < 300 and isinstance(c_res, dict):
                    for proc in c_res.get("processed") or []:
                        req_id = ((proc.get("request") or {}).get("id"))
                        if req_id:
                            st_a, _ = _api_call(
                                f"https://zenodo.org/api/requests/{req_id}/actions/accept",
                                token,
                                method="POST",
                                payload={},
                                rdm_accept=False,
                            )
                            if st_a < 300:
                                comm_linked = True
                                communities_added += 1
        else:
            updated_drafts += 1

        n_ctrl = sum(1 for s in md_new["subjects"] if "id" in s)
        n_kw = sum(1 for s in md_new["subjects"] if "subject" in s)
        summary_rows.append(
            {
                "id": rid,
                "doi": rec_doi if was_published else None,
                "state": "published" if was_published else "draft_preserved",
                "cluster": cluster,
                "resource_type": md_new["resource_type"]["id"],
                "title": md_new["title"],
                "controlled_subjects": n_ctrl,
                "keyword_tags": n_kw,
                "related_identifiers": len(md_new["related_identifiers"]),
                "in_aureon_institute_community": comm_linked,
            }
        )
        print(
            f"[{idx:02d}/{len(records)}] OK id={rid} ({'pub' if was_published else 'draft'}) "
            f"cluster={cluster} ctrl_subj={n_ctrl} kw={n_kw} rel={len(md_new['related_identifiers'])} comm={comm_linked}",
            flush=True,
        )
        time.sleep(0.55)

    report = {
        "schema": "aureon.zenodo_portfolio_curation.v1",
        "total_records_discovered": len(records),
        "updated_published_records": updated_published,
        "updated_unpublished_drafts_preserved": updated_drafts,
        "newly_enrolled_in_aureon_institute_community": communities_added,
        "failures_count": len(failures),
        "failures": failures,
        "cluster_distribution": dict(sorted(cluster_counts.items(), key=lambda kv: -kv[1])),
        "records": summary_rows,
    }
    out_path = (repo_root / args.report_out).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(
        f"[zenodo-curator] DONE published={updated_published} drafts={updated_drafts} "
        f"new_community_links={communities_added} failures={len(failures)}",
        flush=True,
    )
    return 0 if not failures else 2


if __name__ == "__main__":
    raise SystemExit(main())
