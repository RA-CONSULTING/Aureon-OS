import express, { type Request, type Response } from 'express';
import cors from 'cors';
import { spawn } from 'node:child_process';
import fsSync from 'node:fs';
import fs from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import type { AureonOrganismEngine } from './src/engines/organismEngine.ts';
import { COMPANY_METADATA } from './src/companyMetadata.ts';
import type {
  AureonCouncilVoiceId,
  CouncilLedgerEntry,
  RepoDocMeta,
  TaskItem,
  TaskSummary,
  ThoughtEntry,
} from './src/types.ts';
import { verifySiliconEegChain } from './src/engines/siliconEegEngine.ts';
import { verifySiliconGenomeChain } from './src/engines/siliconGenomeEngine.ts';
import {
  getFusionCandlesAndDepth,
  getFusionTradingConsolePayload,
} from './src/services/fusionTradingService.ts';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT_DIR = __dirname;

function loadLocalEnvFiles(): void {
  if (process.env.AUREON_PUBLIC_READ_ONLY === '1') return;
  const candidates = [path.join(ROOT_DIR, '.env'), path.join(os.homedir(), '.aureon', '.env')];
  for (const envPath of candidates) {
    if (!fsSync.existsSync(envPath)) continue;
    try {
      const content = fsSync.readFileSync(envPath, 'utf8');
      for (const rawLine of content.split(/\r?\n/)) {
        let line = rawLine.trim();
        if (!line || line.startsWith('#')) continue;
        if (line.startsWith('export ')) line = line.slice(7).trim();
        const eqIdx = line.indexOf('=');
        if (eqIdx <= 0) continue;
        const key = line.slice(0, eqIdx).trim();
        let val = line.slice(eqIdx + 1).trim();
        if (
          val.length >= 2 &&
          ((val.startsWith('"') && val.endsWith('"')) || (val.startsWith("'") && val.endsWith("'")))
        ) {
          val = val.slice(1, -1);
        } else {
          const hashIdx = val.indexOf(' #');
          if (hashIdx !== -1) val = val.slice(0, hashIdx).trim();
        }
        if (!(key in process.env) || process.env[key] === '') {
          process.env[key] = val;
        }
      }
    } catch {
      // Ignore unreadable optional .env file
    }
  }
}

loadLocalEnvFiles();

function resolvePort(): number {
  const portArgIdx = process.argv.indexOf('--port');
  if (portArgIdx !== -1 && process.argv[portArgIdx + 1]) {
    const parsed = Number(process.argv[portArgIdx + 1]);
    if (Number.isFinite(parsed) && parsed > 0) return parsed;
  }
  return Number(process.env.PORT || 3000);
}

const PORT = resolvePort();
const sseClients = new Set<Response>();

let organismInstance: AureonOrganismEngine | null = null;
let organismPromise: Promise<AureonOrganismEngine> | null = null;

function ensureOrganism(): Promise<AureonOrganismEngine> {
  if (organismInstance) return Promise.resolve(organismInstance);
  if (!organismPromise) {
    organismPromise = import('./src/engines/organismEngine.ts').then(({ AureonOrganismEngine: EngineCls }) => {
      if (!organismInstance) {
        organismInstance = new EngineCls();
      }
      return organismInstance;
    });
  }
  return organismPromise;
}

function getOrganism(): AureonOrganismEngine {
  if (!organismInstance) {
    throw new Error('Organism engine accessed before ensureOrganism() resolved');
  }
  return organismInstance;
}
const organism: Pick<
  AureonOrganismEngine,
  | 'getSnapshot'
  | 'subscribe'
  | 'launchAll'
  | 'stopAll'
  | 'toggleComponent'
  | 'setMultiverse'
  | 'refreshVerifiedKrakenTradeProofs'
  | 'refreshPlanetaryRadar'
  | 'refreshBtcHydro'
  | 'refreshThermoFluid'
  | 'refreshAllLiveTelemetry'
  | 'placePaperOrder'
  | 'closePaperPosition'
  | 'runSelfRepairSweep'
  | 'toggleIntelligenceAdapter'
  | 'conveneCouncilDeliberation'
  | 'queryAureonLlm'
  | 'probeNetworkIntegrity'
  | 'runNeuralDreamCycle'
  | 'verifyCognitivePipeline'
  | 'runSiliconBaitTest'
  | 'subscribeSiliconEegFrames'
  | 'runSiliconGenomeFalsificationTest'
> = {
  getSnapshot: () => getOrganism().getSnapshot(),
  subscribe: (fn) => getOrganism().subscribe(fn),
  launchAll: (mode) => getOrganism().launchAll(mode),
  stopAll: () => getOrganism().stopAll(),
  toggleComponent: (name) => getOrganism().toggleComponent(name),
  setMultiverse: (enabled) => getOrganism().setMultiverse(enabled),
  refreshVerifiedKrakenTradeProofs: (force) => getOrganism().refreshVerifiedKrakenTradeProofs(force),
  refreshPlanetaryRadar: (force) => getOrganism().refreshPlanetaryRadar(force),
  refreshBtcHydro: (force) => getOrganism().refreshBtcHydro(force),
  refreshThermoFluid: (force) => getOrganism().refreshThermoFluid(force),
  refreshAllLiveTelemetry: () => getOrganism().refreshAllLiveTelemetry(),
  placePaperOrder: (payload) => getOrganism().placePaperOrder(payload),
  closePaperPosition: (id) => getOrganism().closePaperPosition(id),
  runSelfRepairSweep: (manual) => getOrganism().runSelfRepairSweep(manual),
  toggleIntelligenceAdapter: (id) => getOrganism().toggleIntelligenceAdapter(id),
  conveneCouncilDeliberation: (voice) => getOrganism().conveneCouncilDeliberation(voice),
  queryAureonLlm: (prompt, voice) => getOrganism().queryAureonLlm(prompt, voice),
  probeNetworkIntegrity: () => getOrganism().probeNetworkIntegrity(),
  runNeuralDreamCycle: () => getOrganism().runNeuralDreamCycle(),
  verifyCognitivePipeline: (autoHeal) => getOrganism().verifyCognitivePipeline(autoHeal),
  runSiliconBaitTest: () => getOrganism().runSiliconBaitTest(),
  subscribeSiliconEegFrames: (fn) => getOrganism().subscribeSiliconEegFrames(fn),
  runSiliconGenomeFalsificationTest: () => getOrganism().runSiliconGenomeFalsificationTest(),
};

// Operator work queue & Mind Hub state
let taskCounter = 3;
const tasks: TaskItem[] = [
  {
    id: 'task-001',
    title: 'Synchronize 86-component Master Launcher dependency DAG & 48-adapter Mycelium mesh across 12 layers',
    owner: 'Unity Supervisor',
    status: 'ready',
    created_at: new Date(Date.now() - 240000).toISOString(),
  },
  {
    id: 'task-002',
    title: 'Validate Queen 9-node Auris coherence against Λ(t)',
    owner: 'HNC Core',
    status: 'in_progress',
    created_at: new Date(Date.now() - 160000).toISOString(),
  },
  {
    id: 'task-003',
    title: 'Monitor Orca whale sonar across Kraken and Binance feeds',
    owner: 'Orca Command',
    status: 'queued',
    created_at: new Date(Date.now() - 90000).toISOString(),
  },
];

let thoughtCounter = 0;
const thoughts: ThoughtEntry[] = [];
let thoughtsSeededFromLedger = false;

function ledgerEntryToThoughtEntry(entry: CouncilLedgerEntry, routeOverride?: string): ThoughtEntry {
  thoughtCounter += 1;
  const verdict: ThoughtEntry['verdict'] =
    entry.finalDecision === 'CONSCIENCE_VETO'
      ? 'HOLD'
      : entry.finalDecision === 'HOLD_OBSERVE'
        ? 'ACTIVE'
        : 'PAPER';
  return {
    id: `thought-${String(thoughtCounter).padStart(3, '0')}`,
    author: 'aureon-brain',
    route: routeOverride ?? `organ/cognitive_council_ledger · ${entry.voice}`,
    voice: entry.voice,
    message: entry.synthesizedThought,
    verdict,
    timestamp: entry.timestamp,
    ledgerSha256: entry.entrySha256,
    prevLedgerSha256: entry.prevHash,
    councilDecision: entry.finalDecision,
    matchedPattern: `${entry.matchedPatternId} (${(entry.matchedPatternSimilarity * 100).toFixed(1)}%)`,
    posteriorProbs: entry.posteriorProbs,
    wisdomScore: entry.wisdomScore,
    reasoningSteps: entry.reasoningSteps,
  };
}

function ensureThoughtsSeeded(): void {
  if (thoughtsSeededFromLedger) return;
  const snap = organism.getSnapshot();
  thoughtsSeededFromLedger = true;
  const recentLedger = [...snap.cognitiveCouncil.ledger].slice(0, 3).reverse();
  for (const entry of recentLedger) {
    thoughts.unshift(ledgerEntryToThoughtEntry(entry));
  }
}

function summarizeTasks(): TaskSummary {
  return {
    total: tasks.length,
    ready: tasks.filter((t) => t.status === 'ready').length,
    in_progress: tasks.filter((t) => t.status === 'in_progress').length,
    queued: tasks.filter((t) => t.status === 'queued').length,
    done: tasks.filter((t) => t.status === 'done').length,
  };
}

const REPO_DOCS_CACHE_TTL_MS = 300_000;
let repoDocsCache: { fetchedAt: number; docs: RepoDocMeta[] } | null = null;
let repoDocsInFlight: Promise<RepoDocMeta[]> | null = null;

async function scanRepoDocsFresh(): Promise<RepoDocMeta[]> {
  const dirsToScan = [
    { rel: '', category: 'Root' },
    { rel: 'docs', category: 'White Papers' },
    { rel: 'docs/architecture', category: 'Architecture' },
    { rel: 'aureon-trading/docs', category: 'Docs' },
    { rel: 'aureon-trading/docs/architecture', category: 'Architecture' },
    { rel: 'aureon-trading/docs/dashboards', category: 'Dashboards' },
    { rel: 'aureon-trading/docs/guides', category: 'Guides' },
    { rel: 'aureon-trading/docs/research', category: 'Research' },
  ];

  const perDirResults = await Promise.all(
    dirsToScan.map(async (dir) => {
      const targetDir = dir.rel ? path.join(ROOT_DIR, dir.rel) : ROOT_DIR;
      try {
        const entries = await fs.readdir(targetDir, { withFileTypes: true });
        const mdFiles = entries.filter((e) => e.isFile() && e.name.endsWith('.md'));
        const items = await Promise.all(
          mdFiles.map(async (entry) => {
            try {
              const stat = await fs.stat(path.join(targetDir, entry.name));
              return {
                path: dir.rel ? `${dir.rel}/${entry.name}` : entry.name,
                name: entry.name,
                category: dir.category,
                sizeBytes: stat.size,
              } satisfies RepoDocMeta;
            } catch {
              return null;
            }
          })
        );
        return items.filter((item): item is RepoDocMeta => item !== null);
      } catch {
        return [] as RepoDocMeta[];
      }
    })
  );

  const docs = perDirResults.flat();

  const priority = [
    'docs/whitepapers/HNC_UNIFIED_WHITE_PAPER.md',
    'docs/architecture/AURIS_HNC_FIELD_MECHANICS.md',
    'docs/architecture/HNC_WAVE_SWARM.md',
    'docs/architecture/HARMONIC_RAINBOW.md',
    'docs/architecture/SILICON_GENOMICS.md',
    'docs/architecture/SILICON_ELECTROPHYSIOLOGY.md',
    'LAUNCHER_INVENTORY.md',
    'SYSTEM_OVERVIEW.md',
    'AUREON_OPERATING_CORE.md',
    'README.md',
    'CAPABILITIES.md',
    'EVALUATE.md',
  ];
  docs.sort((a, b) => {
    const ai = priority.indexOf(a.path);
    const bi = priority.indexOf(b.path);
    if (ai !== -1 || bi !== -1) return (ai === -1 ? 999 : ai) - (bi === -1 ? 999 : bi);
    return a.path.localeCompare(b.path);
  });
  return docs;
}

