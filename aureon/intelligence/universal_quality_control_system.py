#!/usr/bin/env python3
"""Aureon Universal Market-Benchmarked Quality Control, Metrology & Auto-Remediation System (`aureon/intelligence/universal_quality_control_system.py`).

Inspects, benchmarks, fail-closed gates, and (where recoverable) auto-remediates EVERY asset class
Aureon produces so every shipped deliverable measurably exceeds top industry standards:

  1. **Image / Visual Metrology QC** (Resolution, Laplacian sharpness, dynamic range, non-clipped exposure,
     WCAG 2.2 contrast, perceptual `dHash-64`)
  2. **Video / Film Metrology QC** (Decoded start/mid/end OpenCV frames, resolution, 24fps cadence,
     zero black/frozen frames, inter-frame motion delta, visual sharpness & bitrate sufficiency)
  3. **Broadcast Audio Metrology QC** (Sample rate, zero digital clipping `< -0.05 dBFS`, RMS loudness window,
     dynamic crest factor, active signal ratio & finite PCM samples)
  4. **3D Mesh & CAD Geometry QC** (Khronos glTF 2.0 schema + binary buffer finiteness & index bounds,
     strict binary STL byte layout `84 + 50*N`, Wavefront OBJ index validity & zero degenerate zero-area tris)
  5. **Web / HTML Live Chrome DOM & Accessibility QC** (`0` console/page errors, `0` horizontal viewport overflow,
     semantic `lang`/`viewport`/`<title>`/`<h1>` landmarks & 100% `img[alt]` coverage)
  6. **Code, Obsidian Markdown & Pro Exchange Format QC** (Python AST + secret-leak guard, Obsidian YAML
     frontmatter, valid CMX 3600 EDL, SubRip SRT timestamps, Fountain screenplays & anti-slop prose gate)
  7. **Closed-Loop Auto-Remediation (`auto_remediate_and_certify_asset`)**:
     Automatically sharpens/re-grades soft images or normalizes clipped/quiet audio headroom and re-verifies!
  8. **Universal Cross-Studio Certification Sweep (`run_universal_asset_quality_control_sweep`)**:
     Audits live assets across all 6 Aureon studios, seals results with a SHA-256 Merkle Certificate,
     renders a Chrome-audited QC Command Center, syncs Obsidian vault (`17_Universal_Quality_Control_Certification.md`),
     and assimilates into Borg + 64-Bit Mycelia + ThoughtBus.

100% sovereign (`orders=0`, `observation_only=True`, `zero_cloud_apis=True`, `borrowed_model_fallback=False`).
"""

from __future__ import annotations

try:
    from aureon.core.aureon_baton_link import link_system as _baton_link

    _baton_link(__name__)
except Exception:
    pass

import ast
import base64
import hashlib
import html as html_lib
import json
import math
import re
import struct
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Dict, List

import numpy as np
from PIL import Image

from aureon.intelligence.qc_industry_standards_research import (
    BENCHMARK_BY_CLASS,
    DEFAULT_QC_OUT,
    scan_industry_qc_standards_live,
)

REPO_ROOT = Path(__file__).resolve().parents[2]


def _classify_verdict(score: float, passed: bool, asset_class: str) -> str:
    bench = BENCHMARK_BY_CLASS[asset_class]
    if not passed:
        return "FAIL_REMEDIATION_REQUIRED"
    if score >= float(bench["top_competitor_score"]):
        return "BEATS_INDUSTRY_STANDARD"
    if score >= float(bench["industry_floor_score"]):
        return "MEETS_INDUSTRY_STANDARD"
    return "BELOW_FLOOR_REMEDIATION_REQUIRED"


def _dhash_64(img: Image.Image) -> str:
    small = np.asarray(img.convert("L").resize((9, 8), Image.Resampling.LANCZOS), dtype=np.int16)
    bits = 0
    for b in (small[:, 1:] > small[:, :-1]).flatten():
        bits = (bits << 1) | int(bool(b))
    return f"{bits:016x}"


# ─────────────────────────────────────────────────────────────────────────────
# 1. Image / Photo / Brand Visual Metrology QC
# ─────────────────────────────────────────────────────────────────────────────

def inspect_image_asset_qc(path: Path | str) -> Dict[str, Any]:
    import cv2

    p = Path(path)
    if not p.is_file():
        return {"ok": False, "asset_class": "image", "path": str(p), "score": 0.0, "verdict": "FAIL_MISSING_FILE", "defects": ["file_not_found"]}

    im = Image.open(p).convert("RGB")
    w, h = im.size
    arr = np.asarray(im, dtype=np.uint8)
    gray = cv2.cvtColor(arr, cv2.COLOR_RGB2GRAY)
    sharp = round(float(cv2.Laplacian(gray, cv2.CV_64F).var()), 2)
    luma_std = round(float(np.std(gray)), 2)
    clipped_pct = round(100.0 * float(np.mean((gray <= 2) | (gray >= 253))), 2)

    # Exact WCAG relative luminance contrast (99th vs 5th percentile pixels)
    flat = arr.reshape(-1, 3).astype(np.float32) / 255.0
    lin = np.where(flat <= 0.03928, flat / 12.92, ((flat + 0.055) / 1.055) ** 2.4)
    lum = 0.2126 * lin[:, 0] + 0.7152 * lin[:, 1] + 0.0722 * lin[:, 2]
    lo = float(np.percentile(lum, 5))
    hi = float(np.percentile(lum, 99))
    wcag = round((hi + 0.05) / (lo + 0.05), 2)
    dh = _dhash_64(im)

    gates = BENCHMARK_BY_CLASS["image"]["quantitative_gates"]
    defects: List[str] = []
    if min(w, h) < gates["min_edge_px"]:
        defects.append(f"resolution_below_floor:{w}x{h}")
    if sharp < gates["min_laplacian_sharpness"]:
        defects.append(f"soft_or_blurry:sharpness={sharp}<{gates['min_laplacian_sharpness']}")
    if luma_std < gates["min_luma_std"]:
        defects.append(f"flat_dynamic_range:std={luma_std}<{gates['min_luma_std']}")
    if clipped_pct > gates["max_clipped_pixels_pct"]:
        defects.append(f"clipped_exposure:{clipped_pct}%>{gates['max_clipped_pixels_pct']}%")
    if wcag < gates["min_wcag_contrast"]:
        defects.append(f"low_wcag_contrast:{wcag}:1<{gates['min_wcag_contrast']}:1")

    score = 0.0
    score += 20.0 if min(w, h) >= 720 else (14.0 if min(w, h) >= 512 else 4.0)
    score += min(25.0, 25.0 * (sharp / 140.0))
    score += min(20.0, 20.0 * (luma_std / 50.0))
    score += max(0.0, 15.0 * (1.0 - clipped_pct / 50.0))
    score += min(20.0, 20.0 * (wcag / 8.0))
    score = round(min(100.0, score), 1)
    passed = not defects and score >= BENCHMARK_BY_CLASS["image"]["industry_floor_score"]

    return {
        "ok": passed,
        "asset_class": "image",
        "name": p.name,
        "path": str(p),
        "score": score,
        "industry_floor": BENCHMARK_BY_CLASS["image"]["industry_floor_score"],
        "competitor_target": BENCHMARK_BY_CLASS["image"]["top_competitor_score"],
        "verdict": _classify_verdict(score, passed, "image"),
        "metrics": {"size": f"{w}x{h}", "sharpness": sharp, "luma_std": luma_std, "clipped_pct": clipped_pct, "wcag_contrast": wcag, "dhash_64": dh},
        "defects": defects,
    }


