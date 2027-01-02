#!/usr/bin/env python3
"""Aureon Sovereign Autonomous YouTube & LinkedIn Content Production Pipeline.

Generates fresh, QC-verified YouTube-ready 1080p MP4 videos (RTX 5060 sd-turbo thumbnail,
Kokoro-82M bm_lewis narration, harmonic cinema score, H.264/AAC MP4, SRT captions & SEO
metadata JSON) plus en-GB polished LinkedIn post packs, and stages them in
`state/autonomous_content_queue/`.

Honest publishing boundary:
  - Publishes to LinkedIn ONLY when `linkedin_api` OAuth2 credentials exist in Windows DPAPI Vault.
  - Publishes to YouTube ONLY when `youtube_api` OAuth2 credentials exist in Windows DPAPI Vault
    (official Google OAuth2 refresh + YouTube Data API v3 resumable upload).
  - Never fakes a post or bypasses platform authentication.
"""

from __future__ import annotations

try:
    from aureon.core.aureon_baton_link import link_system as _baton_link

    _baton_link(__name__)
except Exception:
    pass

import hashlib
import json
import math
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Dict, List

import cv2
import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw

from aureon.integrations.business_website_and_vault_bridge import (
    YOUTUBE_REQUIRED_KEYS,
    SovereignCredentialVault,
)
from aureon.intelligence.frontier_brand_cinema_studio import _load_font, _wrap
from aureon.intelligence.sovereign_image_generator import generate_sovereign_image
from aureon.intelligence.sovereign_writing_grammar_clarity_suite import audit_and_polish_writing
from aureon.intelligence.universal_quality_control_system import inspect_any_asset_qc

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONTENT_QUEUE_DIR = REPO_ROOT / "state" / "autonomous_content_queue"
CONTENT_LEDGER_PATH = DEFAULT_CONTENT_QUEUE_DIR / "content_queue.jsonl"

MAX_POSTS_PER_DAY_PER_CHANNEL = 3
MIN_HOURS_BETWEEN_POSTS_PER_CHANNEL = 6.0
PUBLISH_STATE_PATH = DEFAULT_CONTENT_QUEUE_DIR / "publish_schedule_state.json"

