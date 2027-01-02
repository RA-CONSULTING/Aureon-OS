(async () => {
  "use strict";
  let typesData = {};
  try {
    const resp = await fetch("booking-data.json", { cache: "no-store" });
    if (resp.ok) {
      const payload = await resp.json();
      typesData = payload.types || {};
    }
  } catch (_e) {}

  const tabs = [...document.querySelectorAll('.bk-tablist [role="tab"]')];
  const panels = [...document.querySelectorAll('.bk-tabs [role="tabpanel"]')];

  function selectTab(target) {
    tabs.forEach((t, i) => {
      const active = t === target;
      t.setAttribute("aria-selected", String(active));
      t.toggleAttribute("focusgroupstart", active);
      const panel = panels[i];
      if (!panel) return;
      if (active) {
        panel.removeAttribute("hidden");
        panel.setAttribute("tabindex", "0");
        t.scrollIntoView({ block: "nearest", inline: "nearest" });
      } else {
        panel.setAttribute("hidden", "onbeforematch" in HTMLElement.prototype ? "until-found" : "");
        panel.removeAttribute("tabindex");
      }
    });
  }

  tabs.forEach((t, i) => {
    t.addEventListener("click", () => selectTab(t));
    t.addEventListener("keydown", (e) => {
      if (e.key === "ArrowRight") {
        e.preventDefault();
        const n = tabs[(i + 1) % tabs.length];
        n.focus();
        selectTab(n);
      } else if (e.key === "ArrowLeft") {
        e.preventDefault();
        const p = tabs[(i - 1 + tabs.length) % tabs.length];
        p.focus();
        selectTab(p);
      }
    });
  });
  panels.forEach((p, i) => p.addEventListener("beforematch", () => selectTab(tabs[i])));

  const urlType = new URLSearchParams(location.search).get("type");
  if (urlType) {
    const matchTab = tabs.find((t) => t.dataset.st === urlType);
    if (matchTab) selectTab(matchTab);
  }

  const viewerTz = Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC";
  document.querySelectorAll(".bk-slot-local[data-utc]").forEach((el) => {
    try {
      const d = new Date(el.dataset.utc);
      el.textContent = "Your time (" + viewerTz + "): " + new Intl.DateTimeFormat("en-GB", {
        weekday: "short",
        day: "2-digit",
        month: "short",
        hour: "2-digit",
        minute: "2-digit",
        timeZone: viewerTz,
      }).format(d);
    } catch (_e) {
      el.textContent = "UTC: " + el.dataset.utc;
    }
  });

  let selectedSlot = null;
  function chooseSlotBtn(btn) {
    document.querySelectorAll(".bk-slot-btn.selected").forEach((b) => b.classList.remove("selected"));
    btn.classList.add("selected");
    selectedSlot = {
      slot_type: btn.dataset.slotType,
      start_utc: btn.dataset.start,
      end_utc: btn.dataset.end,
      organizer_mailbox: btn.dataset.orgMail,
      human: btn.dataset.human,
    };
    const banner = document.getElementById("chosen-slot-banner");
    if (banner) {
      banner.textContent = "Selected slot: " + selectedSlot.human + " · Desk: " + selectedSlot.organizer_mailbox;
    }
  }

  document.querySelectorAll(".bk-slot-btn").forEach((btn) => {
    btn.addEventListener("click", () => chooseSlotBtn(btn));
  });
  const activePanel = panels.find((p) => !p.hasAttribute("hidden")) || document;
  const firstBtn = activePanel.querySelector(".bk-slot-btn") || document.querySelector(".bk-slot-btn");
  if (firstBtn) chooseSlotBtn(firstBtn);

  const form = document.getElementById("slot-booking-form");
  form?.addEventListener("submit", async (ev) => {
    ev.preventDefault();
    if (!form.checkValidity()) {
      const firstBad = form.querySelector(":invalid");
      firstBad?.focus();
      return;
    }
    if (!selectedSlot) return;
    const name = document.getElementById("att-name").value.trim();
    const email = document.getElementById("att-email").value.trim();
    const org = document.getElementById("att-org").value.trim();
    const notes = document.getElementById("att-notes").value.trim();
    const spec = typesData[selectedSlot.slot_type] || { title: "Aureon Walkthrough", default_agenda: "Scoped briefing" };
    const statusEl = document.getElementById("booking-result");

    const fmtIcs = (iso) => iso.replace(/[-:]/g, "").replace(".000", "");
    const uid = "aureon-web-" + Date.now() + "@aureonzorzatechnologies.pl";
    const ics = [
      "BEGIN:VCALENDAR",
      "VERSION:2.0",
      "PRODID:-//Aureon-OS Unified Calendar//NI696693//EN",
      "METHOD:REQUEST",
      "BEGIN:VEVENT",
      "UID:" + uid,
      "DTSTAMP:" + fmtIcs(new Date().toISOString().slice(0, 19) + "Z"),
      "DTSTART:" + fmtIcs(selectedSlot.start_utc),
      "DTEND:" + fmtIcs(selectedSlot.end_utc),
      "SUMMARY:" + spec.title + " - " + org,
      "ORGANIZER:mailto:" + selectedSlot.organizer_mailbox,
      "ATTENDEE;RSVP=TRUE;CN=" + name + ":mailto:" + email,
      "DESCRIPTION:Booked via aureonzorzatechnologies.pl/booking/ | Notes: " + (notes || "Walkthrough"),
      "END:VEVENT",
      "END:VCALENDAR",
    ].join("\r\n");
    const blob = new Blob([ics], { type: "text/calendar;charset=utf-8" });
    const dl = document.createElement("a");
    dl.href = URL.createObjectURL(blob);
    dl.download = "aureon_slot_invite.ics";
    dl.click();

    const subj = encodeURIComponent("Book Slot: " + spec.title + " — " + org + " (" + selectedSlot.start_utc + ")");
    const body = encodeURIComponent(
      "Please confirm Automated Calendar Slot:\nSlot: " + selectedSlot.human +
      " (" + selectedSlot.start_utc + ")\nAttendee: " + name + " (" + email + ")\nOrganisation: " + org +
      "\nAgenda: " + (notes || spec.default_agenda)
    );
    if (statusEl) {
      statusEl.textContent = "Calendar invite (.ics) downloaded. ";
      const mailLink = document.createElement("a");
      mailLink.href = "mailto:" + selectedSlot.organizer_mailbox + "?subject=" + subj + "&body=" + body;
      mailLink.textContent = "Send confirmation email to " + selectedSlot.organizer_mailbox;
      statusEl.appendChild(mailLink);
    }
  });
})();
