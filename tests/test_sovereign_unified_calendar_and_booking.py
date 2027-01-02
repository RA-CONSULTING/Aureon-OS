"""End-to-end tests for Aureon's Sovereign Unified 5-Calendar, Automated Slot-Booking & 5-Mailbox iMIP Sync Engine."""

from __future__ import annotations

from pathlib import Path

from aureon.cli.unified_toolbox import UnifiedToolbox
from aureon.intelligence.autonomous_cli_dispatcher import try_autonomous_cli_dispatch
from aureon.intelligence.sovereign_agent_ecosystem import audit_full_arsenal_coverage
from aureon.intelligence.sovereign_unified_business_email_and_document_dispatcher import (
    package_context_documents_and_links,
)
from aureon.intelligence.sovereign_unified_calendar_and_booking_engine import (
    SovereignUnifiedCalendarDB,
    book_slot_automatically,
    compute_available_booking_slots,
    export_unified_calendar_ics_feeds,
    process_inbound_calendar_message,
    reschedule_or_cancel_booking,
    run_sovereign_unified_calendar_and_booking_cycle,
)


def test_5calendar_arsenal_coverage_and_cross_calendar_conflict_shifting(tmp_path: Path) -> None:
    tb = UnifiedToolbox(include_vm=True, include_legacy_integrations=True)
    cov = audit_full_arsenal_coverage(toolbox=tb)
    assert cov["ok"] is True
    assert cov["total_tools_in_arsenal"] >= 384
    assert cov["unassigned_tools_count"] == 0

    db_p = tmp_path / "cal.db"
    av = compute_available_booking_slots(
        slot_type="INVESTOR_DILIGENCE_30M",
        days_ahead=7,
        max_slots=5,
        db_path=db_p,
    )
    assert av["ok"] is True and len(av["slots"]) == 5
    first_slot_utc = av["slots"][0]["start_utc"]

    # Book slot 1 on Investor/Founder calendar (`gary@aureonzorzatechnologies.com`)
    b1 = book_slot_automatically(
        attendee_name="Claire Vance",
        attendee_email="claire@deepseedvc.example.co.uk",
        attendee_org="DeepSeed Ventures",
        slot_type="INVESTOR_DILIGENCE_30M",
        preferred_start_utc=first_slot_utc,
        send_live_invite=False,
        out_dir=tmp_path,
        db_path=db_p,
    )
    assert b1["ok"] is True
    assert b1["conflict_auto_shifted"] is False
    assert b1["calendar_id"] == "CAL-03_FOUNDER_VC_PILOTS"
    assert Path(b1["ics_path"]).is_file()

    # Attempt to book the EXACT SAME UTC timestamp on SRC Engineering (`enquiries@srcengineering.co.uk`)
    # -> Cross-calendar free/busy defence MUST detect the clash and auto-shift to the next free slot!
    b2 = book_slot_automatically(
        attendee_name="Martin Kerr",
        attendee_email="m.kerr@belfastmarine.example.co.uk",
        attendee_org="Belfast Marine Fabrication",
        slot_type="SRC_ENGINEERING_CAD_BIM_REVIEW_45M",
        preferred_start_utc=first_slot_utc,
        auto_resolve_conflict=True,
        send_live_invite=False,
        out_dir=tmp_path,
        db_path=db_p,
    )
    assert b2["ok"] is True
    assert b2["conflict_auto_shifted"] is True
    assert b2["calendar_id"] == "CAL-04_SRC_ENGINEERING_CAD"
    assert b2["event"]["start_utc"] != first_slot_utc

    # Verify UK GDPR Art. 25 public free/busy feed contains ZERO personal attendee emails or names!
    feeds = export_unified_calendar_ics_feeds(db_path=db_p, out_dir=tmp_path, sync_public_freebusy_to_website=False)
    assert feeds["ok"] is True
    pub_ics = Path(feeds["feeds"]["public_freebusy_ics"]).read_text(encoding="utf-8")
    assert "claire@deepseedvc.example.co.uk" not in pub_ics
    assert "Claire Vance" not in pub_ics
    assert "Busy" in pub_ics


