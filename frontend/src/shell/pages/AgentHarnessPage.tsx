/**
 * Aureon-OS Sovereign LLM Agent Harness — 100% In-House Natural-Language Console,
 * 12-Scenario Benchmark Scorecard, CodeArchitect Skill Forge & Capability Matrix.
 *
 * Talks to the loopback Sovereign Agent Harness backend via Vite's `/harness-api`
 * proxy (-> http://127.0.0.1:8792/api/*), keeping :8790 fail-closed HNC ingress untouched.
 */

import { useEffect, useId, useMemo, useRef, useState } from "react";
import {
  Activity,
  BookOpen,
  Bot,
  Brain,
  CheckCircle2,
  Code2,
  Cpu,
  Flame,
  Globe,
  Mic,
  MicOff,
  Pause,
  Play,
  RefreshCcw,
  RotateCcw,
  Send,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  Volume2,
  Wrench,
  XCircle,
} from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import "./agentHarness.css";

interface TaskPlanStep {
  step: number;
  stage: string;
  detail: string;
  elapsed_ms: number;
}

interface SwarmCouncilReport {
  families?: string[];
  steps?: number;
  clusters?: Record<string, number | null>;
  lead?: string;
}

interface SkillAuthoredReceipt {
  ok?: boolean;
  skill_name?: string;
  description?: string;
  code?: string;
  code_sha256?: string;
  static_safe?: boolean;
  stored_in_library?: boolean;
  library_total?: number;
  output?: Record<string, unknown>;
}

interface HarnessChatReceipt {
  ok?: boolean;
  error?: string;
  reply: string;
  normalized_prompt?: string;
  typo_fixes?: string[];
  voice?: string;
  dialect?: string;
  route?: string;
  borrowed_model_fallback?: boolean;
  slop_violations?: number;
  authority_guard?: { blocked?: boolean; reasons?: string[] };
  capability_families?: string[];
  swarm_council?: SwarmCouncilReport | null;
  tools_executed?: string[];
  sources_cited?: string[];
  mutations_executed?: Array<Record<string, unknown>>;
  skill_authored?: SkillAuthoredReceipt | null;
  assimilated?: boolean;
  total_elapsed_ms?: number;
  task_plan?: {
    goal?: string;
    normalized?: string;
    detected_intents?: string[];
    total_elapsed_ms?: number;
    steps?: TaskPlanStep[];
  };
  autonomy?: AutonomySnapshot;
  aureon_7b?: {
    ok?: boolean;
    model?: string;
    text?: string;
    elapsed_ms?: number;
    error?: string;
  };
  audio?: {
    ok?: boolean;
    engine?: string;
    voice_id?: string;
    wav_url?: string;
    duration_sec?: number;
  };
  telemetry?: HarnessState;
}

interface AutonomySnapshot {
  mode?: string;
  guardrails_open?: boolean;
  runtime_authority?: { mode?: string; live_trading?: boolean; may_act?: boolean };
  allow_writes?: boolean;
  allow_shell?: boolean;
  tool_count?: number;
  safe_code_control?: { auto_approve?: boolean; pending_count?: number; recent_reviews_count?: number };
  contract_stack?: { contract_count?: number; queue_count?: number };
  connectome?: { woven?: number; nodes?: number; unfelt?: number; coverage_pct?: number };
  mycelium?: { connected_systems_count?: number; connected_systems?: string[] };
  operator_gateway_8790_note?: string;
  recent_audit_events?: Array<Record<string, unknown>>;
}

interface EntityCycleItem {
  cycle_number?: number;
  cycle_id?: string;
  mode?: string;
  goal?: string;
  timestamp_utc?: string;
  ok?: boolean;
  status?: string;
  self_talk?: string;
  self_talk_source?: string;
  tools_used?: string[];
  skill_name?: string;
  evolution_status?: string;
  elapsed_ms?: number;
  borrowed_model_fallback?: boolean;
}

interface EntityLoopStatus {
  ok?: boolean;
  running?: boolean;
  paused?: boolean;
  busy?: boolean;
  active_mode?: string;
  interval_s?: number;
  speak_autonomously?: boolean;
  cycle_count?: number;
  skills_authored?: number;
  tools_run_total?: number;
  last_evolution_status?: string;
  last_cycle_at?: string | null;
  borrowed_model_fallback?: boolean;
  last_receipt?: EntityCycleItem | null;
  recent_cycles?: EntityCycleItem[];
}

interface HarnessState {
  model?: string;
  provider_mode?: string;
  borrowed_model_fallback?: boolean;
  aureon_7b_ready?: boolean;
  aureon_7b_device?: string;
  aureon_7b_quantize?: string;
  hnc_live?: boolean;
  hnc?: {
    step?: number;
    lambda_t?: number;
    coherence_gamma?: number;
    consciousness_psi?: number;
    consciousness_level?: string;
    coherence_verdict?: string;
  };
  auris?: { consensus?: string; agreeing?: number; total?: number };
  qgita?: { global_R?: number; c_phi?: number };
  solar_and_earth?: { schumann?: string; space_weather?: string };
  exchanges?: {
    kraken_ready?: boolean;
    kraken_margin_ready?: boolean;
    binance_ready?: boolean;
    alpaca_ready?: boolean;
    ssl_errors?: number;
  };
  connectome?: { woven?: number; nodes?: number; unfelt?: number; coverage_pct?: number; failed?: number };
  autonomy?: { mode?: string; may_act?: boolean; live_trading?: boolean; allow_writes?: boolean; allow_shell?: boolean; tool_count?: number };
  skill_library_count?: number;
  benchmark_summary?: BenchmarkSummary;
}

interface BenchmarkSummary {
  total_scenarios?: number;
  passed_scenarios?: number;
  failed_scenarios?: number;
  pass_rate_pct?: number;
  suite_wall_ms?: number;
  avg_total_latency_ms?: number;
  p50_total_latency_ms?: number;
  p95_total_latency_ms?: number;
  avg_7b_latency_ms?: number;
  p95_7b_latency_ms?: number;
  unique_tools_exercised_count?: number;
  unique_tools_exercised?: string[];
  total_live_mutations_verified?: number;
  autonomy_mode?: string;
  live_trading_armed?: boolean;
  may_act?: boolean;
  connectome_woven?: number;
  connectome_nodes?: number;
  connectome_unfelt?: number;
  connectome_coverage_pct?: number;
  skill_library_total?: number;
  borrowed_model_fallbacks?: number;
  total_slop_violations?: number;
}

interface BenchmarkRow {
  index: number;
  id: string;
  category: string;
  title: string;
  prompt: string;
  passed: boolean;
  failures: string[];
  total_latency_ms: number;
  aureon_7b_latency_ms: number;
  tools_executed: string[];
  sources_cited: string[];
  capability_families: string[];
  swarm_lead?: string | null;
  swarm_clusters?: Record<string, number> | null;
  skill_authored_name?: string | null;
  skill_output?: Record<string, unknown> | null;
  mutations_executed?: Array<Record<string, unknown>>;
  authority_blocked?: boolean;
  typo_fixes?: string[];
  reply: string;
}

interface BenchmarkReport {
  ok?: boolean;
  generated_utc?: string;
  model?: string;
  provider_mode?: string;
  summary?: BenchmarkSummary;
  scenarios?: BenchmarkRow[];
}

interface SkillRow {
  name: string;
  category: string;
  level: string;
  status: string;
  description: string;
  entry_function: string;
  created_by: string;
  code: string;
}

interface GuardedToolRow {
  name: string;
  effect: string;
  description: string;
}

interface ChatTurn {
  id: number;
  role: "user" | "aureon";
  text: string;
  receipt?: HarnessChatReceipt;
}

interface MonitorSnapshot {
  ok?: boolean;
  ts?: number;
  telemetry?: HarnessState;
  neural_audio?: {
    total_models_mb?: number;
    kokoro?: { ready?: boolean; sample_rate_hz?: number; voice_count?: number };
    piper?: { ready?: boolean; sample_rate_hz?: number; voices?: string[] };
    whisper?: { ready?: boolean; model?: string };
    silero_vad?: { ready?: boolean };
  };
  mic?: {
    running?: boolean;
    auto_speak?: boolean;
    last_heard?: string;
    last_reply?: string;
    last_tts_backend?: string;
    last_tts_voice?: string;
    last_audio_file?: string;
  };
  desktop?: {
    armed?: boolean;
    dry_run?: boolean;
    emergency_stopped?: boolean;
    pyautogui_available?: boolean;
  };
  latest_screenshot?: { name: string; path: string; bytes: number; mtime: number } | null;
  recent_voice_turns?: Array<{
    ts?: number;
    source?: string;
    route?: string;
    heard?: string;
    spoken?: string;
    reply?: string;
    tts_backend?: string;
    tts_voice?: string;
    wav_path?: string;
    tools_executed?: string[];
  }>;
  recent_mutations?: Array<Record<string, unknown>>;
  authored_stories?: Array<{
    name: string;
    title: string;
    words: number;
    mtime: number;
    path: string;
    preview: string;
  }>;
  recent_audio_clips?: Array<{ file: string; url: string; bytes: number; mtime: number }>;
}

type HarnessTab = "console" | "monitor" | "benchmarks" | "skills" | "matrix";

