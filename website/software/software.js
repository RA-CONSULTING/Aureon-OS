(() => {
  "use strict";
  const tabs = [...document.querySelectorAll('.sf-tablist [role="tab"]')];
  const panels = [...document.querySelectorAll('.sf-tabs [role="tabpanel"]')];
  if (!tabs.length || !panels.length) return;

  if (!("onbeforematch" in HTMLElement.prototype)) {
    panels.forEach((p, i) => {
      if (i > 0) p.setAttribute("hidden", "");
    });
  }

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
        const next = tabs[(i + 1) % tabs.length];
        next.focus();
        selectTab(next);
      } else if (e.key === "ArrowLeft") {
        e.preventDefault();
        const prev = tabs[(i - 1 + tabs.length) % tabs.length];
        prev.focus();
        selectTab(prev);
      }
    });
  });

  panels.forEach((p, i) => {
    p.addEventListener("beforematch", () => selectTab(tabs[i]));
  });
})();