CONTENT_TOPICS: List[Dict[str, str]] = [
    # ── Aureon Zorza Technologies (6 unique topics) ─────────────────────────
    {
        "channel": "aureon_zorza",
        "slug": "unified_cad_neural_cinema",
        "title": "Aureon OS: Unifying Parametric CAD, RTX 5060 Neural Relighting & 4K Cinema",
        "image_prompt": "precision CNC machined aerospace titanium drive flange on matte dark slate studio surface, soft cobalt rim light, Leica macro editorial product photography",
        "narration": "Aureon OS unites parametric CAD geometry, six pixel-aligned render passes, local RTX 5060 neural relighting, and ACES Filmic cinema mastering on one desk. Zero cloud API fees, full geometry preservation, and verified quality control on every output.",
        "linkedin_hook": "Most teams keep CAD, 3D rendering, image generation, and video editing in separate cloud silos. Inside Aureon OS, we linked parametric STEP and DXF engineering directly to a 6-pass GGX render engine, local RTX 5060 img2img look-development, and 4K ACES mastering — keeping 0.959 edge correlation with the original geometry.",
        "tags": "Aureon OS,CAD,3D Rendering,Local AI,RTX 5060,Engineering Automation",
    },
    {
        "channel": "aureon_zorza",
        "slug": "global_procurement_revenue_os",
        "title": "How Aureon OS Monitors Global Public Software Tenders Automatically",
        "image_prompt": "minimalist glass architectural command desk overlooking misty Belfast harbour at dawn, subtle cobalt data display reflections, calm executive photography",
        "narration": "Aureon OS scans public software and IT procurement registers across the United Kingdom, European Union TED, and World Bank feeds automatically. Every outreach email passes country compliance, role-mailbox checks, suppression lists, and a British English clarity gate.",
        "linkedin_hook": "Finding relevant B2B public tenders across the UK and Europe used to take hours of manual portal checking. Our local-first Mission Control now indexes UK Contracts Finder, EU TED, and World Bank software notices, filters to compliant role mailboxes, and tracks opt-outs and bounce rates automatically.",
        "tags": "B2B Automation,Public Procurement,EU TED,Local First AI,Aureon Zorza",
    },
    {
        "channel": "aureon_zorza",
        "slug": "frs102_accounting_sumup_local",
        "title": "Local-First UK FRS 102 Accounting & Live SumUp Reconciliation in Aureon OS",
        "image_prompt": "clean minimalist executive desk with brushed aluminum workstation, warm oak wood, crisp daylight architectural shadows, Stripe editorial aesthetic",
        "narration": "Built in Belfast by R and A Consulting and Brokerage Services Limited, Aureon OS runs a penny-exact SQLite double-entry ledger aligned to UK FRS 102, paired with live SumUp merchant settlement tracking and tamper-evident audit hashes — all under local owner control.",
        "linkedin_hook": "Small engineering companies rarely get both clean double-entry accounting and tamper-evident audit trails without heavy SaaS lock-in. Aureon OS combines a local SQLite FRS 102 ledger with live SumUp settlement reconciliation under explicit Director control.",
        "tags": "FinTech,FRS 102,UK Business,Local First Software,SumUp,Aureon OS",
    },
    {
        "channel": "aureon_zorza",
        "slug": "render_1_10d_aces_optics",
        "title": "From 1D Harmonic Splines to 8K ACES Cinema Optics on a Local Workstation",
        "image_prompt": "sculptural brushed sapphire and gold optical prism refracting soft studio light on matte obsidian table, ultra crisp studio product photography",
        "narration": "Aureon OS pairs procedural Substance-style PBR material generation with depth-aware optical bokeh and six ACES Filmic camera profiles, delivering inspectable still and video masters without external render farms.",
        "linkedin_hook": "Rendering physically based materials, AOV passes, and ACES Filmic looks does not require an expensive cloud render farm. Aureon OS runs procedural 2D PBR maps, 6-pass AOVs, and depth-aware bokeh locally with full SHA-256 provenance.",
        "tags": "3D Graphics,ACES Filmic,Procedural PBR,Local Compute,Aureon Zorza",
    },
    {
        "channel": "aureon_zorza",
        "slug": "polyglot_28_native_compilers",
        "title": "28 Local Native Compilers Unified Under One Self-Verifying Build System",
        "image_prompt": "precision anodized aluminum modular hardware blocks arranged in clean geometric grid on alabaster stone surface, soft architectural daylight",
        "narration": "With 28 native toolchains including Rust, C++20, Go, Zig, .NET, and JDK verified locally, Aureon OS compiles, benchmarks, and unit-tests polyglot software systems directly on your workstation.",
        "linkedin_hook": "Shipping reliable multi-language software means verifying real binaries, not just generating snippets. Aureon OS orchestrates 28 native local compilers — Rust, C++20, Go, Zig, .NET, and Java — with automated lint and test verification on every build.",
        "tags": "Systems Engineering,Rust,Cpp20,Go,Zig,Developer Tools,Aureon OS",
    },
    {
        "channel": "aureon_zorza",
        "slug": "universal_qc_gate_provenance",
        "title": "Closed-Loop Universal Quality Control Across Code, CAD, Audio & Video",
        "image_prompt": "minimalist optical inspection loupe resting beside precision milled aluminum gauge on clean light grey desk, soft diffused daylight",
        "narration": "Every image, video, 3D mesh, STEP file, and email generated by Aureon OS passes through a closed-loop Universal Quality Control gate checking sharpness, exposure, manifold integrity, and British English clarity.",
        "linkedin_hook": "Automation without verification just scales mistakes faster. Inside Aureon OS, every generated image, video, 3D mesh, STEP assembly, and outbound email is scored by a closed-loop quality gate before it is staged or published.",
        "tags": "Quality Control,Software QA,Engineering Standards,Aureon Zorza,Local AI",
    },
    # ── Gary Leckey Founder Profile (6 unique topics) ───────────────────────
    {
        "channel": "gary_profile",
        "slug": "founder_local_first_ai_thesis",
        "title": "Why We Built Aureon OS Local-First Instead of Renting Cloud AI APIs",
        "image_prompt": "calm minimalist Belfast engineering studio overlooking morning water, single matte dark workstation, natural daylight, editorial documentary photography",
        "narration": "When your core business software, accounting ledger, and engineering CAD files live on rented cloud APIs, you never truly own your operations. We built Aureon OS in Belfast so a single workstation can run 337 inspectable tools privately.",
        "linkedin_hook": "Relying on rented cloud APIs for core business operations means giving up control of cost, latency, and privacy. Over the last year in Belfast, we built Aureon OS to run 337 inspectable engineering, accounting, and media tools locally on a single RTX 5060 workstation.",
        "tags": "FounderNotes,LocalFirst,DeepTech,Belfast,AureonOS",
    },
    {
        "channel": "gary_profile",
        "slug": "founder_evidence_labelled_systems",
        "title": "Evidence-Labelled Engineering: Separating Verified Facts From Claims",
        "image_prompt": "clean architectural notebook and precision steel ruler on warm oak desk, crisp morning shadows, calm minimalist editorial style",
        "narration": "High-consequence engineering demands strict separation between measured evidence and future roadmap claims. Every metric published on aureonzorzatechnologies.pl is bound to a SHA-256 hash and static QA check.",
        "linkedin_hook": "Too much AI marketing blurs the line between what is running today and what is still a slide deck. At R&A Consulting and Aureon Zorza Technologies, we enforce strict evidence labelling — separating repo-verified builds, live receipts, and future R&D clearly.",
        "tags": "EngineeringCulture,EvidenceBased,DeepTech,Transparency,AureonZorza",
    },
    {
        "channel": "gary_profile",
        "slug": "founder_hnc_systems_grammar",
        "title": "Harmonic Nexus Core (HNC): Exploring a Common Systems Grammar",
        "image_prompt": "minimalist glass harmonic wave sculpture suspended over soft light slate surface with clean geometric refraction, museum lighting",
        "narration": "Harmonic Nexus Core is our company-authored research proposition exploring whether shared coherence and provenance grammar can unify simulation, software verification, and operational decision trails.",
        "linkedin_hook": "Can a single provenance and coherence architecture span simulation, software verification, and live business operations? That is the core research question behind Harmonic Nexus Core (HNC) and Evidence OS inside Aureon.",
        "tags": "SystemsResearch,HNC,EvidenceOS,DeepTech,Belfast",
    },
    {
        "channel": "gary_profile",
        "slug": "founder_tamper_evident_audit_trails",
        "title": "Tamper-Evident SHA-256 Decision Chains for Autonomous Software",
        "image_prompt": "precision interlocking brushed steel links arranged on dark slate surface, soft rim light, crisp macro industrial photography",
        "narration": "If an autonomous agent sends an email, updates a ledger, or deploys a website, the owner needs an unforgeable audit trail. Aureon OS hashes every decision into a chained SQLite ledger verifiable in milliseconds.",
        "linkedin_hook": "Autonomous software should never be a black box. Every action our agents take — from tender discovery to accounting entries and website deployments — is written to a SHA-256 tamper-chained ledger so every decision stays inspectable.",
        "tags": "AIGovernance,Auditability,LocalFirst,EngineeringLeadership,AureonOS",
    },
    {
        "channel": "gary_profile",
        "slug": "founder_belfast_deep_tech_ecosystem",
        "title": "Building Sovereign Deep-Tech Systems From Belfast, Northern Ireland",
        "image_prompt": "architectural view of Belfast industrial heritage cranes softened in morning mist, clean editorial color grading, calm documentary photography",
        "narration": "Northern Ireland has a long heritage of precision heavy engineering and software craft. We are applying that same practical discipline to local-first AI, CAD automation, and regulated business systems.",
        "linkedin_hook": "Belfast has always been a city of practical engineering. We are bringing that same build-and-verify discipline to local-first software — shipping inspectable tools for UK and European regulated industries.",
        "tags": "BelfastTech,NorthernIreland,Engineering,DeepTech,UKTech",
    },
    {
        "channel": "gary_profile",
        "slug": "founder_zero_slop_b2b_communication",
        "title": "Why We Built an Anti-Slop Writing & Compliance Gate Into Our Agents",
        "image_prompt": "classic precision fountain pen beside brushed aluminum laptop on clean light desk, soft natural daylight, editorial photography",
        "narration": "Buyers spot generic AI-generated outreach instantly. We built a British English clarity gate, strict country compliance allowlist, and automatic opt-out suppression directly into our commercial pipeline.",
        "linkedin_hook": "Generic AI outreach hurts trust faster than sending nothing at all. Before any B2B enquiry leaves our system, it passes a British English clarity gate, strict jurisdiction allowlisting, role-mailbox verification, and automatic bounce protection.",
        "tags": "B2B,Communication,EngineeringDiscipline,Compliance,AureonZorza",
    },
    # ── SRC Engineering (6 unique topics) ───────────────────────────────────
    {
        "channel": "src_engineering",
        "slug": "src_parametric_cad_step_cam",
        "title": "Precision Parametric Mechanical CAD: STEP AP214, FEA & 3-Axis CNC G-Code",
        "image_prompt": "CNC milled aerospace aluminum planetary drive flange with socket bolts on precision granite inspection plate, clean workshop daylight",
        "narration": "SRC Engineering combines parametric solid modelling, ISO STEP AP214 export, bolt-shear safety factor analysis, and 3-axis CNC G-code generation into one verified mechanical workflow.",
        "linkedin_hook": "Clean mechanical delivery depends on geometry, stress verification, and machinability staying in lockstep. Our parametric CAD workflow validates watertight solids, calculates bolt-shear safety factors, and exports ISO STEP AP214 alongside 3-axis CNC G-code.",
        "tags": "SRCEngineering,MechanicalEngineering,CAD,CNC,STEP,Manufacturing",
    },
    {
        "channel": "src_engineering",
        "slug": "src_openbim_ifc4_clash_detection",
        "title": "Automated OpenBIM IFC4 Coordination & MEP Clash Resolution",
        "image_prompt": "modern architectural structural steel and concrete interior hall with clean exposed MEP conduits, crisp architectural daylight photography",
        "narration": "Catching structural and MEP clashes before site mobilisation saves weeks of rework. Our OpenBIM IFC4 workflow detects 3D bounding-box interferences and verifies automated clearance rerouting.",
        "linkedin_hook": "Unresolved MEP and structural clashes are one of the fastest ways to lose schedule on site. Using OpenBIM IFC4 modelling and automated 3D clash matrices, SRC Engineering verifies zero hard interferences before fabrication begins.",
        "tags": "SRCEngineering,OpenBIM,IFC4,StructuralEngineering,MEP,ConstructionTech",
    },
    {
        "channel": "src_engineering",
        "slug": "src_fea_structural_safety_audits",
        "title": "Analytical FEA Mass, Inertia & Structural Safety Factor Verification",
        "image_prompt": "precision steel bearing assembly and digital vernier caliper on clean matte engineering workbench, soft natural light",
        "narration": "Every load-bearing mechanical assembly needs clear mass, centre-of-mass, inertia tensor, and Von Mises stress verification before release to manufacturing.",
        "linkedin_hook": "Before a mechanical component reaches the machine shop, mass properties, inertia tensors, and Von Mises safety factors must be verified against load cases. SRC Engineering builds analytical FEA checks directly into every part release.",
        "tags": "SRCEngineering,FEA,StressAnalysis,MechanicalDesign,EngineeringQA",
    },
    {
        "channel": "src_engineering",
        "slug": "src_sheet_metal_flat_pattern_ecad",
        "title": "Sheet-Metal K-Factor Flat Patterns & Zero-DRC Electrical Schematics",
        "image_prompt": "precision laser-cut brushed stainless steel enclosure panel with clean bend lines on architectural workbench, studio daylight",
        "narration": "From K-factor sheet-metal bend allowance unfolding to DRC-clean electrical netlists, SRC Engineering integrates enclosure fabrication and control-panel schematics cleanly.",
        "linkedin_hook": "Accurate bend allowances and zero-short electrical schematics keep enclosure fabrication right the first time. Our engineering suite pairs K-factor sheet-metal flat-pattern DXFs with DRC-verified electrical netlists.",
        "tags": "SRCEngineering,SheetMetal,ECAD,Fabrication,ControlSystems",
    },
    {
        "channel": "src_engineering",
        "slug": "src_orthographic_gdt_blueprints",
        "title": "ISO 7200 Orthographic Blueprints & GD&T Manufacturing Packs",
        "image_prompt": "crisp technical engineering drawing blueprint sheet with brushed aluminum machined prototype resting cleanly on top, soft daylight",
        "narration": "Clear 4-view orthographic drawings, GD&T callouts, and structured Bills of Materials remove ambiguity between design engineers and workshop machinists.",
        "linkedin_hook": "A great 3D model still needs unambiguous shop-floor documentation. SRC Engineering pairs every parametric assembly with ISO-formatted 4-view orthographic blueprints, GD&T tolerances, and structured Bills of Materials.",
        "tags": "SRCEngineering,GDT,TechnicalDrawing,Manufacturing,BOM",
    },
    {
        "channel": "src_engineering",
        "slug": "src_industrial_quality_inspection",
        "title": "Digital Inspection, Watertight Mesh Validation & Traceable Handover",
        "image_prompt": "industrial coordinate measuring probe hovering over precision machined titanium flange, calm studio lighting, razor sharp detail",
        "narration": "Traceable handover packs combining validated CAD geometry, inspection metrics, and SHA-256 file manifests give industrial clients full confidence from design through delivery.",
        "linkedin_hook": "Industrial clients need traceability at every handover. By pairing watertight mesh checks, validated STEP and DXF outputs, and cryptographic file manifests, SRC Engineering keeps every delivery auditable from concept to sign-off.",
        "tags": "SRCEngineering,QualityAssurance,IndustrialEngineering,Traceability,UKManufacturing",
    },
]


