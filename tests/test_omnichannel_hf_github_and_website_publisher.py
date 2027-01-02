#!/usr/bin/env python3
"""End-to-End Verification Suite for Aureon-OS Omnichannel 15-Repo Hugging Face,
GitHub `README.md` & 62-Page Full-Company Website Enhancement & Metadata Publisher.
"""

from __future__ import annotations

import json
import shutil
import zipfile
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey


def test_omnichannel_metadata_manifest_hf_yaml_upgrader_and_showcase_html() -> None:
    from aureon.intelligence.sovereign_omnichannel_hf_github_and_website_publisher import (
        ALL_15_HF_REPOS,
        _upgrade_hf_yaml_frontmatter,
        _upgrade_showcase_space_index_html,
        build_live_omnichannel_metadata_manifest,
    )

    assert len(ALL_15_HF_REPOS) == 15
    mf = build_live_omnichannel_metadata_manifest(query_live_hf=False)
    assert mf["corporate"]["company_number"] == "NI696693"
    assert mf["corporate"]["legal_entity"] == "R&A Consulting and Brokerage Services Ltd"
    assert mf["platform_metrics"]["unified_tools_total"] == 425
    assert mf["platform_metrics"]["polyglot_languages_total"] >= 74
    assert mf["platform_metrics"]["hf_repos_total"] == 15

    # 1. Verify dataset multi-line `configs:` YAML frontmatter is preserved while canonical tags are added
    ds_fm = (
        "pretty_name: Aureon Isambard Data\n"
        "license: other\n"
        "configs:\n"
        "  - config_name: sft_hnc_research\n"
        "    default: true\n"
    )
    up_ds = _upgrade_hf_yaml_frontmatter(
        ds_fm,
        repo_id="GaryLeckey/aureon-isambard-data",
        repo_type="dataset",
        short_desc="Isambard-AI BPE-65k Tokenizer & Curated HNC SFT Datasets",
        banner_raw_url="https://huggingface.co/datasets/GaryLeckey/aureon-isambard-data/resolve/main/assets/aureon_os_v2027_hero_banner.png",
    )
    assert "config_name: sft_hnc_research" in up_ds
    assert "  - aureon-os" in up_ds
    assert "  - hnc-lang" in up_ds

    # 2. Verify Space YAML frontmatter enforces <= 60-char short_description
    sp_fm = "title: Aureon Lab\nsdk: gradio\nshort_description: Old description\n"
    up_sp = _upgrade_hf_yaml_frontmatter(
        sp_fm,
        repo_id="GaryLeckey/aureon-hnc-lab",
        repo_type="space",
        short_desc="A" * 95,
        banner_raw_url="https://huggingface.co/spaces/GaryLeckey/aureon-hnc-lab/resolve/main/assets/aureon_os_v2027_hero_banner.png",
    )
    sd_line = [ln for ln in up_sp.splitlines() if ln.startswith("short_description:")][0]
    assert len(sd_line.split(":", 1)[1].strip()) <= 60

    # 3. Verify Showcase Space index.html portal upgrade is idempotent & British English
    sample_html = '<!doctype html>\n<html lang="en"><body><main><section class="hero">Hero</section></main></body></html>'
    h1 = _upgrade_showcase_space_index_html(sample_html, mf)
    h2 = _upgrade_showcase_space_index_html(h1, mf)
    assert '<html lang="en-GB">' in h1
    assert "Aureon Sentinel v1.0.0" in h1
    assert "https://aureonzorzatechnologies.pl/software/tutorials/" in h1
    assert h1 == h2