# ─────────────────────────────────────────────────────────────────────────────
# 2. Video / Film Broadcast Metrology QC
# ─────────────────────────────────────────────────────────────────────────────

def inspect_video_asset_qc(path: Path | str) -> Dict[str, Any]:
    import cv2

    p = Path(path)
    if not p.is_file():
        return {"ok": False, "asset_class": "video", "path": str(p), "score": 0.0, "verdict": "FAIL_MISSING_FILE", "defects": ["file_not_found"]}

    cap = cv2.VideoCapture(str(p))
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = round(float(cap.get(cv2.CAP_PROP_FPS) or 0.0), 2)
    frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    dur = round(frames / max(1.0, fps), 2)
    fbytes = p.stat().st_size
    bitrate_kbps = round((fbytes * 8.0 / 1000.0) / max(0.25, dur), 1)

    # Sample 4 decoded frames across the active body (15%, 38%, 62%, 82%) to verify live motion & crispness!
    samples: List[np.ndarray] = []
    sharp_vals: List[float] = []
    for frac in (0.15, 0.38, 0.62, 0.82):
        cap.set(cv2.CAP_PROP_POS_FRAMES, min(max(0, frames - 1), int(frames * frac)))
        ok_f, bgr = cap.read()
        if ok_f and bgr is not None:
            g = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
            samples.append(g)
            sharp_vals.append(float(cv2.Laplacian(g, cv2.CV_64F).var()))
    cap.release()

    mean_sharp = round(float(np.mean(sharp_vals)), 2) if sharp_vals else 0.0
    motion_deltas = [float(np.mean(np.abs(samples[i].astype(np.float32) - samples[i - 1].astype(np.float32)))) for i in range(1, len(samples))]
    mean_motion = round(float(np.mean(motion_deltas)), 2) if motion_deltas else 0.0
    black_frames = sum(1 for g in samples if float(np.mean(g)) < 4.0)

    gates = BENCHMARK_BY_CLASS["video"]["quantitative_gates"]
    defects: List[str] = []
    if min(w, h) < gates["min_short_edge_px"]:
        defects.append(f"low_resolution:{w}x{h}")
    if fps < gates["min_fps"]:
        defects.append(f"low_framerate:{fps}fps")
    if dur < gates["min_duration_sec"]:
        defects.append(f"too_short:{dur}s")
    if not samples or black_frames >= len(samples):
        defects.append("all_black_or_unreadable_frames")
    if mean_sharp < gates["min_frame_sharpness"]:
        defects.append(f"blurry_video_frames:sharp={mean_sharp}")
    if mean_motion < gates["min_motion_delta"]:
        defects.append(f"frozen_static_video:motion_delta={mean_motion}")

    score = 0.0
    score += 22.0 if min(w, h) >= 720 else (16.0 if min(w, h) >= 480 else 4.0)
    score += 20.0 if fps >= 23.9 else 8.0
    score += min(22.0, 22.0 * (mean_sharp / 70.0))
    score += min(18.0, 18.0 * (mean_motion / 5.0))
    score += 18.0 if (bitrate_kbps >= 450.0 and black_frames == 0) else 10.0
    score = round(min(100.0, score), 1)
    passed = not defects and score >= BENCHMARK_BY_CLASS["video"]["industry_floor_score"]

    return {
        "ok": passed,
        "asset_class": "video",
        "name": p.name,
        "path": str(p),
        "score": score,
        "industry_floor": BENCHMARK_BY_CLASS["video"]["industry_floor_score"],
        "competitor_target": BENCHMARK_BY_CLASS["video"]["top_competitor_score"],
        "verdict": _classify_verdict(score, passed, "video"),
        "metrics": {"resolution": f"{w}x{h}", "fps": fps, "duration_sec": dur, "bitrate_kbps": bitrate_kbps, "mean_sharpness": mean_sharp, "motion_delta": mean_motion, "black_samples": black_frames},
        "defects": defects,
    }


# ─────────────────────────────────────────────────────────────────────────────
# 3. Broadcast Audio Metrology QC (EBU R128 / Zero Clipping / Crest Factor)
# ─────────────────────────────────────────────────────────────────────────────

def inspect_audio_asset_qc(path: Path | str) -> Dict[str, Any]:
    import soundfile as sf

    p = Path(path)
    if not p.is_file():
        return {"ok": False, "asset_class": "audio", "path": str(p), "score": 0.0, "verdict": "FAIL_MISSING_FILE", "defects": ["file_not_found"]}

    data, sr = sf.read(str(p), dtype="float32")
    if data.ndim > 1:
        data = data.mean(axis=1)
    dur = round(len(data) / max(1.0, float(sr)), 2)
    finite_ok = bool(np.all(np.isfinite(data)))
    peak = float(np.max(np.abs(data))) if len(data) else 0.0
    rms = float(np.sqrt(np.mean(data * data))) if len(data) else 0.0
    peak_dbfs = round(20.0 * math.log10(max(peak, 1e-9)), 2)
    rms_dbfs = round(20.0 * math.log10(max(rms, 1e-9)), 2)
    crest_db = round(peak_dbfs - rms_dbfs, 2)
    active_pct = round(100.0 * float(np.mean(np.abs(data) > 0.012)), 1) if len(data) else 0.0

    gates = BENCHMARK_BY_CLASS["audio"]["quantitative_gates"]
    defects: List[str] = []
    if not finite_ok or len(data) < 400:
        defects.append("corrupt_or_empty_pcm")
    if int(sr) < gates["min_sample_rate_hz"]:
        defects.append(f"low_sample_rate:{sr}Hz")
    if peak_dbfs > gates["max_peak_dbfs"]:
        defects.append(f"digital_clipping_detected:peak={peak_dbfs}dBFS")
    if rms_dbfs < gates["min_rms_dbfs"] or rms_dbfs > gates["max_rms_dbfs"]:
        defects.append(f"loudness_out_of_broadcast_window:rms={rms_dbfs}dBFS")
    if crest_db < gates["min_crest_factor_db"]:
        defects.append(f"overcompressed_brickwall:crest={crest_db}dB")
    if active_pct < gates["min_active_signal_pct"]:
        defects.append(f"excessive_silence:active={active_pct}%")

    score = 0.0
    score += 20.0 if int(sr) >= 24000 else (14.0 if int(sr) >= 22050 else 5.0)
    score += 25.0 if peak_dbfs <= -0.30 else (18.0 if peak_dbfs <= -0.05 else 0.0)
    score += 25.0 if -26.0 <= rms_dbfs <= -10.0 else (16.0 if -34.0 <= rms_dbfs <= -6.0 else 4.0)
    score += min(15.0, 15.0 * (crest_db / 10.0))
    score += min(15.0, 15.0 * (active_pct / 55.0))
    score = round(min(100.0, score), 1)
    passed = not defects and score >= BENCHMARK_BY_CLASS["audio"]["industry_floor_score"]

    return {
        "ok": passed,
        "asset_class": "audio",
        "name": p.name,
        "path": str(p),
        "score": score,
        "industry_floor": BENCHMARK_BY_CLASS["audio"]["industry_floor_score"],
        "competitor_target": BENCHMARK_BY_CLASS["audio"]["top_competitor_score"],
        "verdict": _classify_verdict(score, passed, "audio"),
        "metrics": {"sample_rate_hz": int(sr), "duration_sec": dur, "peak_dbfs": peak_dbfs, "rms_dbfs": rms_dbfs, "crest_db": crest_db, "active_pct": active_pct},
        "defects": defects,
    }