const QUICK_SCENARIOS = [
  {
    label: "Energy + NOAA",
    prompt: "whats the enegery and fluid turbulence look like right now?",
  },
  {
    label: "World + Keyed APIs",
    prompt: "whats goining on in the world across news, earthquakes, NASA asteroids, and our live exchange accounts?",
  },
  {
    label: "HNC Master Formula",
    prompt: "Explain the Harmonic Nexus Core Master Equation and report our live Lambda and Gamma coherence.",
  },
  {
    label: "Swarm Council",
    prompt: "Convene the swarm to correlate Kraken trading margin readiness, HNC research corpus coherence, and capability benchmark status.",
  },
  {
    label: "Repo + Connectome",
    prompt: "Inspect aureon/operator/prompt_router.py and sense the organism connectome coverage and swarm modules.",
  },
  {
    label: "Wikipedia + Sensors",
    prompt: "Use Wikipedia to research Schumann resonances and magnetoencephalography and compare them with our live Schumann and NOAA readings.",
  },
  {
    label: "Weave & Pulse Connectome",
    prompt: "Touch and weave aureon.operator.sovereign_autonomous_cognition into the connectome and publish a live connectome pulse.",
  },
  {
    label: "Publish Bus + Mycelium",
    prompt: "Publish a live autonomous mutation thought to ThoughtBus topic cognition.live.benchmark and broadcast it across the Mycelium mesh.",
  },
  {
    label: "Write & Patch Live Module",
    prompt: "Write and patch an AST-validated live Python probe module at queen_strategies/aureon_live_mutation_probe.py using SafeCodeControl auto-approval and verify the patched file.",
  },
  {
    label: "Enqueue Work Order",
    prompt: "Submit a goal contract and enqueue an autonomous work order on OrganismContractStack to continuously benchmark Connectome and HNC coherence.",
  },
  {
    label: "Safe Shell Check",
    prompt: "Run execute_shell with command 'git --version' and check skill_base_status and read_state.",
  },
  {
    label: "Write & Narrate Story",
    prompt: "Write a short story about the Belfast crane banksman reading the live HNC lighthouse signal.",
  },
  {
    label: "Can You Speak?",
    prompt: "Can you speak and hear me right now?",
  },
  {
    label: "Take Screenshot",
    prompt: "Take a screenshot of my screen and report my cursor position.",
  },
  {
    label: "Self-Code Energy Skill",
    prompt: "Create and execute a Python skill to compute the live energy-to-coherence ratio and turbulence stability index with Kraken and Alpaca readiness.",
  },
];

async function harnessFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`/harness-api${path}`, { cache: "no-store", ...init });
  if (!res.ok) {
    const txt = await res.text().catch(() => "");
    throw new Error(`HTTP ${res.status} ${txt.slice(0, 160)}`);
  }
  return (await res.json()) as T;
}