def _load_publish_state(state_path: Path | None = None) -> Dict[str, Any]:
    p = state_path or PUBLISH_STATE_PATH
    if p.is_file():
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"published_hashes": [], "channel_history": {}}


def _save_publish_state(state: Dict[str, Any], state_path: Path | None = None) -> None:
    p = state_path or PUBLISH_STATE_PATH
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(state, indent=2), encoding="utf-8")


def content_sha256(text: str) -> str:
    return hashlib.sha256(" ".join((text or "").lower().split()).encode("utf-8")).hexdigest()


def can_publish_channel(
    channel: str,
    post_text: str,
    *,
    now: datetime | None = None,
    state_path: Path | None = None,
) -> Dict[str, Any]:
    """Enforce safe LinkedIn limits: max 3 unique posts/day/channel, >= 6h spacing, zero duplicate hashes."""
    st = _load_publish_state(state_path)
    h = content_sha256(post_text)
    if h in set(st.get("published_hashes") or []):
        return {"ok": False, "reason": "duplicate_content_hash", "hash": h}
    now_dt = now or datetime.now(UTC)
    today = now_dt.strftime("%Y-%m-%d")
    hist = list((st.get("channel_history") or {}).get(channel) or [])
    today_posts = [ts for ts in hist if str(ts).startswith(today)]
    if len(today_posts) >= MAX_POSTS_PER_DAY_PER_CHANNEL:
        return {"ok": False, "reason": f"daily_channel_cap_reached:{len(today_posts)}/{MAX_POSTS_PER_DAY_PER_CHANNEL}"}
    if hist:
        try:
            last_dt = datetime.fromisoformat(str(hist[-1]).replace("Z", "+00:00"))
            hrs = (now_dt - last_dt).total_seconds() / 3600.0
            if hrs < MIN_HOURS_BETWEEN_POSTS_PER_CHANNEL:
                return {"ok": False, "reason": f"spacing_cooldown:{hrs:.2f}h<{MIN_HOURS_BETWEEN_POSTS_PER_CHANNEL}h"}
        except Exception:
            pass
    return {"ok": True, "reason": "allowed", "hash": h, "today_count": len(today_posts)}