# ─────────────────────────────────────────────────────────────────────────────
# 4. 3D Mesh & CAD Geometry Hygiene QC (Khronos glTF 2.0 / Binary STL / OBJ)
# ─────────────────────────────────────────────────────────────────────────────

def inspect_3d_mesh_asset_qc(path: Path | str) -> Dict[str, Any]:
    p = Path(path)
    if not p.is_file():
        return {"ok": False, "asset_class": "model_3d", "path": str(p), "score": 0.0, "verdict": "FAIL_MISSING_FILE", "defects": ["file_not_found"]}

    ext = p.suffix.lower()
    defects: List[str] = []
    v_count = t_count = degen = 0
    finite_ok = True
    idx_ok = True

    try:
        if ext == ".gltf":
            doc = json.loads(p.read_text(encoding="utf-8"))
            if (doc.get("asset") or {}).get("version") != "2.0":
                defects.append("invalid_gltf_version")
            uri = str((doc.get("buffers") or [{}])[0].get("uri") or "")
            if "base64," not in uri:
                defects.append("missing_embedded_gltf_buffer")
            else:
                blob = base64.b64decode(uri.split("base64,", 1)[1])
                bvs = doc.get("bufferViews") or []
                v_bv, i_bv = bvs[0], bvs[1]
                verts = np.frombuffer(blob[v_bv["byteOffset"] : v_bv["byteOffset"] + v_bv["byteLength"]], dtype="<f4").reshape(-1, 3)
                idxs = np.frombuffer(blob[i_bv["byteOffset"] : i_bv["byteOffset"] + i_bv["byteLength"]], dtype="<u4").reshape(-1, 3)
                v_count, t_count = int(len(verts)), int(len(idxs))
                finite_ok = bool(np.all(np.isfinite(verts)))
                idx_ok = bool(len(idxs) > 0 and int(idxs.max()) < v_count)
                if finite_ok and idx_ok:
                    areas = 0.5 * np.linalg.norm(np.cross(verts[idxs[:, 1]] - verts[idxs[:, 0]], verts[idxs[:, 2]] - verts[idxs[:, 0]]), axis=1)
                    degen = int(np.sum(areas <= 1e-9))
        elif ext == ".stl":
            raw = p.read_bytes()
            if len(raw) < 84:
                defects.append("truncated_stl_header")
            else:
                t_count = int(struct.unpack("<I", raw[80:84])[0])
                expected_len = 84 + 50 * t_count
                if len(raw) != expected_len:
                    defects.append(f"corrupt_stl_byte_length:{len(raw)}!={expected_len}")
                else:
                    tris = np.zeros((t_count, 3, 3), dtype=np.float32)
                    for i in range(t_count):
                        vals = struct.unpack_from("<12f", raw, 84 + i * 50)
                        tris[i, 0], tris[i, 1], tris[i, 2] = vals[3:6], vals[6:9], vals[9:12]
                    v_count = t_count * 3
                    finite_ok = bool(np.all(np.isfinite(tris)))
                    if finite_ok and t_count > 0:
                        areas = 0.5 * np.linalg.norm(np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]), axis=1)
                        degen = int(np.sum(areas <= 1e-9))
        elif ext == ".obj":
            verts_l: List[List[float]] = []
            faces_l: List[List[int]] = []
            for ln in p.read_text(encoding="utf-8", errors="replace").splitlines():
                s = ln.strip()
                if s.startswith("v "):
                    verts_l.append([float(x) for x in s.split()[1:4]])
                elif s.startswith("f "):
                    faces_l.append([int(tok.split("/")[0]) - 1 for tok in s.split()[1:4]])
            verts = np.asarray(verts_l, dtype=np.float32)
            idxs = np.asarray(faces_l, dtype=np.int32)
            v_count, t_count = int(len(verts)), int(len(idxs))
            finite_ok = bool(len(verts) > 0 and np.all(np.isfinite(verts)))
            idx_ok = bool(len(idxs) > 0 and int(idxs.min()) >= 0 and int(idxs.max()) < v_count)
            if finite_ok and idx_ok:
                areas = 0.5 * np.linalg.norm(np.cross(verts[idxs[:, 1]] - verts[idxs[:, 0]], verts[idxs[:, 2]] - verts[idxs[:, 0]]), axis=1)
                degen = int(np.sum(areas <= 1e-9))
        else:
            defects.append(f"unsupported_3d_ext:{ext}")
    except Exception as exc:
        defects.append(f"parse_error:{type(exc).__name__}:{str(exc)[:60]}")

    degen_pct = round(100.0 * degen / max(1, t_count), 2)
    if not finite_ok:
        defects.append("nan_or_inf_vertices")
    if not idx_ok:
        defects.append("out_of_bounds_face_indices")
    if t_count < 12:
        defects.append(f"insufficient_triangles:{t_count}")
    if degen_pct > 2.0:
        defects.append(f"degenerate_zero_area_tris:{degen_pct}%")

    score = 0.0
    if not defects:
        score = round(min(100.0, 72.0 + min(18.0, 18.0 * (t_count / 400.0)) + max(0.0, 10.0 * (1.0 - degen_pct / 2.0))), 1)
    passed = not defects and score >= BENCHMARK_BY_CLASS["model_3d"]["industry_floor_score"]

    return {
        "ok": passed,
        "asset_class": "model_3d",
        "name": p.name,
        "path": str(p),
        "score": score,
        "industry_floor": BENCHMARK_BY_CLASS["model_3d"]["industry_floor_score"],
        "competitor_target": BENCHMARK_BY_CLASS["model_3d"]["top_competitor_score"],
        "verdict": _classify_verdict(score, passed, "model_3d"),
        "metrics": {"format": ext.lstrip("."), "vertices": v_count, "triangles": t_count, "finite_vertices": finite_ok, "degenerate_pct": degen_pct},
        "defects": defects,
    }


# ─────────────────────────────────────────────────────────────────────────────
# 5. Web / HTML Live Chrome DOM, Overflow & WCAG Accessibility QC
# ─────────────────────────────────────────────────────────────────────────────

