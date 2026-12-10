import { Fragment, useMemo, useState, type FormEvent } from 'react';
import {
  ArrowDownRight,
  ArrowUpRight,
  Check,
  Copy,
  Plus,
  RefreshCw,
  Search,
  ShieldCheck,
  X,
} from 'lucide-react';
import type { OrganismSnapshot, WhaleBotSignal } from '../types';
import { BtcHydroPipelinePanel } from './BtcHydroPipelinePanel';

interface TradingOrcaViewProps {
  snapshot: OrganismSnapshot;
  onPlacePaperOrder: (payload: {
    exchange: 'Kraken' | 'Binance' | 'Alpaca' | 'Capital';
    symbol: string;
    side: 'LONG' | 'SHORT';
    qty: number;
  }) => Promise<void>;
  onClosePosition: (id: string) => Promise<void>;
  onRefreshWhaleProofs: () => Promise<void>;
}

export function TradingOrcaView({
  snapshot,
  onPlacePaperOrder,
  onClosePosition,
  onRefreshWhaleProofs,
}: TradingOrcaViewProps) {
  const { portfolio } = snapshot;
  const [exchange, setExchange] = useState<'Kraken' | 'Binance' | 'Alpaca' | 'Capital'>('Kraken');
  const [symbol, setSymbol] = useState('BTC/USD');
  const [side, setSide] = useState<'LONG' | 'SHORT'>('LONG');
  const [qty, setQty] = useState('0.1');
  const [submitting, setSubmitting] = useState(false);

  const [sonarQuery, setSonarQuery] = useState('');
  const [refreshingProof, setRefreshingProof] = useState(false);
  const [expandedProofId, setExpandedProofId] = useState<string | null>(null);
  const [copiedId, setCopiedId] = useState<string | null>(null);

  const filteredSignals = useMemo(() => {
    const q = sonarQuery.trim().toLowerCase();
    if (!q) return portfolio.whaleSignals;
    return portfolio.whaleSignals.filter(
      (s) =>
        s.primaryTradeId.toLowerCase().includes(q) ||
        s.tradeIds.some((id) => id.toLowerCase().includes(q)) ||
        s.firm.toLowerCase().includes(q) ||
        s.symbol.toLowerCase().includes(q) ||
        s.receiptHash.toLowerCase().includes(q)
    );
  }, [portfolio.whaleSignals, sonarQuery]);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    const numericQty = Number(qty);
    if (!Number.isFinite(numericQty) || numericQty <= 0) return;
    setSubmitting(true);
    try {
      await onPlacePaperOrder({ exchange, symbol, side, qty: numericQty });
    } finally {
      setSubmitting(false);
    }
  }

  async function handleRefreshProof() {
    setRefreshingProof(true);
    try {
      await onRefreshWhaleProofs();
    } finally {
      setRefreshingProof(false);
    }
  }

  async function handleCopyReceipt(sig: WhaleBotSignal) {
    const proofPayload = {
      venue: sig.venue,
      pair: sig.pair,
      symbol: sig.symbol,
      primary_trade_id: sig.primaryTradeId,
      verified_trade_ids: sig.tradeIds,
      receipt_sha256: sig.receiptHash,
      proof_source: sig.proofSource,
      proof_endpoint: sig.proofEndpoint,
      fills: sig.fills,
      behavioral_firm_attribution: {
        firm: sig.firm,
        office: sig.office,
        pattern: sig.pattern,
        confidence: sig.confidence,
        basis: sig.attributionBasis,
        exchange_identifies_counterparty: sig.exchangeIdentifiesFirm,
      },
    };
    try {
      await navigator.clipboard.writeText(JSON.stringify(proofPayload, null, 2));
      setCopiedId(sig.id);
      setTimeout(() => setCopiedId((curr) => (curr === sig.id ? null : curr)), 1800);
    } catch {
      // Clipboard unavailable in restricted context
    }
  }

  return (
    <div className="space-y-6">
      {/* Portfolio KPIs */}
      <section className="grid grid-cols-1 gap-px overflow-hidden rounded-lg border border-[#1a2f40] bg-[#1a2f40] sm:grid-cols-2 lg:grid-cols-4">
        <div className="bg-[#0b1823] p-5">
          <div className="text-xs text-[#8ea6b5]">
            {snapshot.tradingMode.startsWith('live/')
              ? 'Live Multi-Exchange Equity'
              : 'Paper Portfolio Equity'}
          </div>
          <div className="mt-2 font-mono text-2xl font-semibold tabular-nums text-[#edf4f7]">
            ${portfolio.totalEquityUsd.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
          </div>
          <div className="mt-1 text-xs text-[#8ea6b5]">
            {snapshot.tradingMode.startsWith('live/')
              ? snapshot.tradingMode
              : 'Paper mode · Live public quotes'}
          </div>
        </div>

        <div className="bg-[#0b1823] p-5">
          <div className="text-xs text-[#8ea6b5]">Cash Available</div>
          <div className="mt-2 font-mono text-2xl font-semibold tabular-nums text-[#edf4f7]">
            ${portfolio.cashAvailableUsd.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
          </div>
          <div className="mt-1 text-xs text-[#8ea6b5]">
            {snapshot.tradingMode.startsWith('live/')
              ? '45% Capital reserve + $2 Alpaca reserve · Single-executor lock'
              : 'Margin stress buffer nominal'}
          </div>
        </div>

        <div className="bg-[#0b1823] p-5">
          <div className="text-xs text-[#8ea6b5]">Open Unrealized P&amp;L</div>
          <div
            className={`mt-2 font-mono text-2xl font-semibold tabular-nums ${
              portfolio.pnlTotalUsd >= 0 ? 'text-[#4fd1b5]' : 'text-rose-400'
            }`}
          >
            {portfolio.pnlTotalUsd >= 0 ? '+' : ''}${portfolio.pnlTotalUsd.toFixed(2)}
          </div>
          <div className="mt-1 font-mono text-xs tabular-nums text-[#8ea6b5]">
            Today: {portfolio.pnlTodayUsd >= 0 ? '+' : ''}${portfolio.pnlTodayUsd.toFixed(2)}
          </div>
        </div>

        <div className="bg-[#0b1823] p-5">
          <div className="text-xs text-[#8ea6b5]">Avalanche Harvester Treasury</div>
          <div className="mt-2 font-mono text-2xl font-semibold tabular-nums text-[#e5be67]">
            ${portfolio.harvesterTreasuryUsd.toFixed(2)}
          </div>
          <div className="mt-1 text-xs text-[#8ea6b5]">10% realized profit reserve</div>
        </div>
      </section>

      {/* Live BTC Hydrodynamic Flow & 20-Second Probability Pipeline (Scanner 528 -> Kelly -> Unified Margin) */}
      <BtcHydroPipelinePanel hydro={snapshot.btcHydro} />

      {/* Orca Command Center: Whale & Firm Sonar with Verified Trade ID Proofs */}
      <section className="rounded-lg border border-[#1a2f40] bg-[#0b1823] p-6">
        <div className="flex flex-wrap items-start justify-between gap-4 border-b border-[#1a2f40] pb-4">
          <div>
            <h2 className="flex items-center gap-2 text-base font-semibold text-[#edf4f7]">
              <ShieldCheck className="h-4 w-4 text-[#4fd1b5]" />
              Orca Command Center — Whale &amp; Firm Sonar (Verified Trade ID Ledger)
            </h2>
            <p className="mt-1 text-xs text-[#8ea6b5]">
              Every row binds real Kraken, Coinbase, and Bitstamp public exchange <code className="text-[#4fd1b5]">trade_id</code> prints (with SHA-256 receipt hash) against behavioral firm fingerprint attribution. Public exchange feeds are anonymous and do not legally disclose counterparty firm identity.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <div className="relative">
              <Search className="pointer-events-none absolute left-2.5 top-2.5 h-3.5 w-3.5 text-[#6f8a9c]" />
              <input
                type="text"
                value={sonarQuery}
                onChange={(e) => setSonarQuery(e.target.value)}
                placeholder="Search Trade ID or firm..."
                className="w-52 rounded-md border border-[#22394c] bg-[#061119] py-2 pl-8 pr-3 text-xs text-[#edf4f7] placeholder-[#6f8a9c] focus:border-[#4fd1b5] focus:outline-none"
              />
            </div>
            <button
              type="button"
              disabled={refreshingProof}
              onClick={() => void handleRefreshProof()}
              className="inline-flex items-center gap-1.5 whitespace-nowrap rounded-md border border-[#2a4559] bg-[#0f202e] px-3 py-2 text-xs font-medium text-[#edf4f7] transition hover:border-[#4fd1b5] disabled:opacity-50"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${refreshingProof ? 'animate-spin' : ''}`} />
              {refreshingProof ? 'Fetching Prints...' : 'Refresh Trade IDs'}
            </button>
          </div>
        </div>

        {filteredSignals.length === 0 ? (
          <div className="py-10 text-center text-xs text-[#8ea6b5]">
            {portfolio.whaleSignals.length === 0
              ? 'Pulling live verified trade IDs from Kraken public Trades API...'
              : 'No trade ID receipts match your filter.'}
          </div>
        ) : (
          <div className="mt-2 overflow-x-auto">
            <table className="w-full min-w-[920px] border-collapse text-left text-xs">
              <thead>
                <tr className="border-b border-[#1a2f40] text-[#8ea6b5]">
                  <th className="py-2.5 pr-4 font-medium">Verified Exchange Trade ID(s)</th>
                  <th className="py-2.5 pr-4 font-medium">Venue / Pair</th>
                  <th className="py-2.5 pr-4 font-medium">Execution</th>
                  <th className="py-2.5 pr-4 text-right font-medium">Executed Value</th>
                  <th className="py-2.5 pr-4 font-medium">Attributed Firm (Behavioral)</th>
                  <th className="py-2.5 pr-4 font-medium">Receipt Hash</th>
                  <th className="py-2.5 text-right font-medium">Proof</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#132433]">
                {filteredSignals.map((sig) => {
                  const isExpanded = expandedProofId === sig.id;
                  return (
                    <Fragment key={sig.id}>
                      <tr className="hover:bg-[#0f202e]/60">
                        <td className="py-3 pr-4 font-mono tabular-nums">
                          <div className="font-semibold text-[#4fd1b5]">#{sig.primaryTradeId}</div>
                          {sig.tradeIds.length > 1 && (
                            <div className="mt-0.5 text-[11px] text-[#8ea6b5]">
                              +{sig.tradeIds.length - 1} clustered fills ({sig.tradeIds[sig.tradeIds.length - 1]})
                            </div>
                          )}
                        </td>
                        <td className="py-3 pr-4">
                          <div className="font-semibold text-[#edf4f7]">{sig.symbol}</div>
                          <div className="mt-0.5 font-mono text-[11px] text-[#6f8a9c]">
                            {sig.venue} · {sig.pair}
                          </div>
                        </td>
                        <td className="py-3 pr-4 font-mono text-[11px]">
                          <span className={sig.side === 'BUY' ? 'text-[#4fd1b5]' : 'text-rose-400'}>
                            {sig.side} {sig.orderType}
                          </span>
                          <div className="mt-0.5 tabular-nums text-[#8ea6b5]">
                            {new Date(sig.executedAt).toLocaleTimeString('en-GB', { hour12: false })} UTC
                          </div>
                        </td>
                        <td className="py-3 pr-4 text-right font-mono tabular-nums">
                          <div className="font-semibold text-[#edf4f7]">
                            ${sig.impactUsd.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
                          </div>
                          <div className="mt-0.5 text-[11px] text-[#8ea6b5]">
                            {sig.totalVolume} @ ${sig.price.toLocaleString()}
                          </div>
                        </td>
                        <td className="py-3 pr-4">
                          <div className="font-medium text-[#e5be67]">
                            {sig.firm} <span className="font-mono text-[11px] text-[#8ea6b5]">({Math.round(sig.confidence * 100)}% inferred)</span>
                          </div>
                          <div className="mt-0.5 text-[11px] text-[#8ea6b5]">
                            {sig.pattern} · {sig.office}
                          </div>
                        </td>
                        <td className="py-3 pr-4 font-mono text-[11px] tabular-nums text-[#8ea6b5]">
                          {sig.receiptHash}
                        </td>
                        <td className="py-3 text-right">
                          <button
                            type="button"
                            onClick={() => setExpandedProofId(isExpanded ? null : sig.id)}
                            className="whitespace-nowrap rounded border border-[#243d50] bg-[#061119] px-2.5 py-1 font-mono text-[11px] text-[#edf4f7] transition hover:border-[#4fd1b5]"
                          >
                            {isExpanded ? 'Hide Proof' : 'Inspect Proof'}
                          </button>
                        </td>
                      </tr>

                      {isExpanded && (
                        <tr className="bg-[#061119]">
                          <td colSpan={7} className="p-4">
                            <div className="flex flex-wrap items-start justify-between gap-4 border-b border-[#142635] pb-3">
                              <div className="space-y-1 text-xs">
                                <div className="font-semibold text-[#edf4f7]">
                                  Trade ID Provenance Receipt · SHA-256 <code className="text-[#4fd1b5]">{sig.receiptHash}</code>
                                </div>
                                <div className="font-mono text-[11px] text-[#8ea6b5]">
                                  Source: {sig.proofSource} · Trade IDs: {sig.tradeIds.map((id) => `#${id}`).join(', ')}
                                </div>
                                <div className="text-[11px] text-amber-300">
                                  Evidence split: Trade IDs above are verified {sig.venue} exchange executions. Firm name (“{sig.firm}”) is a behavioral fingerprint attribution — public exchange feeds never expose legal counterparty names.
                                </div>
                              </div>

                              <button
                                type="button"
                                onClick={() => void handleCopyReceipt(sig)}
                                className="inline-flex items-center gap-1.5 whitespace-nowrap rounded border border-[#2a4559] bg-[#0b1823] px-3 py-1.5 font-mono text-[11px] text-[#edf4f7] hover:border-[#4fd1b5]"
                              >
                                {copiedId === sig.id ? (
                                  <>
                                    <Check className="h-3.5 w-3.5 text-[#4fd1b5]" />
                                    Copied JSON
                                  </>
                                ) : (
                                  <>
                                    <Copy className="h-3.5 w-3.5" />
                                    Copy Proof JSON
                                  </>
                                )}
                              </button>
                            </div>

                            <div className="mt-3 overflow-x-auto">
                              <table className="w-full border-collapse text-left font-mono text-[11px]">
                                <thead>
                                  <tr className="border-b border-[#142635] text-[#6f8a9c]">
                                    <th className="py-1.5 pr-4">{sig.venue} Trade ID</th>
                                    <th className="py-1.5 pr-4">Side / Type</th>
                                    <th className="py-1.5 pr-4 text-right">Price</th>
                                    <th className="py-1.5 pr-4 text-right">Volume</th>
                                    <th className="py-1.5 pr-4 text-right">Notional USD</th>
                                    <th className="py-1.5 text-right">Executed UTC</th>
                                  </tr>
                                </thead>
                                <tbody className="divide-y divide-[#10202e]">
                                  {sig.fills.map((fill) => (
                                    <tr key={fill.tradeId}>
                                      <td className="py-1.5 pr-4 text-[#4fd1b5]">#{fill.tradeId}</td>
                                      <td className="py-1.5 pr-4 text-[#edf4f7]">
                                        {fill.side} {fill.orderType}
                                      </td>
                                      <td className="py-1.5 pr-4 text-right tabular-nums text-[#edf4f7]">
                                        ${fill.price.toLocaleString(undefined, { minimumFractionDigits: 2 })}
                                      </td>
                                      <td className="py-1.5 pr-4 text-right tabular-nums text-[#a9bfcd]">
                                        {fill.volume}
                                      </td>
                                      <td className="py-1.5 pr-4 text-right tabular-nums text-[#edf4f7]">
                                        ${fill.notionalUsd.toLocaleString(undefined, { minimumFractionDigits: 2 })}
                                      </td>
                                      <td className="py-1.5 text-right tabular-nums text-[#8ea6b5]">
                                        {fill.executedAt}
                                      </td>
                                    </tr>
                                  ))}
                                </tbody>
                              </table>
                            </div>

                            <div className="mt-3 font-mono text-[11px] text-[#6f8a9c] break-all">
                              Verify endpoint: {sig.proofEndpoint}
                            </div>
                          </td>
                        </tr>
                      )}
                    </Fragment>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {/* Live Multi-Exchange Public Feed Strip */}
      <section className="rounded-lg border border-[#1a2f40] bg-[#0b1823] p-5">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#1a2f40] pb-3">
          <h2 className="text-sm font-semibold text-[#edf4f7]">Multi-Exchange Market Stream</h2>
          <span className="text-xs text-[#8ea6b5]">
            Kraken · Binance · Alpaca · Capital (real orders blocked without API keys)
          </span>
        </div>

        <div className="mt-3 grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-5">
          {portfolio.tickers.map((tk) => (
            <div key={tk.symbol} className="rounded border border-[#172b3b] bg-[#061119] p-3.5">
              <div className="flex items-center justify-between text-xs">
                <span className="font-semibold text-[#edf4f7]">{tk.symbol}</span>
                <span className="text-[11px] text-[#8ea6b5]">{tk.exchange}</span>
              </div>
              <div className="mt-1.5 font-mono text-lg font-semibold tabular-nums text-[#edf4f7]">
                {tk.price > 0
                  ? `$${tk.price.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`
                  : 'Connecting...'}
              </div>
              <div className="mt-1 flex items-center justify-between font-mono text-[11px] tabular-nums">
                <span className={tk.change24hPct >= 0 ? 'text-[#4fd1b5]' : 'text-rose-400'}>
                  {tk.price > 0 ? `${tk.change24hPct >= 0 ? '+' : ''}${tk.change24hPct.toFixed(2)}%` : 'Live WS'}
                </span>
                <span className="text-[#6f8a9c]">{tk.price > 0 ? `${tk.spreadBps} bps` : 'syncing'}</span>
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* Active Positions + Paper Order Ticket */}
      <section className="grid grid-cols-1 gap-6 xl:grid-cols-12">
        <div className="rounded-lg border border-[#1a2f40] bg-[#0b1823] p-5 xl:col-span-8">
          <div className="flex items-center justify-between border-b border-[#1a2f40] pb-3">
            <h2 className="text-sm font-semibold text-[#edf4f7]">
              Active Paper Positions ({portfolio.positions.length})
            </h2>
            <span className="font-mono text-xs text-[#e5be67]">COST BASIS TRACKER ACTIVE</span>
          </div>

          {portfolio.positions.length === 0 ? (
            <div className="py-10 text-center text-xs text-[#8ea6b5]">
              No open paper positions. Submit an order on the right to open a tracked paper position.
            </div>
          ) : (
            <div className="mt-2 overflow-x-auto">
              <table className="w-full min-w-[680px] border-collapse text-left text-xs">
                <thead>
                  <tr className="border-b border-[#1a2f40] text-[#8ea6b5]">
                    <th className="py-2.5 pr-3 font-medium">Venue</th>
                    <th className="py-2.5 pr-3 font-medium">Symbol</th>
                    <th className="py-2.5 pr-3 font-medium">Side</th>
                    <th className="py-2.5 pr-3 text-right font-medium">Qty</th>
                    <th className="py-2.5 pr-3 text-right font-medium">Entry</th>
                    <th className="py-2.5 pr-3 text-right font-medium">Current</th>
                    <th className="py-2.5 pr-3 text-right font-medium">P&amp;L</th>
                    <th className="py-2.5 text-right font-medium">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#132433]">
                  {portfolio.positions.map((pos) => (
                    <tr key={pos.id} className="hover:bg-[#0f202e]/60">
                      <td className="py-2.5 pr-3 text-[#8ea6b5]">{pos.exchange}</td>
                      <td className="py-2.5 pr-3 font-mono font-semibold text-[#edf4f7]">
                        {pos.symbol}
                      </td>
                      <td className="py-2.5 pr-3 font-mono">
                        <span
                          className={`inline-flex items-center gap-0.5 ${
                            pos.side === 'LONG' ? 'text-[#4fd1b5]' : 'text-rose-400'
                          }`}
                        >
                          {pos.side === 'LONG' ? (
                            <ArrowUpRight className="h-3.5 w-3.5" />
                          ) : (
                            <ArrowDownRight className="h-3.5 w-3.5" />
                          )}
                          {pos.side}
                        </span>
                      </td>
                      <td className="py-2.5 pr-3 text-right font-mono tabular-nums text-[#edf4f7]">
                        {pos.qty}
                      </td>
                      <td className="py-2.5 pr-3 text-right font-mono tabular-nums text-[#8ea6b5]">
                        ${pos.entryPrice.toLocaleString(undefined, { minimumFractionDigits: 2 })}
                      </td>
                      <td className="py-2.5 pr-3 text-right font-mono tabular-nums text-[#edf4f7]">
                        ${pos.currentPrice.toLocaleString(undefined, { minimumFractionDigits: 2 })}
                      </td>
                      <td
                        className={`py-2.5 pr-3 text-right font-mono tabular-nums ${
                          pos.pnlUsd >= 0 ? 'text-[#4fd1b5]' : 'text-rose-400'
                        }`}
                      >
                        {pos.pnlUsd >= 0 ? '+' : ''}${pos.pnlUsd.toFixed(2)} ({pos.pnlPct >= 0 ? '+' : ''}
                        {pos.pnlPct.toFixed(2)}%)
                      </td>
                      <td className="py-2.5 text-right">
                        {pos.id.startsWith('live-') ? (
                          <span className="inline-flex items-center rounded border border-[#1e4d48] bg-[#0e2a29] px-2 py-0.5 font-mono text-[10px] font-semibold text-[#4fd1b5]">
                            LIVE BROKER
                          </span>
                        ) : (
                          <button
                            type="button"
                            onClick={() => void onClosePosition(pos.id)}
                            className="inline-flex items-center gap-1 rounded border border-[#243d50] px-2 py-1 text-[11px] text-[#c2d4df] hover:border-rose-400/60 hover:text-rose-200"
                          >
                            <X className="h-3 w-3" />
                            Close
                          </button>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

        {/* Paper Order Simulator */}
        <div className="rounded-lg border border-[#1a2f40] bg-[#0b1823] p-5 xl:col-span-4">
          <h2 className="text-sm font-semibold text-[#edf4f7]">Paper Order Ticket</h2>
          <p className="mt-1 text-xs text-[#8ea6b5]">
            Routes live-priced paper order intents through organ/unified_market_trader without touching real exchange funds.
          </p>

          <form onSubmit={handleSubmit} className="mt-4 space-y-3 text-xs">
            <label className="block">
              <span className="text-[#8ea6b5]">Venue</span>
              <select
                value={exchange}
                onChange={(e) => setExchange(e.target.value as 'Kraken' | 'Binance' | 'Alpaca' | 'Capital')}
                className="mt-1 w-full rounded-md border border-[#22394c] bg-[#061119] px-3 py-2 text-[#edf4f7] focus:border-[#4fd1b5] focus:outline-none"
              >
                <option value="Kraken">Kraken</option>
                <option value="Binance">Binance</option>
                <option value="Alpaca">Alpaca</option>
                <option value="Capital">Capital</option>
              </select>
            </label>

            <label className="block">
              <span className="text-[#8ea6b5]">Instrument</span>
              <select
                value={symbol}
                onChange={(e) => setSymbol(e.target.value)}
                className="mt-1 w-full rounded-md border border-[#22394c] bg-[#061119] px-3 py-2 font-mono text-[#edf4f7] focus:border-[#4fd1b5] focus:outline-none"
              >
                {portfolio.tickers.map((tk) => (
                  <option key={tk.symbol} value={tk.symbol}>
                    {tk.symbol} ({tk.price > 0 ? `$${tk.price.toLocaleString()}` : 'Connecting...'})
                  </option>
                ))}
              </select>
            </label>

            <div className="grid grid-cols-2 gap-2">
              <button
                type="button"
                onClick={() => setSide('LONG')}
                className={`rounded-md border py-2 font-mono font-semibold transition ${
                  side === 'LONG'
                    ? 'border-[#4fd1b5] bg-[#123036] text-[#4fd1b5]'
                    : 'border-[#1f3649] bg-[#061119] text-[#8ea6b5]'
                }`}
              >
                LONG
              </button>
              <button
                type="button"
                onClick={() => setSide('SHORT')}
                className={`rounded-md border py-2 font-mono font-semibold transition ${
                  side === 'SHORT'
                    ? 'border-rose-400 bg-rose-500/15 text-rose-300'
                    : 'border-[#1f3649] bg-[#061119] text-[#8ea6b5]'
                }`}
              >
                SHORT
              </button>
            </div>

            <label className="block">
              <span className="text-[#8ea6b5]">Quantity</span>
              <input
                type="number"
                step="any"
                min="0.001"
                value={qty}
                onChange={(e) => setQty(e.target.value)}
                required
                className="mt-1 w-full rounded-md border border-[#22394c] bg-[#061119] px-3 py-2 font-mono text-[#edf4f7] focus:border-[#4fd1b5] focus:outline-none"
              />
            </label>

            <button
              type="submit"
              disabled={submitting}
              className="inline-flex w-full items-center justify-center gap-1.5 rounded-md bg-[#e5be67] px-4 py-2.5 text-xs font-semibold text-[#061119] transition hover:bg-[#f0ce81] disabled:opacity-50"
            >
              <Plus className="h-3.5 w-3.5" />
              {submitting ? 'Routing Paper Intent...' : 'Submit Paper Order'}
            </button>
          </form>
        </div>
      </section>

      {/* Exchange Adapter Readiness */}
      <section className="rounded-lg border border-[#1a2f40] bg-[#0b1823] p-5">
        <div className="flex items-center justify-between border-b border-[#1a2f40] pb-3">
          <h3 className="text-sm font-semibold text-[#edf4f7]">Exchange Adapter Readiness</h3>
          <span
            className={`font-mono text-xs ${
              portfolio.exchanges.some((e) => e.orderGate === 'LIVE_ARMED' || e.credentials === 'configured_env')
                ? 'text-[#4fd1b5]'
                : 'text-amber-400'
            }`}
          >
            {portfolio.exchanges.some((e) => e.orderGate === 'LIVE_ARMED')
              ? `REAL ORDERS ARMED · ${portfolio.exchanges.filter((e) => e.orderGate === 'LIVE_ARMED').length}/4 EXCHANGES LIVE`
              : portfolio.exchanges.some((e) => e.credentials === 'configured_env')
                ? `VAULT KEYS VERIFIED · ${portfolio.exchanges.filter((e) => e.credentials === 'configured_env').length}/4 LIVE TELEMETRY MIRROR`
                : 'ENV KEYS UNSET · PAPER ONLY'}
          </span>
        </div>
        <div className="mt-2 grid grid-cols-1 gap-4 md:grid-cols-2">
          {portfolio.exchanges.map((ex) => (
            <div key={ex.exchange} className="border-b border-[#132433] pb-3 text-xs last:border-b-0">
              <div className="flex items-center justify-between">
                <span className="font-semibold text-[#edf4f7]">{ex.exchange}</span>
                <span className="font-mono text-[11px] text-[#4fd1b5]">
                  {ex.credentials === 'configured_env' ? 'ENV READY' : ex.feedHealth} · {ex.orderGate}
                </span>
              </div>
              <p className="mt-1 text-[#8ea6b5]">{ex.role}</p>
              {ex.readOnlyBalanceSummary && (
                <p className="mt-1 text-[11px] text-[#a9bfcd]">{ex.readOnlyBalanceSummary}</p>
              )}
              <div className="mt-1 font-mono text-[11px] text-[#6f8a9c]">
                {ex.channels.join(' · ')}
              </div>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
