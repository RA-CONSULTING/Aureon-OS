#!/usr/bin/env python3
"""Aureon-OS Categorized Google Drive Content Library Archiver.

Automatically uploads and categorizes every creative/engineering artifact Aureon OS
produces into one structured Google Drive folder tree (`Aureon-OS Content Library/`):

  - 01_YouTube_Videos          (.mp4, .srt, .edl, youtube_metadata.json)
  - 02_Thumbnails_And_Images   (.png, .webp, .jpg, .jpeg)
  - 03_CAD_And_3D_Assets       (.step, .dxf, .glb, .gltf, .stl, .3mf, .nc)
  - 04_LinkedIn_Social_Packs   (linkedin_post_pack.json, pack_manifest.json)
  - 05_Audio_Voice_And_Briefings (.mp3, .wav)

Uses bare `gdrive` CLI strictly via `readonly` / `mutate` namespaces and deduplicates
locally by SHA-256 (`state/gdrive_uploaded_manifest.json`) so identical files are
never uploaded twice.
"""

from __future__ import annotations

try:
    from aureon.core.aureon_baton_link import link_system as _baton_link

    _baton_link(__name__)
except Exception:
    pass

import hashlib
import json
import re
import shutil
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Dict, List, Sequence

REPO_ROOT = Path(__file__).resolve().parents[2]
GDRIVE_ROOT_FOLDER_NAME = "Aureon-OS Content Library"
GDRIVE_MANIFEST_PATH = REPO_ROOT / "state" / "gdrive_uploaded_manifest.json"

CATEGORY_FOLDERS: Dict[str, str] = {
    "videos": "01_YouTube_Videos",
    "images": "02_Thumbnails_And_Images",
    "cad_3d": "03_CAD_And_3D_Assets",
    "social": "04_LinkedIn_Social_Packs",
    "audio": "05_Audio_Voice_And_Briefings",
    "grants_vc": "06_Grants_And_VC_Applications",
}


def classify_content_category(path: Path | str) -> str:
    p = Path(path)
    name = p.name.lower()
    ext = p.suffix.lower()
    if ext in (".mp4", ".mov", ".webm", ".srt", ".edl") or name == "youtube_metadata.json":
        return "videos"
    if ext in (".mp3", ".wav", ".ogg", ".flac"):
        return "audio"
    if ext in (".docx", ".xlsx", ".pptx", ".pdf") or any(k in name for k in ("grant", "vc_", "portal_", "pitch_deck", "financial_model", "executive_brief")):
        return "grants_vc"
    if ext in (".step", ".stp", ".dxf", ".glb", ".gltf", ".stl", ".3mf", ".nc", ".ifc"):
        return "cad_3d"
    if name in ("linkedin_post_pack.json", "pack_manifest.json") or "linkedin" in name:
        return "social"
    if ext in (".png", ".webp", ".jpg", ".jpeg"):
        return "images"
    return "social"


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(131_072), b""):
            h.update(chunk)
    return h.hexdigest()


def _gdrive_cmd() -> str | None:
    return shutil.which("gdrive") or shutil.which("gdrive.cmd") or shutil.which("gdrive.exe")


def _run_gdrive(args: List[str], *, timeout: int = 120) -> subprocess.CompletedProcess[str]:
    exe = _gdrive_cmd() or "gdrive"
    return subprocess.run([exe, *args], capture_output=True, text=True, timeout=timeout)


def _extract_id(output: str, *, exclude_names: Sequence[str] = ()) -> str:
    excluded = {str(n).strip() for n in exclude_names if str(n).strip()}
    for ln in output.splitlines():
        s = ln.strip()
        if not s or s.startswith("-") or s.lower().startswith("id "):
            continue
        # Match Google Drive IDs (25+ chars, never folder labels or uploaded filename stems)
        for cand in re.findall(r"(?<![A-Za-z0-9_.-])([A-Za-z0-9_-]{25,})(?![A-Za-z0-9_.-])", s):
            if cand in excluded or re.match(r"^\d\d_[A-Z]", cand):
                continue
            return cand
    return ""


def _load_manifest(manifest_path: Path | None = None) -> Dict[str, Any]:
    p = manifest_path or GDRIVE_MANIFEST_PATH
    if p.is_file():
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"root_folder_id": "", "category_folder_ids": {}, "uploaded_by_sha256": {}}


def _save_manifest(data: Dict[str, Any], manifest_path: Path | None = None) -> None:
    p = manifest_path or GDRIVE_MANIFEST_PATH
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, indent=2), encoding="utf-8")