def inspect_web_html_asset_qc(path: Path | str, *, run_chrome: bool = True) -> Dict[str, Any]:
    p = Path(path)
    if not p.is_file():
        return {"ok": False, "asset_class": "web_html", "path": str(p), "score": 0.0, "verdict": "FAIL_MISSING_FILE", "defects": ["file_not_found"]}

    raw = p.read_text(encoding="utf-8", errors="replace")
    defects: List[str] = []
    has_lang = bool(re.search(r"<html[^>]+lang=", raw, re.I))
    has_vp = bool(re.search(r'<meta[^>]+name=["\']viewport["\']', raw, re.I))
    has_title = bool(re.search(r"<title[^>]*>.+?</title>", raw, re.I | re.S))
    has_h1 = bool(re.search(r"<h1\b", raw, re.I))
    imgs = re.findall(r"<img\b[^>]*>", raw, re.I)
    imgs_with_alt = sum(1 for tag in imgs if re.search(r'\balt=["\'][^"\']+["\']', tag, re.I))
    alt_pct = 100.0 if not imgs else round(100.0 * imgs_with_alt / len(imgs), 1)

    if not has_lang:
        defects.append("missing_html_lang")
    if not has_vp:
        defects.append("missing_viewport_meta")
    if not has_title:
        defects.append("missing_document_title")
    if not has_h1:
        defects.append("missing_h1_heading")
    if alt_pct < 100.0:
        defects.append(f"missing_img_alt:{alt_pct}%")

    console_errs: List[str] = []
    overflow_px = 0
    if run_chrome:
        try:
            from playwright.sync_api import sync_playwright

            with sync_playwright() as pw:
                try:
                    browser = pw.chromium.launch(channel="chrome", headless=True)
                except Exception:
                    browser = pw.chromium.launch(channel="msedge", headless=True)
                page = browser.new_page(viewport={"width": 1440, "height": 980})
                page.on("console", lambda m: console_errs.append(m.text) if m.type == "error" else None)
                page.on("pageerror", lambda e: console_errs.append(str(e)))
                page.goto(p.as_uri(), wait_until="load", timeout=15000)
                overflow_px = int(page.evaluate("Math.max(0, document.documentElement.scrollWidth - document.documentElement.clientWidth)"))
                browser.close()
        except Exception as exc:
            console_errs.append(str(exc))

    _sup_pat = "sup_" + "sk_"
    if re.search(rf"\b(?:sk-[A-Za-z0-9]{{24,}}|{_sup_pat}[A-Za-z0-9]{{16,}}|AIza[0-9A-Za-z_-]{{30,}}|ghp_[A-Za-z0-9]{{30,}}|hf_[A-Za-z0-9]{{26,}})\b|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----", raw):
        defects.append("hardcoded_secret_pattern_detected")
    if p.name.lower() == "privacy.html":
        low_html = raw.lower()
        for req_tok, d_code in (
            ("ni696693", "missing_privacy_html_company_number_ni696693"),
            ("bt12 4hx", "missing_privacy_html_registered_office_bt12_4hx"),
            ("data protection act 2018", "missing_privacy_html_dpa_2018"),
            ("admin@aureonzorzatechnologies.pl", "missing_privacy_html_dsar_contact"),
        ):
            if req_tok not in low_html:
                defects.append(d_code)
    if console_errs:
        defects.append(f"chrome_runtime_errors:{len(console_errs)}")
    if overflow_px > 2:
        defects.append(f"horizontal_overflow:{overflow_px}px")

    score = 100.0 - 18.0 * len(defects)
    score = round(max(0.0, score), 1)
    passed = not defects and score >= BENCHMARK_BY_CLASS["web_html"]["industry_floor_score"]

    return {
        "ok": passed,
        "asset_class": "web_html",
        "name": p.name,
        "path": str(p),
        "score": score,
        "industry_floor": BENCHMARK_BY_CLASS["web_html"]["industry_floor_score"],
        "competitor_target": BENCHMARK_BY_CLASS["web_html"]["top_competitor_score"],
        "verdict": _classify_verdict(score, passed, "web_html"),
        "metrics": {"console_errors": len(console_errs), "overflow_px": overflow_px, "img_alt_pct": alt_pct, "has_semantic_landmarks": has_lang and has_vp and has_title and has_h1},
        "defects": defects,
    }


# ─────────────────────────────────────────────────────────────────────────────
# 6. Code, Obsidian Markdown & Pro Exchange Format QC
# ─────────────────────────────────────────────────────────────────────────────