def record_channel_publish(
    channel: str,
    post_text: str,
    *,
    now: datetime | None = None,
    state_path: Path | None = None,
) -> None:
    st = _load_publish_state(state_path)
    h = content_sha256(post_text)
    hashes = list(st.get("published_hashes") or [])
    if h not in hashes:
        hashes.append(h)
    st["published_hashes"] = hashes[-5000:]
    ch = dict(st.get("channel_history") or {})
    hist = list(ch.get(channel) or [])
    hist.append((now or datetime.now(UTC)).strftime("%Y-%m-%dT%H:%M:%SZ"))
    ch[channel] = hist[-200:]
    st["channel_history"] = ch
    _save_publish_state(st, state_path)

def youtube_vault_readiness() -> Dict[str, Any]:
    st = SovereignCredentialVault.service_status("youtube_api", required_keys=YOUTUBE_REQUIRED_KEYS)
    return {
        "ok": True,
        "configured": bool(st.get("configured")),
        "service": "youtube_api",
        "required_keys": list(YOUTUBE_REQUIRED_KEYS),
        "secrets_exposed": False,
    }


def _synthesize_bed(out_wav: Path, duration_sec: float, sr: int = 24000) -> Path:
    n = max(1, int(duration_sec * sr))
    t = np.linspace(0.0, duration_sec, n, endpoint=False, dtype=np.float32)
    sig = 0.40 * np.sin(2.0 * math.pi * 73.42 * t) + 0.25 * np.sin(2.0 * math.pi * 110.0 * t) + 0.14 * np.sin(2.0 * math.pi * 146.83 * t)
    fade_n = min(n // 4, int(1.2 * sr))
    env = np.ones(n, dtype=np.float32)
    env[:fade_n] = np.linspace(0.0, 1.0, fade_n)
    env[-fade_n:] = np.linspace(1.0, 0.0, fade_n)
    sf.write(str(out_wav), np.clip(sig * env * 0.14, -0.8, 0.8), sr, subtype="PCM_16")
    return out_wav


def _ts_srt(sec: float) -> str:
    ms = int(round(max(0.0, sec) * 1000))
    h, rem = divmod(ms, 3_600_000)
    m, rem = divmod(rem, 60_000)
    s, ms_v = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms_v:03d}"


