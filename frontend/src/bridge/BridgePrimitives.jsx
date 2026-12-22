import { useEffect, useState } from "react";
import { AlertTriangle, CheckCircle2, Lock, ShieldAlert, ShieldCheck } from "lucide-react";

export function isFiniteNum(value) {
  return typeof value === "number" && Number.isFinite(value);
}

export function fmtNum(value, digits = 2, suffix = "") {
  if (!isFiniteNum(value)) return "—";
  return `${value.toFixed(digits)}${suffix}`;
}

export function fmtSigned(value, digits = 2, suffix = "") {
  if (!isFiniteNum(value)) return "—";
  return `${value >= 0 ? "+" : ""}${value.toFixed(digits)}${suffix}`;
}

export function fmtCompactUsd(value) {
  if (!isFiniteNum(value)) return "—";
  const abs = Math.abs(value);
  const sign = value < 0 ? "-" : "";
  if (abs >= 1e9) return `${sign}$${(abs / 1e9).toFixed(2)}B`;
  if (abs >= 1e6) return `${sign}$${(abs / 1e6).toFixed(2)}M`;
  if (abs >= 1e3) return `${sign}$${(abs / 1e3).toFixed(1)}K`;
  return `${sign}$${abs.toFixed(2)}`;
}

export function shortSha(hash, head = 8, tail = 6) {
  if (typeof hash !== "string" || !hash.trim()) return "—";
  const clean = hash.trim();
  if (clean.length <= head + tail + 2) return clean;
  return `${clean.slice(0, head)}…${clean.slice(-tail)}`;
}

const PORT_STYLES = {
  "3000": "border-[#e5be67]/40 bg-[#e5be67]/10 text-[#e5be67]",
  "8787": "border-violet-400/40 bg-violet-500/15 text-violet-300",
  "8790": "border-emerald-400/40 bg-emerald-500/15 text-[#4fd1b5]",
  "8077": "border-cyan-400/45 bg-cyan-500/15 text-cyan-300",
  SSE: "border-teal-400/40 bg-teal-500/15 text-[#4fd1b5]",
};

