import { useEffect, useMemo, useState, type FormEvent } from 'react';
import { FileText, Plus, Search, Trash2 } from 'lucide-react';
import type { RepoDocMeta, TaskItem, TaskSummary } from '../types';

const STATUS_CYCLE: Record<TaskItem['status'], TaskItem['status']> = {
  queued: 'in_progress',
  in_progress: 'ready',
  ready: 'done',
  done: 'queued',
};

export function OperationsDocsView() {
  const [items, setItems] = useState<TaskItem[]>([]);
  const [summary, setSummary] = useState<TaskSummary>({
    total: 0,
    ready: 0,
    in_progress: 0,
    queued: 0,
    done: 0,
  });
  const [title, setTitle] = useState('');
  const [owner, setOwner] = useState('Coding Organism');

  const [docs, setDocs] = useState<RepoDocMeta[]>([]);
  const [docQuery, setDocQuery] = useState('');
  const [docCategory, setDocCategory] = useState<string>('ALL');
  const [selectedDoc, setSelectedDoc] = useState('docs/whitepapers/HNC_UNIFIED_WHITE_PAPER.md');
  const [docContent, setDocContent] = useState('');
  const [loadingDoc, setLoadingDoc] = useState(false);

  async function loadTasks() {
    const res = await fetch('/api/items');
    if (res.ok) {
      const data = await res.json();
      setItems(data.items ?? []);
      if (data.summary) setSummary(data.summary);
    }
  }

  useEffect(() => {
    void loadTasks();
    fetch('/api/repo/docs')
      .then((r) => r.json())
      .then((d) => {
        const list: RepoDocMeta[] = d.docs ?? [];
        setDocs(list);
        if (list.length > 0 && !list.some((x) => x.path === 'docs/whitepapers/HNC_UNIFIED_WHITE_PAPER.md')) {
          setSelectedDoc(list[0].path);
        }
      })
      .catch(() => setDocs([]));
  }, []);

  useEffect(() => {
    if (!selectedDoc) return;
    setLoadingDoc(true);
    fetch(`/api/repo/doc?path=${encodeURIComponent(selectedDoc)}`)
      .then((r) => r.json())
      .then((d) => setDocContent(d.content ?? 'Document unavailable.'))
      .catch(() => setDocContent('Document unavailable.'))
      .finally(() => setLoadingDoc(false));
  }, [selectedDoc]);

  async function handleAddTask(e: FormEvent) {
    e.preventDefault();
    if (!title.trim() || !owner.trim()) return;
    const res = await fetch('/api/items', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ title: title.trim(), owner: owner.trim(), status: 'queued' }),
    });
    if (res.ok) {
      setTitle('');
      await loadTasks();
    }
  }

  async function handleCycle(item: TaskItem) {
    await fetch(`/api/items/${encodeURIComponent(item.id)}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ status: STATUS_CYCLE[item.status] }),
    });
    await loadTasks();
  }

  async function handleDelete(id: string) {
    await fetch(`/api/items/${encodeURIComponent(id)}`, { method: 'DELETE' });
    await loadTasks();
  }

  const docCategories = useMemo(() => {
    const set = new Set<string>();
    for (const d of docs) set.add(d.category);
    return ['ALL', ...Array.from(set)];
  }, [docs]);

  const filteredDocs = useMemo(() => {
    const q = docQuery.trim().toLowerCase();
    return docs.filter((d) => {
      if (docCategory !== 'ALL' && d.category !== docCategory) return false;
      if (!q) return true;
      return (
        d.name.toLowerCase().includes(q) ||
        d.path.toLowerCase().includes(q) ||
        d.category.toLowerCase().includes(q)
      );
    });
  }, [docs, docQuery, docCategory]);

  return (
    <div className="space-y-6">
      {/* Operator Brand Glass Task Queue */}
      <section className="aureon-glass-hero p-6">
        <div aria-hidden="true" className="aureon-specular-gold pointer-events-none absolute inset-x-0 top-0 h-px" />
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#24435a]/50 pb-4">
          <div>
            <h2 className="text-base font-semibold text-[#edf4f7]">
              Coding Organism &amp; Operator Work Queue
            </h2>
            <p className="mt-0.5 text-xs text-[#8ea6b5]">
              {summary.total} tasks · {summary.ready} ready · {summary.in_progress} in progress · {summary.queued} queued
            </p>
          </div>
        </div>

        <form onSubmit={handleAddTask} className="mt-4 grid grid-cols-1 gap-2.5 sm:grid-cols-12">
          <input
            type="text"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="Queue a new organism task or coding objective..."
            required
            className="rounded-md border border-[#22394c] bg-[#061119] px-3 py-2 text-xs text-[#edf4f7] placeholder-[#6f8a9c] focus:border-[#4fd1b5] focus:outline-none sm:col-span-6"
          />
          <input
            type="text"
            value={owner}
            onChange={(e) => setOwner(e.target.value)}
            placeholder="Owner organ"
            required
            className="rounded-md border border-[#22394c] bg-[#061119] px-3 py-2 text-xs text-[#edf4f7] placeholder-[#6f8a9c] focus:border-[#4fd1b5] focus:outline-none sm:col-span-4"
          />
          <button
            type="submit"
            className="inline-flex items-center justify-center gap-1.5 rounded-md bg-[#e5be67] px-4 py-2 text-xs font-semibold text-[#061119] hover:bg-[#f0ce81] sm:col-span-2"
          >
            <Plus className="h-3.5 w-3.5" />
            Queue
          </button>
        </form>

        <div className="mt-4 divide-y divide-[#132433]">
          {items.map((item) => (
            <div key={item.id} className="flex items-center justify-between gap-3 py-2.5 text-xs">
              <div className="min-w-0">
                <div className="truncate font-medium text-[#edf4f7]">{item.title}</div>
                <div className="mt-0.5 font-mono text-[11px] text-[#6f8a9c]">
                  {item.id} · {item.owner}
                </div>
              </div>
              <div className="flex shrink-0 items-center gap-2">
                <button
                  type="button"
                  onClick={() => void handleCycle(item)}
                  className="rounded border border-[#22394c] bg-[#061119] px-2.5 py-1 font-mono text-[10px] uppercase text-[#4fd1b5] hover:border-[#4fd1b5]"
                >
                  {item.status}
                </button>
                <button
                  type="button"
                  onClick={() => void handleDelete(item.id)}
                  aria-label={`Remove ${item.title}`}
                  className="rounded p-1 text-[#6f8a9c] hover:text-rose-300"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* Repository Docs Explorer */}
      <section className="grid grid-cols-1 gap-6 xl:grid-cols-12">
        <div className="rounded-lg border border-[#1a2f40] bg-[#0b1823] p-5 xl:col-span-4">
          <div className="text-sm font-semibold text-[#edf4f7]">
            Repository Architecture &amp; Runbooks ({docs.length})
          </div>
          <div className="relative mt-3">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-3.5 w-3.5 text-[#6f8a9c]" />
            <input
              type="text"
              value={docQuery}
              onChange={(e) => setDocQuery(e.target.value)}
              placeholder="Search repository docs & white papers..."
              className="w-full rounded-md border border-[#22394c] bg-[#061119] py-2 pl-9 pr-3 text-xs text-[#edf4f7] placeholder-[#6f8a9c] focus:border-[#4fd1b5] focus:outline-none"
            />
          </div>
          <div className="mt-2.5 flex flex-wrap gap-1">
            {docCategories.map((cat) => (
              <button
                key={cat}
                type="button"
                onClick={() => setDocCategory(cat)}
                className={`rounded border px-2 py-0.5 font-mono text-[10px] transition ${
                  docCategory === cat
                    ? 'border-[#4fd1b5] bg-[#12303c] text-[#4fd1b5]'
                    : 'border-[#1a2f40] bg-[#061119] text-[#8ea6b5] hover:text-[#edf4f7]'
                }`}
              >
                {cat}
              </button>
            ))}
          </div>
          <ul className="mt-3 max-h-[420px] divide-y divide-[#132433] overflow-y-auto pr-1">
            {filteredDocs.map((doc) => (
              <li key={doc.path}>
                <button
                  type="button"
                  onClick={() => setSelectedDoc(doc.path)}
                  className={`flex w-full items-center gap-2 py-2.5 text-left text-xs transition ${
                    doc.path === selectedDoc
                      ? 'font-semibold text-[#e5be67]'
                      : 'text-[#a9bfcd] hover:text-[#edf4f7]'
                  }`}
                >
                  <FileText className="h-3.5 w-3.5 shrink-0 text-[#4fd1b5]" />
                  <span className="min-w-0 truncate">
                    <span className="block truncate">{doc.name}</span>
                    {doc.path !== doc.name && (
                      <span className="block truncate font-mono text-[10px] font-normal text-[#6f8a9c]">
                        {doc.path}
                      </span>
                    )}
                  </span>
                </button>
              </li>
            ))}
          </ul>
        </div>

        <div className="rounded-lg border border-[#1a2f40] bg-[#0b1823] p-5 xl:col-span-8">
          <div className="flex items-center justify-between border-b border-[#1a2f40] pb-3">
            <code className="text-xs font-semibold text-[#4fd1b5]">{selectedDoc}</code>
            <span className="text-[11px] text-[#8ea6b5]">Read-only repository source</span>
          </div>
          {loadingDoc ? (
            <div className="py-12 text-center text-xs text-[#8ea6b5]">Loading document...</div>
          ) : (
            <pre className="mt-4 max-h-[440px] overflow-auto whitespace-pre-wrap break-words rounded bg-[#061119] p-4 font-mono text-xs leading-relaxed text-[#d7e5ec]">
              {docContent}
            </pre>
          )}
        </div>
      </section>
    </div>
  );
}