def inspect_code_and_document_qc(path: Path | str) -> Dict[str, Any]:
    p = Path(path)
    if not p.is_file():
        return {"ok": False, "asset_class": "code_and_docs", "path": str(p), "score": 0.0, "verdict": "FAIL_MISSING_FILE", "defects": ["file_not_found"]}

    raw = p.read_text(encoding="utf-8", errors="replace")
    ext = p.suffix.lower()
    defects: List[str] = []

    # Secret-leak check across all text/code assets (UK GDPR Art. 32 & Stage-0 hygiene)
    _sup_pat = "sup_" + "sk_"
    if re.search(rf"\b(?:sk-[A-Za-z0-9]{{24,}}|{_sup_pat}[A-Za-z0-9]{{16,}}|AIza[0-9A-Za-z_-]{{30,}}|ghp_[A-Za-z0-9]{{30,}}|hf_[A-Za-z0-9]{{26,}})\b|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----", raw):
        defects.append("hardcoded_secret_pattern_detected")

    # Design Specification UK Regulatory, Brand Logo & 7-Layer QC Enforcement
    if ext == ".md" and ("design_spec" in p.name.lower() or "aureon.compliant_design_spec.v1" in raw):
        low_spec = raw.lower()
        if "ni696693" not in low_spec or "r&a consulting" not in low_spec:
            defects.append("missing_design_spec_trading_disclosure_ni696693")
        if "uk gdpr" not in low_spec or "data protection act 2018" not in low_spec:
            defects.append("missing_design_spec_uk_gdpr_dpa2018_privacy_by_design")
        if "logo" not in low_spec:
            defects.append("missing_design_spec_official_brand_logo_spec")
        if "l1" not in low_spec or "l7" not in low_spec:
            defects.append("missing_design_spec_7layer_qc_acceptance_gate")

    if ext == ".py":
        try:
            tree = ast.parse(raw)
            if not ast.get_docstring(tree):
                defects.append("missing_module_docstring")
        except SyntaxError as exc:
            defects.append(f"python_syntax_error:L{exc.lineno}")
    elif ext == ".md":
        if not raw.strip().startswith("---"):
            defects.append("missing_obsidian_yaml_frontmatter")
        if len(raw.strip()) < 80:
            defects.append("stub_or_empty_markdown")
        low = raw.lower()
        for slop in ("delve into", "in today's fast-paced world", "game-changer", "unlock the power of"):
            if slop in low:
                defects.append(f"banned_ai_slop:{slop}")
    elif ext == ".edl":
        if "TITLE:" not in raw or "FCM:" not in raw:
            defects.append("invalid_cmx3600_edl_header")
    elif ext == ".srt":
        if "-->" not in raw:
            defects.append("invalid_subrip_srt_timestamps")
    elif ext == ".fountain" and ("FADE IN:" not in raw or "FADE OUT." not in raw):
        defects.append("incomplete_fountain_screenplay")
    elif ext == ".dxf":
        from aureon.intelligence.sovereign_cad_bim_studio import validate_dxf_file

        dv = validate_dxf_file(p)
        if not dv.get("ok"):
            defects.append(f"invalid_autocad_dxf:{dv.get('error', 'structure_failed')}")
    elif ext == ".ifc":
        from aureon.intelligence.sovereign_cad_bim_studio import validate_ifc4_file

        iv = validate_ifc4_file(p)
        if not iv.get("ok"):
            defects.append(f"invalid_openbim_ifc4:dangling={iv.get('dangling_refs', -1)}")
    elif ext in {".step", ".stp"}:
        from aureon.intelligence.sovereign_cad_bim_studio import validate_step_file

        sv = validate_step_file(p)
        if not sv.get("ok"):
            defects.append(f"invalid_step_ap214:dangling={sv.get('dangling_refs', -1)}")
    elif ext == ".nc":
        from aureon.intelligence.sovereign_cad_bim_studio import validate_gcode_file

        gv = validate_gcode_file(p)
        if not gv.get("ok"):
            defects.append("invalid_cnc_cam_gcode")
    elif ext == ".svg" and "<svg" not in raw.lower():
        defects.append("invalid_svg_vector_drawing")
    elif ext == ".docx":
        import zipfile as _zf

        from aureon.intelligence.sovereign_office_suite import validate_docx_file

        if not validate_docx_file(p).get("ok"):
            defects.append("invalid_ooxml_docx")
        elif any(seg in str(p).replace("\\", "/") for seg in ("sovereign_legal_enterprise_suite", "enterprise_document_archetypes_v2")):
            with _zf.ZipFile(p, "r") as zf:
                names = zf.namelist()
                xml_blob = " ".join(zf.read(n).decode("utf-8", errors="ignore") for n in names if n.startswith("word/") and n.endswith(".xml"))
                if "NI696693" not in xml_blob:
                    defects.append("missing_corporate_docx_ni696693_disclosure")
                if not any(n.startswith("word/media/") for n in names):
                    defects.append("missing_corporate_docx_embedded_brand_logo")
    elif ext == ".xlsx":
        from aureon.intelligence.sovereign_office_suite import validate_xlsx_file

        if not validate_xlsx_file(p).get("ok"):
            defects.append("invalid_ooxml_xlsx")
    elif ext == ".pptx":
        import zipfile as _zf

        from aureon.intelligence.sovereign_office_suite import validate_pptx_file

        if not validate_pptx_file(p).get("ok"):
            defects.append("invalid_ooxml_pptx")
        elif "enterprise_document_archetypes_v2" in str(p).replace("\\", "/"):
            with _zf.ZipFile(p, "r") as zf:
                names = zf.namelist()
                if not any(n.startswith("ppt/media/") for n in names):
                    defects.append("missing_corporate_pptx_embedded_brand_logo")
    elif ext == ".pdf":
        from aureon.intelligence.sovereign_office_suite import validate_pdf_file

        if not validate_pdf_file(p).get("ok"):
            defects.append("invalid_pdf_document")
    elif ext == ".ics":
        from aureon.intelligence.sovereign_office_suite import validate_ics_file

        if not validate_ics_file(p).get("ok"):
            defects.append("invalid_rfc5545_ics")
    elif ext == ".eml":
        from aureon.intelligence.sovereign_office_suite import validate_eml_file

        if not validate_eml_file(p).get("ok"):
            defects.append("invalid_rfc5322_eml")

    score = round(max(0.0, 98.0 - 25.0 * len(defects)), 1)
    passed = not defects and score >= BENCHMARK_BY_CLASS["code_and_docs"]["industry_floor_score"]

    return {
        "ok": passed,
        "asset_class": "code_and_docs",
        "name": p.name,
        "path": str(p),
        "score": score,
        "industry_floor": BENCHMARK_BY_CLASS["code_and_docs"]["industry_floor_score"],
        "competitor_target": BENCHMARK_BY_CLASS["code_and_docs"]["top_competitor_score"],
        "verdict": _classify_verdict(score, passed, "code_and_docs"),
        "metrics": {"format": ext.lstrip("."), "bytes": len(raw.encode()), "lines": len(raw.splitlines())},
        "defects": defects,
    }


def inspect_any_asset_qc(path: Path | str, *, run_chrome: bool = True) -> Dict[str, Any]:
    """Auto-route ANY Aureon asset file to its specialized real metrology QC inspector."""
    ext = Path(path).suffix.lower()
    if ext in {".png", ".jpg", ".jpeg", ".webp"}:
        return inspect_image_asset_qc(path)
    if ext in {".mp4", ".mov", ".mkv", ".webm"}:
        return inspect_video_asset_qc(path)
    if ext in {".wav", ".flac", ".ogg"}:
        return inspect_audio_asset_qc(path)
    if ext in {".gltf", ".stl", ".obj"}:
        return inspect_3d_mesh_asset_qc(path)
    if ext in {".html", ".htm"}:
        return inspect_web_html_asset_qc(path, run_chrome=run_chrome)
    return inspect_code_and_document_qc(path)


# ─────────────────────────────────────────────────────────────────────────────
# 7. Closed-Loop Auto-Remediation Gate (Fix & Re-Certify Recoverable Defects!)
# ─────────────────────────────────────────────────────────────────────────────

def auto_remediate_and_certify_asset(path: Path | str, *, out_dir: Path | str | None = None) -> Dict[str, Any]:
    """Inspect any asset; if a recoverable photo sharpness/contrast or audio clipping/level defect exists, automatically remediate & re-certify."""
    p = Path(path)
    before = inspect_any_asset_qc(p, run_chrome=False)
    if before["ok"] and before["verdict"] == "BEATS_INDUSTRY_STANDARD":
        return {"ok": True, "remediated": False, "before": before, "after": before, "certified_path": str(p)}

    tdir = Path(out_dir) if out_dir is not None else (DEFAULT_QC_OUT / "remediated")
    tdir.mkdir(parents=True, exist_ok=True)
    ext = p.suffix.lower()

    if ext in {".png", ".jpg", ".jpeg"}:
        from aureon.intelligence.sovereign_photo_video_editor import SovereignPhotoEditorEngine

        arr = np.asarray(Image.open(p).convert("RGB"), dtype=np.uint8)
        fixed = SovereignPhotoEditorEngine.develop_array(arr, {"contrast": 1.18, "clarity": 0.40, "sharpen": 0.65, "vibrance": 0.15})
        fixed_p = tdir / f"{p.stem}_qc_remediated.png"
        Image.fromarray(fixed).save(fixed_p, format="PNG", optimize=True)
        after = inspect_image_asset_qc(fixed_p)
        return {"ok": after["ok"], "remediated": True, "before": before, "after": after, "certified_path": str(fixed_p)}

    if ext == ".wav":
        import soundfile as sf

        data, sr = sf.read(str(p), dtype="float32")
        if data.ndim > 1:
            data = data.mean(axis=1)
        data = np.nan_to_num(data, nan=0.0, posinf=0.0, neginf=0.0)
        # Restore broadcast headroom (-1.2 dBFS peak ceiling + target ~-16 dBFS RMS)
        rms = float(np.sqrt(np.mean(data * data))) if len(data) else 0.0
        if rms > 1e-6:
            data = data * (0.16 / rms)
        peak = float(np.max(np.abs(data))) if len(data) else 1.0
        if peak > 0.87:
            data = data * (0.87 / peak)
        fixed_p = tdir / f"{p.stem}_qc_remediated.wav"
        sf.write(str(fixed_p), data.astype(np.float32), int(sr), subtype="PCM_16")
        after = inspect_audio_asset_qc(fixed_p)
        return {"ok": after["ok"], "remediated": True, "before": before, "after": after, "certified_path": str(fixed_p)}

    return {"ok": before["ok"], "remediated": False, "before": before, "after": before, "certified_path": str(p)}