export default function AgentHarnessPage() {
  const uid = useId();
  const [activeTab, setActiveTab] = useState<HarnessTab>("console");
  const [state, setState] = useState<HarnessState | null>(null);
  const [offlineNote, setOfflineNote] = useState<string>("");

  const [turns, setTurns] = useState<ChatTurn[]>([
    {
      id: 0,
      role: "aureon",
      text:
        "Aureon-OS Sovereign LLM Agent Harness is live and armed 100% in-house. " +
        "Send any natural-language task below: Aureon decomposes your request into live steps, " +
        "convenes the Fleadh Swarm Council across multi-domain goals, invokes guarded repo & Connectome tools, " +
        "queries live keyed APIs (NOAA, NASA, USGS, Alpaca, Kraken, Binance) and Wikipedia, authors & sandbox-executes " +
        "CodeArchitect skills, and synthesizes via local aureon-7b-v65k on your RTX 5060 with zero external LLMs.",
    },
  ]);
  const [selectedTurnId, setSelectedTurnId] = useState<number | null>(null);
  const [prompt, setPrompt] = useState("");
  const [voice, setVoice] = useState("");
  const [dialect, setDialect] = useState("");
  const [autoSpeak, setAutoSpeak] = useState(false);
  const [busy, setBusy] = useState(false);
  const chatScrollRef = useRef<HTMLDivElement>(null);

  const [benchmark, setBenchmark] = useState<BenchmarkReport | null>(null);
  const [benchRunning, setBenchRunning] = useState(false);

  const [skills, setSkills] = useState<SkillRow[]>([]);
  const [guardedTools, setGuardedTools] = useState<GuardedToolRow[]>([]);
  const [autonomy, setAutonomy] = useState<AutonomySnapshot | null>(null);
  const [monitor, setMonitor] = useState<MonitorSnapshot | null>(null);
  const [monitorStatusMsg, setMonitorStatusMsg] = useState<string>("");
  const [speakInput, setSpeakInput] = useState<string>("");
  const [speakBusy, setSpeakBusy] = useState<boolean>(false);
  const [activeAudioUrl, setActiveAudioUrl] = useState<string>("");
  const [storyPrompt, setStoryPrompt] = useState<string>("");
  const [storyBusy, setStoryBusy] = useState<boolean>(false);
  const [latestStory, setLatestStory] = useState<Record<string, unknown> | null>(null);
  const [skillFilter, setSkillFilter] = useState("");
  const [forgeGoal, setForgeGoal] = useState("");
  const [forging, setForging] = useState(false);
  const [forgeReceipt, setForgeReceipt] = useState<Record<string, unknown> | null>(null);
  const [obsidianStatus, setObsidianStatus] = useState<{
    ok?: boolean;
    mode?: string;
    note_count?: number;
    vault_path?: string;
  } | null>(null);
  const [obsidianSyncing, setObsidianSyncing] = useState(false);
  const [initiative, setInitiative] = useState<{
    ok?: boolean;
    action?: string;
    pursuit_intent?: string;
    statement?: string;
    executed?: boolean;
    timestamp_utc?: string;
  } | null>(null);
  const [initiativeBusy, setInitiativeBusy] = useState(false);
  const [micListening, setMicListening] = useState(false);
  const [entityLoop, setEntityLoop] = useState<EntityLoopStatus | null>(null);
  const [entityBusy, setEntityBusy] = useState(false);
  const entityHeadingId = useId();

  const dialogRef = useRef<HTMLDialogElement>(null);
  const [dialogTitle, setDialogTitle] = useState("");
  const [dialogContent, setDialogContent] = useState<{ subtitle?: string; body: string; code?: string }>({
    body: "",
  });

  const openModal = (title: string, body: string, opts?: { subtitle?: string; code?: string }) => {
    setDialogTitle(title);
    setDialogContent({ subtitle: opts?.subtitle, body, code: opts?.code });
    dialogRef.current?.showModal();
  };

  useEffect(() => {
    const dlg = dialogRef.current;
    if (!dlg) return;
    const onClose = () => {
      dlg.returnValue = "";
    };
    dlg.addEventListener("close", onClose);
    if (!("closedBy" in HTMLDialogElement.prototype)) {
      let downOut = false;
      const outside = (e: PointerEvent) => {
        const r = dlg.getBoundingClientRect();
        return e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom;
      };
      const onDown = (e: PointerEvent) => {
        downOut = outside(e);
      };
      const onUp = (e: PointerEvent) => {
        if (downOut && outside(e)) dlg.close();
      };
      dlg.addEventListener("pointerdown", onDown);
      dlg.addEventListener("pointerup", onUp);
      return () => {
        dlg.removeEventListener("close", onClose);
        dlg.removeEventListener("pointerdown", onDown);
        dlg.removeEventListener("pointerup", onUp);
      };
    }
    return () => dlg.removeEventListener("close", onClose);
  }, []);

  const refreshState = async () => {
    try {
      const s = await harnessFetch<HarnessState>("/state");
      setState(s);
      setOfflineNote("");
    } catch (err) {
      setOfflineNote(err instanceof Error ? err.message : String(err));
    }
  };

  const loadBenchmark = async () => {
    try {
      const b = await harnessFetch<BenchmarkReport>("/benchmark");
      if (b && b.scenarios && b.scenarios.length) {
        setBenchmark(b);
        return;
      }
    } catch {
      // Fallback to static public receipt if harness server is restarting
    }
    try {
      const r = await fetch("/aureon_agent_harness_benchmark.json", { cache: "no-store" });
      if (r.ok) setBenchmark((await r.json()) as BenchmarkReport);
    } catch {
      // ignore
    }
  };

  const loadSkills = async () => {
    try {
      const res = await harnessFetch<{ skills?: SkillRow[]; guarded_tools?: GuardedToolRow[] }>("/skills");
      setSkills(res.skills || []);
      setGuardedTools(res.guarded_tools || []);
    } catch {
      // ignore
    }
  };

  const loadAutonomy = async () => {
    try {
      const a = await harnessFetch<AutonomySnapshot>("/autonomy");
      setAutonomy(a);
    } catch {
      // ignore
    }
  };

  const loadMonitor = async () => {
    try {
      const m = await harnessFetch<MonitorSnapshot>("/monitor");
      setMonitor(m);
      if (m.telemetry) {
        setState((prev) => ({ ...(prev || {}), ...m.telemetry }));
      }
    } catch {
      // ignore
    }
  };

  const loadObsidianStatus = async () => {
    try {
      const o = await harnessFetch<{ ok?: boolean; mode?: string; note_count?: number; vault_path?: string }>(
        "/obsidian/status",
      );
      setObsidianStatus(o);
    } catch {
      // ignore
    }
  };

  const loadEntityLoop = async () => {
    try {
      const l = await harnessFetch<EntityLoopStatus>("/autonomy/loop");
      setEntityLoop(l);
    } catch {
      // ignore
    }
  };

  const handleEntityLoopAction = async (
    action: "run_now" | "start" | "pause" | "config",
    extra?: Record<string, unknown>,
  ) => {
    if (entityBusy) return;
    setEntityBusy(true);
    try {
      await harnessFetch<Record<string, unknown>>("/autonomy/loop", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ action, ...(extra || {}) }),
      });
      await loadEntityLoop();
      if (action === "run_now") {
        void loadSkills();
        void loadObsidianStatus();
        void loadAutonomy();
      }
    } catch (err) {
      setMonitorStatusMsg(`Entity loop error: ${err instanceof Error ? err.message : String(err)}`);
    } finally {
      setEntityBusy(false);
    }
  };

  const handleObsidianSync = async () => {
    if (obsidianSyncing) return;
    setObsidianSyncing(true);
    try {
      const res = await harnessFetch<{ ok?: boolean; total_markdown_notes?: number; connectome_nodes?: number }>(
        "/obsidian/sync",
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ full: true }),
        },
      );
      if (res.ok) {
        setMonitorStatusMsg(
          `Synced Obsidian vault: ${res.connectome_nodes ?? 0} nodes · ${res.total_markdown_notes ?? 0} Markdown notes.`,
        );
      }
      await loadObsidianStatus();
    } catch (err) {
      setMonitorStatusMsg(`Obsidian sync error: ${err instanceof Error ? err.message : String(err)}`);
    } finally {
      setObsidianSyncing(false);
    }
  };

  const handleInitiative = async (execute: boolean) => {
    if (initiativeBusy) return;
    setInitiativeBusy(true);
    try {
      const res = execute
        ? await harnessFetch<Record<string, unknown>>("/autonomy/initiative", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ execute: true, speak: autoSpeak, play_on_host: autoSpeak }),
          })
        : await harnessFetch<Record<string, unknown>>("/autonomy/initiative");
      setInitiative({
        ok: Boolean(res.ok),
        action: String(res.action || ""),
        pursuit_intent: String(res.pursuit_intent || ""),
        statement: String(res.statement || ""),
        executed: Boolean(res.executed),
        timestamp_utc: String(res.timestamp_utc || ""),
      });
      const audioObj = res.audio as { ok?: boolean; wav_url?: string } | undefined;
      if (audioObj?.ok && audioObj.wav_url) {
        setActiveAudioUrl(`${audioObj.wav_url.replace(/^\/api\//, "/harness-api/")}&t=${Date.now()}`);
      }
      if (execute) {
        void loadObsidianStatus();
        void loadAutonomy();
      }
    } catch (err) {
      setMonitorStatusMsg(`Initiative error: ${err instanceof Error ? err.message : String(err)}`);
    } finally {
      setInitiativeBusy(false);
    }
  };

  const handleListenOnce = async () => {
    if (micListening || busy) return;
    setMicListening(true);
    setMonitorStatusMsg("Listening via local Faster-Whisper + Silero VAD...");
    try {
      const res = await harnessFetch<{ ok?: boolean; heard?: string; reply?: string; reason?: string }>(
        "/voice/mic",
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ action: "listen_once" }),
        },
      );
      if (res.ok && res.heard) {
        const nowId = Date.now();
        setTurns((prev) => [
          ...prev,
          { id: nowId, role: "user", text: `[mic] ${res.heard}` },
          { id: nowId + 1, role: "aureon", text: res.reply || "(spoken)" },
        ]);
        setMonitorStatusMsg(`Heard: "${res.heard}"`);
      } else {
        setMonitorStatusMsg(`Mic: ${res.reason || "no speech detected"}`);
      }
      void loadMonitor();
    } catch (err) {
      setMonitorStatusMsg(`Mic error: ${err instanceof Error ? err.message : String(err)}`);
    } finally {
      setMicListening(false);
    }
  };

  useEffect(() => {
    void refreshState();
    void loadBenchmark();
    void loadSkills();
    void loadAutonomy();
    void loadMonitor();
    void loadObsidianStatus();
    void loadEntityLoop();
    const timer = window.setInterval(() => {
      void refreshState();
      void loadAutonomy();
      void loadMonitor();
    }, 3500);
    const loopTimer = window.setInterval(() => {
      void loadEntityLoop();
    }, 10_000);
    return () => {
      window.clearInterval(timer);
      window.clearInterval(loopTimer);
    };
  }, []);

  const handleVoiceSpeak = async (textToSpeak: string, usePipeline = false) => {
    const clean = textToSpeak.trim();
    if (!clean || speakBusy) return;
    setSpeakBusy(true);
    setMonitorStatusMsg("Synthesizing open-source neural speech...");
    try {
      const res = await harnessFetch<Record<string, unknown>>("/voice/speak", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          text: clean,
          voice: voice || "natural",
          dialect: dialect || "standard_plain",
          play_on_host: true,
          pipeline: usePipeline,
        }),
      });
      if (res.ok && typeof res.wav_url === "string" && res.wav_url) {
        const proxied = res.wav_url.replace(/^\/api\//, "/harness-api/");
        setActiveAudioUrl(`${proxied}&t=${Date.now()}`);
        setMonitorStatusMsg(
          `Spoke via ${String(res.engine || "kokoro-82m")} (${String(res.voice_id || "")}) · ${String(res.duration_sec ?? "")}s`,
        );
      } else {
        setMonitorStatusMsg(`Voice synthesis notice: ${String(res.error || "unavailable")}`);
      }
      void loadMonitor();
    } catch (err) {
      setMonitorStatusMsg(`Voice error: ${err instanceof Error ? err.message : String(err)}`);
    } finally {
      setSpeakBusy(false);
    }
  };

  const handleMicAction = async (action: string) => {
    setMonitorStatusMsg(`Executing ${action.replace(/_/g, " ")}...`);
    try {
      const res = await harnessFetch<Record<string, unknown>>("/voice/mic", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ action }),
      });
      setMonitorStatusMsg(
        String(res.message || (res.heard ? `Heard: ${String(res.heard)}` : res.reason || "Updated")),
      );
      void loadMonitor();
    } catch (err) {
      setMonitorStatusMsg(`Control error: ${err instanceof Error ? err.message : String(err)}`);
    }
  };

  const handleAuthorStory = async () => {
    const req =
      storyPrompt.trim() ||
      "Write a short story about the Belfast crane banksman reading the live HNC lighthouse signal";
    if (storyBusy) return;
    setStoryBusy(true);
    setMonitorStatusMsg("Authoring prose, running 5-gate acoustic grading, and narrating in neural audio...");
    try {
      const res = await harnessFetch<Record<string, unknown>>("/story/author", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          prompt: req,
          voice: voice || "street_poet",
          dialect: dialect || "ulster_belfast",
          play_on_host: true,
        }),
      });
      setLatestStory(res);
      if (typeof res.wav_url === "string" && res.wav_url) {
        setActiveAudioUrl(`${res.wav_url.replace(/^\/api\//, "/harness-api/")}&t=${Date.now()}`);
      }
      setMonitorStatusMsg(`Authored and narrated: ${String(res.saved_path || res.title || "story")}`);
      void loadMonitor();
    } catch (err) {
      setMonitorStatusMsg(`Story error: ${err instanceof Error ? err.message : String(err)}`);
    } finally {
      setStoryBusy(false);
    }
  };

  const runPrompt = async (rawText: string) => {
    const trimmed = rawText.trim();
    if (!trimmed || busy) return;
    setActiveTab("console");
    setPrompt("");
    setBusy(true);
    const userId = Date.now();
    setTurns((prev) => [...prev, { id: userId, role: "user", text: trimmed }]);
    try {
      const receipt = await harnessFetch<HarnessChatReceipt>("/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          text: trimmed,
          peer_id: "react_harness_operator",
          voice: voice || null,
          dialect: dialect || null,
          speak: autoSpeak,
          play_on_host: autoSpeak,
        }),
      });
      const replyId = userId + 1;
      setTurns((prev) => [
        ...prev,
        { id: replyId, role: "aureon", text: receipt.reply || "(empty reply)", receipt },
      ]);
      setSelectedTurnId(replyId);
      if (receipt.audio?.ok && receipt.audio.wav_url) {
        setActiveAudioUrl(`${receipt.audio.wav_url.replace(/^\/api\//, "/harness-api/")}&t=${Date.now()}`);
      }
      if (receipt.telemetry) {
        setState((prev) => ({ ...(prev || {}), ...receipt.telemetry }));
      }
      if (receipt.autonomy) {
        setAutonomy(receipt.autonomy);
      }
      if (receipt.skill_authored?.ok) {
        void loadSkills();
      }
    } catch (err) {
      setTurns((prev) => [
        ...prev,
        {
          id: userId + 1,
          role: "aureon",
          text: `Harness connection error: ${err instanceof Error ? err.message : String(err)}`,
        },
      ]);
    } finally {
      setBusy(false);
      requestAnimationFrame(() => {
        chatScrollRef.current?.scrollTo({ top: chatScrollRef.current.scrollHeight, behavior: "smooth" });
      });
    }
  };

  const handleReset = async () => {
    try {
      await harnessFetch("/reset", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ peer_id: "react_harness_operator" }),
      });
    } catch {
      // ignore
    }
    setTurns([
      {
        id: Date.now(),
        role: "aureon",
        text: "Session reset. Ready for your next natural-language task.",
      },
    ]);
    setSelectedTurnId(null);
  };

  const runAllBenchmarks = async () => {
    if (benchRunning) return;
    setBenchRunning(true);
    try {
      const report = await harnessFetch<BenchmarkReport>("/benchmark/run", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: "{}",
      });
      setBenchmark(report);
      void refreshState();
      void loadSkills();
    } catch (err) {
      openModal("Benchmark Error", err instanceof Error ? err.message : String(err));
    } finally {
      setBenchRunning(false);
    }
  };

  const runExistingSkill = async (skillName: string) => {
    try {
      const res = await harnessFetch<Record<string, unknown>>("/skills/run", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ skill_name: skillName }),
      });
      openModal(`Sandbox Execution: ${skillName}`, JSON.stringify(res.output ?? res, null, 2), {
        subtitle: `Status: ${res.ok ? "VALIDATED & EXECUTED" : "FAILED"} · ${String(res.elapsed_ms ?? 0)}ms · borrowed_fallback=false`,
      });
    } catch (err) {
      openModal(`Skill Error: ${skillName}`, err instanceof Error ? err.message : String(err));
    }
  };

  const handleForgeSkill = async () => {
    const goal = forgeGoal.trim();
    if (!goal || forging) return;
    setForging(true);
    try {
      const res = await harnessFetch<Record<string, unknown>>("/skills/run", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ goal }),
      });
      setForgeReceipt(res);
      setForgeGoal("");
      void loadSkills();
      void refreshState();
    } catch (err) {
      setForgeReceipt({ ok: false, error: err instanceof Error ? err.message : String(err) });
    } finally {
      setForging(false);
    }
  };

  const inspectedReceipt = useMemo(() => {
    if (selectedTurnId !== null) {
      const hit = turns.find((t) => t.id === selectedTurnId && t.receipt);
      if (hit?.receipt) return hit.receipt;
    }
    for (let i = turns.length - 1; i >= 0; i -= 1) {
      if (turns[i].receipt) return turns[i].receipt;
    }
    return null;
  }, [turns, selectedTurnId]);

  const filteredSkills = useMemo(() => {
    const q = skillFilter.trim().toLowerCase();
    if (!q) return skills;
    return skills.filter(
      (s) =>
        s.name.toLowerCase().includes(q) ||
        s.description.toLowerCase().includes(q) ||
        s.category.toLowerCase().includes(q),
    );
  }, [skills, skillFilter]);

  const tabItems: Array<{ id: HarnessTab; label: string }> = [
    { id: "console", label: "Natural-Language Console" },
    {
      id: "monitor",
      label: `Live Voice, Story Studio & Monitor${monitor?.mic?.running ? " (MIC LIVE)" : ""}`,
    },
    {
      id: "benchmarks",
      label: `Scenario Benchmarks (${benchmark?.summary?.passed_scenarios ?? 0}/${benchmark?.summary?.total_scenarios ?? 20})`,
    },
    { id: "skills", label: `Skill Library & CodeArchitect (${skills.length || state?.skill_library_count || 0})` },
    { id: "matrix", label: "Connected Faculties & APIs" },
  ];

  const handleTabKeyDown = (e: React.KeyboardEvent<HTMLDivElement>) => {
    const ids = tabItems.map((t) => t.id);
    const idx = ids.indexOf(activeTab);
    if (e.key === "ArrowRight") {
      e.preventDefault();
      setActiveTab(ids[(idx + 1) % ids.length]);
    } else if (e.key === "ArrowLeft") {
      e.preventDefault();
      setActiveTab(ids[(idx - 1 + ids.length) % ids.length]);
    } else if (e.key === "Home") {
      e.preventDefault();
      setActiveTab(ids[0]);
    } else if (e.key === "End") {
      e.preventDefault();
      setActiveTab(ids[ids.length - 1]);
    }
  };

  const hnc = state?.hnc;
  const auris = state?.auris;
  const conn = state?.connectome;
  const ex = state?.exchanges;
  const bSum = benchmark?.summary || state?.benchmark_summary;

  return (
    <div className="mx-auto flex max-w-7xl flex-col gap-4 p-4 md:p-6">
      {/* Header & Live Organism Vitals */}
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="space-y-1">
          <div className="flex flex-wrap items-center gap-2">
            <Bot className="h-6 w-6 text-primary" />
            <h1 className="text-2xl font-semibold tracking-tight">Sovereign LLM Agent Harness</h1>
            <Badge className="gap-1">
              <Cpu className="h-3 w-3" /> {state?.model || "aureon-7b-v65k"} · {state?.aureon_7b_device || "cuda"}
            </Badge>
            <Badge variant="outline" className="border-emerald-500/40 text-emerald-400">
              AUTONOMY: {(autonomy?.mode || state?.autonomy?.mode || "full").toUpperCase()} · may_act={String(autonomy?.runtime_authority?.may_act ?? state?.autonomy?.may_act ?? true)}
            </Badge>
            <Badge variant="outline" className="border-sky-500/40 text-sky-400">
              100% In-House · {autonomy?.tool_count ?? 18}/18 Tools
            </Badge>
          </div>
          <p className="text-sm text-muted-foreground">
            Unified natural-language task harness driving Aureon-OS tools, keyed APIs, Wikipedia acquisition,
            Fleadh Swarm Council, Connectome inspection, and CodeArchitect self-coding skills.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-1.5 text-xs">
          <Badge variant="outline">
            HNC Λ(t): {hnc?.lambda_t != null ? Number(hnc.lambda_t).toFixed(2) : "—"} · Γ:{" "}
            {hnc?.coherence_gamma != null ? Number(hnc.coherence_gamma).toFixed(3) : "—"}
          </Badge>
          <Badge variant="outline">
            Auris: {auris?.consensus || "—"} ({auris?.agreeing ?? "—"}/{auris?.total ?? 9})
          </Badge>
          <Badge variant="outline">
            Connectome: {conn?.woven ?? "—"}/{conn?.nodes ?? "—"} (unfelt={conn?.unfelt ?? 0})
          </Badge>
          <Badge variant="outline">
            Bench:{" "}
            {bSum?.total_scenarios
              ? `${bSum.passed_scenarios}/${bSum.total_scenarios} (${bSum.pass_rate_pct}%) · ${bSum.total_live_mutations_verified ?? 0} muts`
              : "ready"}
          </Badge>
          <Button size="sm" variant="ghost" onClick={() => void refreshState()} aria-label="Refresh vitals">
            <RefreshCcw className="h-3.5 w-3.5" />
          </Button>
        </div>
      </div>

      {offlineNote && (
        <Card className="border-amber-500/40 bg-amber-500/5">
          <CardContent className="p-3 text-xs text-amber-300">
            Live harness proxy check notice: {offlineNote}. Ensure `scripts/talk_to_aureon.py --serve --port 8792` is running.
          </CardContent>
        </Card>
      )}

      {/* Accessible Single-Row Tablist (Modern Web Guidance) */}
      <div
        className="harness-tablist"
        role="tablist"
        aria-label="Aureon Agent Harness sections"
        onKeyDown={handleTabKeyDown}
      >
        {tabItems.map((tab) => (
          <button
            key={tab.id}
            type="button"
            role="tab"
            id={`${uid}-tab-${tab.id}`}
            aria-selected={activeTab === tab.id}
            onClick={() => setActiveTab(tab.id)}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* TAB 1: Natural-Language Console */}
      <div
        role="tabpanel"
        aria-labelledby={`${uid}-tab-console`}
        hidden={activeTab !== "console"}
      >
        <div className="space-y-3 pt-1">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex flex-wrap items-center gap-2 text-xs">
              <label className="flex items-center gap-1.5 text-muted-foreground">
                Voice
                <select
                  className="rounded-md border border-border bg-card px-2 py-1 text-foreground"
                  value={voice}
                  onChange={(e) => setVoice(e.target.value)}
                >
                  <option value="">Auto (Natural)</option>
                  <option value="banksman">Banksman</option>
                  <option value="street_poet">Street Poet</option>
                  <option value="poet">The Poet</option>
                  <option value="gangster">Gangster</option>
                </select>
              </label>
              <label className="flex items-center gap-1.5 text-muted-foreground">
                Dialect
                <select
                  className="rounded-md border border-border bg-card px-2 py-1 text-foreground"
                  value={dialect}
                  onChange={(e) => setDialect(e.target.value)}
                >
                  <option value="">Auto</option>
                  <option value="standard_plain">Standard Plain</option>
                  <option value="ulster_belfast">Ulster / Belfast</option>
                  <option value="dublin_irish">Dublin Irish</option>
                  <option value="scottish_ulster_scots">Scottish</option>
                  <option value="london_mle_cockney">London MLE</option>
                </select>
              </label>
              <Button
                type="button"
                size="sm"
                variant={autoSpeak ? "default" : "outline"}
                aria-pressed={autoSpeak}
                onClick={() => setAutoSpeak((prev) => !prev)}
              >
                <Volume2 className="mr-1.5 h-3.5 w-3.5" /> {autoSpeak ? "Auto-Speak ON" : "Auto-Speak"}
              </Button>
              <Button size="sm" variant="outline" onClick={() => void handleReset()}>
                <RotateCcw className="mr-1.5 h-3.5 w-3.5" /> Reset
              </Button>
              <Badge variant="outline" className="gap-1.5 py-1 text-xs">
                <BookOpen className="h-3.5 w-3.5 text-primary" />
                Obsidian: {obsidianStatus?.note_count ?? "—"} notes
              </Badge>
              <Button
                type="button"
                size="sm"
                variant="outline"
                disabled={obsidianSyncing}
                onClick={() => void handleObsidianSync()}
              >
                <RefreshCcw className={`mr-1.5 h-3.5 w-3.5 ${obsidianSyncing ? "animate-spin" : ""}`} />
                {obsidianSyncing ? "Syncing..." : "Sync Vault"}
              </Button>
            </div>
            <Card className="border-primary/25 bg-card/60">
              <CardContent className="flex flex-wrap items-center justify-between gap-3 py-2.5 px-3.5 text-xs">
                <div className="min-w-0 flex-1 space-y-0.5">
                  <div className="flex items-center gap-2 font-medium text-foreground">
                    <Sparkles className="h-3.5 w-3.5 text-primary shrink-0" />
                    <span>Autonomous Goal &amp; Initiative</span>
                    {initiative?.executed && (
                      <Badge variant="default" className="h-4 px-1.5 text-[10px]">
                        executed: {initiative.action}
                      </Badge>
                    )}
                  </div>
                  <p className="text-muted-foreground">
                    {initiative?.statement ||
                      "Ask Aureon what it wants to do next toward its live goals, or let it execute autonomously and log to Obsidian."}
                  </p>
                </div>
                <div className="flex shrink-0 gap-2">
                  <Button
                    type="button"
                    size="sm"
                    variant="outline"
                    disabled={initiativeBusy}
                    onClick={() => void handleInitiative(false)}
                  >
                    What Next?
                  </Button>
                  <Button
                    type="button"
                    size="sm"
                    disabled={initiativeBusy}
                    onClick={() => void handleInitiative(true)}
                  >
                    <Play className="mr-1.5 h-3.5 w-3.5" />
                    {initiativeBusy ? "Running..." : "Run Autonomously"}
                  </Button>
                </div>
              </CardContent>
            </Card>
            <section aria-labelledby={entityHeadingId}>
              <Card className="border-emerald-500/30 bg-card/70">
                <CardContent className="space-y-2.5 py-3 px-3.5 text-xs">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex flex-wrap items-center gap-2 min-w-0">
                      <Cpu className="h-3.5 w-3.5 text-emerald-400 shrink-0" aria-hidden="true" />
                      <h2 id={entityHeadingId} className="font-semibold text-foreground text-xs">
                        Autonomous Living Entity Loop
                      </h2>
                      <Badge
                        variant={entityLoop?.running && !entityLoop?.paused ? "default" : "secondary"}
                        className="h-4 px-1.5 text-[10px]"
                      >
                        {entityLoop?.running && !entityLoop?.paused
                          ? `LIVE · Cycle #${entityLoop?.cycle_count ?? 0}`
                          : "PAUSED"}
                      </Badge>
                      <Badge variant="outline" className="h-4 px-1.5 text-[10px] border-emerald-500/40 text-emerald-300">
                        100% In-House 7B
                      </Badge>
                      <span className="text-[11px] text-muted-foreground">
                        Skills: <strong className="text-foreground">{entityLoop?.skills_authored ?? 0}</strong> ·
                        Tools: <strong className="text-foreground">{entityLoop?.tools_run_total ?? 0}</strong> ·
                        Evo: <strong className="text-foreground">{entityLoop?.last_evolution_status || "ready"}</strong>
                      </span>
                    </div>
                    <div className="flex flex-wrap shrink-0 gap-1.5">
                      <Button
                        type="button"
                        size="sm"
                        disabled={entityBusy || Boolean(entityLoop?.busy)}
                        onClick={() => void handleEntityLoopAction("run_now")}
                      >
                        <Play className="mr-1 h-3 w-3" aria-hidden="true" />
                        Run Cycle Now
                      </Button>
                      <Button
                        type="button"
                        size="sm"
                        variant="outline"
                        disabled={entityBusy}
                        onClick={() =>
                          void handleEntityLoopAction(
                            entityLoop?.running && !entityLoop?.paused ? "pause" : "start",
                          )
                        }
                      >
                        <Pause className="mr-1 h-3 w-3" aria-hidden="true" />
                        {entityLoop?.running && !entityLoop?.paused ? "Pause" : "Resume"}
                      </Button>
                      <Button
                        type="button"
                        size="sm"
                        variant={entityLoop?.speak_autonomously ? "default" : "outline"}
                        aria-pressed={Boolean(entityLoop?.speak_autonomously)}
                        disabled={entityBusy}
                        onClick={() =>
                          void handleEntityLoopAction("config", {
                            speak_autonomously: !entityLoop?.speak_autonomously,
                          })
                        }
                      >
                        <Volume2 className="mr-1 h-3 w-3" aria-hidden="true" />
                        Auto-Speak Thoughts
                      </Button>
                    </div>
                  </div>
                  <p aria-live="polite" className="text-muted-foreground">
                    {entityLoop?.last_receipt?.self_talk ||
                      "Aureon's continuous autonomous loop wakes on aureon-7b-v65k to self-question, author validated Python skills, evolve, and write Obsidian receipts."}
                  </p>
                  {(entityLoop?.recent_cycles || []).length > 0 && (
                    <ul className="max-h-40 overflow-y-auto space-y-1.5 pr-1 border-t border-border/50 pt-2">
                      {(entityLoop?.recent_cycles || []).slice(0, 5).map((cyc) => (
                        <li
                          key={cyc.cycle_id || String(cyc.cycle_number)}
                          className="rounded-md border border-border/50 bg-background/50 px-2.5 py-1.5 text-[11px]"
                        >
                          <div className="flex flex-wrap items-center justify-between gap-2">
                            <span className="flex flex-wrap items-center gap-1.5">
                              <strong className="text-foreground">#{cyc.cycle_number}</strong>
                              <Badge variant="outline" className="h-4 px-1.5 text-[10px]">
                                {cyc.mode}
                              </Badge>
                              <Badge
                                variant={cyc.ok ? "default" : "destructive"}
                                className="h-4 px-1.5 text-[10px]"
                              >
                                {cyc.status}
                              </Badge>
                              {cyc.skill_name && (
                                <span className="text-emerald-400">skill: {cyc.skill_name}</span>
                              )}
                            </span>
                            <span className="text-muted-foreground tabular-nums">
                              {cyc.timestamp_utc ? cyc.timestamp_utc.slice(11, 19) + "Z" : ""}
                              {typeof cyc.elapsed_ms === "number" ? ` · ${cyc.elapsed_ms}ms` : ""}
                            </span>
                          </div>
                          <p className="mt-0.5 text-muted-foreground line-clamp-2">{cyc.self_talk}</p>
                        </li>
                      ))}
                    </ul>
                  )}
                </CardContent>
              </Card>
            </section>
            <div className="flex flex-wrap gap-1.5">
              {QUICK_SCENARIOS.map((sc) => (
                <Button
                  key={sc.label}
                  size="sm"
                  variant="outline"
                  className="h-7 px-2.5 text-xs"
                  disabled={busy}
                  onClick={() => void runPrompt(sc.prompt)}
                >
                  {sc.label}
                </Button>
              ))}
            </div>
          </div>

          <div className="grid gap-4 lg:grid-cols-[minmax(0,1.75fr)_minmax(310px,1fr)]">
            {/* Chat Column */}
            <Card className="flex min-h-[540px] flex-col">
              <CardHeader className="border-b border-border/60 py-3">
                <CardTitle className="flex items-center justify-between text-sm">
                  <span className="flex items-center gap-2">
                    <Brain className="h-4 w-4 text-primary" /> Autonomous Task Thread
                  </span>
                  <span className="text-xs font-normal text-muted-foreground">
                    Click any reply to inspect its execution plan
                  </span>
                </CardTitle>
              </CardHeader>
              <div ref={chatScrollRef} className="flex-1 space-y-3 overflow-y-auto p-4 max-h-[520px]">
                {turns.map((turn) => {
                  const r = turn.receipt;
                  const isSelected = turn.id === selectedTurnId;
                  return (
                    <div
                      key={turn.id}
                      className={turn.role === "user" ? "flex justify-end" : "flex justify-start"}
                    >
                      <div
                        onClick={() => r && setSelectedTurnId(turn.id)}
                        className={
                          turn.role === "user"
                            ? "max-w-[82%] rounded-xl border border-primary/40 bg-primary/15 px-3.5 py-2.5 text-sm whitespace-pre-wrap"
                            : `max-w-[95%] rounded-xl border px-3.5 py-2.5 text-sm whitespace-pre-wrap ${
                                isSelected ? "border-primary bg-card" : "border-border/70 bg-card/60"
                              } ${r ? "cursor-pointer" : ""}`
                        }
                      >
                        <div>{turn.text}</div>
                        {r && (
                          <div className="mt-2.5 space-y-2 border-t border-border/50 pt-2">
                            <div className="flex flex-wrap items-center gap-1.5">
                              {r.authority_guard?.blocked ? (
                                <Badge variant="outline" className="gap-1 border-amber-500/40 text-amber-400">
                                  <ShieldAlert className="h-3 w-3" /> authority guard held
                                </Badge>
                              ) : (
                                <Badge variant="outline" className="gap-1 border-emerald-500/40 text-emerald-400">
                                  <ShieldCheck className="h-3 w-3" /> 100% in-house
                                </Badge>
                              )}
                              {r.swarm_council?.lead && (
                                <Badge variant="outline" className="text-sky-400">
                                  swarm: {r.swarm_council.lead}
                                </Badge>
                              )}
                              {r.skill_authored?.ok && (
                                <Badge variant="outline" className="text-emerald-400">
                                  skill: {r.skill_authored.skill_name}
                                </Badge>
                              )}
                              {(r.mutations_executed || []).map((m, mi) => (
                                <Badge key={mi} variant="outline" className="border-emerald-500/40 text-emerald-400 font-mono text-[10px]">
                                  mut: {String(m.type || "live")}
                                </Badge>
                              ))}
                              {(r.tools_executed || []).slice(0, 6).map((t) => (
                                <Badge key={t} variant="secondary" className="font-mono text-[10px]">
                                  {t}
                                </Badge>
                              ))}
                              <span className="text-[11px] text-muted-foreground">
                                {r.total_elapsed_ms ?? 0}ms (7B: {r.aureon_7b?.elapsed_ms ?? 0}ms)
                              </span>
                              <Button
                                type="button"
                                size="sm"
                                variant="ghost"
                                className="h-6 px-2 text-[11px]"
                                disabled={speakBusy}
                                onClick={(ev) => {
                                  ev.stopPropagation();
                                  void handleVoiceSpeak(turn.text, false);
                                }}
                              >
                                <Volume2 className="mr-1 h-3 w-3" /> Speak Neural
                              </Button>
                            </div>
                            {r.skill_authored?.code && (
                              <details className="text-xs">
                                <summary className="cursor-pointer font-medium text-emerald-400">
                                  Self-Coded Skill: {r.skill_authored.skill_name} (AST-validated &amp; persisted)
                                </summary>
                                <pre className="mt-1.5 overflow-x-auto rounded-md bg-muted/60 p-2.5 text-[11px]">
                                  {r.skill_authored.code}
                                </pre>
                              </details>
                            )}
                            {(r.mutations_executed?.length ?? 0) > 0 && (
                              <details className="text-xs">
                                <summary className="cursor-pointer font-medium text-emerald-400">
                                  Live Organism Mutations Executed ({r.mutations_executed?.length})
                                </summary>
                                <pre className="mt-1.5 overflow-x-auto rounded-md bg-muted/60 p-2.5 text-[11px]">
                                  {JSON.stringify(r.mutations_executed, null, 2)}
                                </pre>
                              </details>
                            )}
                            {r.aureon_7b && (
                              <details className="text-xs">
                                <summary className="cursor-pointer font-medium text-muted-foreground">
                                  Local aureon-7b-v65k (:11435) Neural Trace ({r.aureon_7b.elapsed_ms ?? 0}ms)
                                </summary>
                                <pre className="mt-1.5 overflow-x-auto rounded-md bg-muted/60 p-2.5 text-[11px]">
                                  {r.aureon_7b.text || r.aureon_7b.error || "(no raw tokens)"}
                                </pre>
                              </details>
                            )}
                          </div>
                        )}
                      </div>
                    </div>
                  );
                })}
                {busy && (
                  <p className="animate-pulse text-xs text-muted-foreground">
                    Aureon-OS is dispatching tools, APIs, Swarm Council, and local aureon-7b-v65k…
                  </p>
                )}
              </div>
              {activeAudioUrl && (
                <div className="flex items-center gap-2 border-t border-border/60 bg-muted/20 px-3 py-1.5">
                  <Volume2 className="h-3.5 w-3.5 text-primary shrink-0" />
                  <audio
                    src={activeAudioUrl}
                    controls
                    autoPlay
                    className="h-8 w-full"
                    aria-label="Latest Aureon neural voice reply"
                  />
                </div>
              )}
              <form
                className="flex gap-2 border-t border-border/60 p-3"
                onSubmit={(e) => {
                  e.preventDefault();
                  void runPrompt(prompt);
                }}
              >
                <Textarea
                  value={prompt}
                  onChange={(e) => setPrompt(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === "Enter" && !e.shiftKey) {
                      e.preventDefault();
                      void runPrompt(prompt);
                    }
                  }}
                  placeholder="Give Aureon any natural-language task (Enter to execute, Shift+Enter for newline)..."
                  className="min-h-[46px] resize-none"
                  rows={2}
                />
                <Button
                  type="button"
                  variant={micListening ? "default" : "outline"}
                  disabled={busy || micListening}
                  onClick={() => void handleListenOnce()}
                  aria-label="Listen with local microphone"
                  title="Listen once via local Faster-Whisper + Silero VAD"
                >
                  {micListening ? <MicOff className="mr-1.5 h-4 w-4 animate-pulse" /> : <Mic className="mr-1.5 h-4 w-4" />}
                  {micListening ? "Listening..." : "Mic"}
                </Button>
                <Button type="submit" disabled={busy || !prompt.trim()} aria-label="Execute natural-language task">
                  <Send className="mr-1.5 h-4 w-4" /> Run
                </Button>
              </form>
            </Card>

            {/* Live Execution Inspector */}
            <Card className="flex flex-col">
              <CardHeader className="border-b border-border/60 py-3">
                <CardTitle className="flex items-center justify-between text-sm">
                  <span className="flex items-center gap-2">
                    <Activity className="h-4 w-4 text-primary" /> Execution Plan &amp; Swarm Trace
                  </span>
                  {inspectedReceipt && (
                    <Badge variant="outline">{inspectedReceipt.total_elapsed_ms ?? 0}ms</Badge>
                  )}
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-3 overflow-y-auto p-4 text-xs max-h-[560px]">
                {!inspectedReceipt ? (
                  <p className="text-muted-foreground">
                    Run any prompt to inspect intent normalization, Fleadh Swarm Council cluster Γ scores,
                    step-by-step tool latencies, and grounded citations.
                  </p>
                ) : (
                  <>
                    {(inspectedReceipt.typo_fixes?.length ?? 0) > 0 && (
                      <div className="rounded-lg border border-border/70 bg-muted/30 p-2.5">
                        <p className="font-semibold text-primary">Typo Normalization</p>
                        <p className="mt-1 font-mono text-[11px]">{inspectedReceipt.typo_fixes?.join(", ")}</p>
                      </div>
                    )}

                    <div className="rounded-lg border border-border/70 bg-muted/30 p-2.5">
                      <p className="font-semibold text-primary">Fleadh Swarm Council</p>
                      {inspectedReceipt.swarm_council ? (
                        <div className="mt-1.5 space-y-1.5">
                          <div className="flex items-center justify-between">
                            <span>Lead Family:</span>
                            <Badge className="font-mono text-[10px]">{inspectedReceipt.swarm_council.lead}</Badge>
                          </div>
                          {Object.entries(inspectedReceipt.swarm_council.clusters || {}).map(([fam, gamma]) => (
                            <div key={fam} className="space-y-0.5">
                              <div className="flex justify-between font-mono text-[11px]">
                                <span>{fam}</span>
                                <span>Γ = {gamma != null ? Number(gamma).toFixed(3) : "—"}</span>
                              </div>
                              <div className="h-1.5 w-full rounded bg-muted">
                                <div
                                  className="h-1.5 rounded bg-primary"
                                  style={{ width: `${Math.min(100, Math.max(8, Number(gamma || 0) * 100))}%` }}
                                />
                              </div>
                            </div>
                          ))}
                        </div>
                      ) : (
                        <p className="mt-1 text-muted-foreground">
                          Single-family direct route ({(inspectedReceipt.capability_families || ["general"]).join(", ")})
                        </p>
                      )}
                    </div>

                    <div className="space-y-1.5">
                      <p className="font-semibold uppercase tracking-wider text-muted-foreground">
                        Task Plan Steps ({inspectedReceipt.task_plan?.steps?.length ?? 0})
                      </p>
                      {(inspectedReceipt.task_plan?.steps || []).map((st) => (
                        <div key={st.step} className="rounded-lg border border-border/60 bg-background/50 p-2">
                          <div className="flex items-center justify-between">
                            <span className="font-mono font-semibold text-foreground">
                              #{st.step} {st.stage}
                            </span>
                            <span className="font-mono text-[11px] text-muted-foreground">{st.elapsed_ms}ms</span>
                          </div>
                          <p className="mt-0.5 text-[11px] text-muted-foreground break-words">{st.detail}</p>
                        </div>
                      ))}
                    </div>

                    {(inspectedReceipt.mutations_executed?.length ?? 0) > 0 && (
                      <div className="space-y-1.5">
                        <p className="font-semibold uppercase tracking-wider text-emerald-400">
                          Live Mutations Verified ({inspectedReceipt.mutations_executed?.length})
                        </p>
                        <pre className="max-h-48 overflow-auto rounded-lg border border-emerald-500/30 bg-muted/40 p-2 text-[10px]">
                          {JSON.stringify(inspectedReceipt.mutations_executed, null, 2)}
                        </pre>
                      </div>
                    )}

                    <div className="space-y-1.5">
                      <p className="font-semibold uppercase tracking-wider text-muted-foreground">
                        Grounded Sources ({inspectedReceipt.sources_cited?.length ?? 0})
                      </p>
                      <div className="flex flex-wrap gap-1">
                        {(inspectedReceipt.sources_cited || []).map((src) => (
                          <Badge key={src} variant="outline" className="max-w-full truncate font-mono text-[10px]">
                            {src}
                          </Badge>
                        ))}
                      </div>
                    </div>
                  </>
                )}
              </CardContent>
            </Card>
          </div>
        </div>
      </div>

      {/* TAB 2: Live Voice, Story Studio & Continuous Organism Monitor */}
      <div
        role="tabpanel"
        aria-labelledby={`${uid}-tab-monitor`}
        hidden={activeTab !== "monitor"}
      >
        <div className="space-y-4 pt-1">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div role="toolbar" aria-label="Neural voice and live monitor controls" className="flex flex-wrap items-center gap-2">
              <div role="group" aria-label="Microphone and speech toggles" className="flex flex-wrap gap-2">
                <Button
                  type="button"
                  size="sm"
                  variant={monitor?.mic?.running ? "default" : "outline"}
                  aria-pressed={Boolean(monitor?.mic?.running)}
                  onClick={() => void handleMicAction(monitor?.mic?.running ? "stop" : "start")}
                >
                  {monitor?.mic?.running ? <MicOff className="mr-1.5 h-3.5 w-3.5" /> : <Mic className="mr-1.5 h-3.5 w-3.5" />}
                  {monitor?.mic?.running ? "Stop Live Mic" : "Start Live Mic"}
                </Button>
                <Button type="button" size="sm" variant="outline" onClick={() => void handleMicAction("listen_once")}>
                  Listen Once
                </Button>
                <Button
                  type="button"
                  size="sm"
                  variant={monitor?.mic?.auto_speak ? "default" : "outline"}
                  aria-pressed={Boolean(monitor?.mic?.auto_speak)}
                  onClick={() => void handleMicAction("toggle_auto_speak")}
                >
                  <Volume2 className="mr-1.5 h-3.5 w-3.5" /> Auto-Speak Replies
                </Button>
                <Button
                  type="button"
                  size="sm"
                  variant={monitor?.desktop?.armed && !monitor?.desktop?.dry_run ? "default" : "outline"}
                  aria-pressed={Boolean(monitor?.desktop?.armed && !monitor?.desktop?.dry_run)}
                  onClick={() =>
                    void handleMicAction(
                      monitor?.desktop?.armed && !monitor?.desktop?.dry_run ? "disarm_desktop" : "arm_desktop_live",
                    )
                  }
                >
                  {monitor?.desktop?.armed && !monitor?.desktop?.dry_run ? "Disarm Desktop" : "Arm Desktop Live"}
                </Button>
              </div>
              <Button type="button" size="sm" variant="ghost" onClick={() => void loadMonitor()}>
                <RefreshCcw className="mr-1 h-3.5 w-3.5" /> Refresh
              </Button>
            </div>
            <p role="status" className="text-xs text-primary">
              {monitorStatusMsg || "Live 3.5s telemetry & voice monitor active"}
            </p>
          </div>

          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-6">
            <Card>
              <CardContent className="p-3">
                <p className="text-[11px] uppercase text-muted-foreground">Kokoro-82M Neural</p>
                <p className="mt-1 text-base font-bold text-emerald-400">
                  {monitor?.neural_audio?.kokoro?.ready ? "24 kHz READY" : "OFF"}
                </p>
                <p className="text-[11px] text-muted-foreground">
                  {monitor?.neural_audio?.kokoro?.voice_count ?? 54} voices · Apache-2.0
                </p>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-3">
                <p className="text-[11px] uppercase text-muted-foreground">Piper Regional VITS</p>
                <p className="mt-1 text-base font-bold text-emerald-400">
                  {monitor?.neural_audio?.piper?.voices?.length ?? 0} Voices
                </p>
                <p className="text-[11px] text-muted-foreground">Irish · Scottish · Northern · UK · US</p>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-3">
                <p className="text-[11px] uppercase text-muted-foreground">Faster-Whisper + VAD</p>
                <p className="mt-1 text-base font-bold text-emerald-400">
                  {monitor?.neural_audio?.whisper?.ready ? "LOCAL READY" : "OFF"}
                </p>
                <p className="text-[11px] text-muted-foreground">100% offline 16 kHz STT</p>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-3">
                <p className="text-[11px] uppercase text-muted-foreground">HNC Live Kernel</p>
                <p className="mt-1 text-base font-bold">Step {hnc?.step ?? "—"}</p>
                <p className="text-[11px] text-muted-foreground">
                  Λ={hnc?.lambda_t != null ? Number(hnc.lambda_t).toFixed(2) : "—"} · Γ=
                  {hnc?.coherence_gamma != null ? Number(hnc.coherence_gamma).toFixed(3) : "—"}
                </p>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-3">
                <p className="text-[11px] uppercase text-muted-foreground">Authored Manuscripts</p>
                <p className="mt-1 text-base font-bold">{monitor?.authored_stories?.length ?? 0}</p>
                <p className="text-[11px] text-muted-foreground">5-Gate Prosody Graded</p>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-3">
                <p className="text-[11px] uppercase text-muted-foreground">Desktop Control</p>
                <p className="mt-1 text-base font-bold">
                  {monitor?.desktop?.armed
                    ? monitor.desktop.dry_run
                      ? "DRY-RUN"
                      : "LIVE ARMED"
                    : "DISARMED"}
                </p>
                <p className="text-[11px] text-muted-foreground">FAILSAFE active</p>
              </CardContent>
            </Card>
          </div>

          <div className="grid gap-4 lg:grid-cols-2">
            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="flex items-center gap-2 text-sm">
                  <BookOpen className="h-4 w-4 text-primary" /> Neural Voice &amp; Story/Book Studio
                </CardTitle>
                <CardDescription>
                  Speak in Kokoro-82M / Piper VITS (or full 12-stage Thought-to-Voice pipeline) and author stories,
                  book chapters, or screenplays graded on real CMUdict acoustics.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="space-y-1.5">
                  <label htmlFor={`${uid}-speak-input`} className="text-xs font-medium text-muted-foreground">
                    Neural Speech Synthesizer
                  </label>
                  <div className="flex flex-wrap gap-2">
                    <Input
                      id={`${uid}-speak-input`}
                      className="flex-1 min-w-[200px]"
                      value={speakInput}
                      onChange={(e) => setSpeakInput(e.target.value)}
                      placeholder="Type a line for Aureon to speak aloud in neural audio..."
                    />
                    <Button
                      type="button"
                      size="sm"
                      disabled={speakBusy}
                      onClick={() =>
                        void handleVoiceSpeak(
                          speakInput || "Aureon open-source neural voice is online and crystal clear.",
                          false,
                        )
                      }
                    >
                      <Volume2 className="mr-1 h-3.5 w-3.5" /> Speak Aloud
                    </Button>
                    <Button
                      type="button"
                      size="sm"
                      variant="outline"
                      disabled={speakBusy}
                      onClick={() =>
                        void handleVoiceSpeak(
                          speakInput || "Check the live board and weigh the steel load in ink.",
                          true,
                        )
                      }
                    >
                      12-Stage Pipeline
                    </Button>
                  </div>
                </div>

                {activeAudioUrl && (
                  <audio
                    controls
                    preload="none"
                    src={activeAudioUrl}
                    aria-label="Synthesized Aureon neural voice playback"
                    className="w-full"
                  />
                )}

                <div className="space-y-1.5 border-t border-border/60 pt-3">
                  <label htmlFor={`${uid}-story-input`} className="text-xs font-medium text-muted-foreground">
                    Story, Book Chapter &amp; Screenplay Authoring (Aureon7BNarrativeWriter)
                  </label>
                  <div className="flex flex-wrap gap-2">
                    <Input
                      id={`${uid}-story-input`}
                      className="flex-1 min-w-[200px]"
                      value={storyPrompt}
                      onChange={(e) => setStoryPrompt(e.target.value)}
                      placeholder="e.g. Write a book chapter about the Belfast crane yard and the harmonic lighthouse..."
                    />
                    <Button type="button" size="sm" disabled={storyBusy} onClick={() => void handleAuthorStory()}>
                      <Sparkles className="mr-1 h-3.5 w-3.5" /> {storyBusy ? "Authoring…" : "Author & Narrate"}
                    </Button>
                  </div>
                </div>

                {latestStory && (
                  <div className="rounded-lg border border-border/70 bg-muted/30 p-3 text-xs space-y-1.5">
                    <p className="font-semibold text-primary">{String(latestStory.title || "Authored Manuscript")}</p>
                    <p className="whitespace-pre-wrap text-foreground/90 max-h-48 overflow-y-auto">
                      {String(latestStory.prose || "")}
                    </p>
                    <p className="font-mono text-[11px] text-muted-foreground">
                      Saved: {String(latestStory.saved_path || "")} · Words: {String(latestStory.word_count || 0)}
                    </p>
                  </div>
                )}

                {(monitor?.authored_stories?.length ?? 0) > 0 && (
                  <div className="space-y-1.5">
                    <p className="text-[11px] font-semibold uppercase text-muted-foreground">
                      Recent Saved Manuscripts ({monitor?.authored_stories?.length})
                    </p>
                    <div className="space-y-1 max-h-36 overflow-y-auto">
                      {(monitor?.authored_stories || []).slice(0, 5).map((st) => (
                        <div key={st.name} className="flex items-center justify-between gap-2 rounded border border-border/60 px-2.5 py-1.5 text-xs">
                          <span className="truncate font-medium">{st.title}</span>
                          <span className="shrink-0 font-mono text-[10px] text-muted-foreground">{st.words}w</span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="flex items-center gap-2 text-sm">
                  <Activity className="h-4 w-4 text-primary" /> Live Voice Transcripts &amp; Mutation Watch
                </CardTitle>
                <CardDescription>
                  Continuous live feed from microphone sessions, neural speech synthesis, and autonomous organism mutations.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-3 text-xs max-h-[520px] overflow-y-auto">
                <div className="space-y-1.5">
                  <p className="font-semibold uppercase tracking-wider text-primary">
                    Live Voice Activity ({monitor?.recent_voice_turns?.length ?? 0})
                  </p>
                  {(monitor?.recent_voice_turns || []).length === 0 ? (
                    <p className="text-muted-foreground">No voice turns logged yet. Click Speak Aloud or start `--mic`.</p>
                  ) : (
                    (monitor?.recent_voice_turns || []).slice(0, 8).map((v, idx) => (
                      <div key={idx} className="rounded-lg border border-border/60 bg-background/50 p-2">
                        <div className="flex items-center justify-between gap-2">
                          <Badge variant="outline" className="font-mono text-[10px]">
                            {v.tts_backend || "neural"} · {v.route || "voice"}
                          </Badge>
                          <span className="font-mono text-[10px] text-muted-foreground">{v.source || ""}</span>
                        </div>
                        <p className="mt-1 font-medium text-foreground">Heard: {v.heard}</p>
                        <p className="mt-0.5 text-muted-foreground">{(v.spoken || v.reply || "").slice(0, 220)}</p>
                      </div>
                    ))
                  )}
                </div>

                <div className="space-y-1.5 border-t border-border/60 pt-2">
                  <p className="font-semibold uppercase tracking-wider text-emerald-400">
                    Live Autonomy Mutations ({monitor?.recent_mutations?.length ?? 0})
                  </p>
                  {(monitor?.recent_mutations || []).slice(0, 8).map((m, idx) => (
                    <div key={idx} className="rounded-lg border border-emerald-500/25 bg-background/50 p-2 font-mono text-[11px]">
                      <span className="font-semibold text-emerald-400">{String(m.event || m.type || "mutation")}</span>
                      <div className="mt-0.5 truncate text-muted-foreground">{JSON.stringify(m)}</div>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          </div>
        </div>
      </div>

      {/* TAB 3: Scenario Benchmarks */}
      <div
        role="tabpanel"
        aria-labelledby={`${uid}-tab-benchmarks`}
        hidden={activeTab !== "benchmarks"}
      >
        <div className="space-y-4 pt-1">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-lg font-semibold">18-Scenario Live Benchmark (12 Cognition + 6 Live Organism Mutations)</h2>
              <p className="text-xs text-muted-foreground">
                {benchmark?.generated_utc
                  ? `Last verified ${benchmark.generated_utc} · autonomy=${bSum?.autonomy_mode || "full"} · mutations=${bSum?.total_live_mutations_verified ?? 0} · wall ${bSum?.suite_wall_ms ?? 0}ms`
                  : "Run all 18 live scenarios across cognition, keyed APIs, Wikipedia, Swarm Council, Connectome weave/pulse, ThoughtBus/Mycelium, repo write/patch, Contract Stack, and safe shell."}
              </p>
            </div>
            <div className="flex gap-2">
              <Button size="sm" variant="outline" onClick={() => void loadBenchmark()}>
                <RefreshCcw className="mr-1.5 h-3.5 w-3.5" /> Refresh
              </Button>
              <Button size="sm" disabled={benchRunning} onClick={() => void runAllBenchmarks()}>
                <Play className="mr-1.5 h-3.5 w-3.5" />
                {benchRunning ? "Running 18 Scenarios…" : "Run All 18 Live Benchmarks"}
              </Button>
            </div>
          </div>

          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-6">
            <Card>
              <CardContent className="p-3">
                <p className="text-[11px] uppercase text-muted-foreground">Pass Rate</p>
                <p className="mt-1 text-xl font-bold text-emerald-400">
                  {bSum?.passed_scenarios ?? 0}/{bSum?.total_scenarios ?? 18} ({bSum?.pass_rate_pct ?? 0}%)
                </p>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-3">
                <p className="text-[11px] uppercase text-muted-foreground">Live Mutations</p>
                <p className="mt-1 text-xl font-bold text-emerald-400">{bSum?.total_live_mutations_verified ?? 0}</p>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-3">
                <p className="text-[11px] uppercase text-muted-foreground">Avg / P95 Latency</p>
                <p className="mt-1 text-xl font-bold">
                  {bSum?.avg_total_latency_ms ?? 0}/{bSum?.p95_total_latency_ms ?? 0} ms
                </p>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-3">
                <p className="text-[11px] uppercase text-muted-foreground">Connectome Woven</p>
                <p className="mt-1 text-xl font-bold">
                  {bSum?.connectome_woven ?? conn?.woven ?? 0}/{bSum?.connectome_nodes ?? conn?.nodes ?? 0}
                </p>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-3">
                <p className="text-[11px] uppercase text-muted-foreground">Tools / Skills</p>
                <p className="mt-1 text-xl font-bold">
                  {bSum?.unique_tools_exercised_count ?? 0} / {bSum?.skill_library_total ?? 0}
                </p>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-3">
                <p className="text-[11px] uppercase text-muted-foreground">External LLMs / Slop</p>
                <p className="mt-1 text-xl font-bold text-emerald-400">
                  {bSum?.borrowed_model_fallbacks ?? 0} / {bSum?.total_slop_violations ?? 0}
                </p>
              </CardContent>
            </Card>
          </div>

          <div
            tabIndex={0}
            role="region"
            aria-labelledby={`${uid}-bench-caption`}
            className="harness-table-wrapper"
          >
            <table>
              <caption id={`${uid}-bench-caption`}>
                Aureon-OS + aureon-7b-v65k Autonomous Agent Harness Scenario Scorecard
              </caption>
              <thead>
                <tr>
                  <th>Scenario</th>
                  <th>Category</th>
                  <th>Tools, Swarm &amp; Skill Proof</th>
                  <th>Latency</th>
                  <th>Verdict</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {(benchmark?.scenarios || []).map((row) => (
                  <tr key={row.id}>
                    <th scope="row">
                      <div className="font-mono text-xs text-primary">{row.id}</div>
                      <div className="mt-0.5 text-[11px] font-normal text-muted-foreground">{row.title}</div>
                    </th>
                    <td>{row.category}</td>
                    <td>
                      <div className="flex flex-wrap gap-1">
                        {(row.tools_executed || []).slice(0, 5).map((t) => (
                          <Badge key={t} variant="secondary" className="font-mono text-[10px]">
                            {t}
                          </Badge>
                        ))}
                        {row.swarm_lead && (
                          <Badge variant="outline" className="text-sky-400 text-[10px]">
                            swarm:{row.swarm_lead}
                          </Badge>
                        )}
                        {row.skill_authored_name && (
                          <Badge variant="outline" className="text-emerald-400 text-[10px]">
                            skill:{row.skill_authored_name}
                          </Badge>
                        )}
                        {(row.mutations_executed || []).map((m, mi) => (
                          <Badge key={mi} variant="outline" className="border-emerald-500/40 text-emerald-400 text-[10px]">
                            mut:{String(m.type || "live")}
                          </Badge>
                        ))}
                        {row.authority_blocked && (
                          <Badge variant="outline" className="text-amber-400 text-[10px]">
                            guard:held
                          </Badge>
                        )}
                      </div>
                    </td>
                    <td className="whitespace-nowrap font-mono text-xs">
                      {row.total_latency_ms}ms
                      <div className="text-[10px] text-muted-foreground">7B: {row.aureon_7b_latency_ms}ms</div>
                    </td>
                    <td>
                      {row.passed ? (
                        <Badge variant="outline" className="gap-1 border-emerald-500/40 text-emerald-400">
                          <CheckCircle2 className="h-3 w-3" /> PASS
                        </Badge>
                      ) : (
                        <Badge variant="outline" className="gap-1 border-destructive/40 text-destructive">
                          <XCircle className="h-3 w-3" /> FAIL
                        </Badge>
                      )}
                    </td>
                    <td className="whitespace-nowrap">
                      <div className="flex gap-1.5">
                        <Button
                          size="sm"
                          variant="outline"
                          className="h-7 px-2 text-xs"
                          onClick={() =>
                            openModal(`${row.id} — ${row.title}`, row.reply, {
                              subtitle: `Prompt: ${row.prompt}`,
                              code: JSON.stringify(row, null, 2),
                            })
                          }
                        >
                          Inspect
                        </Button>
                        <Button
                          size="sm"
                          variant="secondary"
                          className="h-7 px-2 text-xs"
                          onClick={() => void runPrompt(row.prompt)}
                        >
                          Replay
                        </Button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      {/* TAB 3: Skill Library & CodeArchitect Forge */}
      <div
        role="tabpanel"
        aria-labelledby={`${uid}-tab-skills`}
        hidden={activeTab !== "skills"}
      >
        <div className="space-y-4 pt-1">
          <Card>
            <CardHeader className="pb-2">
              <CardTitle className="flex items-center gap-2 text-base">
                <Code2 className="h-4 w-4 text-primary" /> Forge New Skill with CodeArchitect
              </CardTitle>
              <CardDescription>
                Describe any calculation or telemetry probe in natural language. Aureon synthesizes Python code,
                AST-validates it via SkillValidator + code_validate, saves it to SkillLibrary, and runs it in SAFE_BUILTINS.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-3">
              <form
                className="flex flex-wrap gap-2"
                onSubmit={(e) => {
                  e.preventDefault();
                  void handleForgeSkill();
                }}
              >
                <Input
                  className="flex-1 min-w-[260px]"
                  value={forgeGoal}
                  onChange={(e) => setForgeGoal(e.target.value)}
                  placeholder="e.g. Create a skill to compute the live solar-Schumann-HNC harmonic coupling score..."
                />
                <Button type="submit" disabled={forging || !forgeGoal.trim()}>
                  <Sparkles className="mr-1.5 h-4 w-4" />
                  {forging ? "Forging…" : "Forge, Validate & Run"}
                </Button>
              </form>
              {forgeReceipt && (
                <pre className="max-h-56 overflow-auto rounded-md border border-border bg-muted/40 p-3 text-xs">
                  {JSON.stringify(forgeReceipt, null, 2)}
                </pre>
              )}
            </CardContent>
          </Card>

          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-base font-semibold">
              Validated SkillLibrary ({filteredSkills.length} of {skills.length})
            </h2>
            <Input
              className="max-w-xs"
              type="search"
              value={skillFilter}
              onChange={(e) => setSkillFilter(e.target.value)}
              placeholder="Filter skills by name or category…"
            />
          </div>

          <div className="grid gap-3 md:grid-cols-2 lg:grid-cols-3">
            {filteredSkills.map((sk) => (
              <Card key={sk.name} className="flex flex-col">
                <CardHeader className="pb-2">
                  <CardTitle className="break-words font-mono text-sm text-primary">{sk.name}</CardTitle>
                  <div className="flex flex-wrap gap-1.5">
                    <Badge variant="secondary" className="text-[10px]">
                      {sk.category}
                    </Badge>
                    <Badge variant="outline" className="text-[10px] text-emerald-400">
                      {sk.status}
                    </Badge>
                  </div>
                </CardHeader>
                <CardContent className="flex flex-1 flex-col gap-3 text-xs text-muted-foreground">
                  <p className="flex-1">{sk.description}</p>
                  <div className="flex gap-2">
                    <Button
                      size="sm"
                      variant="outline"
                      className="h-7 text-xs"
                      onClick={() =>
                        openModal(`Skill Source: ${sk.name}`, sk.description, {
                          subtitle: `Category: ${sk.category} · Entry: ${sk.entry_function} · Created by: ${sk.created_by}`,
                          code: sk.code,
                        })
                      }
                    >
                      View AST Code
                    </Button>
                    <Button
                      size="sm"
                      className="h-7 text-xs"
                      onClick={() => void runExistingSkill(sk.name)}
                    >
                      <Play className="mr-1 h-3 w-3" /> Run Live
                    </Button>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>

          {guardedTools.length > 0 && (
            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="flex items-center gap-2 text-sm">
                  <Wrench className="h-4 w-4 text-primary" /> Registered Guarded Operator Tools ({guardedTools.length})
                </CardTitle>
              </CardHeader>
              <CardContent className="grid gap-2 md:grid-cols-2 lg:grid-cols-3">
                {guardedTools.map((t) => (
                  <div key={t.name} className="rounded-lg border border-border/60 p-2.5 text-xs">
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-mono font-semibold text-foreground">{t.name}</span>
                      <Badge variant="outline" className="text-[10px]">
                        {t.effect}
                      </Badge>
                    </div>
                    <p className="mt-1 text-[11px] text-muted-foreground">{t.description}</p>
                  </div>
                ))}
              </CardContent>
            </Card>
          )}
        </div>
      </div>

      {/* TAB 4: Connected Faculties & API Matrix */}
      <div
        role="tabpanel"
        aria-labelledby={`${uid}-tab-matrix`}
        hidden={activeTab !== "matrix"}
      >
        <div className="grid gap-3 pt-1 md:grid-cols-2 lg:grid-cols-3">
          {[
            {
              title: "Local Aureon 7B GPU Server (:11435)",
              icon: Cpu,
              status: state?.aureon_7b_ready ? "LIVE CUDA" : "CHECKING",
              detail: `${state?.model || "aureon-7b-v65k"} · ${state?.aureon_7b_quantize || "nf4_4bit"} · borrowed_model_fallback=False`,
            },
            {
              title: "Canonical HNC Kernel + QGITA + Auris",
              icon: Activity,
              status: state?.hnc_live ? "FRESH LIVE" : "CHECKING",
              detail: `Step ${hnc?.step ?? "—"} · Λ(t)=${hnc?.lambda_t != null ? Number(hnc.lambda_t).toFixed(2) : "—"} · Γ=${hnc?.coherence_gamma != null ? Number(hnc.coherence_gamma).toFixed(3) : "—"} · QGITA R=${state?.qgita?.global_R != null ? Number(state.qgita.global_R).toFixed(3) : "—"}`,
            },
            {
              title: "Organism Connectome",
              icon: Brain,
              status: conn?.coverage_pct ? `${conn.coverage_pct}% WOVEN` : "ACTIVE",
              detail: `${conn?.woven ?? "—"}/${conn?.nodes ?? "—"} modules wired · ${conn?.failed ?? 0} failed · Guarded sense_organism + list_organism`,
            },
            {
              title: "Live Exchanges & Market Energy",
              icon: Flame,
              status: ex?.ssl_errors === 0 ? "0 TLS ERRORS" : "ACTIVE",
              detail: `Kraken Margin=${ex?.kraken_margin_ready ? "READY" : "off"} · Binance=${ex?.binance_ready ? "CONNECTED" : "off"} · Alpaca=${ex?.alpaca_ready ? "ACTIVE" : "off"}`,
            },
            {
              title: "Planetary, Space & Open-World APIs",
              icon: Globe,
              status: "LIVE KEYED",
              detail: "NOAA SWPC Kp · NASA NeoWs (keyed) · USGS M4.5+ Seismic · World News RSS · Wikipedia MediaWiki/REST",
            },
            {
              title: "Full Autonomy Runtime & Audit",
              icon: ShieldCheck,
              status: (autonomy?.mode || "full").toUpperCase(),
              detail: `live_trading=${String(autonomy?.runtime_authority?.live_trading ?? true)} · may_act=${String(autonomy?.runtime_authority?.may_act ?? true)} · allow_writes=${String(autonomy?.allow_writes ?? true)} · allow_shell=${String(autonomy?.allow_shell ?? true)} · SafeCodeControl auto_approve=${String(autonomy?.safe_code_control?.auto_approve ?? true)} (${autonomy?.safe_code_control?.recent_reviews_count ?? 0} reviews) · ContractStack queue=${autonomy?.contract_stack?.queue_count ?? 0}`,
            },
          ].map((item) => {
            const Icon = item.icon;
            return (
              <Card key={item.title}>
                <CardHeader className="pb-2">
                  <CardTitle className="flex items-center justify-between gap-2 text-sm">
                    <span className="flex items-center gap-2">
                      <Icon className="h-4 w-4 text-primary" /> {item.title}
                    </span>
                    <Badge variant="outline" className="border-emerald-500/40 text-emerald-400 text-[10px]">
                      {item.status}
                    </Badge>
                  </CardTitle>
                </CardHeader>
                <CardContent className="text-xs text-muted-foreground">{item.detail}</CardContent>
              </Card>
            );
          })}
        </div>
      </div>

      {/* Native Modal Dialog (Modern Web Guidance) */}
      <dialog
        ref={dialogRef}
        className="harness-dialog"
        aria-labelledby={`${uid}-dlg-title`}
        {...({ closedby: "any" } as Record<string, string>)}
      >
        <div className="flex items-center justify-between gap-3 border-b border-border px-5 py-3.5">
          <h1 id={`${uid}-dlg-title`} className="text-base font-semibold">
            {dialogTitle}
          </h1>
          <form method="dialog">
            <Button type="submit" size="sm" variant="outline" value="close">
              Close
            </Button>
          </form>
        </div>
        <div className="max-h-[72vh] space-y-3 overflow-y-auto p-5 text-sm">
          {dialogContent.subtitle && (
            <p className="text-xs text-muted-foreground">{dialogContent.subtitle}</p>
          )}
          <div className="whitespace-pre-wrap">{dialogContent.body}</div>
          {dialogContent.code && (
            <pre className="overflow-x-auto rounded-md border border-border bg-muted/50 p-3 text-xs">
              {dialogContent.code}
            </pre>
          )}
        </div>
      </dialog>
    </div>
  );
}