def test_inbound_ics_rsvp_reschedule_cancel_and_nl_email_monitor(tmp_path: Path) -> None:
    db_p = tmp_path / "monitor_cal.db"
    bk = book_slot_automatically(
        attendee_name="Dr Hannah Reid",
        attendee_email="h.reid@ukri-procurement.example.gov.uk",
        attendee_org="UKRI Digital Procurement",
        slot_type="PUBLIC_TENDER_CLARIFICATION_30M",
        send_live_invite=False,
        out_dir=tmp_path,
        db_path=db_p,
    )
    orig_start = bk["event"]["start_utc"]
    uid = bk["ics_uid"]

    # 1. Inbound RFC 6047 iMIP `METHOD:REPLY` with `PARTSTAT=ACCEPTED` -> promotes status to `ATTENDEE_CONFIRMED`
    rsvp_ics = (
        "BEGIN:VCALENDAR\r\nVERSION:2.0\r\nMETHOD:REPLY\r\nBEGIN:VEVENT\r\n"
        f"UID:{uid}\r\nATTENDEE;PARTSTAT=ACCEPTED:mailto:h.reid@ukri-procurement.example.gov.uk\r\n"
        "END:VEVENT\r\nEND:VCALENDAR\r\n"
    )
    r1 = process_inbound_calendar_message(
        sender_email="Dr Hannah Reid <h.reid@ukri-procurement.example.gov.uk>",
        subject="Accepted: Public Procurement Briefing",
        ics_payload=rsvp_ics,
        out_dir=tmp_path,
        db_path=db_p,
    )
    assert r1["ok"] is True
    assert r1["event"]["status"] == "ATTENDEE_CONFIRMED"
    assert r1["event"]["rsvp_partstat"] == "ACCEPTED"
    assert r1["event"]["sequence_num"] == 1

    # 2. Natural-language email reschedule request -> moves booking & increments `SEQUENCE` to 2
    r2 = process_inbound_calendar_message(
        sender_email="h.reid@ukri-procurement.example.gov.uk",
        subject=f"Re: Briefing ({bk['booking_id']})",
        body_text="Could we please reschedule our call to Thursday 14:30 instead?",
        out_dir=tmp_path,
        db_path=db_p,
    )
    assert r2["ok"] is True
    assert r2["event"]["status"] == "RESCHEDULED_CONFIRMED"
    assert r2["event"]["sequence_num"] == 2
    assert r2["event"]["start_utc"] != orig_start

    # 3. Cancellation releases the slot cleanly
    r3 = reschedule_or_cancel_booking(
        bk["booking_id"],
        action="CANCEL",
        out_dir=tmp_path,
        db_path=db_p,
    )
    assert r3["ok"] is True
    assert r3["event"]["status"] == "CANCELLED_SLOT_RELEASED"
    assert SovereignUnifiedCalendarDB(db_path=db_p).summary()["active_bookings_count"] == 0

    # 4. Brand-new inbound email asking to book a CAD review slot -> auto-books on SRC Engineering calendar!
    r4 = process_inbound_calendar_message(
        sender_email="chief.engineer@antrimsteel.example.co.uk",
        subject="Schedule a call for STEP CAD & OpenBIM review",
        body_text="Hi team, we would like to book a slot to review our mechanical CAD flange tolerances.",
        recipient_mailbox="enquiries@srcengineering.co.uk",
        out_dir=tmp_path,
        db_path=db_p,
    )
    assert r4["ok"] is True
    assert r4["calendar_id"] == "CAL-04_SRC_ENGINEERING_CAD"


def test_outreach_email_packaging_cli_dispatch_and_full_cycle(tmp_path: Path) -> None:
    pkg = package_context_documents_and_links(
        intent="B2B_COMMERCIAL_PILOT_OR_BUYER",
        organization="North Channel Logistics Ltd",
        opportunity_title="Autonomous ERP & Calendar Workflow Pilot",
        estimated_value_gbp=48000.0,
        include_documents=True,
    )
    assert pkg["ok"] is True
    assert any("aureonzorzatechnologies.pl/booking/" in lk["url"] for lk in pkg["smart_links"])
    assert any(str(a).endswith(".ics") for a in pkg["attachments"])

    cyc = run_sovereign_unified_calendar_and_booking_cycle(
        allow_live=False,
        send_live_director_invite_proof=False,
        upload_to_gdrive=False,
        sync_to_obsidian=False,
        sync_website_booking_page=False,
        out_dir=tmp_path / "cycle_out",
        db_path=tmp_path / "cycle_out" / "cal.db",
    )
    assert cyc["ok"] is True
    assert cyc["verdict"] == "UNIFIED_5_CALENDAR_AND_AUTOMATED_SLOT_BOOKING_LIVE"
    assert cyc["calendar_summary"]["active_bookings_count"] == 4
    assert Path(cyc["showcase_png"]).is_file()

    cli = try_autonomous_cli_dispatch(
        "We also need Aureon os to build the unitifyed calander systems and have automated slot booking through out the system and business emails and calanders",
        None,
        allow_network=False,
    )
    assert cli is not None and cli["ok"] is True
    assert cli["mode"] == "sovereign_unified_calendar_and_booking"