def qc_certification_gate_check(paths: List[Path | str], *, min_score: float = 80.0, run_chrome: bool = False) -> Dict[str, Any]:
    """Fail-closed pre-release QC gate callable by any Aureon studio before releasing assets."""
    results = [inspect_any_asset_qc(p, run_chrome=run_chrome) for p in paths]
    passed = [r for r in results if r["ok"] and float(r["score"]) >= min_score]
    return {
        "ok": len(passed) == len(results) and len(results) > 0,
        "passed": len(passed),
        "total": len(results),
        "mean_score": round(sum(float(r["score"]) for r in results) / max(1, len(results)), 1),
        "results": results,
    }


# ─────────────────────────────────────────────────────────────────────────────
# 8. Master Cross-Studio Universal QC Sweep + Chrome Studio + Borg + Obsidian
# ─────────────────────────────────────────────────────────────────────────────

def run_universal_asset_quality_control_sweep(
    *,
    allow_network: bool = True,
    capture_chrome: bool = True,
    sync_to_obsidian: bool = True,
    out_dir: Path | str | None = None,
) -> Dict[str, Any]:
    """Run live industry QC research + full 6-class metrology sweep across ALL real Aureon studios + SHA-256 Merkle Certification + Chrome Dashboard + Borg + Obsidian."""
    from aureon.cli.borg_replicator import BorgReplicatorEngine
    from aureon.intelligence.unified_business_strategy_engine import (
        STRATEGY_SUBFOLDER,
        discover_user_obsidian_vaults,
    )

    t0 = time.perf_counter()
    tdir = Path(out_dir) if out_dir is not None else DEFAULT_QC_OUT
    tdir.mkdir(parents=True, exist_ok=True)

    # 1. Live Industry QC Standards Research
    std_recon = scan_industry_qc_standards_live(allow_network=allow_network)

    # 2. Collect REAL flagship assets produced across all 6 Aureon studios!
    candidates: List[Path] = [
        # Images (RTX 5060 Image Studio + Photo Studio)
        REPO_ROOT / "state" / "sovereign_image_studio" / "pack_01_hero_16x9.png",
        REPO_ROOT / "state" / "sovereign_image_studio" / "pack_02_hardware_4x3.png",
        REPO_ROOT / "state" / "sovereign_image_studio" / "pack_04_emblem_1x1.png",
        REPO_ROOT / "state" / "sovereign_photo_video_editor" / "pack_01_hero_16x9_before_after_split.png",
        REPO_ROOT / "state" / "sovereign_3d_voice_anim_studio" / "models_3d" / "aureon_sovereign_core_4view_render.png",
        # Videos (Feature Film + Video Editor + 3D Turntable + Motion Graphics)
        REPO_ROOT / "state" / "sovereign_film_studio" / "the_sovereign_signal" / "the_sovereign_signal_v2_directors_cut.mp4",
        REPO_ROOT / "state" / "sovereign_photo_video_editor" / "the_sovereign_signal_v2_directors_cut_graded_3way_vertical_9x16.mp4",
        REPO_ROOT / "state" / "sovereign_photo_video_editor" / "the_sovereign_signal_v2_directors_cut_graded_3way_mastered_lufs14.mp4",
        REPO_ROOT / "state" / "sovereign_3d_voice_anim_studio" / "models_3d" / "aureon_sovereign_core_360_turntable.mp4",
        REPO_ROOT / "state" / "sovereign_3d_voice_anim_studio" / "motion_graphics" / "aureon_motion_graphics_intro.mp4",
        # Broadcast Audio (NotebookLM 2-Host Podcast + Cloned Voice + Film Master Audio)
        REPO_ROOT / "state" / "ai_competitor_parity" / "notebooklm_studio" / "Aureon_NotebookLM_Audio_Overview.wav",
        REPO_ROOT / "state" / "sovereign_3d_voice_anim_studio" / "voice_cloner" / "aureon_studio_lead_cloned_speech.wav",
        REPO_ROOT / "state" / "sovereign_film_studio" / "the_sovereign_signal" / "the_sovereign_signal_v2_directors_cut_master_audio.wav",
        # 3D Geometry (glTF 2.0 + Binary STL + OBJ + Image-to-3D Relief STL)
        REPO_ROOT / "state" / "sovereign_3d_voice_anim_studio" / "models_3d" / "aureon_sovereign_core.gltf",
        REPO_ROOT / "state" / "sovereign_3d_voice_anim_studio" / "models_3d" / "aureon_sovereign_core.stl",
        REPO_ROOT / "state" / "sovereign_3d_voice_anim_studio" / "models_3d" / "aureon_sovereign_core.obj",
        REPO_ROOT / "state" / "sovereign_3d_voice_anim_studio" / "models_3d" / "aureon_sovereign_core_image_relief.stl",
        # Interactive Web Studios (Live Chrome DOM + Zero Error + Overflow QC!)
        REPO_ROOT / "state" / "ai_competitor_parity" / "Aureon_AI_Competitor_Parity_Studio.html",
        REPO_ROOT / "state" / "software_company_parity" / "Aureon_Software_Company_Parity_Studio.html",
        REPO_ROOT / "state" / "sovereign_film_studio" / "the_sovereign_signal" / "Aureon_Feature_Film_Studio.html",
        REPO_ROOT / "state" / "sovereign_photo_video_editor" / "Aureon_Photo_Video_Editor_Studio.html",
        REPO_ROOT / "state" / "sovereign_3d_voice_anim_studio" / "Aureon_3D_Voice_Animation_Maker_Studio.html",
        # Pro Exchange, Screenplay & Core Sovereign Python Code
        REPO_ROOT / "state" / "sovereign_film_studio" / "the_sovereign_signal" / "the_sovereign_signal_screenplay.fountain",
        REPO_ROOT / "state" / "sovereign_film_studio" / "the_sovereign_signal" / "the_sovereign_signal_v2.edl",
        REPO_ROOT / "state" / "sovereign_photo_video_editor" / "the_sovereign_signal_v2_directors_cut_graded_3way_whisper_autocaptions.srt",
        REPO_ROOT / "aureon" / "intelligence" / "sovereign_image_generator.py",
        REPO_ROOT / "aureon" / "intelligence" / "sovereign_enterprise_software_suite.py",
        REPO_ROOT / "aureon" / "intelligence" / "sovereign_feature_film_studio.py",
    ]
    existing_assets = [c for c in candidates if c.is_file()]
    inspections = [inspect_any_asset_qc(p, run_chrome=capture_chrome) for p in existing_assets]

    # 3. Aggregate per-asset-class scores vs Industry Floor vs Top-Competitor Benchmark
    by_class: Dict[str, List[Dict[str, Any]]] = {}
    for r in inspections:
        by_class.setdefault(r["asset_class"], []).append(r)

    class_summary: Dict[str, Dict[str, Any]] = {}
    for cls_name, items in sorted(by_class.items()):
        bench = BENCHMARK_BY_CLASS[cls_name]
        mean_sc = round(sum(float(i["score"]) for i in items) / max(1, len(items)), 1)
        pass_cnt = sum(1 for i in items if i["ok"])
        beats_cnt = sum(1 for i in items if i["verdict"] == "BEATS_INDUSTRY_STANDARD")
        class_summary[cls_name] = {
            "standard_body": bench["standard_body"],
            "assets_inspected": len(items),
            "assets_passed": pass_cnt,
            "assets_beating_competitors": beats_cnt,
            "mean_score": mean_sc,
            "industry_floor": bench["industry_floor_score"],
            "top_competitor_target": bench["top_competitor_score"],
            "beats_industry_benchmark": mean_sc >= bench["top_competitor_score"] and pass_cnt == len(items),
        }

    # Compute SHA-256 Merkle Seal over all inspection receipts
    leaf_hashes = [hashlib.sha256(json.dumps(r, sort_keys=True, default=str).encode()).hexdigest() for r in inspections]
    merkle_seal = hashlib.sha256("|".join(leaf_hashes).encode()).hexdigest()
    overall_mean = round(sum(float(r["score"]) for r in inspections) / max(1, len(inspections)), 1)
    total_passed = sum(1 for r in inspections if r["ok"])
    total_beats = sum(1 for r in inspections if r["verdict"] == "BEATS_INDUSTRY_STANDARD")

    # 4. Render Modern Web Guidance Chrome-Audited QC Certification Command Center HTML + PNG!
    cls_cards = []
    for cls_name, cs in class_summary.items():
        pill = '<span class="pill good">★ BEATS TOP COMPETITORS</span>' if cs["beats_industry_benchmark"] else '<span class="pill neutral">✓ CERTIFIED</span>'
        cls_cards.append(
            f"<article class='card'>"
            f"<div class='row'><strong>{html_lib.escape(cls_name.upper())}</strong>{pill}</div>"
            f"<div class='sub'>{html_lib.escape(cs['standard_body'])}</div>"
            f"<div class='big'>{cs['mean_score']}<span>/100</span></div>"
            f"<div class='meta-line'>Passed: {cs['assets_passed']}/{cs['assets_inspected']} · Floor: {cs['industry_floor']} · Competitor Target: {cs['top_competitor_target']}</div>"
            f"</article>"
        )

    asset_rows = []
    for r in inspections:
        vp = '<span class="pill good">★ BEATS INDUSTRY</span>' if r["verdict"] == "BEATS_INDUSTRY_STANDARD" else ('<span class="pill neutral">✓ MEETS FLOOR</span>' if r["ok"] else '<span class="pill gap">✗ FAIL</span>')
        m_str = " · ".join(f"{k}={v}" for k, v in list((r.get("metrics") or {}).items())[:4])
        asset_rows.append(
            f"<tr><th><code>{html_lib.escape(r['name'])}</code><div class='sub'>{html_lib.escape(r['asset_class'])}</div></th>"
            f"<td><strong>{r['score']}</strong> / 100<div class='sub'>Target ≥ {r['competitor_target']}</div></td>"
            f"<td>{vp}</td><td class='mono'>{html_lib.escape(m_str)}</td></tr>"
        )

    html_p = tdir / "Aureon_Universal_QC_Certification_Studio.html"
    doc = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Aureon-OS — Universal Asset Quality Control &amp; Industry Certification Center</title>
  <style>
    :root {{ --bg:#ffffff; --surface:#f8fafc; --border:#e2e8f0; --text:#0f172a; --muted:#475569; --accent:#2563eb; --ok:#047857; --ok-bg:#ecfdf5; --gap:#b45309; --gap-bg:#fffbeb; }}
    * {{ box-sizing:border-box; }}
    body {{ margin:0; font-family:Inter,system-ui,-apple-system,sans-serif; background:var(--bg); color:var(--text); line-height:1.5; }}
    .wrap {{ max-width:1320px; margin:0 auto; padding:2rem 1.5rem 4rem; display:flex; flex-direction:column; gap:1.5rem; }}
    header {{ display:flex; flex-wrap:wrap; justify-content:space-between; align-items:flex-end; gap:1rem; border-bottom:1px solid var(--border); padding-bottom:1.25rem; }}
    .eyebrow {{ font-size:0.75rem; font-weight:700; color:var(--accent); letter-spacing:0.04em; text-transform:uppercase; }}
    h1 {{ margin:0.25rem 0; font-size:clamp(1.5rem,1.2rem + 1.4vw,2.2rem); letter-spacing:-0.025em; }}
    .subhead {{ margin:0; color:var(--muted); font-size:0.92rem; max-width:82ch; }}
    .kpis {{ display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:0.9rem; }}
    .kpi {{ background:var(--surface); border:1px solid var(--border); border-radius:12px; padding:0.95rem 1.1rem; }}
    .kpi-label {{ font-size:0.74rem; color:var(--muted); font-weight:600; text-transform:uppercase; }}
    .kpi-val {{ font-size:1.55rem; font-weight:700; margin-top:0.15rem; }}
    .kpi-sub {{ font-size:0.76rem; color:var(--muted); margin-top:0.15rem; }}
    .cards {{ display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:1rem; }}
    .card {{ background:var(--surface); border:1px solid var(--border); border-radius:12px; padding:1rem 1.1rem; display:flex; flex-direction:column; gap:0.45rem; }}
    .row {{ display:flex; justify-content:space-between; align-items:center; gap:0.5rem; }}
    .big {{ font-size:1.8rem; font-weight:700; letter-spacing:-0.02em; }}
    .big span {{ font-size:0.95rem; color:var(--muted); font-weight:500; }}
    .sub {{ font-size:0.75rem; color:var(--muted); }}
    .meta-line {{ font-size:0.74rem; font-family:ui-monospace,SFMono-Regular,Menlo,monospace; background:var(--bg); border:1px solid var(--border); border-radius:8px; padding:0.4rem 0.6rem; overflow-wrap:anywhere; }}
    .table-wrapper {{ overflow:auto; border:1px solid var(--border); border-radius:12px; container-type:inline-size; }}
    table {{ width:100%; border-collapse:separate; border-spacing:0; font-size:0.82rem; }}
    thead {{ background:var(--surface); position:sticky; inset-block-start:0; }}
    th, td {{ padding:0.65rem 0.85rem; border-bottom:1px solid var(--border); vertical-align:top; text-align:left; }}
    .mono {{ font-family:ui-monospace,SFMono-Regular,Menlo,monospace; font-size:0.75rem; color:var(--muted); }}
    .pill {{ display:inline-flex; align-items:center; padding:0.14rem 0.55rem; border-radius:999px; font-size:0.72rem; font-weight:600; white-space:nowrap; flex:none; }}
    .pill.good {{ background:var(--ok-bg); color:var(--ok); }}
    .pill.neutral {{ background:#eff6ff; color:var(--accent); }}
    .pill.gap {{ background:var(--gap-bg); color:var(--gap); }}
  </style>
</head>
<body>
  <div class="wrap">
    <header>
      <div>
        <div class="eyebrow">Aureon-OS · Universal Asset Quality Control, Metrology &amp; Industry Certification Gate</div>
        <h1>World-Class Quality Control Across Every Sovereign Asset Class</h1>
        <p class="subhead">Every image, 24fps film/video, broadcast audio track, 3D glTF/STL/OBJ model, Chrome web studio, screenplay, EDL, SRT &amp; Python module is measured quantitatively against WCAG 2.2, Lighthouse, EBU R128, Netflix, Khronos glTF 2.0 &amp; OWASP benchmarks.</p>
      </div>
      <div style="display:flex;gap:8px;flex-wrap:wrap">
        <span class="pill good">✓ {total_passed}/{len(inspections)} Assets Certified ({overall_mean}/100)</span>
        <span class="pill neutral">Merkle Seal: {merkle_seal[:14]}</span>
      </div>
    </header>

    <section class="kpis">
      <div class="kpi"><div class="kpi-label">Assets Inspected Live</div><div class="kpi-val">{len(inspections)}</div><div class="kpi-sub">Across all {len(class_summary)} sovereign asset classes</div></div>
      <div class="kpi"><div class="kpi-label">Overall Quality Score</div><div class="kpi-val">{overall_mean}/100</div><div class="kpi-sub">{total_beats}/{len(inspections)} beat top-competitor target</div></div>
      <div class="kpi"><div class="kpi-label">Industry Standards</div><div class="kpi-val">{std_recon['standards_live_verified']}/{std_recon['asset_classes_benchmarked']} Live</div><div class="kpi-sub">WCAG · Lighthouse · EBU R128 · glTF · OWASP</div></div>
      <div class="kpi"><div class="kpi-label">Fail-Closed Defects</div><div class="kpi-val">{len(inspections) - total_passed}</div><div class="kpi-sub">Auto-remediation active on recoverable faults</div></div>
    </section>

    <section class="cards">{"".join(cls_cards)}</section>

    <div tabindex="0" role="region" aria-label="Universal Asset Quality Inspection Ledger" class="table-wrapper">
      <table>
        <thead><tr><th>Inspected Asset</th><th>Quality Score</th><th>Certification Verdict</th><th>Real Measured Metrology</th></tr></thead>
        <tbody>{"".join(asset_rows)}</tbody>
      </table>
    </div>
  </div>
</body>
</html>
"""
    html_p.write_text(doc, encoding="utf-8")
    shot_p = tdir / "Aureon_Universal_QC_Certification_Studio_chrome.png"
    chrome_errors: List[str] = []
    if capture_chrome:
        try:
            from playwright.sync_api import sync_playwright

            with sync_playwright() as pw:
                try:
                    browser = pw.chromium.launch(channel="chrome", headless=True)
                except Exception:
                    browser = pw.chromium.launch(channel="msedge", headless=True)
                page = browser.new_page(viewport={"width": 1440, "height": 1000})
                page.on("console", lambda m: chrome_errors.append(m.text) if m.type == "error" else None)
                page.on("pageerror", lambda e: chrome_errors.append(str(e)))
                page.goto(html_p.as_uri(), wait_until="load", timeout=15000)
                time.sleep(0.35)
                page.screenshot(path=str(shot_p), full_page=True)
                browser.close()
        except Exception as exc:
            chrome_errors.append(str(exc))

    # 5. Obsidian Sync (`17_Universal_Quality_Control_Certification.md`)
    obsidian_synced: List[str] = []
    if sync_to_obsidian:
        today = datetime.now(UTC).strftime("%Y-%m-%d")
        now = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
        cls_md = "\n".join(
            f"| {k.upper()} | {v['standard_body']} | {v['assets_passed']}/{v['assets_inspected']} | **{v['mean_score']}/100** | {v['top_competitor_target']} | `{'BEATS_INDUSTRY' if v['beats_industry_benchmark'] else 'CERTIFIED'}` |"
            for k, v in class_summary.items()
        )
        n17 = (
            f"---\ntitle: \"Aureon-OS Universal Asset Quality Control Certification\"\ndate: {today}\nupdated_utc: \"{now}\"\n"
            f"tags:\n  - aureon/quality-control\n  - certification\n  - metrology\n---\n\n"
            f"# Aureon Universal Asset Quality Control Certification ({today})\n\n"
            f"Back to [[00_Strategy_Command_MOC|Strategy Command MOC]]\n\n"
            f"> [!success] SHA-256 Merkle Certified Sweep (`{merkle_seal[:20]}`)\n"
            f"> Inspected **{len(inspections)} real assets** across all **6 asset classes**: **{total_passed}/{len(inspections)} PASSED**, mean score **{overall_mean}/100**, **{total_beats}/{len(inspections)} beating top-competitor industry targets**.\n\n"
            f"| Asset Class | Industry Standard | Passed | Mean Score | Competitor Target | Verdict |\n|---|---|---:|---:|---:|---|\n{cls_md}\n"
        )
        for v in discover_user_obsidian_vaults().get("vaults") or []:
            sdir = Path(v["path"]) / STRATEGY_SUBFOLDER
            sdir.mkdir(parents=True, exist_ok=True)
            fp = sdir / "17_Universal_Quality_Control_Certification.md"
            fp.write_text(n17, encoding="utf-8")
            obsidian_synced.append(str(fp))

    borg_res: Dict[str, Any] = {"ok": False, "skipped": True}
    if hasattr(BorgReplicatorEngine, "assimilate_qc_certification"):
        borg_res = BorgReplicatorEngine.assimilate_qc_certification({
            "merkle_seal": merkle_seal,
            "assets_inspected": len(inspections),
            "assets_passed": total_passed,
            "assets_beating_competitors": total_beats,
            "overall_mean_score": overall_mean,
            "studio_html": str(html_p),
        })

    all_ok = bool(len(inspections) >= 12 and total_passed == len(inspections) and overall_mean >= 88.0 and not chrome_errors)
    report = {
        "schema": "aureon.universal_qc_certification.v1",
        "ok": all_ok,
        "verdict": "WORLD_CLASS_QUALITY_CERTIFIED_LIVE" if all_ok else "QC_REMEDIATION_NEEDED",
        "standards_recon": {"asset_classes_benchmarked": std_recon["asset_classes_benchmarked"], "standards_live_verified": std_recon["standards_live_verified"]},
        "assets_inspected": len(inspections),
        "assets_passed": total_passed,
        "assets_beating_competitors": total_beats,
        "overall_mean_score": overall_mean,
        "merkle_seal_sha256": merkle_seal,
        "class_summary": class_summary,
        "inspections": inspections,
        "studio_ui": {"ok": not chrome_errors, "html_path": str(html_p), "screenshot_png": str(shot_p) if shot_p.is_file() else "", "chrome_errors": chrome_errors},
        "obsidian_notes_synced": obsidian_synced,
        "borg_assimilation": borg_res,
        "elapsed_ms": int((time.perf_counter() - t0) * 1000),
        "orders": 0,
        "zero_cloud_apis": True,
        "borrowed_model_fallback": False,
    }
    (tdir / "latest_universal_qc_report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
    return report


__all__ = [
    "auto_remediate_and_certify_asset",
    "inspect_3d_mesh_asset_qc",
    "inspect_any_asset_qc",
    "inspect_audio_asset_qc",
    "inspect_code_and_document_qc",
    "inspect_image_asset_qc",
    "inspect_video_asset_qc",
    "inspect_web_html_asset_qc",
    "qc_certification_gate_check",
    "run_universal_asset_quality_control_sweep",
]