def test_omnichannel_github_readme_and_62page_website_enhancement_offline(tmp_path: Path) -> None:
    from aureon.intelligence.sovereign_office_suite import (
        validate_pdf_file,
        validate_xlsx_file,
    )
    from aureon.intelligence.sovereign_omnichannel_hf_github_and_website_publisher import (
        REPO_ROOT,
        run_sovereign_omnichannel_hf_github_and_website_release,
    )

    tmp_readme = tmp_path / "README.md"
    shutil.copy2(REPO_ROOT / "README.md", tmp_readme)

    tmp_web = tmp_path / "website"
    shutil.copytree(REPO_ROOT / "website", tmp_web, ignore=shutil.ignore_patterns("downloads", "media"))
    # Create empty placeholder directories for software downloads/media referenced by software pages if any
    for sub in ("software/downloads", "software/media"):
        (tmp_web / sub).mkdir(parents=True, exist_ok=True)
    for src_f in (REPO_ROOT / "website" / "software" / "downloads").glob("*.pdf"):
        shutil.copy2(src_f, tmp_web / "software" / "downloads" / src_f.name)
    for src_z in (REPO_ROOT / "website" / "software" / "downloads").glob("*.zip"):
        # Touch 1-byte stub in tmp_web so audit_site dead-link check passes instantaneously without copying 12 MB
        (tmp_web / "software" / "downloads" / src_z.name).write_bytes(b"PK")
    for src_m in (REPO_ROOT / "website" / "software" / "media").glob("*"):
        if src_m.is_file():
            (tmp_web / "software" / "media" / src_m.name).write_bytes(b"0")

    rep = run_sovereign_omnichannel_hf_github_and_website_release(
        allow_live=False,
        upload_huggingface=False,
        update_github_readme=True,
        enhance_website=True,
        capture_chrome=False,
        sync_to_obsidian=False,
        upload_to_gdrive=False,
        website_root=tmp_web,
        readme_path=tmp_readme,
        out_dir=tmp_path / "omni_out",
    )
    assert rep["ok"] is True
    assert rep["verdict"] == "OMNICHANNEL_15_HF_REPOS_GITHUB_AND_62PAGE_WEBSITE_ALIGNED"

    # Verify README.md has 425 tools, 74 languages, NI696693 BibTeX & 0 personal Gmail addresses
    rm_txt = tmp_readme.read_text(encoding="utf-8")
    assert "425 Unified Tools Across 7 Layers" in rm_txt
    assert "74-Language Polyglot Atlas" in rm_txt
    assert "@software{leckey_aureon_os_2027" in rm_txt
    assert "gaxlec@gmail.com" not in rm_txt.lower()

    # Verify website static audit (0 errors, 0 warnings), en-GB harmonization, Software nav & llms.txt
    w_res = rep["website_all_systems"]
    assert w_res["static_audit"]["errors"] == 0
    assert w_res["static_audit"]["warnings"] == 0
    assert w_res["features_total_rendered"] >= 24
    assert (tmp_web / "llms.txt").is_file()
    assert "NI696693" in (tmp_web / "llms.txt").read_text(encoding="utf-8")
    about_txt = (tmp_web / "about" / "index.html").read_text(encoding="utf-8")
    assert '<html lang="en-GB">' in about_txt
    assert 'href="../software/"' in about_txt

    # Verify Ed25519-signed 2-Page Report PDF & 5-Sheet XLSX
    dl = rep["deliverables"]
    pdf_p = Path(dl["report_pdf"])
    cert_p = Path(dl["report_ed25519_cert"])
    xlsx_p = Path(dl["ledger_xlsx"])
    pv = validate_pdf_file(pdf_p)
    assert pv["ok"] is True and pv["pages"] == 2
    cert = json.loads(cert_p.read_text(encoding="utf-8"))
    Ed25519PublicKey.from_public_bytes(bytes.fromhex(cert["issuer_public_key_hex"])).verify(
        bytes.fromhex(cert["ed25519_signature_hex"]),
        pdf_p.read_bytes(),
    )
    assert validate_xlsx_file(xlsx_p)["ok"] is True
    with zipfile.ZipFile(xlsx_p) as zf:
        assert zf.read("xl/workbook.xml").decode("utf-8").count("<sheet ") == 5


def test_425_unified_tools_zero_orphans_and_dispatcher_intent() -> None:
    from aureon.cli.unified_toolbox import UnifiedToolbox
    from aureon.intelligence.autonomous_cli_dispatcher import (
        _OMNICHANNEL_HF_GITHUB_WEBSITE_RE,
    )
    from aureon.intelligence.sovereign_agent_ecosystem import (
        audit_full_arsenal_coverage,
    )

    tb = UnifiedToolbox()
    assert tb.summary()["total_tools_and_skills"] == 425
    cov = audit_full_arsenal_coverage(toolbox=tb)
    assert cov["unassigned_tools_count"] == 0
    assert cov["arsenal_coverage_pct"] == 100.0

    assert _OMNICHANNEL_HF_GITHUB_WEBSITE_RE.search(
        "Update the entire hugging face ensuring that our meta data is up to date along side the git hub read me and update and enhance the entire company website"
    )