export function ProvenanceBadge({ port, path, status }) {
  const tone = PORT_STYLES[String(port)] || "border-slate-500/40 bg-slate-800/60 text-slate-300";
  const dotTone =
    status === "live"
      ? "bg-[#4fd1b5]"
      : status === "honest_unavailable"
        ? "bg-amber-400"
        : status === "offline"
          ? "bg-rose-400"
          : "bg-slate-400";
  return (
    <span
      title={path ? `:${port} ${path}` : `:${port}`}
      className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 font-mono text-[9px] font-semibold tracking-tight whitespace-nowrap ${tone}`}
    >
      {status && <span className={`h-1.5 w-1.5 rounded-full ${dotTone}`} />}
      <span>{port === "SSE" ? "SSE" : `:${port}`}</span>
      {path ? <span className="max-w-[140px] truncate opacity-80">{path}</span> : null}
    </span>
  );
}

export function GlassPanel({
  title,
  subtitle,
  port,
  path,
  status,
  accent = "mint",
  rightSlot,
  children,
  className = "",
  bodyClassName = "",
}) {
  const topLine =
    accent === "gold"
      ? "from-transparent via-[#e5be67]/70 to-transparent"
      : accent === "cyan"
        ? "from-transparent via-cyan-400/70 to-transparent"
        : accent === "violet"
          ? "from-transparent via-violet-400/65 to-transparent"
          : "from-transparent via-[#4fd1b5]/65 to-transparent";

  return (
    <section
      className={`relative flex min-h-0 flex-col overflow-hidden rounded-xl border border-[#234359]/75 bg-[#071522]/80 shadow-[0_12px_32px_-14px_rgba(0,0,0,0.75)] backdrop-blur-md ${className}`}
    >
      <div aria-hidden="true" className={`pointer-events-none absolute inset-x-0 top-0 h-px bg-gradient-to-r ${topLine}`} />
      <header className="flex shrink-0 items-center justify-between gap-2 border-b border-[#1b364a]/70 bg-[#081927]/75 px-3 py-2">
        <div className="min-w-0">
          <div className="flex items-center gap-2">
            <h3 className="truncate text-[11px] font-semibold tracking-wide text-[#edf4f7]">{title}</h3>
            {port && <ProvenanceBadge port={port} path={path} status={status} />}
          </div>
          {subtitle ? <p className="truncate text-[10px] text-[#8ea6b5]">{subtitle}</p> : null}
        </div>
        {rightSlot ? <div className="flex shrink-0 items-center gap-1.5">{rightSlot}</div> : null}
      </header>
      <div className={`min-h-0 flex-1 overflow-y-auto p-2.5 ${bodyClassName}`}>{children}</div>
    </section>
  );
}

function safeText(v) {
  if (v === null || v === undefined) return "—";
  if (typeof v === "string" || typeof v === "number" || typeof v === "boolean") return String(v);
  if (typeof v === "object") {
    const inner = v.status ?? v.state ?? v.label ?? v.name ?? v.verdict;
    if (typeof inner === "string" || typeof inner === "number") return String(inner);
    try {
      return JSON.stringify(v).slice(0, 64);
    } catch {
      return "—";
    }
  }
  return String(v);
}

export function MetricTile({ label, value, sub, accent = "default" }) {
  const valueTone =
    accent === "mint"
      ? "text-[#4fd1b5]"
      : accent === "gold"
        ? "text-[#e5be67]"
        : accent === "cyan"
          ? "text-cyan-300"
          : accent === "rose"
            ? "text-rose-300"
            : accent === "amber"
              ? "text-amber-300"
              : "text-[#edf4f7]";

  return (
    <div className="rounded-lg border border-[#1c374b]/75 bg-[#05111b]/80 px-2.5 py-2">
      <div className="truncate font-mono text-[9px] uppercase tracking-wider text-[#8ea6b5]">{safeText(label)}</div>
      <div className={`mt-0.5 truncate font-mono text-xs font-bold tabular-nums ${valueTone}`}>{safeText(value)}</div>
      {sub ? <div className="mt-0.5 truncate font-mono text-[9px] text-[#7390a3]">{safeText(sub)}</div> : null}
    </div>
  );
}

export function FailClosedState({ title = "FAIL-CLOSED", source, detail }) {
  return (
    <div className="flex flex-col items-start gap-1 rounded-lg border border-amber-500/35 bg-amber-950/20 px-3 py-2.5 font-mono text-[10px] text-amber-200">
      <div className="flex items-center gap-1.5 font-semibold text-amber-300">
        <AlertTriangle className="h-3.5 w-3.5 shrink-0" />
        <span>{title}</span>
      </div>
      {source ? <div className="text-[10px] text-amber-200/90">AWAITING {source}</div> : null}
      {detail ? <div className="text-[9px] text-[#8ea6b5]">{detail}</div> : null}
    </div>
  );
}

export function HashPill({ label, hash, valid, onInspect }) {
  const Icon = valid === true ? ShieldCheck : valid === false ? ShieldAlert : CheckCircle2;
  const tone =
    valid === true
      ? "border-emerald-400/40 bg-emerald-500/10 text-[#4fd1b5]"
      : valid === false
        ? "border-rose-400/45 bg-rose-500/15 text-rose-300"
        : "border-[#2a4a63] bg-[#081927]/80 text-[#93acb9]";
  return (
    <button
      type="button"
      onClick={onInspect}
      className={`inline-flex items-center gap-1.5 rounded-md border px-2 py-1 font-mono text-[10px] transition hover:brightness-110 ${tone}`}
    >
      <Icon className="h-3 w-3 shrink-0" />
      <span className="font-semibold">{label}</span>
      <span className="opacity-80">{shortSha(hash)}</span>
    </button>
  );
}

/**
 * Mandatory 2-Step Arm / Confirm guard for every mutating control on the Ship Bridge.
 * Auto-disarms after 6 seconds. Never enables live trading.
 */
export function TwoStepArmControl({
  label,
  confirmLabel = "CONFIRM",
  onConfirm,
  disabled = false,
  danger = false,
  compact = false,
}) {
  const [armed, setArmed] = useState(false);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!armed) return undefined;
    const id = window.setTimeout(() => setArmed(false), 6000);
    return () => window.clearTimeout(id);
  }, [armed]);

  async function handleConfirm() {
    if (busy || disabled) return;
    setBusy(true);
    try {
      await onConfirm();
    } finally {
      setBusy(false);
      setArmed(false);
    }
  }

  const pad = compact ? "px-2 py-0.5 text-[10px]" : "px-2.5 py-1 text-[10px]";

  if (!armed) {
    return (
      <button
        type="button"
        disabled={disabled || busy}
        onClick={() => setArmed(true)}
        className={`inline-flex items-center gap-1 rounded-md border font-mono font-semibold transition disabled:opacity-40 ${pad} ${
          danger
            ? "border-rose-400/45 bg-rose-500/10 text-rose-200 hover:border-rose-300"
            : "border-[#2c4e68] bg-[#0c2131]/90 text-[#e5be67] hover:border-[#e5be67]/70"
        }`}
      >
        <Lock className="h-3 w-3 shrink-0" />
        <span>ARM: {label}</span>
      </button>
    );
  }

  return (
    <div className="inline-flex items-center gap-1">
      <button
        type="button"
        disabled={disabled || busy}
        onClick={() => void handleConfirm()}
        className={`inline-flex items-center gap-1 rounded-md border border-amber-300/80 bg-amber-400/25 font-mono font-bold text-amber-100 transition hover:bg-amber-400/35 disabled:opacity-40 ${pad}`}
      >
        <span>{busy ? "EXEC…" : confirmLabel}</span>
      </button>
      <button
        type="button"
        disabled={busy}
        onClick={() => setArmed(false)}
        className={`rounded-md border border-[#2a475e] bg-[#06131f] font-mono text-[#8ea6b5] hover:text-[#edf4f7] ${pad}`}
      >
        CANCEL
      </button>
    </div>
  );
}