async function listRepoDocs(): Promise<RepoDocMeta[]> {
  const now = Date.now();
  if (repoDocsCache && now - repoDocsCache.fetchedAt < REPO_DOCS_CACHE_TTL_MS) {
    return repoDocsCache.docs;
  }
  if (!repoDocsInFlight) {
    repoDocsInFlight = scanRepoDocsFresh()
      .then((docs) => {
        repoDocsCache = { fetchedAt: Date.now(), docs };
        return docs;
      })
      .finally(() => {
        repoDocsInFlight = null;
      });
  }
  return repoDocsInFlight;
}

function isSafeExternalUrl(rawUrl: string): boolean {
  try {
    const parsed = new URL(rawUrl);
    if (parsed.protocol !== 'https:' && parsed.protocol !== 'http:') return false;
    const host = parsed.hostname.toLowerCase();
    if (
      host === 'localhost' ||
      host === '127.0.0.1' ||
      host === '0.0.0.0' ||
      host === '::1' ||
      host.startsWith('10.') ||
      host.startsWith('192.168.') ||
      host.startsWith('169.254.') ||
      /^172\.(1[6-9]|2\d|3[0-1])\./.test(host)
    ) {
      return false;
    }
    return true;
  } catch {
    return false;
  }
}

async function createApp() {
  const app = express();
  app.use(cors());
  app.use(express.json({ limit: '1mb' }));

  // Instant liveness probe for container readiness checks even before lazy engine finishes loading
  app.get('/healthz', (_req: Request, res: Response) => {
    if (!organismInstance) {
      void ensureOrganism();
      res.json({
        ok: true,
        service: 'aureon-master-launcher',
        booting: true,
      });
      return;
    }
    const snap = organism.getSnapshot();
    res.json({
      ok: true,
      service: 'aureon-master-launcher',
      organism_active: snap.organismActive,
      autonomy_mode: snap.autonomyMode,
      trading_mode: snap.tradingMode,
      release_boundary: snap.releaseBoundary,
      components_running: snap.summary.running,
      components_total: snap.summary.totalComponents,
      cycle: snap.cycle,
      uptime_seconds: snap.uptimeSeconds,
    });
  });

  // Ensure lazy-loaded organism engine is ready before serving API/MCP/readiness routes
  app.use(['/api', '/mcp', '/readyz'], async (_req, _res, next) => {
    try {
      await ensureOrganism();
      next();
    } catch (err) {
      next(err);
    }
  });

  // Live Organism snapshot & SSE real-time stream
  app.get('/api/organism/state', (_req: Request, res: Response) => {
    res.json(organism.getSnapshot());
  });

  app.get('/api/organism/stream', (req: Request, res: Response) => {
    res.setHeader('Content-Type', 'text/event-stream');
    res.setHeader('Cache-Control', 'no-cache');
    res.setHeader('Connection', 'keep-alive');
    res.flushHeaders?.();
    sseClients.add(res);

    const send = (payload: unknown) => {
      if (!res.writableEnded) {
        res.write(`data: ${JSON.stringify(payload)}\n\n`);
      }
    };

    send(organism.getSnapshot());
    const unsub = organism.subscribe((snap) => send(snap));
    req.on('close', () => {
      sseClients.delete(res);
      unsub();
    });
  });

  // Read-only FocusDirector snapshot & SSE mirror (reads persisted state from backend FocusDirector)
  const readFocusDirectorState = () => {
    const framePath = path.join(ROOT_DIR, 'state', 'aureon_focus_director_state.json');
    const receiptsPath = path.join(ROOT_DIR, 'state', 'focus_director_receipts.jsonl');
    let frame: Record<string, unknown> | null = null;
    try {
      if (fsSync.existsSync(framePath)) {
        frame = JSON.parse(fsSync.readFileSync(framePath, 'utf-8'));
      }
    } catch {
      frame = null;
    }
    const receipts: Record<string, unknown>[] = [];
    try {
      if (fsSync.existsSync(receiptsPath)) {
        const lines = fsSync.readFileSync(receiptsPath, 'utf-8').trim().split(/\r?\n/).slice(-64);
        for (const line of lines) {
          if (!line.trim()) continue;
          try {
            receipts.push(JSON.parse(line));
          } catch {
            // drop malformed receipt fail-closed
          }
        }
      }
    } catch {
      // ignore
    }
    return { ok: Boolean(frame), available: Boolean(frame), frame, receipts };
  };

  app.get('/api/focus/state', (_req: Request, res: Response) => {
    const snap = readFocusDirectorState();
    res.json(snap);
  });

  app.get('/api/focus/stream', (req: Request, res: Response) => {
    res.setHeader('Content-Type', 'text/event-stream');
    res.setHeader('Cache-Control', 'no-cache');
    res.setHeader('Connection', 'keep-alive');
    res.flushHeaders?.();
    let lastSeq = -1;
    const emit = () => {
      if (res.writableEnded) return;
      const snap = readFocusDirectorState();
      const seq = typeof snap.frame?.seq === 'number' ? snap.frame.seq : -1;
      if (snap.frame && seq !== lastSeq) {
        lastSeq = seq;
        res.write(`data: ${JSON.stringify(snap.frame)}\n\n`);
      }
    };
    emit();
    const timer = setInterval(emit, 1200);
    req.on('close', () => clearInterval(timer));
  });

  // Master Launcher controls
  app.post('/api/launcher/launch', (req: Request, res: Response) => {
    const rawMode = String(req.body?.mode ?? 'full-paper');
    const mode =
      rawMode === 'guarded' ? 'guarded' : rawMode === 'armed-live' ? 'armed-live' : 'full-paper';
    organism.launchAll(mode);
    res.json(organism.getSnapshot());
  });

  // Loopback-only Ship Bridge operator controls (strictly disabled on public read-only mirrors)
  const isLoopbackControlAllowed = (req: Request): boolean => {
    if (process.env.AUREON_PUBLIC_READ_ONLY === '1') return false;
    const addr = String(req.socket?.remoteAddress || req.ip || '').trim();
    return addr === '127.0.0.1' || addr === '::1' || addr === '::ffff:127.0.0.1';
  };

  const resolveProjectPython = (): string => {
    const winVenv = path.join(ROOT_DIR, '.venv', 'Scripts', 'python.exe');
    if (fsSync.existsSync(winVenv)) return winVenv;
    const unixVenv = path.join(ROOT_DIR, '.venv', 'bin', 'python');
    if (fsSync.existsSync(unixVenv)) return unixVenv;
    return process.platform === 'win32' ? 'python' : 'python3';
  };

  const runBridgePythonJson = (
    script: string,
    payload: Record<string, unknown>
  ): Promise<{ code: number; json: Record<string, unknown> | null; stderr: string }> =>
    new Promise((resolve) => {
      const py = resolveProjectPython();
      const child = spawn(py, ['-B', '-c', script], {
        cwd: ROOT_DIR,
        env: { ...process.env, PYTHONUTF8: '1', PYTHONIOENCODING: 'utf-8' },
        stdio: ['pipe', 'pipe', 'pipe'],
      });
      let out = '';
      let err = '';
      const timer = setTimeout(() => {
        try {
          child.kill();
        } catch {
          // ignore
        }
      }, 15000);
      child.stdout.on('data', (chunk: Buffer) => {
        out += chunk.toString('utf8');
      });
      child.stderr.on('data', (chunk: Buffer) => {
        err += chunk.toString('utf8');
      });
      child.on('close', (code) => {
        clearTimeout(timer);
        let parsed: Record<string, unknown> | null = null;
        try {
          const trimmed = out.trim();
          if (trimmed) parsed = JSON.parse(trimmed) as Record<string, unknown>;
        } catch {
          parsed = null;
        }
        resolve({ code: code ?? 1, json: parsed, stderr: err.slice(0, 300) });
      });
      child.stdin.write(JSON.stringify(payload));
      child.stdin.end();
    });

  app.post('/api/bridge/switchboard/toggle', async (req: Request, res: Response) => {
    if (!isLoopbackControlAllowed(req)) {
      res.status(403).json({ ok: false, error: 'loopback_operator_control_required' });
      return;
    }
    const flagId = String(req.body?.flagId ?? req.body?.flag_id ?? '').trim();
    if (!/^[A-Z0-9_]+$/.test(flagId)) {
      res.status(400).json({ ok: false, error: 'invalid_flag_id' });
      return;
    }
    if (typeof req.body?.enabled !== 'boolean') {
      res.status(400).json({ ok: false, error: 'boolean_enabled_required' });
      return;
    }
    const enabled = Boolean(req.body.enabled);
    const confirm = typeof req.body?.confirm === 'string' ? req.body.confirm : '';
    const pyScript = [
      'import json, sys',
      'from aureon.operator import feature_switchboard as sb',
      'req = json.loads(sys.stdin.read() or "{}")',
      'fid = str(req.get("flagId") or "")',
      'en = bool(req.get("enabled"))',
      'conf = str(req.get("confirm") or "")',
      'flag = sb.get_flag(fid)',
      'if flag is None:',
      '    print(json.dumps({"ok": False, "status": 404, "error": "unknown_feature_flag", "flagId": fid}))',
      'elif flag.kind == "hard_boundary" and en and conf != fid:',
      '    print(json.dumps({"ok": False, "status": 400, "error": "hard_boundary_confirm_required", "confirm_required": fid}))',
      'else:',
      '    sb.save_flag(fid, en)',
      '    print(json.dumps({"ok": True, "status": 200, "flag": sb.flag_view(flag), "summary": sb.summary()}))',
    ].join('\n');
    const result = await runBridgePythonJson(pyScript, { flagId, enabled, confirm });
    const status = Number(result.json?.status ?? (result.code === 0 ? 200 : 500));
    if (result.json?.ok === true) {
      process.env[flagId] = enabled ? '1' : '0';
      if (flagId === 'AUREON_LIVE_TRADING' && enabled) {
        organism.launchAll('armed-live');
      }
    }
    res.status(status).json(
      result.json ?? { ok: false, error: 'switchboard_toggle_failed', detail: result.stderr }
    );
  });

  app.post('/api/bridge/release-ledger/record', async (req: Request, res: Response) => {
    if (!isLoopbackControlAllowed(req)) {
      res.status(403).json({ ok: false, error: 'loopback_operator_control_required' });
      return;
    }
    const eventType = String(req.body?.event_type ?? 'release_decision').trim();
    const actor = String(req.body?.actor ?? 'ship_bridge_operator').trim().slice(0, 80);
    const note = String(req.body?.note ?? 'Ship Bridge v2.3 live armed checkpoint').trim().slice(0, 240);
    const mode = String(req.body?.mode ?? organism.getSnapshot().tradingMode).trim().slice(0, 120);
    const pyScript = [
      'import json, sys',
      'from aureon.operator.release_ledger import append_release_ledger_event, build_release_ledger_receipt',
      'req = json.loads(sys.stdin.read() or "{}")',
      'try:',
      '    ev = append_release_ledger_event(',
      '        event_type=str(req.get("event_type") or "release_decision"),',
      '        actor=str(req.get("actor") or "ship_bridge_operator"),',
      '        payload={"note": str(req.get("note") or ""), "mode": str(req.get("mode") or ""), "source": "ship_bridge_v2.3"},',
      '    )',
      '    rec = build_release_ledger_receipt(limit=25)',
      '    print(json.dumps({"ok": True, "status": 200, "event": ev, "receipt": rec}))',
      'except Exception as exc:',
      '    print(json.dumps({"ok": False, "status": 400, "error": str(exc)[:200]}))',
    ].join('\n');
    const result = await runBridgePythonJson(pyScript, { event_type: eventType, actor, note, mode });
    const status = Number(result.json?.status ?? (result.code === 0 ? 200 : 500));
    res.status(status).json(
      result.json ?? { ok: false, error: 'release_ledger_record_failed', detail: result.stderr }
    );
  });

  app.post('/api/launcher/stop', (_req: Request, res: Response) => {
    organism.stopAll();
    res.json(organism.getSnapshot());
  });

  app.post('/api/launcher/component/toggle', (req: Request, res: Response) => {
    const name = String(req.body?.name ?? '').trim();
    if (!name) {
      res.status(400).json({ error: 'component_name_required' });
      return;
    }
    const comp = organism.toggleComponent(name);
    if (!comp) {
      res.status(404).json({ error: 'component_not_found' });
      return;
    }
    res.json({ component: comp, snapshot: organism.getSnapshot() });
  });

  app.post('/api/brain/multiverse', (req: Request, res: Response) => {
    organism.setMultiverse(Boolean(req.body?.enabled));
    res.json(organism.getSnapshot());
  });

  app.post('/api/orca/refresh-proof', async (_req: Request, res: Response) => {
    await organism.refreshVerifiedKrakenTradeProofs(true);
    res.json(organism.getSnapshot());
  });

  app.get('/api/radar', (_req: Request, res: Response) => {
    res.json(organism.getSnapshot().planetaryRadar);
  });

  app.post('/api/radar/refresh', async (_req: Request, res: Response) => {
    const snap = await organism.refreshPlanetaryRadar(true);
    res.json(snap);
  });

  app.get('/api/radar/native-intelligence', async (req: Request, res: Response) => {
    const focusRegion = typeof req.query.region === 'string' ? req.query.region : 'Global';
    const forceRefresh = req.query.refresh === 'true' || req.query.refresh === '1';
    try {
      const { computeNativeAureonIntelligence } = await import('./src/engines/aureonNativeIntelligence.ts');
      const data = await computeNativeAureonIntelligence(organism.getSnapshot(), {
        focusRegion,
        forceRefresh,
      });
      res.json({ data });
    } catch {
      res.status(502).json({ error: 'Failed to compute native Aureon intelligence snapshot.' });
    }
  });

  app.post('/api/radar/native-intelligence', async (req: Request, res: Response) => {
    const focusRegion =
      typeof req.body?.focusRegion === 'string' ? req.body.focusRegion : 'Global';
    const forceRefresh = Boolean(req.body?.forceRefresh);
    try {
      const { computeNativeAureonIntelligence } = await import('./src/engines/aureonNativeIntelligence.ts');
      const data = await computeNativeAureonIntelligence(organism.getSnapshot(), {
        focusRegion,
        forceRefresh,
      });
      res.json({ data });
    } catch {
      res.status(502).json({ error: 'Failed to compute native Aureon intelligence snapshot.' });
    }
  });

  app.get('/api/short-horizon', async (_req: Request, res: Response) => {
    try {
      const { computeNativeAureonIntelligence } = await import('./src/engines/aureonNativeIntelligence.ts');
      const data = await computeNativeAureonIntelligence(organism.getSnapshot());
      res.json(data.shortHorizonForecast);
    } catch {
      res.status(502).json({ error: 'Failed to read 20-second HNC forecast ledger.' });
    }
  });

  app.get('/api/hydro/state', (_req: Request, res: Response) => {
    res.json(organism.getSnapshot().btcHydro);
  });

  app.post('/api/hydro/refresh', async (_req: Request, res: Response) => {
    const snap = await organism.refreshBtcHydro(true);
    res.json(snap.btcHydro);
  });

  app.get('/api/thermo-fluid/state', (_req: Request, res: Response) => {
    res.json(organism.getSnapshot().thermoFluid);
  });

  app.post('/api/thermo-fluid/refresh', async (_req: Request, res: Response) => {
    const snap = await organism.refreshThermoFluid(true);
    res.json(snap.thermoFluid);
  });

  app.post('/api/hydro/execute-paper', (req: Request, res: Response) => {
    const snap = organism.getSnapshot();
    const hydro = snap.btcHydro;
    if (hydro.validation.calibrationStatus !== 'VALIDATED_LIVE') {
      res.status(409).json({
        error: 'calibration_not_validated',
        message: `20s empirical calibration status is ${hydro.validation.calibrationStatus} (${hydro.gradedCount}/${hydro.warmupTarget} matured out-of-sample +20s receipts, Brier skill ${(hydro.signal.calibrationSkill * 100).toFixed(1)}%). Kelly remains auto-throttled at $0.`,
      });
      return;
    }
    if (hydro.signal.phantomVeto || hydro.kelly.recommendedBtcQty <= 0) {
      res.status(409).json({
        error: 'phantom_veto_active',
        message: 'Obsidian/Phantom filter vetoed entry: 20s out-of-sample Brier skill below gate or Kelly size is 0.',
      });
      return;
    }
    const requestedSide = req.body?.side === 'SHORT' ? 'SHORT' : req.body?.side === 'LONG' ? 'LONG' : null;
    const derivedSide: 'LONG' | 'SHORT' =
      requestedSide ??
      (hydro.unifiedMarginGate.verdict === 'ENTER_SHORT' || hydro.signal.pDown20s > hydro.signal.pUp20s
        ? 'SHORT'
        : 'LONG');
    const qty = Number(hydro.kelly.recommendedBtcQty);
    const position = organism.placePaperOrder({
      exchange: 'Kraken',
      symbol: 'BTC/USD',
      side: derivedSide,
      qty,
    });
    res.status(201).json({ position, snapshot: organism.getSnapshot() });
  });

  app.get('/api/radar/geopolitical-risk', async (req: Request, res: Response) => {
    const focusRegion = typeof req.query.region === 'string' ? req.query.region : 'Global';
    const { getCachedGeopoliticalRisk } = await import('./src/services/geminiRiskService.ts');
    const cached = getCachedGeopoliticalRisk(focusRegion);
    res.json({ data: cached });
  });

  app.post('/api/radar/geopolitical-risk', async (req: Request, res: Response) => {
    const focusRegion =
      typeof req.body?.focusRegion === 'string' ? req.body.focusRegion : 'Global';
    const forceRefresh = Boolean(req.body?.forceRefresh);
    const { GeminiRiskServiceError, runGeopoliticalRiskAnalysis } = await import(
      './src/services/geminiRiskService.ts'
    );
    try {
      const { computeNativeAureonIntelligence } = await import('./src/engines/aureonNativeIntelligence.ts');
      const snap = organism.getSnapshot();
      const nativeContext = await computeNativeAureonIntelligence(snap, {
        focusRegion,
        forceRefresh: false,
      }).catch(() => undefined);
      const data = await runGeopoliticalRiskAnalysis(snap, {
        focusRegion,
        forceRefresh,
        nativeContext,
      });
      res.json({ data });
    } catch (err) {
      if (err instanceof GeminiRiskServiceError) {
        res.status(err.statusCode).json({
          error: err.message,
          code: err.code,
        });
        return;
      }
      res.status(502).json({
        error: 'Failed to run search-grounded geopolitical risk analysis.',
        code: 'UPSTREAM_GEMINI_ERROR',
      });
    }
  });

  app.get('/api/company', (_req: Request, res: Response) => {
    res.json(COMPANY_METADATA);
  });

  // Live-priced paper order router (strictly paper — real exchange mutations disabled)
  app.post('/api/paper/orders', (req: Request, res: Response) => {
    const exchange = String(req.body?.exchange ?? 'Kraken');
    const symbol = String(req.body?.symbol ?? 'BTC/USD');
    const side = req.body?.side === 'SHORT' ? 'SHORT' : 'LONG';
    const qty = Number(req.body?.qty ?? 0);

    if (!['Kraken', 'Binance', 'Alpaca', 'Capital'].includes(exchange)) {
      res.status(400).json({ error: 'invalid_exchange' });
      return;
    }
    if (!Number.isFinite(qty) || qty <= 0 || qty > 100000) {
      res.status(400).json({ error: 'invalid_quantity' });
      return;
    }
    const snap = organism.getSnapshot();
    const ticker = snap.portfolio.tickers.find((t) => t.symbol === symbol);
    if (!ticker || ticker.price <= 0) {
      res.status(503).json({ error: 'live_quote_unavailable', message: `Waiting for live exchange quote for ${symbol}.` });
      return;
    }

    const position = organism.placePaperOrder({
      exchange: exchange as 'Kraken' | 'Binance' | 'Alpaca' | 'Capital',
      symbol,
      side,
      qty,
    });
    res.status(201).json({ position, snapshot: organism.getSnapshot() });
  });

  app.delete('/api/paper/positions/:id', (req: Request, res: Response) => {
    const closed = organism.closePaperPosition(req.params.id);
    if (!closed) {
      res.status(404).json({ error: 'position_not_found' });
      return;
    }
    res.json({ ok: true, snapshot: organism.getSnapshot() });
  });

  // Standard health / readiness / terminal / cognition endpoints
  app.get('/api/health', (_req: Request, res: Response) => {
    const snap = organism.getSnapshot();
    res.json({
      ok: true,
      service: 'aureon-master-launcher',
      organism_active: snap.organismActive,
      autonomy_mode: snap.autonomyMode,
      trading_mode: snap.tradingMode,
      release_boundary: snap.releaseBoundary,
      components_running: snap.summary.running,
      components_total: snap.summary.totalComponents,
      cycle: snap.cycle,
      uptime_seconds: snap.uptimeSeconds,
    });
  });

  app.get('/readyz', (_req: Request, res: Response) => {
    const snap = organism.getSnapshot();
    res.json({
      ready: snap.organismActive,
      running_components: snap.summary.running,
      total_components: snap.summary.totalComponents,
      providers: ['AureonBrain-Offline'],
    });
  });

  app.get('/api/cognition', (_req: Request, res: Response) => {
    const snap = organism.getSnapshot();
    res.json({
      schema: 'aureon.brain-proof.v4',
      organism_active: snap.organismActive,
      inhouse_llm: snap.cognitiveCouncil.engineId,
      external_llm_dependency: snap.cognitiveCouncil.externalApiDependency,
      hnc: snap.brain,
      cognitive_council: snap.cognitiveCouncil,
      neural_cognition: snap.neuralCognition,
      silicon_electrophysiology: snap.siliconElectrophysiology,
      silicon_genome: snap.siliconGenome,
      metacognition: snap.metacognition,
      release_boundary: snap.releaseBoundary,
    });
  });

  // Silicon Electrophysiology & Phasic ERP Hash-Chained Emitter endpoints
  app.get('/api/eeg/latest', (_req: Request, res: Response) => {
    res.json(organism.getSnapshot().siliconElectrophysiology.latestFrame);
  });

  app.get('/api/eeg/state', (_req: Request, res: Response) => {
    res.json(organism.getSnapshot().siliconElectrophysiology);
  });

  app.get('/api/eeg/verify-chain', (_req: Request, res: Response) => {
    const eeg = organism.getSnapshot().siliconElectrophysiology;
    const verification = verifySiliconEegChain(eeg.recentFrames);
    res.json({
      ok: verification.verified,
      ...verification,
      chainLength: eeg.chainLength,
      governanceHoldLocked: eeg.governanceHoldLocked,
    });
  });

  app.post('/api/eeg/bait-test', (_req: Request, res: Response) => {
    const { report, snapshot } = organism.runSiliconBaitTest();
    res.json({
      ok: report.passed,
      report,
      siliconElectrophysiology: snapshot.siliconElectrophysiology,
      snapshot,
    });
  });

  app.get('/api/eeg/stream', (req: Request, res: Response) => {
    res.setHeader('Content-Type', 'text/event-stream');
    res.setHeader('Cache-Control', 'no-cache');
    res.setHeader('Connection', 'keep-alive');
    res.flushHeaders?.();
    sseClients.add(res);

    const sendFrame = (frame: unknown) => {
      if (!res.writableEnded) {
        res.write(`data: ${JSON.stringify(frame)}\n\n`);
      }
    };

    sendFrame(organism.getSnapshot().siliconElectrophysiology.latestFrame);
    const unsub = organism.subscribeSiliconEegFrames((frame) => sendFrame(frame));
    req.on('close', () => {
      sseClients.delete(res);
      unsub();
    });
  });

  // Silicon Molecular Genomics, Epigenetics & mRNA Ribosomal Bridge endpoints
  app.get('/api/genome/state', (_req: Request, res: Response) => {
    res.json(organism.getSnapshot().siliconGenome);
  });

  app.get('/api/genome/karyotype', (_req: Request, res: Response) => {
    res.json(organism.getSnapshot().siliconGenome.latestPacket);
  });

  app.get('/api/genome/verify-chain', (_req: Request, res: Response) => {
    const genome = organism.getSnapshot().siliconGenome;
    const verification = verifySiliconGenomeChain(genome.recentPackets);
    res.json({
      ok:
        verification.verified &&
        genome.latestPacket.p53_checkpoint_passed &&
        !genome.latestPacket.frameshift_detected,
      ...verification,
      chainLength: genome.chainLength,
      karyotypeMerkleRoot: genome.latestPacket.karyotype_merkle_root,
      codonParitySha256: genome.codonParitySha256,
      p53CheckpointPassed: genome.latestPacket.p53_checkpoint_passed,
      frameshiftDetected: genome.latestPacket.frameshift_detected,
      immuneStatus: genome.latestPacket.immune_status,
    });
  });

  app.post('/api/genome/falsify-test', (_req: Request, res: Response) => {
    const { report, snapshot } = organism.runSiliconGenomeFalsificationTest();
    res.json({
      ok: report.passed,
      report,
      siliconGenome: snapshot.siliconGenome,
      snapshot,
    });
  });

  app.get('/api/neural/state', (_req: Request, res: Response) => {
    res.json(organism.getSnapshot().neuralCognition);
  });

  app.post('/api/neural/dream-cycle', (_req: Request, res: Response) => {
    const result = organism.runNeuralDreamCycle();
    res.json({
      ok: true,
      dreamResult: result.dreamResult,
      neuralCognition: result.snapshot.neuralCognition,
      snapshot: result.snapshot,
    });
  });

  app.post('/api/neural/verify', (req: Request, res: Response) => {
    const autoHeal = Boolean(req.body?.autoHeal);
    const snapshot = organism.verifyCognitivePipeline(autoHeal);
    res.json({
      ok: snapshot.neuralCognition.cognitiveActivityVerified,
      neuralCognition: snapshot.neuralCognition,
      snapshot,
    });
  });

  app.get('/api/council/state', (_req: Request, res: Response) => {
    res.json(organism.getSnapshot().cognitiveCouncil);
  });

  app.get('/api/council/ledger', (_req: Request, res: Response) => {
    const cc = organism.getSnapshot().cognitiveCouncil;
    res.json({
      engineId: cc.engineId,
      externalApiDependency: cc.externalApiDependency,
      ledgerChainIntact: cc.ledgerChainIntact,
      ledgerHeadSha256: cc.ledgerHeadSha256,
      deliberationCount: cc.deliberationCount,
      ledger: cc.ledger,
    });
  });

  app.post('/api/council/deliberate', (req: Request, res: Response) => {
    const validVoices: AureonCouncilVoiceId[] = [
      'queen',
      'council',
      'architect',
      'vault',
      'miner',
      'scout',
      'lover',
    ];
    const rawVoice = String(req.body?.voice ?? 'council');
    const voice: AureonCouncilVoiceId = validVoices.includes(rawVoice as AureonCouncilVoiceId)
      ? (rawVoice as AureonCouncilVoiceId)
      : 'council';
    const result = organism.conveneCouncilDeliberation(voice);
    ensureThoughtsSeeded();
    const thought = ledgerEntryToThoughtEntry(result.entry);
    thoughts.unshift(thought);
    if (thoughts.length > 40) thoughts.length = 40;
    res.status(201).json(result);
  });

  app.post('/api/council/llm', (req: Request, res: Response) => {
    const prompt = String(req.body?.prompt ?? req.body?.message ?? '').trim();
    if (!prompt) {
      res.status(400).json({ error: 'prompt_required' });
      return;
    }
    const validVoices: AureonCouncilVoiceId[] = [
      'queen',
      'council',
      'architect',
      'vault',
      'miner',
      'scout',
      'lover',
    ];
    const rawVoice = String(req.body?.voice ?? '');
    const voice: AureonCouncilVoiceId | undefined = validVoices.includes(
      rawVoice as AureonCouncilVoiceId
    )
      ? (rawVoice as AureonCouncilVoiceId)
      : undefined;

    const result = organism.queryAureonLlm(prompt, voice);
    ensureThoughtsSeeded();
    thoughtCounter += 1;
    const userEntry: ThoughtEntry = {
      id: `thought-${String(thoughtCounter).padStart(3, '0')}`,
      author: 'operator',
      route: 'operator-query',
      voice,
      message: prompt,
      verdict: 'QUEUED',
      timestamp: new Date().toISOString(),
    };
    const brainEntry = ledgerEntryToThoughtEntry(result.entry);
    thoughts.unshift(brainEntry, userEntry);
    if (thoughts.length > 40) thoughts.length = 40;
    res.status(201).json({
      ...result,
      thoughts: [brainEntry, userEntry],
    });
  });

  app.get('/api/metacognition', (_req: Request, res: Response) => {
    res.json(organism.getSnapshot().metacognition);
  });

  app.post('/api/metacognition/self-test', (_req: Request, res: Response) => {
    const repair = organism.runSelfRepairSweep(true);
    const snapshot = organism.getSnapshot();
    res.json({
      ok: snapshot.metacognition.overallIntegrityPct === 100,
      repair,
      metacognition: snapshot.metacognition,
      snapshot,
    });
  });

  app.get('/api/grand-unified', (_req: Request, res: Response) => {
    res.json(organism.getSnapshot().grandUnified);
  });

  // Sanitized unified read of live Python World-View, Emotional Rainbow, Big Wheel Goal Nexus,
  // Temporal NOW Goal-ETA, Tandem Legacy Payloads & Cloud Metabolic Sustainability daemons.
  app.get('/api/frontier/world-view', async (_req: Request, res: Response) => {
    const readSafeJson = async (filePath: string): Promise<Record<string, unknown> | null> => {
      try {
        if (!fsSync.existsSync(filePath)) return null;
        const raw = await fs.readFile(filePath, 'utf-8');
        const parsed = JSON.parse(raw) as unknown;
        return parsed && typeof parsed === 'object' && !Array.isArray(parsed)
          ? (parsed as Record<string, unknown>)
          : null;
      } catch {
        return null;
      }
    };

    const runtimeDir = process.env.AUREON_RUNTIME_DIR || path.join(ROOT_DIR, 'runtime');
    const [
      metacogState,
      heartbeatState,
      liveMirror,
      localRuntime,
      globalCoverageState,
      taxonomyPricingState,
      categoryCorrelationState,
      globalEnergyFlowState,
      unifiedBacktestState,
      encyclopediaState,
      feedAuditState,
      gapCloserState,
      solarCmeState,
      deep5wState,
      equityPressureState,
      repoUnificationState,
      quantumQuackersState,
      nexusEarthCodexState,
      energyPredictionState,
      fluidWaveForensicsState,
    ] = await Promise.all([
      readSafeJson(path.join(ROOT_DIR, 'state', 'aureon_metacognition_state.json')),
      readSafeJson(path.join(ROOT_DIR, 'state', 'world_view_daemon_heartbeat.json')),
      readSafeJson(path.join(runtimeDir, 'live_telemetry.json')),
      readSafeJson(path.join(ROOT_DIR, 'state', 'unified_runtime_status.json')),
      readSafeJson(path.join(ROOT_DIR, 'state', 'global_asset_coverage.json')),
      readSafeJson(path.join(ROOT_DIR, 'state', 'aureon_asset_taxonomy_and_pricing.json')),
      readSafeJson(path.join(ROOT_DIR, 'state', 'aureon_category_correlation_matrix.json')),
      readSafeJson(path.join(ROOT_DIR, 'state', 'global_energy_flow.json')),
      readSafeJson(path.join(ROOT_DIR, 'state', 'unified_probability_backtest.json')),
      readSafeJson(path.join(ROOT_DIR, 'state', 'aureon_data_packet_encyclopedia.json')),
      readSafeJson(path.join(ROOT_DIR, 'state', 'aureon_global_data_feed_audit.json')),
      readSafeJson(path.join(ROOT_DIR, 'state', 'aureon_institutional_gap_closer.json')),
      readSafeJson(path.join(ROOT_DIR, 'state', 'aureon_solar_cme_harmonic_calibration.json')),
      readSafeJson(path.join(ROOT_DIR, 'state', 'aureon_deep_reasoning_5w_angles.json')),
      readSafeJson(path.join(ROOT_DIR, 'state', 'aureon_equity_energy_pressure.json')),
      readSafeJson(path.join(ROOT_DIR, 'state', 'aureon_repo_legacy_unification.json')),
      readSafeJson(path.join(ROOT_DIR, 'state', 'aureon_quantum_quackers_mesh.json')),
      readSafeJson(path.join(ROOT_DIR, 'state', 'aureon_nexus_earth_codex_mesh.json')),
      readSafeJson(path.join(ROOT_DIR, 'state', 'aureon_global_energy_prediction_engine.json')),
      readSafeJson(path.join(ROOT_DIR, 'state', 'aureon_fluid_wave_cycle_forensics.json')),
    ]);
    if (globalEnergyFlowState) delete globalEnergyFlowState.price_memory;

    const snap = organism.getSnapshot();
    const mirrorPortfolio =
      (liveMirror?.portfolio_summary as Record<string, unknown> | undefined) ?? null;
    const mirrorCognition =
      (liveMirror?.cognition as Record<string, unknown> | undefined) ?? null;
    const mirrorMetabolic =
      (mirrorCognition?.metabolic_sustainability as Record<string, unknown> | undefined) ?? null;
    const localCombined =
      (localRuntime?.combined as Record<string, unknown> | undefined) ?? null;
    const localMetabolic =
      (localRuntime?.metabolic_sustainability as Record<string, unknown> | undefined) ?? null;

    const capitalGbp =
      typeof mirrorPortfolio?.capital_equity_gbp === 'number'
        ? mirrorPortfolio.capital_equity_gbp
        : typeof localCombined?.capital_equity_gbp === 'number'
          ? localCombined.capital_equity_gbp
          : 25.8;
    const alpacaUsd =
      typeof mirrorPortfolio?.alpaca_equity_usd === 'number'
        ? mirrorPortfolio.alpaca_equity_usd
        : typeof localCombined?.alpaca_equity === 'number'
          ? localCombined.alpaca_equity
          : 6.88;
    const realized24hGbp =
      typeof mirrorPortfolio?.realized_24h_gbp === 'number'
        ? mirrorPortfolio.realized_24h_gbp
        : 0;
    const openPositionsTotal =
      typeof mirrorPortfolio?.open_positions_total === 'number'
        ? mirrorPortfolio.open_positions_total
        : snap.portfolio.positions.length;

    const monthlyBurnGbp = 15.0;
    const dailyBurnGbp = Number((monthlyBurnGbp / 30).toFixed(4));
    const burnCoverageRatio =
      dailyBurnGbp > 0 ? Number((realized24hGbp / dailyBurnGbp).toFixed(2)) : 0;

    res.json({
      ok: true,
      timestamp_utc: new Date().toISOString(),
      public_read_only_mirror: process.env.AUREON_PUBLIC_READ_ONLY === '1',
      portfolio_nexus: {
        capital_equity_gbp: capitalGbp,
        alpaca_equity_usd: alpacaUsd,
        combined_equity_gbp_equiv: Number((capitalGbp + alpacaUsd * 0.79).toFixed(2)),
        combined_equity_usd_equiv: Number((capitalGbp * 1.27 + alpacaUsd).toFixed(2)),
        realized_24h_gbp: realized24hGbp,
        open_positions_total: openPositionsTotal,
      },
      metabolic_sustainability: mirrorMetabolic ??
        localMetabolic ?? {
          available: true,
          monthly_cloud_cost_gbp: monthlyBurnGbp,
          daily_cloud_burn_gbp: dailyBurnGbp,
          realized_24h_gbp: realized24hGbp,
          daily_burn_coverage_ratio: burnCoverageRatio,
          metabolic_state:
            realized24hGbp >= dailyBurnGbp * 1.5
              ? 'SURPLUS_THRIVING'
              : realized24hGbp >= dailyBurnGbp
                ? 'SELF_SUSTAINING'
                : 'HARVESTING_TO_SUSTAIN',
        },
      emotional_cognitive_architecture: metacogState?.emotional_cognitive_architecture ?? null,
      temporal_now_goal_eta: metacogState?.temporal_now_goal_eta ?? null,
      big_wheel_goal_nexus: metacogState?.big_wheel_goal_nexus ?? null,
      legacy_payloads_tandem: metacogState?.legacy_payloads_tandem ?? null,
      seer: metacogState?.seer ?? null,
      lyra: metacogState?.lyra ?? null,
      quadrumvirate: metacogState?.quadrumvirate ?? null,
      deep_reasoning_wiki_research: metacogState?.deep_reasoning_wiki_research ?? null,
      war_band: heartbeatState?.war_band ?? null,
      veto: heartbeatState?.veto ?? null,
      global_asset_coverage: globalCoverageState ?? liveMirror?.global_asset_coverage ?? null,
      asset_taxonomy_and_pricing:
        taxonomyPricingState ?? metacogState?.asset_taxonomy_and_pricing ?? null,
      category_correlation_matrix:
        categoryCorrelationState ?? metacogState?.category_correlation_matrix ?? null,
      planetary_substrate: liveMirror?.planetary_substrate ?? heartbeatState?.substrate ?? null,
      global_energy_flow: globalEnergyFlowState ?? metacogState?.global_energy_flow ?? null,
      unified_probability_backtest:
        unifiedBacktestState ?? metacogState?.unified_probability_backtest ?? null,
      data_packet_encyclopedia_summary: encyclopediaState?.summary ?? null,
      global_data_feed_audit_summary: feedAuditState?.summary ?? null,
      institutional_gap_closer_summary: gapCloserState
        ? {
            stacks_live: gapCloserState.stacks_live,
            stacks_total: gapCloserState.stacks_total,
            coverage_ratio: gapCloserState.coverage_ratio,
            generated_at: gapCloserState.generated_at,
          }
        : null,
      solar_cme_summary: solarCmeState
        ? {
            solar_cme_regime: solarCmeState.solar_cme_regime,
            geomagnetic_stress_index: solarCmeState.geomagnetic_stress_index,
            parallel_backtest_validation: solarCmeState.parallel_backtest_validation,
          }
        : null,
      deep_reasoning_5w_summary: deep5wState
        ? {
            synthesized_verdict: deep5wState.synthesized_verdict,
            validated_prediction_summary: deep5wState.validated_prediction_summary,
          }
        : null,
      equity_energy_pressure: equityPressureState ?? null,
      repo_legacy_unification_summary: repoUnificationState?.summary ?? null,
      quantum_quackers_summary: quantumQuackersState?.summary ?? null,
      nexus_earth_codex_summary: nexusEarthCodexState?.summary ?? null,
      global_energy_predictions_summary: energyPredictionState?.summary ?? null,
      fluid_wave_forensics_summary: fluidWaveForensicsState?.summary ?? null,
    });
  });

  // Full-Coverage Planetary Encyclopedia, 45/45 Feed Audit, 7/7 Institutional Stacks, Solar/CME,
  // 5-W Multi-Angle Deep Reasoning, Fake-News Veracity, Microstructure Radar & Observer Collapse.
  app.get('/api/frontier/full-coverage', async (_req: Request, res: Response) => {
    const readSafeJson = async (filePath: string): Promise<Record<string, unknown> | null> => {
      try {
        if (!fsSync.existsSync(filePath)) return null;
        const raw = await fs.readFile(filePath, 'utf-8');
        const parsed = JSON.parse(raw) as unknown;
        return parsed && typeof parsed === 'object' && !Array.isArray(parsed)
          ? (parsed as Record<string, unknown>)
          : null;
      } catch {
        return null;
      }
    };

    const [
      encyclopedia,
      feedAudit,
      gapCloser,
      solarCme,
      deep5w,
      predLedger,
      climateGeo,
      microRadar,
      observerCollapse,
      equityPressure,
      macroFinancial,
      emotionalArch,
      unifiedBacktest,
      globalEnergyFlow,
      fullCycleUnderwriter,
      leapfrogSwapHistory,
      repoLegacyUnification,
      quantumQuackersMesh,
      nexusEarthCodexMesh,
      globalEnergyPredictions,
      fluidWaveForensics,
      researchSolarTelemetry,
      outerSolarSystemObservatory,
      solarSystemHarmonicSynthesis,
      drAuris7bState,
      tandemCognitiveNexus,
      metacognitionState,
      seroSpaceWeather,
      solarSystemCollector,
      realTimeDataRaw,
    ] = await Promise.all([
      readSafeJson(path.join(ROOT_DIR, 'state', 'aureon_data_packet_encyclopedia.json')),
      readSafeJson(path.join(ROOT_DIR, 'state', 'aureon_global_data_feed_audit.json')),
      readSafeJson(path.join(ROOT_DIR, 'state', 'aureon_institutional_gap_closer.json')),
      readSafeJson(path.join(ROOT_DIR, 'state', 'aureon_solar_cme_harmonic_calibration.json')),
      readSafeJson(path.join(ROOT_DIR, 'state', 'aureon_deep_reasoning_5w_angles.json')),
      readSafeJson(path.join(ROOT_DIR, 'state', 'aureon_validated_prediction_ledger.json')),
      readSafeJson(path.join(ROOT_DIR, 'state', 'aureon_climate_geopolitical_landscape.json')),
      readSafeJson(path.join(ROOT_DIR, 'state', 'aureon_microstructure_bot_radar.json')),
      readSafeJson(path.join(ROOT_DIR, 'state', 'aureon_observer_collapse_matrix.json')),
      readSafeJson(path.join(ROOT_DIR, 'state', 'aureon_equity_energy_pressure.json')),
      readSafeJson(path.join(ROOT_DIR, 'state', 'global_financial_state.json')),
      readSafeJson(path.join(ROOT_DIR, 'state', 'aureon_emotional_cognitive_state.json')),
      readSafeJson(path.join(ROOT_DIR, 'state', 'unified_probability_backtest.json')),
      readSafeJson(path.join(ROOT_DIR, 'state', 'global_energy_flow.json')),
      readSafeJson(path.join(ROOT_DIR, 'state', 'aureon_full_cycle_leapfrog_underwriter.json')),
      readSafeJson(path.join(ROOT_DIR, 'state', 'aureon_leapfrog_swap_history.json')),
      readSafeJson(path.join(ROOT_DIR, 'state', 'aureon_repo_legacy_unification.json')),
      readSafeJson(path.join(ROOT_DIR, 'state', 'aureon_quantum_quackers_mesh.json')),
      readSafeJson(path.join(ROOT_DIR, 'state', 'aureon_nexus_earth_codex_mesh.json')),
      readSafeJson(path.join(ROOT_DIR, 'state', 'aureon_global_energy_prediction_engine.json')),
      readSafeJson(path.join(ROOT_DIR, 'state', 'aureon_fluid_wave_cycle_forensics.json')),
      readSafeJson(path.join(ROOT_DIR, 'state', 'aureon_research_solar_telemetry.json')),
      readSafeJson(path.join(ROOT_DIR, 'state', 'aureon_outer_solar_system_observatory.json')),
      readSafeJson(path.join(ROOT_DIR, 'state', 'aureon_solar_system_harmonic_synthesis.json')),
      readSafeJson(path.join(ROOT_DIR, 'state', 'aureon_dr_auris_7b_state.json')),
      readSafeJson(path.join(ROOT_DIR, 'state', 'aureon_tandem_cognitive_nexus.json')),
      readSafeJson(path.join(ROOT_DIR, 'state', 'aureon_metacognition_state.json')),
      readSafeJson(path.join(ROOT_DIR, 'state', 'sero_space_weather.json')),
      readSafeJson(path.join(ROOT_DIR, 'state', 'solar_system_collector.json')),
      readSafeJson(path.join(ROOT_DIR, 'real_time_data.json')),
    ]);

    if (globalEnergyFlow) delete globalEnergyFlow.price_memory;
    if (predLedger) delete predLedger.graded;
    if (microRadar) delete microRadar._recent_trades_batch;
    if (fullCycleUnderwriter) delete fullCycleUnderwriter.underwritten_by_route;

    const emotionalCompact = emotionalArch
      ? {
          generated_at: emotionalArch.generated_at,
          dominant_emotion: emotionalArch.dominant_emotion,
          emotional_coherence: emotionalArch.emotional_coherence,
          boldness_sizing_multiplier: emotionalArch.boldness_sizing_multiplier,
          data_ingestion_awareness: emotionalArch.data_ingestion_awareness ?? [],
        }
      : null;

    const toNum = (v: unknown): number | null =>
      typeof v === 'number' && Number.isFinite(v) ? v : null;
    const asRec = (v: unknown): Record<string, unknown> | null =>
      v && typeof v === 'object' && !Array.isArray(v) ? (v as Record<string, unknown>) : null;

    const rtdSummary = asRec(realTimeDataRaw?.summary);
    const rtdKp = asRec(rtdSummary?.kp);
    const rtdWind = asRec(rtdSummary?.solar_wind);
    const rtdXray = asRec(rtdSummary?.xray);
    const seroReading = asRec(seroSpaceWeather?.reading);
    const collectorReading = asRec(solarSystemCollector?.reading);
    const resSolarKp = asRec(researchSolarTelemetry?.kp_telemetry);
    const solarCmeSw = asRec(solarCme?.live_space_weather_telemetry);
    const aurisThrone = asRec(drAuris7bState?.throne_state);
    const aurisKpCal = asRec(drAuris7bState?.solar_kp_calibration);
    const metaKpCal = asRec(metacognitionState?.unified_solar_planetary_calibration);
    const tandemKpCal = asRec(tandemCognitiveNexus?.unified_kp_calibration);

    const kpSubsystems = [
      {
        subsystem: 'real_time_data_feeder',
        kp: toNum(rtdKp?.canonical_kp) ?? toNum(rtdKp?.estimated_kp),
        kp_label: typeof rtdKp?.kp === 'string' ? rtdKp.kp : null,
        gfz_kp: null as number | null,
        time_tag: typeof rtdKp?.timestamp === 'string' ? rtdKp.timestamp : null,
        source: typeof realTimeDataRaw?.source === 'string' ? realTimeDataRaw.source : 'real_time_data_feeder',
      },
      {
        subsystem: 'sero_space_weather',
        kp: toNum(seroReading?.estimated_kp) ?? toNum(seroReading?.kp_index),
        kp_label: typeof seroReading?.kp_label === 'string' ? seroReading.kp_label : null,
        gfz_kp: toNum(seroReading?.gfz_kp),
        time_tag: typeof seroReading?.time_tag === 'string' ? seroReading.time_tag : null,
        source: typeof seroReading?.source === 'string' ? seroReading.source : 'noaa_swpc_1m',
      },
      {
        subsystem: 'solar_system_collector',
        kp: toNum(collectorReading?.estimated_kp) ?? toNum(collectorReading?.kp_index),
        kp_label: typeof collectorReading?.kp_label === 'string' ? collectorReading.kp_label : null,
        gfz_kp: toNum(collectorReading?.gfz_kp),
        time_tag: typeof collectorReading?.noaa_time_tag === 'string' ? collectorReading.noaa_time_tag : null,
        source: typeof collectorReading?.source === 'string' ? collectorReading.source : 'noaa_swpc_plus_j2000_heliosphere',
      },
      {
        subsystem: 'research_solar_bridge',
        kp: toNum(resSolarKp?.noaa_kp),
        kp_label: typeof resSolarKp?.noaa_kp_label === 'string' ? resSolarKp.noaa_kp_label : null,
        gfz_kp: toNum(resSolarKp?.gfz_kp),
        time_tag: typeof resSolarKp?.noaa_time_tag === 'string' ? resSolarKp.noaa_time_tag : null,
        source: 'noaa_swpc_1m_plus_gfz',
      },
      {
        subsystem: 'solar_cme_calibration',
        kp: toNum(solarCmeSw?.kp_1m_noaa) ?? toNum(solarCmeSw?.current_kp),
        kp_label: null as string | null,
        gfz_kp: toNum(solarCmeSw?.gfz_kp),
        time_tag: typeof solarCmeSw?.kp_source_timestamp === 'string' ? solarCmeSw.kp_source_timestamp : null,
        source: 'solar_cme_harmonic_calibration',
      },
      {
        subsystem: 'dr_auris_throne_7b',
        kp: toNum(aurisThrone?.kp_index) ?? toNum(aurisKpCal?.throne_kp),
        kp_label: null as string | null,
        gfz_kp: toNum(aurisThrone?.gfz_kp_index) ?? toNum(aurisKpCal?.gfz_kp),
        time_tag: typeof aurisKpCal?.noaa_time_tag === 'string' ? aurisKpCal.noaa_time_tag : null,
        source: 'dr_auris_7b_bridge',
      },
      {
        subsystem: 'queen_metacognition',
        kp: toNum(metaKpCal?.estimated_kp) ?? toNum(metaKpCal?.kp_index),
        kp_label: typeof metaKpCal?.kp_label === 'string' ? metaKpCal.kp_label : null,
        gfz_kp: toNum(metaKpCal?.gfz_kp),
        time_tag: typeof metaKpCal?.noaa_time_tag === 'string' ? metaKpCal.noaa_time_tag : null,
        source: typeof metaKpCal?.source === 'string' ? metaKpCal.source : 'unified_solar_planetary_calibration',
      },
      {
        subsystem: 'tandem_cognitive_nexus',
        kp: toNum(tandemKpCal?.estimated_kp) ?? toNum(tandemKpCal?.kp_index),
        kp_label: typeof tandemKpCal?.kp_label === 'string' ? tandemKpCal.kp_label : null,
        gfz_kp: toNum(tandemKpCal?.gfz_kp),
        time_tag: typeof tandemKpCal?.noaa_time_tag === 'string' ? tandemKpCal.noaa_time_tag : null,
        source: typeof tandemKpCal?.source === 'string' ? tandemKpCal.source : 'tandem_cognitive_nexus',
      },
    ];

    const liveKps = kpSubsystems.map((s) => s.kp).filter((v): v is number => v !== null);
    const maxSpread = liveKps.length >= 2 ? Number((Math.max(...liveKps) - Math.min(...liveKps)).toFixed(3)) : null;
    const canonicalNoaaKp =
      toNum(resSolarKp?.noaa_kp) ??
      toNum(seroReading?.estimated_kp) ??
      toNum(rtdKp?.canonical_kp) ??
      toNum(tandemKpCal?.noaa_kp);
    const canonicalGfzKp =
      toNum(resSolarKp?.gfz_kp) ??
      toNum(seroReading?.gfz_kp) ??
      toNum(tandemKpCal?.gfz_kp);
    const canonicalConsensusKp =
      toNum(resSolarKp?.consensus_kp) ??
      toNum(seroReading?.consensus_kp) ??
      toNum(tandemKpCal?.consensus_kp) ??
      canonicalNoaaKp;
    const canonicalDivergence =
      canonicalNoaaKp != null && canonicalGfzKp != null
        ? Number(Math.abs(canonicalNoaaKp - canonicalGfzKp).toFixed(3))
        : toNum(resSolarKp?.kp_divergence);

    const unifiedKpParity = {
      available: liveKps.length > 0,
      canonical_noaa_kp: canonicalNoaaKp,
      canonical_noaa_label:
        (typeof resSolarKp?.noaa_kp_label === 'string' ? resSolarKp.noaa_kp_label : null) ??
        (typeof seroReading?.kp_label === 'string' ? seroReading.kp_label : null) ??
        (typeof rtdKp?.kp === 'string' ? rtdKp.kp : null),
      canonical_noaa_time_tag:
        (typeof resSolarKp?.noaa_time_tag === 'string' ? resSolarKp.noaa_time_tag : null) ??
        (typeof seroReading?.time_tag === 'string' ? seroReading.time_tag : null) ??
        (typeof rtdKp?.timestamp === 'string' ? rtdKp.timestamp : null),
      canonical_gfz_kp: canonicalGfzKp,
      canonical_gfz_time_tag:
        (typeof resSolarKp?.gfz_time_tag === 'string' ? resSolarKp.gfz_time_tag : null) ??
        (typeof seroReading?.gfz_time_tag === 'string' ? seroReading.gfz_time_tag : null),
      canonical_gfz_status:
        (typeof resSolarKp?.gfz_status === 'string' ? resSolarKp.gfz_status : null) ??
        (typeof tandemKpCal?.gfz_status === 'string' ? tandemKpCal.gfz_status : null),
      consensus_kp: canonicalConsensusKp,
      kp_divergence: canonicalDivergence,
      max_subsystem_spread: maxSpread,
      subsystems_reporting: liveKps.length,
      subsystems_total: kpSubsystems.length,
      parity_status: maxSpread != null && maxSpread <= 0.34 ? 'UNIFIED_CALIBRATED' : 'SYNCING_CADENCE',
      solar_wind_speed_km_s: toNum(rtdWind?.speed) ?? toNum(tandemKpCal?.solar_wind_speed_km_s),
      solar_wind_density_p_cm3: toNum(rtdWind?.density) ?? toNum(tandemKpCal?.solar_wind_density_p_cm3),
      xray_flux_w_m2: toNum(rtdXray?.flux),
      phi_clock_phase: toNum(collectorReading?.phi_clock_phase),
      lunar_illumination: toNum(collectorReading?.lunar_illumination),
      planetary_harmonic_index: toNum(collectorReading?.planetary_harmonic_index),
      subsystems: kpSubsystems,
    };

    const metacognitionCalibration = metacognitionState
      ? {
          generated_at: metacognitionState.generated_at ?? null,
          updated_at: metacognitionState.updated_at ?? null,
          unified_solar_planetary_calibration: metacognitionState.unified_solar_planetary_calibration ?? null,
          queen_metacognition_5w: metacognitionState.queen_metacognition_5w ?? null,
          seer: asRec(metacognitionState.seer)
            ? {
                grade: asRec(metacognitionState.seer)?.grade ?? null,
                unified_score: asRec(metacognitionState.seer)?.unified_score ?? null,
                action: asRec(metacognitionState.seer)?.action ?? null,
                tactical_mode: asRec(metacognitionState.seer)?.tactical_mode ?? null,
                dominant_rune: asRec(metacognitionState.seer)?.dominant_rune ?? null,
                maeshowe_gamma: asRec(metacognitionState.seer)?.maeshowe_gamma ?? null,
              }
            : null,
          lyra: asRec(metacognitionState.lyra)
            ? {
                grade: asRec(metacognitionState.lyra)?.grade ?? null,
                unified_score: asRec(metacognitionState.lyra)?.unified_score ?? null,
                action: asRec(metacognitionState.lyra)?.action ?? null,
                emotional_frequency_hz: asRec(metacognitionState.lyra)?.emotional_frequency_hz ?? null,
                emotional_zone: asRec(metacognitionState.lyra)?.emotional_zone ?? null,
                cymatics_pattern: asRec(metacognitionState.lyra)?.cymatics_pattern ?? null,
              }
            : null,
          quadrumvirate: asRec(metacognitionState.quadrumvirate)
            ? {
                passed: asRec(metacognitionState.quadrumvirate)?.passed ?? null,
                consensus_action: asRec(metacognitionState.quadrumvirate)?.consensus_action ?? null,
                alignment_score: asRec(metacognitionState.quadrumvirate)?.alignment_score ?? null,
                active_controller: asRec(metacognitionState.quadrumvirate)?.active_controller ?? null,
              }
            : null,
        }
      : null;

    res.json({
      ok: true,
      timestamp_utc: new Date().toISOString(),
      public_read_only_mirror: process.env.AUREON_PUBLIC_READ_ONLY === '1',
      data_packet_encyclopedia: encyclopedia,
      global_data_feed_audit: feedAudit,
      institutional_gap_closer: gapCloser,
      solar_cme_calibration: solarCme,
      deep_reasoning_5w: deep5w,
      validated_prediction_ledger: predLedger,
      climate_geopolitical_landscape: climateGeo,
      microstructure_bot_radar: microRadar,
      observer_collapse_matrix: observerCollapse,
      equity_energy_pressure: equityPressure,
      global_financial_state: (macroFinancial?.last_snapshot as Record<string, unknown> | undefined) ?? macroFinancial,
      emotional_ingestion_summary: emotionalCompact,
      unified_probability_backtest: unifiedBacktest,
      global_energy_flow: globalEnergyFlow,
      full_cycle_underwriter: fullCycleUnderwriter,
      leapfrog_swap_history: leapfrogSwapHistory,
      repo_legacy_unification: repoLegacyUnification,
      quantum_quackers_mesh: quantumQuackersMesh,
      nexus_earth_codex_mesh: nexusEarthCodexMesh,
      global_energy_prediction_engine: globalEnergyPredictions,
      fluid_wave_cycle_forensics: fluidWaveForensics,
      research_solar_telemetry: researchSolarTelemetry,
      outer_solar_system_observatory: outerSolarSystemObservatory,
      solar_system_harmonic_synthesis: solarSystemHarmonicSynthesis,
      dr_auris_7b_state: drAuris7bState,
      tandem_cognitive_nexus: tandemCognitiveNexus,
      metacognition_calibration: metacognitionCalibration,
      unified_kp_parity: unifiedKpParity,
    });
  });

  app.get('/api/frontier/solar-auris-observatory', async (_req: Request, res: Response) => {
    const readSafeJson = async (filePath: string): Promise<Record<string, unknown> | null> => {
      try {
        if (!fsSync.existsSync(filePath)) return null;
        const raw = await fs.readFile(filePath, 'utf-8');
        const parsed = JSON.parse(raw) as unknown;
        return parsed && typeof parsed === 'object' && !Array.isArray(parsed)
          ? (parsed as Record<string, unknown>)
          : null;
      } catch {
        return null;
      }
    };
    try {
      const [
        researchSolarTelemetry,
        outerSolarSystemObservatory,
        solarSystemHarmonicSynthesis,
        drAuris7bState,
        tandemCognitiveNexus,
        seroSpaceWeather,
        solarSystemCollector,
      ] = await Promise.all([
        readSafeJson(path.join(ROOT_DIR, 'state', 'aureon_research_solar_telemetry.json')),
        readSafeJson(path.join(ROOT_DIR, 'state', 'aureon_outer_solar_system_observatory.json')),
        readSafeJson(path.join(ROOT_DIR, 'state', 'aureon_solar_system_harmonic_synthesis.json')),
        readSafeJson(path.join(ROOT_DIR, 'state', 'aureon_dr_auris_7b_state.json')),
        readSafeJson(path.join(ROOT_DIR, 'state', 'aureon_tandem_cognitive_nexus.json')),
        readSafeJson(path.join(ROOT_DIR, 'state', 'sero_space_weather.json')),
        readSafeJson(path.join(ROOT_DIR, 'state', 'solar_system_collector.json')),
      ]);
      res.json({
        ok: true,
        timestamp_utc: new Date().toISOString(),
        research_solar_telemetry: researchSolarTelemetry,
        outer_solar_system_observatory: outerSolarSystemObservatory,
        solar_system_harmonic_synthesis: solarSystemHarmonicSynthesis,
        dr_auris_7b_state: drAuris7bState,
        tandem_cognitive_nexus: tandemCognitiveNexus,
        sero_space_weather: seroSpaceWeather,
        solar_system_collector: solarSystemCollector,
      });
    } catch {
      res.status(500).json({ ok: false, error: 'failed_to_read_solar_auris_observatory' });
    }
  });

  app.get('/api/frontier/fluid-wave-forensics', async (_req: Request, res: Response) => {
    try {
      const filePath = path.join(ROOT_DIR, 'state', 'aureon_fluid_wave_cycle_forensics.json');
      if (!fsSync.existsSync(filePath)) {
        res.json({ ok: false, available: false, fluid_wave_cycle_forensics: null });
        return;
      }
      const raw = await fs.readFile(filePath, 'utf-8');
      const parsed = JSON.parse(raw) as Record<string, unknown>;
      res.json({
        ok: true,
        available: true,
        timestamp_utc: new Date().toISOString(),
        fluid_wave_cycle_forensics: parsed,
      });
    } catch {
      res.status(500).json({ ok: false, error: 'failed_to_read_fluid_wave_cycle_forensics' });
    }
  });

  // Aureon Fusion Trading Console: real OHLCV candles, L2 depth, prediction markers & forecast cone
  app.get('/api/frontier/fusion-candles', async (req: Request, res: Response) => {
    try {
      const symbol = String(req.query.symbol ?? 'BTC/USD');
      const interval = String(req.query.interval ?? '15m');
      const limit = Number(req.query.limit ?? 96);
      const snap = organism.getSnapshot();
      const payload = await getFusionCandlesAndDepth(ROOT_DIR, snap, symbol, interval, limit);
      res.json(payload);
    } catch {
      res.status(500).json({ ok: false, error: 'failed_to_fetch_fusion_candles' });
    }
  });

  // Aureon Fusion Trading Console: multi-venue watchlist, open live & shadow trades, right/wrong prediction forensics
  app.get('/api/frontier/fusion-trading-console', async (_req: Request, res: Response) => {
    try {
      const snap = organism.getSnapshot();
      const payload = await getFusionTradingConsolePayload(ROOT_DIR, snap);
      res.json(payload);
    } catch {
      res.status(500).json({ ok: false, error: 'failed_to_build_fusion_trading_console' });
    }
  });

  app.get('/api/frontier/energy-predictions', async (_req: Request, res: Response) => {
    try {
      const filePath = path.join(ROOT_DIR, 'state', 'aureon_global_energy_prediction_engine.json');
      if (!fsSync.existsSync(filePath)) {
        res.json({ ok: false, available: false, global_energy_prediction_engine: null });
        return;
      }
      const raw = await fs.readFile(filePath, 'utf-8');
      const parsed = JSON.parse(raw) as Record<string, unknown>;
      res.json({
        ok: true,
        available: true,
        timestamp_utc: new Date().toISOString(),
        global_energy_prediction_engine: parsed,
      });
    } catch {
      res.status(500).json({ ok: false, error: 'failed_to_read_global_energy_prediction_engine' });
    }
  });

  app.get('/api/frontier/nexus-earth-codex', async (_req: Request, res: Response) => {
    try {
      const filePath = path.join(ROOT_DIR, 'state', 'aureon_nexus_earth_codex_mesh.json');
      if (!fsSync.existsSync(filePath)) {
        res.json({ ok: false, available: false, nexus_earth_codex_mesh: null });
        return;
      }
      const raw = await fs.readFile(filePath, 'utf-8');
      const parsed = JSON.parse(raw) as Record<string, unknown>;
      res.json({
        ok: true,
        available: true,
        timestamp_utc: new Date().toISOString(),
        nexus_earth_codex_mesh: parsed,
      });
    } catch {
      res.status(500).json({ ok: false, error: 'failed_to_read_nexus_earth_codex_mesh' });
    }
  });

  app.get('/api/frontier/quantum-quackers', async (_req: Request, res: Response) => {
    try {
      const filePath = path.join(ROOT_DIR, 'state', 'aureon_quantum_quackers_mesh.json');
      if (!fsSync.existsSync(filePath)) {
        res.json({ ok: false, available: false, quantum_quackers_mesh: null });
        return;
      }
      const raw = await fs.readFile(filePath, 'utf-8');
      const parsed = JSON.parse(raw) as Record<string, unknown>;
      res.json({
        ok: true,
        available: true,
        timestamp_utc: new Date().toISOString(),
        quantum_quackers_mesh: parsed,
      });
    } catch {
      res.status(500).json({ ok: false, error: 'failed_to_read_quantum_quackers_mesh' });
    }
  });

  app.get('/api/frontier/repo-unification', async (_req: Request, res: Response) => {
    try {
      const filePath = path.join(ROOT_DIR, 'state', 'aureon_repo_legacy_unification.json');
      if (!fsSync.existsSync(filePath)) {
        res.json({ ok: false, available: false, repo_legacy_unification: null });
        return;
      }
      const raw = await fs.readFile(filePath, 'utf-8');
      const parsed = JSON.parse(raw) as Record<string, unknown>;
      res.json({
        ok: true,
        available: true,
        timestamp_utc: new Date().toISOString(),
        repo_legacy_unification: parsed,
      });
    } catch {
      res.status(500).json({ ok: false, error: 'failed_to_read_repo_unification' });
    }
  });

  // Unified Global Energy Flow Ledger (category-level, all venues; aggregates only — no trade IDs or firm labels).
  app.get('/api/frontier/global-energy-flow', async (_req: Request, res: Response) => {
    const readSafeJson = async (filePath: string): Promise<Record<string, unknown> | null> => {
      try {
        if (!fsSync.existsSync(filePath)) return null;
        const raw = await fs.readFile(filePath, 'utf-8');
        const parsed = JSON.parse(raw) as unknown;
        return parsed && typeof parsed === 'object' && !Array.isArray(parsed)
          ? (parsed as Record<string, unknown>)
          : null;
      } catch {
        return null;
      }
    };
    const readHistoryTail = async (filePath: string, maxRows: number): Promise<unknown[]> => {
      try {
        if (!fsSync.existsSync(filePath)) return [];
        const raw = await fs.readFile(filePath, 'utf-8');
        const lines = raw.split(/\r?\n/).filter((line) => line.trim().length > 0);
        const rows: unknown[] = [];
        for (const line of lines.slice(-maxRows)) {
          try {
            rows.push(JSON.parse(line) as unknown);
          } catch {
            /* skip malformed history line */
          }
        }
        return rows;
      } catch {
        return [];
      }
    };

    const [energy, backtest, correlation, history] = await Promise.all([
      readSafeJson(path.join(ROOT_DIR, 'state', 'global_energy_flow.json')),
      readSafeJson(path.join(ROOT_DIR, 'state', 'unified_probability_backtest.json')),
      readSafeJson(path.join(ROOT_DIR, 'state', 'aureon_category_correlation_matrix.json')),
      readHistoryTail(path.join(ROOT_DIR, 'state', 'global_energy_flow_history.jsonl'), 120),
    ]);
    if (energy) delete energy.price_memory;

    res.json({
      ok: true,
      timestamp_utc: new Date().toISOString(),
      global_energy_flow: energy,
      unified_probability_backtest: backtest,
      category_correlation_matrix: correlation,
      history,
    });
  });

  app.post('/api/grand-unified/adapter/toggle', (req: Request, res: Response) => {
    const id = String(req.body?.id ?? '').trim();
    if (!id) {
      res.status(400).json({ error: 'adapter_id_required' });
      return;
    }
    const adapter = organism.toggleIntelligenceAdapter(id);
    if (!adapter) {
      res.status(404).json({ error: 'adapter_not_found' });
      return;
    }
    res.json({ adapter, snapshot: organism.getSnapshot() });
  });

  app.get('/api/hnc/gears', (_req: Request, res: Response) => {
    res.json(organism.getSnapshot().hncGears);
  });

  app.get('/api/telemetry/freshness', (_req: Request, res: Response) => {
    res.json(organism.getSnapshot().telemetryFreshness);
  });

  app.post('/api/telemetry/refresh-all', async (_req: Request, res: Response) => {
    const snapshot = await organism.refreshAllLiveTelemetry();
    res.json({
      ok: true,
      telemetryFreshness: snapshot.telemetryFreshness,
      snapshot,
    });
  });

  app.get('/api/network/integrity', (_req: Request, res: Response) => {
    res.json(organism.getSnapshot().networkIntegrity);
  });

  app.post('/api/network/probe', async (_req: Request, res: Response) => {
    const snapshot = await organism.probeNetworkIntegrity();
    res.json({
      ok: true,
      networkIntegrity: snapshot.networkIntegrity,
      snapshot,
    });
  });

  app.get('/api/flight-test', (_req: Request, res: Response) => {
    const snap = organism.getSnapshot();
    res.json({
      ok: snap.metacognition.operationalStatus === 'FULLY_OPERATIONAL_100',
      integrity_pct: snap.metacognition.overallIntegrityPct,
      interconnectivity_pct: snap.grandUnified.interconnectivityScorePct,
      adapters_online: snap.grandUnified.wiringMatrix.onlineWiredCount,
      adapters_total: snap.grandUnified.wiringMatrix.totalModules,
      ws_streams_connected: snap.grandUnified.wsMesh.connectedStreams,
      hnc_gears_locked: snap.hncGears.gears.filter((g) => g.status === 'ENGAGED_LOCKED').length,
      hnc_gears_total: snap.hncGears.gears.length,
      hnc_beta_stability: snap.hncGears.observer.withinIslandOfStability,
      telemetry_fresh_feeds: snap.telemetryFreshness.freshLiveCount,
      telemetry_total_feeds: snap.telemetryFreshness.totalFeeds,
      telemetry_stale_feeds: snap.telemetryFreshness.staleCount,
      zero_fake_data_verified: snap.telemetryFreshness.zeroFakeDataVerified,
      inhouse_llm_engine: snap.cognitiveCouncil.engineId,
      external_llm_dependency: snap.cognitiveCouncil.externalApiDependency,
      council_ledger_intact: snap.cognitiveCouncil.ledgerChainIntact,
      council_deliberations: snap.cognitiveCouncil.deliberationCount,
      probability_matrix_stochastic: snap.cognitiveCouncil.probabilityMatrix.markov.rowSums.every(
        (s) => Math.abs(s - 1) < 0.005
      ),
      wisdom_civilizations_online: snap.cognitiveCouncil.wisdom.civilizations.length,
      cognitive_verification_pct: snap.neuralCognition.overallCognitiveScorePct,
      ingestion_stages_verified: snap.neuralCognition.ingestionSpine.verifiedStagesCount,
      ingestion_stages_total: snap.neuralCognition.ingestionSpine.totalStagesCount,
      dominant_brainwave: snap.neuralCognition.brainwaves.dominantBand,
      awakening_index_pct: snap.neuralCognition.consciousness.awakeningIndexPct,
      deep_neurons_active: snap.neuralCognition.deepIntelligence.activeNeurons,
      deep_neurons_total: snap.neuralCognition.deepIntelligence.totalNeurons,
      mycelium_hyphae_active: snap.neuralCognition.myceliumNetwork.activeHyphae,
      mycelium_reachability_pct: snap.neuralCognition.myceliumNetwork.crossHiveReachabilityPct,
      silicon_eeg_chain_intact: snap.siliconElectrophysiology.chainIntact,
      silicon_eeg_chain_length: snap.siliconElectrophysiology.chainLength,
      silicon_eeg_hold_locked: snap.siliconElectrophysiology.governanceHoldLocked,
      silicon_genome_chain_intact: snap.siliconGenome.chainIntact,
      silicon_genome_genes_indexed: snap.siliconGenome.latestPacket.total_genes_indexed,
      silicon_genome_p53_passed: snap.siliconGenome.latestPacket.p53_checkpoint_passed,
      silicon_genome_frameshift_detected: snap.siliconGenome.latestPacket.frameshift_detected,
      epistemic_hypotheses_verified: snap.metacognition.hypotheses.filter((h) => h.verdict === 'VERIFIED').length,
      epistemic_hypotheses_total: snap.metacognition.hypotheses.length,
      layers_operational: snap.metacognition.layerMatrix.filter((l) => l.status === 'OPERATIONAL_100').length,
      layers_total: snap.metacognition.layerMatrix.length,
      dag_valid: snap.metacognition.dependencyDagValid,
      soul_protection: snap.metacognition.soulProtection,
      faculty_ledgers_verified: snap.metacognition.facultyLedgers.filter((f) => f.integrityStatus === 'VERIFIED').length,
      receipt_sha256: snap.metacognition.diagnosticReceiptSha256,
    });
  });

  app.get('/api/terminal-state', (_req: Request, res: Response) => {
    const snap = organism.getSnapshot();
    res.json({
      organism_active: snap.organismActive,
      trading_mode: snap.tradingMode,
      release_boundary: snap.releaseBoundary,
      portfolio: snap.portfolio,
      cycle: snap.cycle,
    });
  });

  // Work queue CRUD
  app.get('/api/items', (_req: Request, res: Response) => {
    res.json({ items: tasks, summary: summarizeTasks() });
  });

  app.post('/api/items', (req: Request, res: Response) => {
    const title = String(req.body?.title ?? '').trim();
    const owner = String(req.body?.owner ?? '').trim();
    const statusRaw = String(req.body?.status ?? 'queued');
    const status = (['ready', 'in_progress', 'queued', 'done'].includes(statusRaw)
      ? statusRaw
      : 'queued') as TaskItem['status'];
    if (!title || !owner) {
      res.status(400).json({ error: 'title_and_owner_required' });
      return;
    }
    taskCounter += 1;
    const item: TaskItem = {
      id: `task-${String(taskCounter).padStart(3, '0')}`,
      title,
      owner,
      status,
      created_at: new Date().toISOString(),
    };
    tasks.unshift(item);
    res.status(201).json({ item, summary: summarizeTasks() });
  });

  app.patch('/api/items/:id', (req: Request, res: Response) => {
    const item = tasks.find((t) => t.id === req.params.id);
    if (!item) {
      res.status(404).json({ error: 'not_found' });
      return;
    }
    const statusRaw = String(req.body?.status ?? '');
    if (['ready', 'in_progress', 'queued', 'done'].includes(statusRaw)) {
      item.status = statusRaw as TaskItem['status'];
    }
    res.json({ item, summary: summarizeTasks() });
  });

  app.delete('/api/items/:id', (req: Request, res: Response) => {
    const idx = tasks.findIndex((t) => t.id === req.params.id);
    if (idx === -1) {
      res.status(404).json({ error: 'not_found' });
      return;
    }
    tasks.splice(idx, 1);
    res.json({ ok: true, summary: summarizeTasks() });
  });

  // Mind Hub / In-House AureonLLM & Cognitive Council prompt router
  app.get('/api/thoughts', (_req: Request, res: Response) => {
    ensureThoughtsSeeded();
    res.json({ thoughts });
  });

  app.post('/api/thoughts', (req: Request, res: Response) => {
    const prompt = String(req.body?.message ?? '').trim();
    if (!prompt) {
      res.status(400).json({ error: 'message_required' });
      return;
    }
    ensureThoughtsSeeded();

    const validVoices: AureonCouncilVoiceId[] = [
      'queen',
      'council',
      'architect',
      'vault',
      'miner',
      'scout',
      'lover',
    ];
    const rawVoice = String(req.body?.voice ?? '');
    const requestedVoice: AureonCouncilVoiceId | undefined = validVoices.includes(
      rawVoice as AureonCouncilVoiceId
    )
      ? (rawVoice as AureonCouncilVoiceId)
      : undefined;

    thoughtCounter += 1;
    const userEntry: ThoughtEntry = {
      id: `thought-${String(thoughtCounter).padStart(3, '0')}`,
      author: 'operator',
      route: 'operator-command',
      voice: requestedVoice,
      message: prompt,
      verdict: 'QUEUED',
      timestamp: new Date().toISOString(),
    };

    const lower = prompt.toLowerCase();
    let routeOverride: string | undefined;
    let actionPrefix = '';

    // Preserve real organism control commands first, then reason over resulting live state via In-House AureonLLM
    if (lower === 'launch' || lower.startsWith('launch ') || lower.startsWith('wake ')) {
      organism.launchAll('full-paper');
      routeOverride = 'master-launcher -> AureonLLM';
      actionPrefix = 'Master Launcher verified all runnable organs active across 12 layers. ';
    } else if (lower === 'stop' || lower === 'halt' || lower.startsWith('stop organism')) {
      organism.stopAll();
      routeOverride = 'master-launcher -> AureonLLM';
      actionPrefix = 'Master Launcher halted active organism loops on operator command. ';
    } else if (
      lower.includes('audit') ||
      lower.includes('repair') ||
      lower.includes('self-test')
    ) {
      const repair = organism.runSelfRepairSweep(true);
      routeOverride = 'organ/self_questioning_ai -> AureonLLM';
      actionPrefix = `Metacognitive sweep #${repair.sweeps} completed (${repair.healedThisSweep.length} healed). `;
    } else if (lower.includes('dream') || lower.includes('consolidate')) {
      const { dreamResult } = organism.runNeuralDreamCycle();
      routeOverride = 'organ/queen_neuron_v2 -> AureonLLM';
      actionPrefix = `Dream Cycle #${dreamResult.dreamCyclesCompleted} consolidated ${dreamResult.replayedSamples} telemetry engrams (MSE ${dreamResult.lossBefore.toFixed(4)} -> ${dreamResult.lossAfter.toFixed(4)}). `;
    } else if (
      lower.includes('brainwave') ||
      lower.includes('mycelium') ||
      lower.includes('neural') ||
      lower.includes('pathway')
    ) {
      const snap = organism.verifyCognitivePipeline(false);
      routeOverride = 'organ/queen_mind -> AureonLLM';
      actionPrefix = `Verified ${snap.neuralCognition.ingestionSpine.verifiedStagesCount}/9 ingestion-to-cognition stages, EEG ${snap.neuralCognition.brainwaves.dominantBand} (${snap.neuralCognition.brainwaves.dominantFrequencyHz.toFixed(2)} Hz), and ${snap.neuralCognition.myceliumNetwork.activeHyphae}/24 Hebbian Mycelium hyphae. `;
    }

    const llmResult = organism.queryAureonLlm(prompt, requestedVoice);
    const brainEntry = ledgerEntryToThoughtEntry(llmResult.entry, routeOverride);
    if (actionPrefix) {
      brainEntry.message = `${actionPrefix}${brainEntry.message}`;
    }

    thoughts.unshift(brainEntry, userEntry);
    if (thoughts.length > 40) thoughts.length = 40;
    res.status(201).json({
      thoughts: [brainEntry, userEntry],
      ledgerEntry: llmResult.entry,
      snapshot: llmResult.snapshot,
    });
  });

  // Guarded Public MCP JSON-RPC endpoint
  app.all('/mcp', (req: Request, res: Response) => {
    if (req.method !== 'POST') {
      res.status(405).json({ error: 'Method Not Allowed — use POST JSON-RPC 2.0' });
      return;
    }
    const snap = organism.getSnapshot();
    const { id = 1, method, params = {} } = req.body ?? {};
    if (method === 'initialize') {
      res.json({
        jsonrpc: '2.0',
        id,
        result: { serverInfo: { name: 'aureon-public', version: '1.30.0' }, open_plan_through: 2 },
      });
      return;
    }
    if (method === 'tools/list') {
      res.json({
        jsonrpc: '2.0',
        id,
        result: {
          tools: [
            { name: 'hnc_reality_step', stage: 1 },
            { name: 'qgita_analyze', stage: 2 },
            { name: 'auris_coherence', stage: 2 },
          ],
        },
      });
      return;
    }
    if (method === 'tools/call') {
      const name = String(params?.name ?? '');
      if (name === 'hnc_reality_step') {
        res.json({
          jsonrpc: '2.0',
          id,
          result: {
            coherence: snap.brain.coherence,
            lambda_last: snap.brain.lambda,
            state: snap.brain.fieldState,
            enable_multiverse: snap.brain.multiverseEnabled,
          },
        });
        return;
      }
      if (name === 'qgita_analyze') {
        res.json({
          jsonrpc: '2.0',
          id,
          result: { ftcp_count: snap.brain.qgitaFtcpCount, detection_rate: 'HOLD', status: 'complete' },
        });
        return;
      }
      if (name === 'auris_coherence') {
        res.json({
          jsonrpc: '2.0',
          id,
          result: {
            nodes: snap.brain.aurisNodes.map((n) => ({ name: n.name, coherence: n.coherence, state: n.state })),
            trade_readiness: 'PAPER_ONLY',
          },
        });
        return;
      }
    }
    res.status(400).json({ jsonrpc: '2.0', id, error: { code: -32601, message: 'Unsupported MCP method' } });
  });

  // Repo Docs Explorer
  app.get('/api/repo/docs', async (_req: Request, res: Response) => {
    try {
      res.json({ docs: await listRepoDocs() });
    } catch {
      res.status(500).json({ error: 'failed_to_index_docs' });
    }
  });

  app.get('/api/repo/doc', async (req: Request, res: Response) => {
    const requested = String(req.query.path ?? '').trim();
    const docs = await listRepoDocs();
    const matched = docs.find((d) => d.path === requested);
    if (!matched) {
      res.status(404).json({ error: 'doc_not_found' });
      return;
    }
    const resolved = path.resolve(ROOT_DIR, matched.path);
    if (!resolved.startsWith(ROOT_DIR)) {
      res.status(403).json({ error: 'forbidden_path' });
      return;
    }
    try {
      const content = await fs.readFile(resolved, 'utf-8');
      res.json({ path: matched.path, name: matched.name, content: content.slice(0, 60000) });
    } catch {
      res.status(500).json({ error: 'failed_to_read_doc' });
    }
  });

  // RSS Proxy
  app.get('/api/rss', async (req: Request, res: Response) => {
    const url = String(req.query.url ?? '').trim();
    if (!url || !isSafeExternalUrl(url)) {
      res.status(400).json({ error: 'Invalid url' });
      return;
    }
    try {
      const upstream = await fetch(url, { headers: { 'user-agent': 'NewsProxy/1.0' }, signal: AbortSignal.timeout(8000) });
      if (!upstream.ok) {
        res.status(upstream.status).json({ error: 'Upstream error' });
        return;
      }
      const xml = await upstream.text();
      const items = [...xml.matchAll(/<item>([\s\S]*?)<\/item>/g)].slice(0, 25).map((m) => {
        const b = m[1];
        const pick = (tag: string) => (b.match(new RegExp(`<${tag}>([\\s\\S]*?)<\\/${tag}>`, 'i')) || [])[1]?.trim();
        return { title: pick('title'), link: pick('link'), pubDate: pick('pubDate') };
      });
      res.json({ items });
    } catch {
      res.status(500).json({ error: 'Fetch failed' });
    }
  });

  let viteClose: (() => Promise<void>) | null = null;
  let viteReadyPromise: Promise<unknown> = Promise.resolve();

  if (process.env.NODE_ENV !== 'production') {
    app.head('/', (_req: Request, res: Response) => {
      res.status(200).end();
    });

    // Initialize Vite asynchronously with ws: false & hmr: false so port 3000 binds immediately and port 24678 is never opened
    const viteReady = (async () => {
      const { createServer: createViteServer } = await import('vite');
      const vite = await createViteServer({
        server: { middlewareMode: true, hmr: false, ws: false },
        appType: 'spa',
      });
      viteClose = () => vite.close();
      return vite.middlewares;
    })();
    viteReadyPromise = viteReady;

    app.use(async (req, res, next) => {
      try {
        const middlewares = await viteReady;
        middlewares(req, res, next);
      } catch (err) {
        next(err);
      }
    });
  } else {
    const distDir = path.join(ROOT_DIR, 'dist');
    app.use(express.static(distDir));
    app.get('*', (_req: Request, res: Response) => {
      res.sendFile(path.join(distDir, 'index.html'));
    });
  }

  const bindHost = (process.env.HOST || '').trim();
  const onListening = () => {
    console.log(
      `Aureon OS Unified Autonomous Organism listening on http://${bindHost || 'localhost'}:${PORT}`
    );
    // Warm up organism engine only after Vite middleware has initialized so cold-start HTTP probes never contend for CPU
    void viteReadyPromise.finally(() => {
      setTimeout(() => {
        void ensureOrganism();
      }, 100);
    });
  };
  const httpServer = bindHost ? app.listen(PORT, bindHost, onListening) : app.listen(PORT, onListening);

  let shuttingDown = false;
  const shutdownGracefully = () => {
    if (shuttingDown) return;
    shuttingDown = true;

    const forceExitTimer = setTimeout(() => {
      process.exit(0);
    }, 250);
    forceExitTimer.unref();

    for (const client of sseClients) {
      try {
        client.end();
      } catch {
        // ignore closed socket
      }
    }
    sseClients.clear();

    organismInstance?.shutdown();
    void viteClose?.();
    httpServer.closeAllConnections?.();
    httpServer.close(() => {
      process.exit(0);
    });
  };

  process.once('SIGTERM', shutdownGracefully);
  process.once('SIGINT', shutdownGracefully);
}

createApp().catch((err) => {
  console.error('Failed to start Aureon OS:', err);
  process.exit(1);
});
