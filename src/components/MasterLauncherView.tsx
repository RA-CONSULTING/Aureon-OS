import { useMemo, useState } from 'react';
import { Play, RotateCcw, Search, Square } from 'lucide-react';
import type { OrganismSnapshot } from '../types';

interface MasterLauncherViewProps {
  snapshot: OrganismSnapshot;
  busy: boolean;
  onLaunch: (mode: 'full-paper' | 'guarded') => Promise<void>;
  onStop: () => Promise<void>;
  onToggleComponent: (name: string) => Promise<void>;
}

const KIND_FILTERS = [
  { id: 'all', label: 'All' },
  { id: 'organ', label: 'Organs' },
  { id: 'faculty', label: 'Faculties' },
  { id: 'infra', label: 'Deps & Compose' },
  { id: 'control', label: 'Seats & Loops' },
  { id: 'blocked', label: 'Safety Gated / Stopped' },
] as const;

type FilterId = (typeof KIND_FILTERS)[number]['id'];

export function MasterLauncherView({
  snapshot,
  busy,
  onLaunch,
  onStop,
  onToggleComponent,
}: MasterLauncherViewProps) {
  const [filter, setFilter] = useState<FilterId>('all');
  const [query, setQuery] = useState('');
  const [togglingName, setTogglingName] = useState<string | null>(null);

  const kindCounts = useMemo(() => {
    let organ = 0;
    let faculty = 0;
    let infra = 0;
    let control = 0;
    let blocked = 0;
    for (const c of snapshot.components) {
      if (c.kind === 'organ') organ += 1;
      else if (c.kind === 'faculty') faculty += 1;
      else if (['env_deps', 'python_deps', 'node_deps', 'docker_deps', 'stdio', 'compose'].includes(c.kind)) infra += 1;
      else if (['seat', 'repair', 'coder', 'dashboards'].includes(c.kind)) control += 1;
      if (c.status === 'blocked' || c.status === 'stopped' || c.status === 'standby') blocked += 1;
    }
    return {
      all: snapshot.components.length,
      organ,
      faculty,
      infra,
      control,
      blocked,
    };
  }, [snapshot.components]);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return snapshot.components.filter((c) => {
      if (filter === 'organ' && c.kind !== 'organ') return false;
      if (filter === 'faculty' && c.kind !== 'faculty') return false;
      if (
        filter === 'infra' &&
        !['env_deps', 'python_deps', 'node_deps', 'docker_deps', 'stdio', 'compose'].includes(c.kind)
      ) {
        return false;
      }
      if (filter === 'control' && !['seat', 'repair', 'coder', 'dashboards'].includes(c.kind)) {
        return false;
      }
      if (filter === 'blocked' && c.status !== 'blocked' && c.status !== 'stopped' && c.status !== 'standby') {
        return false;
      }
      if (!q) return true;
      return (
        c.name.toLowerCase().includes(q) ||
        c.layer.toLowerCase().includes(q) ||
        c.reason.toLowerCase().includes(q)
      );
    });
  }, [snapshot.components, filter, query]);

  async function handleToggle(name: string) {
    setTogglingName(name);
    try {
      await onToggleComponent(name);
    } finally {
      setTogglingName(null);
    }
  }

  return (
    <div className="space-y-6">
      {/* Master Launcher Brand Glass Control Header */}
      <section className="aureon-glass-hero p-6">
        <div aria-hidden="true" className="aureon-specular-gold pointer-events-none absolute inset-x-0 top-0 h-px" />
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h2 className="text-lg font-semibold text-[#edf4f7]">
              Aureon Master Launcher — {snapshot.summary.totalComponents}-Component Dependency Catalog ({snapshot.metacognition.overallIntegrityPct}% Operational)
            </h2>
            <p className="mt-1 text-xs text-[#8ea6b5]">
              Boots bootstrap dependencies, seats, {kindCounts.organ} live organs, {kindCounts.faculty} faculty recorders, autonomous self-repair loops, and unified dashboards in canonical DAG order.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              disabled={busy}
              onClick={() => void onLaunch('full-paper')}
              className="inline-flex items-center gap-1.5 whitespace-nowrap rounded-md bg-[#e5be67] px-4 py-2 text-xs font-semibold text-[#061119] transition hover:bg-[#f0ce81] disabled:opacity-50"
            >
              <Play className="h-3.5 w-3.5" />
              Launch All Systems
            </button>
            <button
              type="button"
              disabled={busy}
              onClick={() => void onLaunch('guarded')}
              className="inline-flex items-center gap-1.5 whitespace-nowrap rounded-md border border-[#2a4255] bg-[#0f202e] px-3.5 py-2 text-xs font-medium text-[#edf4f7] transition hover:border-[#4fd1b5] disabled:opacity-50"
            >
              <RotateCcw className="h-3.5 w-3.5" />
              Guarded Profile
            </button>
            <button
              type="button"
              disabled={busy}
              onClick={() => void onStop()}
              className="inline-flex items-center gap-1.5 whitespace-nowrap rounded-md border border-[#2a4255] bg-[#061119] px-3.5 py-2 text-xs font-medium text-[#c2d4df] transition hover:border-rose-400/60 hover:text-rose-200 disabled:opacity-50"
            >
              <Square className="h-3.5 w-3.5" />
              Stop All
            </button>
          </div>
        </div>

        {/* Filter & Search Toolbar */}
        <div className="mt-5 flex flex-wrap items-center justify-between gap-3 border-t border-[#1a2f40] pt-4">
          <div className="flex flex-wrap items-center gap-1 rounded-md bg-[#061119] p-1">
            {KIND_FILTERS.map((item) => (
              <button
                key={item.id}
                type="button"
                onClick={() => setFilter(item.id)}
                className={`whitespace-nowrap rounded px-3 py-1.5 text-xs font-medium transition ${
                  filter === item.id
                    ? 'bg-[#173042] text-[#edf4f7]'
                    : 'text-[#8ea6b5] hover:text-[#edf4f7]'
                }`}
              >
                {item.label} ({kindCounts[item.id]})
              </button>
            ))}
          </div>

          <div className="relative w-full sm:w-64">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-3.5 w-3.5 text-[#6f8a9c]" />
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Filter component or layer..."
              className="w-full rounded-md border border-[#1f3649] bg-[#061119] py-2 pl-9 pr-3 text-xs text-[#edf4f7] placeholder-[#6f8a9c] focus:border-[#4fd1b5] focus:outline-none"
            />
          </div>
        </div>
      </section>

      {/* Full Master Launcher Live Health Table */}
      <section className="overflow-hidden rounded-lg border border-[#1a2f40] bg-[#0b1823]">
        <div className="overflow-x-auto">
          <table className="w-full min-w-[900px] border-collapse text-left text-xs">
            <thead>
              <tr className="border-b border-[#1a2f40] bg-[#08131d] text-[#8ea6b5]">
                <th className="py-3 pl-5 pr-3 font-medium">#</th>
                <th className="py-3 pr-4 font-medium">Component</th>
                <th className="py-3 pr-4 font-medium">Layer</th>
                <th className="py-3 pr-4 font-medium">Status</th>
                <th className="py-3 pr-4 text-right font-medium">PID / Port</th>
                <th className="py-3 pr-4 text-right font-medium">Cycles</th>
                <th className="py-3 pr-4 font-medium">Runtime Reason</th>
                <th className="py-3 pl-2 pr-5 text-right font-medium">Control</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#132433]">
              {filtered.map((comp) => {
                const statusColor =
                  comp.status === 'running'
                    ? 'text-[#4fd1b5]'
                    : comp.status === 'standby'
                      ? 'text-[#e5be67]'
                      : comp.status === 'blocked'
                        ? 'text-amber-400'
                        : 'text-[#6f8a9c]';
                return (
                  <tr key={comp.name} className="hover:bg-[#0f202e]/60">
                    <td className="py-2.5 pl-5 pr-3 font-mono tabular-nums text-[#6f8a9c]">
                      {comp.order}
                    </td>
                    <td className="py-2.5 pr-4 font-mono font-medium text-[#edf4f7]">
                      {comp.name}
                    </td>
                    <td className="py-2.5 pr-4 text-[#8ea6b5]">{comp.layer}</td>
                    <td className={`py-2.5 pr-4 font-mono uppercase ${statusColor}`}>
                      {comp.status === 'blocked' ? 'paper-gated' : comp.status}
                    </td>
                    <td className="py-2.5 pr-4 text-right font-mono tabular-nums text-[#8ea6b5]">
                      {comp.pid ? `pid ${comp.pid}` : '—'}
                      {comp.port ? ` · :${comp.port}` : ''}
                    </td>
                    <td className="py-2.5 pr-4 text-right font-mono tabular-nums text-[#edf4f7]">
                      {comp.cycles}
                    </td>
                    <td className="max-w-md py-2.5 pr-4 text-[#a9bfcd]">{comp.reason}</td>
                    <td className="py-2.5 pl-2 pr-5 text-right">
                      <button
                        type="button"
                        disabled={togglingName === comp.name}
                        onClick={() => void handleToggle(comp.name)}
                        className="whitespace-nowrap rounded border border-[#243d50] bg-[#061119] px-2.5 py-1 font-mono text-[11px] text-[#edf4f7] transition hover:border-[#4fd1b5] disabled:opacity-50"
                      >
                        {comp.status === 'blocked'
                          ? 'Verify Gate'
                          : comp.status === 'running'
                            ? 'Stop'
                            : 'Start'}
                      </button>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