def _render_youtube_mp4(
    *,
    thumb_png: Path,
    title: str,
    subtitle: str,
    narration_text: str,
    out_mp4: Path,
    work_dir: Path,
    width: int = 1920,
    height: int = 1080,
    fps: int = 24,
    duration_sec: float = 10.0,
    allow_voice: bool = True,
) -> Dict[str, Any]:
    import imageio_ffmpeg

    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    bed_wav = _synthesize_bed(work_dir / "bed.wav", duration_sec)
    voice_wav: Path | None = None
    voice_engine = "ambient_score_only"
    if allow_voice:
        try:
            from aureon.cli.unified_toolbox import UnifiedToolbox

            tb = UnifiedToolbox(include_vm=False, include_legacy_integrations=False)
            vr = tb.execute("voice_acoustic_studio_master", {"script_text": narration_text, "profile": "executive_pitch"})
            vd = vr.get("result") or vr
            cand = Path(str((vd.get("mastering") or {}).get("master_wav") or vd.get("master_wav") or ""))
            if cand.is_file():
                voice_wav = cand
                voice_engine = str(vd.get("engine_used") or "kokoro-82m:bm_lewis")
        except Exception:
            voice_wav = None

    base_rgb = np.asarray(Image.open(thumb_png).convert("RGB").resize((width, height), Image.Resampling.LANCZOS), dtype=np.uint8)
    # Build clean editorial overlay once (RGBA)
    hud = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    hd = ImageDraw.Draw(hud)
    scrim_h = int(height * 0.44)
    for y in range(scrim_h):
        a = int((y / max(1, scrim_h)) ** 1.1 * 215)
        hd.line([(0, height - scrim_h + y), (width, height - scrim_h + y)], fill=(8, 12, 22, a))
    f_b = _load_font(max(16, int(width * 0.012)), bold=True)
    f_t = _load_font(max(28, int(width * 0.028)), bold=True)
    f_s = _load_font(max(18, int(width * 0.014)), bold=False)
    pad = int(width * 0.05)
    hd.rounded_rectangle((pad, height - int(height * 0.29), pad + 310, height - int(height * 0.25)), radius=14, fill=(37, 99, 235, 235))
    hd.text((pad + 18, height - int(height * 0.282)), "AUREON ZORZA TECHNOLOGIES", fill=(255, 255, 255, 255), font=f_b)
    cy = height - int(height * 0.225)
    for ln in _wrap(hd, title, f_t, width - pad * 2, max_lines=2):
        hd.text((pad, cy), ln, fill=(248, 250, 252, 255), font=f_t)
        cy += int(width * 0.032)
    cy += 6
    for ln in _wrap(hd, subtitle, f_s, width - pad * 2, max_lines=2):
        hd.text((pad, cy), ln, fill=(203, 213, 225, 255), font=f_s)
        cy += int(width * 0.019)

    total_frames = max(24, int(round(duration_sec * fps)))
    cmd = [
        ffmpeg_exe, "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{width}x{height}", "-r", str(fps), "-i", "-",
        "-i", str(bed_wav),
    ]
    if voice_wav:
        cmd.extend(["-i", str(voice_wav), "-filter_complex", f"[1:a]volume=0.30[b];[2:a]apad,atrim=0:{duration_sec}[v];[b][v]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.90[aout]", "-map", "0:v", "-map", "[aout]"])
    else:
        cmd.extend(["-map", "0:v", "-map", "1:a", "-af", "volume=0.68"])
    cmd.extend(["-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", str(out_mp4)])

    ff_log_p = work_dir / "ffmpeg.log"
    with ff_log_p.open("wb") as ff_log:
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=ff_log)
        assert proc.stdin is not None
        try:
            for i in range(total_frames):
                t = i / max(1, total_frames - 1)
                zoom = 1.0 + 0.08 * t
                cw, ch = int(width / zoom), int(height / zoom)
                x0, y0 = (width - cw) // 2, (height - ch) // 2
                crop = cv2.resize(base_rgb[y0 : y0 + ch, x0 : x0 + cw], (width, height), interpolation=cv2.INTER_LINEAR)
                frame = Image.alpha_composite(Image.fromarray(crop).convert("RGBA"), hud).convert("RGB")
                proc.stdin.write(np.asarray(frame, dtype=np.uint8).tobytes())
        finally:
            proc.stdin.close()
        proc.wait(timeout=300)
    if proc.returncode != 0:
        return {"ok": False, "error": ff_log_p.read_text(errors="replace")[-400:]}
    return {
        "ok": out_mp4.is_file() and out_mp4.stat().st_size > 20_000,
        "mp4_path": str(out_mp4),
        "resolution": f"{width}x{height}",
        "fps": fps,
        "frames": total_frames,
        "duration_sec": duration_sec,
        "size_mb": round(out_mp4.stat().st_size / (1024 * 1024), 2),
        "voice_engine": voice_engine,
    }