def _find_or_create_folder(name: str, *, parent_id: str = "") -> str:
    q_args = ["readonly", "search", "--name-contains", name, "--type", "folder"]
    if parent_id:
        q_args.extend(["--parent-id", parent_id])
    res = _run_gdrive(q_args, timeout=30)
    if res.returncode == 0:
        for ln in res.stdout.splitlines():
            if name in ln:
                fid = _extract_id(ln)
                if fid:
                    return fid
    mk_args = ["mutate", "mkdir", name]
    if parent_id:
        mk_args.extend(["--parent", parent_id])
    mk = _run_gdrive(mk_args, timeout=30)
    if mk.returncode == 0:
        return _extract_id(mk.stdout)
    return ""


def ensure_categorized_drive_folders(*, manifest_path: Path | None = None) -> Dict[str, Any]:
    """Ensure `Aureon-OS Content Library/` and all 5 category subfolders exist in Google Drive."""
    if not _gdrive_cmd():
        return {"ok": False, "error": "gdrive CLI not available"}
    man = _load_manifest(manifest_path)
    root_id = str(man.get("root_folder_id") or "")
    if not root_id:
        root_id = _find_or_create_folder(GDRIVE_ROOT_FOLDER_NAME)
        if not root_id:
            return {"ok": False, "error": "could_not_create_root_drive_folder"}
        man["root_folder_id"] = root_id

    cat_ids = dict(man.get("category_folder_ids") or {})
    for key, fname in CATEGORY_FOLDERS.items():
        if not cat_ids.get(key):
            cid = _find_or_create_folder(fname, parent_id=root_id)
            if cid:
                cat_ids[key] = cid
    man["category_folder_ids"] = cat_ids
    _save_manifest(man, manifest_path)
    return {
        "ok": bool(root_id and len(cat_ids) == len(CATEGORY_FOLDERS)),
        "root_folder_name": GDRIVE_ROOT_FOLDER_NAME,
        "root_folder_id": root_id,
        "root_folder_url": f"https://drive.google.com/drive/folders/{root_id}",
        "category_folder_ids": cat_ids,
    }


def upload_files_categorized_to_gdrive(
    file_paths: Sequence[Path | str],
    *,
    manifest_path: Path | None = None,
) -> Dict[str, Any]:
    """Upload files to their matching Google Drive category folder with SHA-256 deduplication."""
    folders = ensure_categorized_drive_folders(manifest_path=manifest_path)
    if not folders.get("ok"):
        return folders
    man = _load_manifest(manifest_path)
    seen = dict(man.get("uploaded_by_sha256") or {})
    cat_ids = folders["category_folder_ids"]

    uploaded: List[Dict[str, Any]] = []
    skipped_dedupe: List[str] = []
    errors: List[str] = []

    for ref in file_paths:
        p = Path(ref)
        if not p.is_file() or p.stat().st_size == 0:
            continue
        sha = _sha256_file(p)
        if sha in seen:
            skipped_dedupe.append(p.name)
            continue
        cat = classify_content_category(p)
        parent_id = str(cat_ids.get(cat) or folders["root_folder_id"])
        import time as _time

        if len(uploaded) >= 8:
            _time.sleep(0.45)
        up = _run_gdrive(["mutate", "upload", str(p), "--parent", parent_id], timeout=180)
        for backoff_s in (4.0, 9.0):
            if up.returncode == 0:
                break
            err_txt = (up.stderr or up.stdout or "").lower()
            if "quota exceeded" in err_txt or "ratelimit" in err_txt or "429" in err_txt:
                _time.sleep(backoff_s)
                up = _run_gdrive(["mutate", "upload", str(p), "--parent", parent_id], timeout=180)
            else:
                break
        if up.returncode != 0:
            errors.append(f"{p.name}: {(up.stderr or up.stdout).strip()[:160]}")
            continue
        fid = _extract_id(up.stdout, exclude_names=(p.name, p.stem))
        rec = {
            "file_name": p.name,
            "category": CATEGORY_FOLDERS[cat],
            "file_id": fid,
            "url": f"https://drive.google.com/file/d/{fid}/view" if fid else "",
            "bytes": p.stat().st_size,
            "uploaded_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        }
        seen[sha] = rec
        uploaded.append(rec)

    man["uploaded_by_sha256"] = seen
    _save_manifest(man, manifest_path)
    return {
        "ok": len(errors) == 0,
        "root_folder_url": folders["root_folder_url"],
        "uploaded_count": len(uploaded),
        "skipped_already_uploaded": len(skipped_dedupe),
        "total_archived_in_drive": len(seen),
        "uploaded": uploaded,
        "errors": errors,
    }


__all__ = [
    "CATEGORY_FOLDERS",
    "GDRIVE_MANIFEST_PATH",
    "GDRIVE_ROOT_FOLDER_NAME",
    "classify_content_category",
    "ensure_categorized_drive_folders",
    "upload_files_categorized_to_gdrive",
]
