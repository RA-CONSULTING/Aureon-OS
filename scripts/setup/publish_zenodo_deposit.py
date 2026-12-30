#!/usr/bin/env python3
"""Publish or stage an arXiv preprint deposit on Zenodo via REST API v1.

Reads `ZENODO_TOKEN` (or `ZENODO_ACCESS_TOKEN`) from the environment or `.env` (never logging the
token), creates either a new version of an existing Zenodo record (`--parent-recid 25199672`) or a
fresh preprint deposit, uploads the compiled PDF, arXiv `.tar.gz` source bundle, standalone `.tex`,
and JSON benchmark receipt, sets full `.zenodo.json` metadata, and optionally publishes (`--publish`).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict

ZENODO_API = "https://zenodo.org/api/deposit/depositions"


def _load_token(repo_root: Path) -> str:
    for key in ("ZENODO_TOKEN", "ZENODO_ACCESS_TOKEN", "ZENODO_API_TOKEN"):
        val = os.environ.get(key, "").strip()
        if val:
            return val
    env_file = repo_root / ".env"
    if env_file.is_file():
        for line in env_file.read_text(encoding="utf-8", errors="ignore").splitlines():
            s = line.strip()
            if not s or s.startswith("#") or "=" not in s:
                continue
            k, v = s.split("=", 1)
            if k.strip() in {"ZENODO_TOKEN", "ZENODO_ACCESS_TOKEN", "ZENODO_API_TOKEN"}:
                cand = v.strip().strip('"').strip("'")
                if cand:
                    return cand
    return ""


def _api_json(url: str, token: str, *, method: str = "GET", payload: Dict[str, Any] | None = None) -> Dict[str, Any]:
    data = None
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/json",
        "User-Agent": "aureon-os-zenodo-publisher/2.1",
    }
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=90) as resp:
        raw = resp.read().decode("utf-8")
        return json.loads(raw) if raw.strip() else {}


def _upload_bucket_file(bucket_url: str, token: str, file_path: Path) -> Dict[str, Any]:
    url = f"{bucket_url.rstrip('/')}/{urllib.parse.quote(file_path.name)}"
    body = file_path.read_bytes()
    req = urllib.request.Request(
        url,
        data=body,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/octet-stream",
            "Content-Length": str(len(body)),
            "User-Agent": "aureon-os-zenodo-publisher/2.1",
        },
        method="PUT",
    )
    with urllib.request.urlopen(req, timeout=180) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main() -> int:
    import urllib.parse  # noqa: F401

    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--paper-dir",
        default="papers/hnc_ogham32_gpnc_v2_arxiv",
        help="Directory containing .zenodo.json, compiled PDF, and arXiv source bundle.",
    )
    ap.add_argument(
        "--parent-recid",
        default="",
        help="Optional existing Zenodo record ID (e.g. 25199672) to create a new version under Concept DOI.",
    )
    ap.add_argument(
        "--publish",
        action="store_true",
        help="Mint DOI and publish immediately (omit to leave as reviewable Zenodo draft).",
    )
    args = ap.parse_args()

    here = Path(__file__).resolve()
    repo_root = next((p for p in here.parents if (p / "papers").is_dir()), here.parents[2])
    paper_dir = (repo_root / args.paper_dir).resolve()
    meta_path = paper_dir / ".zenodo.json"
    if not meta_path.is_file():
        print(f"Missing {meta_path}", file=sys.stderr)
        return 1

    token = _load_token(repo_root)
    if not token:
        print(
            "ERROR: ZENODO_TOKEN is not set in environment or .env. "
            "Create a Zenodo Personal Access Token with deposit:write (and deposit:actions to publish) "
            "at https://zenodo.org/account/settings/applications/tokens/new/ and set ZENODO_TOKEN.",
            file=sys.stderr,
        )
        return 2

    meta = json.loads(meta_path.read_text(encoding="utf-8"))

    try:
        if args.parent_recid:
            act = _api_json(f"{ZENODO_API}/{args.parent_recid}/actions/newversion", token, method="POST")
            draft_url = (act.get("links") or {}).get("latest_draft")
            if not draft_url:
                raise RuntimeError(f"No latest_draft returned from newversion: {act}")
            dep = _api_json(draft_url, token, method="GET")
            # Clear inherited old files on the new version draft before uploading v2.1 files
            for old_f in dep.get("files") or []:
                fid = old_f.get("id")
                if fid:
                    req = urllib.request.Request(
                        f"{draft_url}/files/{fid}",
                        headers={"Authorization": f"Bearer {token}"},
                        method="DELETE",
                    )
                    with urllib.request.urlopen(req, timeout=60):
                        pass
            dep = _api_json(draft_url, token, method="GET")
        else:
            dep = _api_json(ZENODO_API, token, method="POST", payload={})

        dep_id = dep["id"]
        bucket_url = dep["links"]["bucket"]
        if isinstance(meta.get("upload_files"), list) and meta["upload_files"]:
            files_to_upload = [(repo_root / rel).resolve() for rel in meta["upload_files"]]
        else:
            files_to_upload = [
                paper_dir / "HNC_Harmonic_LLM_v2_1_Ogham32_GPNC_arXiv_Preprint.pdf",
                paper_dir / "arXiv_submission_HNC_Ogham32_GPNC_v2_1.tar.gz",
                paper_dir / "main.tex",
                repo_root / "reports" / "benchmarks" / "hnc_v2_gate_f5_and_7b_gpnc_benchmark.json",
            ]
        uploaded = []
        for fp in files_to_upload:
            if fp.is_file():
                res = _upload_bucket_file(bucket_url, token, fp)
                uploaded.append({"key": res.get("key", fp.name), "size": res.get("size", fp.stat().st_size), "checksum": res.get("checksum")})

        zenodo_metadata = {
            "metadata": {
                "title": meta["title"],
                "upload_type": meta.get("upload_type", "publication"),
                "publication_type": meta.get("publication_type", "preprint"),
                "publication_date": meta.get("publication_date", "2026-12-28"),
                "description": meta["description"],
                "creators": meta["creators"],
                "access_right": meta.get("access_right", "open"),
                "license": meta.get("license", "cc-by-4.0"),
                "keywords": meta.get("keywords", []),
                "version": meta.get("version", "2.1.0"),
                "language": meta.get("language", "eng"),
                "related_identifiers": meta.get("related_identifiers", []),
            }
        }
        updated = _api_json(f"{ZENODO_API}/{dep_id}", token, method="PUT", payload=zenodo_metadata)

        final_state = "draft"
        record_url = (updated.get("links") or {}).get("html") or f"https://zenodo.org/deposit/{dep_id}"
        doi = (updated.get("metadata") or {}).get("prereserve_doi", {}).get("doi") or updated.get("doi")
        if args.publish:
            pub = _api_json(f"{ZENODO_API}/{dep_id}/actions/publish", token, method="POST")
            final_state = "published"
            doi = pub.get("doi") or doi
            record_url = (pub.get("links") or {}).get("record_html") or f"https://zenodo.org/records/{pub.get('id', dep_id)}"

        print(json.dumps({
            "ok": True,
            "state": final_state,
            "deposition_id": dep_id,
            "doi": doi,
            "url": record_url,
            "uploaded_files": uploaded,
        }, indent=2))
        return 0
    except urllib.error.HTTPError as exc:
        err_body = exc.read().decode("utf-8", errors="replace")[:500]
        print(f"Zenodo HTTP {exc.code}: {err_body}", file=sys.stderr)
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