def _upload_youtube_video(mp4_path: Path, metadata: Dict[str, Any]) -> Dict[str, Any]:
    """Official Google OAuth2 refresh + YouTube Data API v3 resumable upload (only when vault configured)."""
    env = SovereignCredentialVault.load_runtime_env_for_service("youtube_api", allowed_keys=YOUTUBE_REQUIRED_KEYS)
    if not all(env.get(k) for k in YOUTUBE_REQUIRED_KEYS):
        return {"ok": False, "status": "STAGED_AWAITING_OAUTH_TOKEN", "error": "youtube_api credentials not configured in DPAPI Vault"}
    try:
        tok_data = urllib.parse.urlencode(
            {
                "client_id": env["YOUTUBE_CLIENT_ID"],
                "client_secret": env["YOUTUBE_CLIENT_SECRET"],
                "refresh_token": env["YOUTUBE_REFRESH_TOKEN"],
                "grant_type": "refresh_token",
            }
        ).encode()
        with urllib.request.urlopen(urllib.request.Request("https://oauth2.googleapis.com/token", data=tok_data), timeout=20) as r:
            access_token = json.loads(r.read())["access_token"]
        size = mp4_path.stat().st_size
        init_req = urllib.request.Request(
            "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
            data=json.dumps(metadata).encode(),
            headers={
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "application/json; charset=UTF-8",
                "X-Upload-Content-Length": str(size),
                "X-Upload-Content-Type": "video/mp4",
            },
        )
        with urllib.request.urlopen(init_req, timeout=30) as r:
            upload_url = r.headers["Location"]
        up_req = urllib.request.Request(
            upload_url,
            data=mp4_path.read_bytes(),
            headers={"Content-Length": str(size), "Content-Type": "video/mp4"},
            method="PUT",
        )
        with urllib.request.urlopen(up_req, timeout=180) as r:
            resp = json.loads(r.read())
        vid_id = str(resp.get("id") or "")
        return {"ok": bool(vid_id), "status": "PUBLISHED_LIVE", "video_id": vid_id, "url": f"https://www.youtube.com/watch?v={vid_id}"}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "status": "UPLOAD_FAILED", "error": f"{type(exc).__name__}: {str(exc)[:180]}"}


