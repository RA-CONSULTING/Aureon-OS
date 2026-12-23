import { useEffect, useMemo, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { ArrowRight, Search, X } from "lucide-react";
import { VISIBLE_NAV_SECTIONS } from "@/shell/nav";

export function CatalogDrawer({ open, onClose }) {
  const navigate = useNavigate();
  const [query, setQuery] = useState("");
  const inputRef = useRef(null);

  useEffect(() => {
    if (!open) return;
    setQuery("");
    const timer = window.setTimeout(() => {
      inputRef.current?.focus();
    }, 0);
    return () => window.clearTimeout(timer);
  }, [open]);

  const filteredSections = useMemo(() => {
    const q = query.trim().toLowerCase();
    return VISIBLE_NAV_SECTIONS.map((section) => {
      const items = section.items.filter((item) => {
        if (item.path === "/") return false;
        if (!q) return true;
        return (
          item.label.toLowerCase().includes(q) ||
          item.description.toLowerCase().includes(q) ||
          section.label.toLowerCase().includes(q)
        );
      });
      return { ...section, items };
    }).filter((section) => section.items.length > 0);
  }, [query]);

  const totalCount = useMemo(
    () => filteredSections.reduce((acc, s) => acc + s.items.length, 0),
    [filteredSections]
  );

  if (!open) return null;

  function go(path) {
    onClose();
    navigate(path);
  }

  return (
    <div
      className="fixed inset-0 z-50 flex justify-end bg-[#020810]/70 backdrop-blur-sm"
      onClick={onClose}
    >
      <div
        role="dialog"
        aria-modal="true"
        aria-label="Aureon Catalog"
        onClick={(e) => e.stopPropagation()}
        className="flex h-full w-[420px] max-w-full flex-col border-l border-[#1d394e] bg-[#06131f]/95 text-[#edf4f7] shadow-2xl"
      >
        <div className="flex shrink-0 items-center justify-between border-b border-[#1d394e] px-4 py-3">
          <div>
            <div className="text-xs font-bold tracking-wide text-[#e5be67]">AUREON CATALOG</div>
            <div className="font-mono text-[10px] text-[#8ea6b5]">
              {totalCount} deep-inspection surfaces · ⌘K to toggle
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close Aureon Catalog"
            className="rounded-md border border-[#234359] bg-[#071826] p-1 text-[#9cb4c3] transition hover:border-[#4fd1b5] hover:text-[#edf4f7]"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="shrink-0 border-b border-[#1d394e] px-3 py-2.5">
          <div className="flex items-center gap-2 rounded-md border border-[#234359] bg-[#04101a] px-2.5 py-1.5 focus-within:border-[#4fd1b5]">
            <Search className="h-3.5 w-3.5 shrink-0 text-[#4fd1b5]" />
            <input
              ref={inputRef}
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Filter surfaces, docs, repo maps, modules…"
              className="w-full bg-transparent font-mono text-xs text-[#edf4f7] placeholder-[#6f8a9c] focus:outline-none"
            />
          </div>
        </div>

        <div className="flex-1 overflow-y-auto px-3 py-2">
          {filteredSections.length === 0 ? (
            <div className="py-10 text-center font-mono text-xs text-[#8ea6b5]">
              No matching catalog surfaces.
            </div>
          ) : (
            <div className="space-y-3">
              {filteredSections.map((section) => (
                <div key={section.label}>
                  <div className="mb-1 px-1.5 font-mono text-[10px] font-semibold uppercase tracking-wider text-[#e5be67]">
                    {section.label}
                  </div>
                  <div className="space-y-1">
                    {section.items.map((item) => {
                      const Icon = item.icon;
                      return (
                        <button
                          key={item.path}
                          type="button"
                          onClick={() => go(item.path)}
                          className="flex w-full items-start gap-2.5 rounded-lg border border-transparent bg-[#04101a]/70 px-2.5 py-2 text-left transition hover:border-[#4fd1b5]/50 hover:bg-[#081c2c]"
                        >
                          <Icon className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[#4fd1b5]" />
                          <div className="min-w-0 flex-1">
                            <div className="flex items-center gap-1.5">
                              <span className="truncate text-xs font-medium text-[#edf4f7]">{item.label}</span>
                              {item.live && (
                                <span className="shrink-0 rounded-full border border-[#4fd1b5]/40 bg-[#4fd1b5]/10 px-1.5 py-0.5 font-mono text-[9px] text-[#4fd1b5]">
                                  live
                                </span>
                              )}
                            </div>
                            <div className="line-clamp-2 text-[10.5px] text-[#8ea6b5]">{item.description}</div>
                          </div>
                        </button>
                      );
                    })}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="shrink-0 border-t border-[#1d394e] px-3 py-2.5">
          <button
            type="button"
            onClick={() => go("/catalog")}
            className="flex w-full items-center justify-between rounded-md border border-[#e5be67]/45 bg-[#e5be67]/12 px-3 py-2 font-mono text-xs font-semibold text-[#e5be67] transition hover:bg-[#e5be67]/22"
          >
            <span>Open full catalog → /catalog</span>
            <ArrowRight className="h-3.5 w-3.5" />
          </button>
        </div>
      </div>
    </div>
  );
}
