"""Regression tests for Aureon Sovereign Local Image Generation System & Full Organism Wiring."""
from __future__ import annotations

from pathlib import Path

from aureon.cli.borg_replicator import BorgReplicatorEngine
from aureon.cli.unified_toolbox import UnifiedToolbox
from aureon.intelligence.autonomous_cli_dispatcher import try_autonomous_cli_dispatch
from aureon.intelligence.sovereign_image_generator import (
    expand_art_direction_prompt,
    generate_brand_campaign_visual_pack,
    generate_sovereign_image,
    image_studio_capabilities,
)


def test_image_studio_capabilities_and_art_direction(tmp_path: Path) -> None:
    caps = image_studio_capabilities()
    assert caps["ok"] is True
    assert caps["zero_cloud_apis"] is True
    assert "hero_16x9" in caps["aspect_presets"]

    brief = expand_art_direction_prompt("Minimalist Belfast harbour workspace", aspect="hero_16x9")
    assert brief["out_size"] == (1280, 720)
    assert "no watermark" in brief["positive_prompt"].lower()

    img_r = generate_sovereign_image(
        "Minimalist machined aluminum workstation on warm oak desk",
        aspect="product_4x3",
        engine="procedural",
        headline="Own Your Workspace",
        badge="SOVEREIGN AI",
        out_dir=tmp_path,
    )
    assert img_r["ok"] is True
    assert img_r["verdict"] == "SOVEREIGN_IMAGE_VERIFIED"
    assert (img_r["width"], img_r["height"]) == (1024, 768)
    assert Path(img_r["image_png"]).is_file()
    assert img_r["quality_audit"]["dhash_64"] != ""
    assert img_r["borg_assimilation"]["ok"] is True
    assert img_r["borg_assimilation"]["mycelia_folded"] is True

    recalled = BorgReplicatorEngine.recall_generated_images("workstation", limit=5)
    assert recalled["ok"] is True and recalled["total_in_vault"] >= 1


def test_brand_visual_pack_toolbox_and_cli_routing(tmp_path: Path) -> None:
    pack = generate_brand_campaign_visual_pack(
        brand_name="Aureon Test Brand",
        engine="procedural",
        capture_chrome_gallery=False,
        sync_to_obsidian=False,
        out_dir=tmp_path,
    )
    assert pack["ok"] is True
    assert pack["assets_passed"] == 4
    assert Path(pack["gallery_html"]).is_file()
    dhashes = {a["quality_audit"]["dhash_64"] for a in pack["assets"]}
    assert len(dhashes) >= 3

    # Verify UnifiedToolbox registration (151 unified tools across 7 layers!)
    tb = UnifiedToolbox(include_vm=False, include_legacy_integrations=False)
    for name in (
        "image_studio_capabilities",
        "generate_sovereign_image",
        "generate_brand_campaign_visual_pack",
    ):
        assert name in tb._entries

    # Verify natural-language CLI dispatcher recognizes image generation prompts!
    # Patch engine to procedural in unit test via monkey-safe import check
    import aureon.intelligence.sovereign_image_generator as sig

    orig_fn = sig.generate_sovereign_image
    try:
        sig.generate_sovereign_image = lambda prompt, **kw: orig_fn(prompt, aspect=kw.get("aspect", "hero_16x9"), engine="procedural", out_dir=tmp_path, assimilate_to_borg=False)
        disp = try_autonomous_cli_dispatch("generate an image of a calm Belfast lighthouse at dawn", engine=None)
        assert disp is not None and disp["ok"] is True and disp["mode"] == "sovereign_image_generator"
    finally:
        sig.generate_sovereign_image = orig_fn