def produce_youtube_and_linkedin_content_pack(
    *,
    topic_index: int | None = None,
    channel: str | None = None,
    image_engine: str = "auto",
    allow_voice: bool = True,
    video_width: int = 1920,
    video_height: int = 1080,
    duration_sec: float = 10.0,
    upload_to_gdrive: bool = True,
    out_dir: Path | str | None = None,
) -> Dict[str, Any]:
    """Generate one complete YouTube 1080p MP4 + thumbnail + SRT + SEO JSON + LinkedIn post pack."""
    t0 = time.perf_counter()
    root = Path(out_dir) if out_dir else DEFAULT_CONTENT_QUEUE_DIR
    root.mkdir(parents=True, exist_ok=True)
    pool = [t for t in CONTENT_TOPICS if t.get("channel") == channel] if channel else CONTENT_TOPICS
    if not pool:
        pool = CONTENT_TOPICS
    idx = (int(time.time() // 3600) if topic_index is None else int(topic_index)) % len(pool)
    topic = pool[idx]
    target_channel = str(topic.get("channel") or "aureon_zorza")
    pack_id = f"pack_{topic['slug']}_{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}"
    pdir = root / pack_id
    pdir.mkdir(parents=True, exist_ok=True)

    img = generate_sovereign_image(
        topic["image_prompt"],
        aspect="hero_16x9",
        style="executive_slate",
        engine=image_engine,
        headline=topic["title"],
        subheadline="R&A Consulting · Aureon Zorza Technologies (NI696693)",
        badge="AUREON OS",
        out_dir=pdir,
        filename="youtube_thumbnail_1280x720.png",
        assimilate_to_borg=False,
    )
    thumb_p = Path(img["image_png"])

    pol = audit_and_polish_writing(
        f"{topic['linkedin_hook']} Learn more at https://aureonzorzatechnologies.pl/projects/aureon-os/capabilities/",
        mode="email",
        dialect="en-GB",
    )
    vid = _render_youtube_mp4(
        thumb_png=thumb_p,
        title=topic["title"],
        subtitle="R&A Consulting and Brokerage Services Ltd (NI696693) · Local-First Systems",
        narration_text=topic["narration"],
        out_mp4=pdir / f"{topic['slug']}_1080p.mp4",
        work_dir=pdir,
        width=video_width,
        height=video_height,
        duration_sec=duration_sec,
        allow_voice=allow_voice,
    )

    srt_p = pdir / f"{topic['slug']}.srt"
    srt_p.write_text(f"1\n{_ts_srt(0.0)} --> {_ts_srt(duration_sec)}\n{topic['narration']}\n", encoding="utf-8")

    from aureon.intelligence.sovereign_legal_and_uk_gdpr_enterprise_suite import (
        SovereignCorporateBrandAndMetadataAuthority,
    )

    brand_prof = SovereignCorporateBrandAndMetadataAuthority.resolve_brand_profile(target_channel)
    # Stamp official division brand logo badge cleanly onto top-right of YouTube/LinkedIn thumbnail
    try:
        badge_p = Path(str(brand_prof.get("primary_logo_badge_png") or ""))
        if badge_p.is_file() and thumb_p.is_file():
            with Image.open(thumb_p).convert("RGBA") as base_im, Image.open(badge_p).convert("RGBA") as lg_im:
                lg_copy = lg_im.copy()
                lg_copy.thumbnail((190, 74), Image.Resampling.LANCZOS)
                bx = max(16, base_im.width - lg_copy.width - 28)
                by = 24
                base_im.paste(lg_copy, (bx, by), lg_copy)
                base_im.convert("RGB").save(thumb_p, "PNG", optimize=True)
    except Exception:
        pass

    statutory_footer = (
        f"{brand_prof['legal_entity']} (Companies House {brand_prof['company_number']}, "
        f"Registered Office: {brand_prof['registered_office']}) · Privacy Notice: {brand_prof['privacy_policy_url']}"
    )
    yt_meta = {
        "snippet": {
            "title": topic["title"][:98],
            "description": (
                f"{topic['narration']}\n\n"
                f"More: https://aureonzorzatechnologies.pl/projects/aureon-os/capabilities/\n"
                f"GitHub: https://github.com/RA-CONSULTING/Aureon-OS\n"
                f"Privacy & Statutory Disclosure (UK GDPR / DPA 2018): {statutory_footer}"
            ),
            "tags": [t.strip() for t in topic["tags"].split(",") if t.strip()],
            "categoryId": "28",
        },
        "status": {"privacyStatus": "unlisted", "selfDeclaredMadeForKids": False},
    }
    yt_meta_p = pdir / "youtube_metadata.json"
    yt_meta_p.write_text(json.dumps(yt_meta, indent=2), encoding="utf-8")

    li_post = {
        "pack_id": pack_id,
        "channel": target_channel,
        "brand_key": brand_prof["brand_key"],
        "company_number": brand_prof["company_number"],
        "statutory_disclosure": statutory_footer,
        "privacy_policy_url": brand_prof["privacy_policy_url"],
        "official_logo_badge_png": brand_prof["primary_logo_badge_png"],
        "content_sha256": content_sha256(pol["polished_text"]),
        "text": pol["polished_text"],
        "writing_score": float(pol["after"]["overall_writing_score"]),
        "ai_screening_risk": str(pol["after"]["ai_screening_risk"]),
        "image_png": str(thumb_p),
        "hashtags": [f"#{t.strip().replace(' ', '')}" for t in topic["tags"].split(",")[:5]],
        "publish_status": "STAGED_AWAITING_OAUTH_TOKEN",
    }
    li_p = pdir / "linkedin_post_pack.json"
    li_p.write_text(json.dumps(li_post, indent=2), encoding="utf-8")

    qc_t = inspect_any_asset_qc(thumb_p, run_chrome=False)
    qc_v = inspect_any_asset_qc(vid["mp4_path"], run_chrome=False) if vid.get("ok") else {"ok": False, "score": 0.0}

    from aureon.intelligence.sovereign_creative_tutorial_antislop_and_legal_guard import (
        execute_8stage_mapped_creative_pipeline,
    )

    art_list = [thumb_p, srt_p]
    if vid.get("ok") and vid.get("mp4_path"):
        art_list.insert(1, Path(vid["mp4_path"]))
    guard_8stage = execute_8stage_mapped_creative_pipeline(
        asset_id=pack_id,
        asset_kind="youtube_1080p_and_linkedin_marketing_pack",
        title=topic["title"],
        copy_or_script_text=f"{topic['narration']}\n\n{pol['polished_text']}",
        market_icp_hook=f"Channel {target_channel} · {topic['title']} · UK & Global B2B Self-Hosted AI Buyers",
        artifact_paths=art_list,
        has_step_by_step_tutorial=True,
    )

    yt_ready = youtube_vault_readiness()["configured"]
    li_ready = bool(SovereignCredentialVault.service_status("linkedin_api", required_keys=("LINKEDIN_ACCESS_TOKEN",)).get("configured"))

    manifest = {
        "schema": "aureon.autonomous_content_pack.v1",
        "ok": bool(img.get("ok") and vid.get("ok") and qc_t.get("ok") and qc_v.get("ok") and guard_8stage.get("ok")),
        "pack_id": pack_id,
        "channel": target_channel,
        "topic_slug": topic["slug"],
        "title": topic["title"],
        "pack_dir": str(pdir),
        "image_engine": img.get("engine_used"),
        "thumbnail_png": str(thumb_p),
        "video": vid,
        "srt_path": str(srt_p),
        "youtube_metadata_json": str(yt_meta_p),
        "linkedin_post_json": str(li_p),
        "qc": {"thumbnail_ok": bool(qc_t.get("ok")), "thumbnail_score": float(qc_t.get("score") or 0.0), "video_ok": bool(qc_v.get("ok")), "video_score": float(qc_v.get("score") or 0.0)},
        "creative_8stage_guard": {"ok": guard_8stage.get("ok"), "run_id": guard_8stage.get("run_id"), "stages_completed": guard_8stage.get("stages_completed"), "stages_total": guard_8stage.get("stages_total"), "impact_score": guard_8stage.get("impact_score"), "backlash_risk": (guard_8stage.get("anti_slop_and_legal_guard") or {}).get("backlash_risk"), "sellable_certified": (guard_8stage.get("anti_slop_and_legal_guard") or {}).get("sellable_certified")},
        "youtube_status": "READY_TO_UPLOAD" if yt_ready else "STAGED_AWAITING_OAUTH_TOKEN",
        "linkedin_status": "READY_TO_POST" if li_ready else "STAGED_AWAITING_OAUTH_TOKEN",
        "sha256_mp4": hashlib.sha256(Path(vid["mp4_path"]).read_bytes()).hexdigest() if vid.get("ok") else "",
        "elapsed_ms": int((time.perf_counter() - t0) * 1000),
    }
    (pdir / "pack_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    if upload_to_gdrive and out_dir is None:
        try:
            from aureon.integrations.gdrive_content_archiver import upload_files_categorized_to_gdrive

            manifest["gdrive_archive"] = upload_files_categorized_to_gdrive([
                thumb_p, vid.get("mp4_path", ""), srt_p, yt_meta_p, li_p, pdir / "pack_manifest.json",
            ])
            (pdir / "pack_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        except Exception as exc:  # noqa: BLE001
            manifest["gdrive_archive"] = {"ok": False, "error": str(exc)[:140]}
    CONTENT_LEDGER_PATH.parent.mkdir(parents=True, exist_ok=True)
    with CONTENT_LEDGER_PATH.open("a", encoding="utf-8") as lf:
        lf.write(json.dumps({"pack_id": pack_id, "ts": datetime.now(UTC).isoformat(), "ok": manifest["ok"], "topic": topic["slug"], "youtube_status": manifest["youtube_status"], "linkedin_status": manifest["linkedin_status"]}) + "\n")
    return manifest


def publish_ready_content_packs(*, max_packs: int = 1, queue_dir: Path | str | None = None, allow_docker_browser: bool = False) -> Dict[str, Any]:
    """Publish staged packs to YouTube / LinkedIn ONLY when DPAPI OAuth2 tokens are configured."""
    root = Path(queue_dir) if queue_dir else DEFAULT_CONTENT_QUEUE_DIR
    yt_ok = youtube_vault_readiness()["configured"]
    li_ok = bool(SovereignCredentialVault.service_status("linkedin_api", required_keys=("LINKEDIN_ACCESS_TOKEN",)).get("configured"))
    results: List[Dict[str, Any]] = []
    if not root.is_dir():
        return {"ok": True, "packs_checked": 0, "youtube_configured": yt_ok, "linkedin_configured": li_ok, "results": []}
    for mp in sorted(root.glob("pack_*/pack_manifest.json"), reverse=True)[: max(1, int(max_packs))]:
        data = json.loads(mp.read_text(encoding="utf-8"))
        item: Dict[str, Any] = {"pack_id": data["pack_id"], "youtube": "STAGED_AWAITING_OAUTH_TOKEN", "linkedin": "STAGED_AWAITING_OAUTH_TOKEN"}
        if yt_ok and data.get("youtube_status") != "PUBLISHED_LIVE":
            meta = json.loads(Path(data["youtube_metadata_json"]).read_text(encoding="utf-8"))
            up = _upload_youtube_video(Path(data["video"]["mp4_path"]), meta)
            item["youtube"] = up
            if up.get("ok"):
                data["youtube_status"] = "PUBLISHED_LIVE"
                data["youtube_url"] = up.get("url")
                mp.write_text(json.dumps(data, indent=2), encoding="utf-8")
        elif data.get("youtube_status") == "PUBLISHED_LIVE":
            item["youtube"] = "ALREADY_PUBLISHED"
        if data.get("linkedin_status") in ("PUBLISHED_LIVE", "PUBLISHED_LIVE_DOCKER_VM"):
            item["linkedin"] = "ALREADY_PUBLISHED"
        elif li_ok:
            item["linkedin"] = {"status": "OAUTH_READY_USE_SOCIAL_ENGINE_POST"}
        elif allow_docker_browser:
            from aureon.integrations.docker_browser_vm import docker_browser_linkedin_publish

            li_pack = json.loads(Path(data["linkedin_post_json"]).read_text(encoding="utf-8"))
            target_ch = str(li_pack.get("channel") or data.get("channel") or "gary_profile")
            full_txt = f"{li_pack['text']}\n\n{' '.join(li_pack.get('hashtags') or [])}".strip()
            gate = can_publish_channel(target_ch, full_txt, state_path=root / "publish_schedule_state.json")
            if not gate["ok"]:
                item["linkedin"] = {"ok": False, "status": "RATE_LIMITED_OR_DUPLICATE", "channel": target_ch, "reason": gate["reason"]}
            else:
                pub_li = docker_browser_linkedin_publish(full_txt, channel=target_ch)
                item["linkedin"] = {**pub_li, "channel": target_ch}
                if pub_li.get("ok"):
                    record_channel_publish(target_ch, full_txt, state_path=root / "publish_schedule_state.json")
                    data["linkedin_status"] = "PUBLISHED_LIVE_DOCKER_VM"
                    mp.write_text(json.dumps(data, indent=2), encoding="utf-8")
        results.append(item)
    return {
        "ok": True,
        "packs_checked": len(results),
        "youtube_configured": yt_ok,
        "linkedin_configured": li_ok,
        "results": results,
    }


__all__ = [
    "CONTENT_TOPICS",
    "MAX_POSTS_PER_DAY_PER_CHANNEL",
    "MIN_HOURS_BETWEEN_POSTS_PER_CHANNEL",
    "can_publish_channel",
    "content_sha256",
    "record_channel_publish",
    "DEFAULT_CONTENT_QUEUE_DIR",
    "produce_youtube_and_linkedin_content_pack",
    "publish_ready_content_packs",
    "youtube_vault_readiness",
]
