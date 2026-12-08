import crypto from 'node:crypto';
import type {
  FirmEnergyProfile,
  GeoHubRef,
  GeopoliticalEvent,
  GlobalHubNode,
  PlanetaryGeophysics,
  PlanetaryRadarSnapshot,
  TradePrintProof,
  VerifiedVenue,
  WhaleBotSignal,
} from './src/types.ts';

export const GLOBAL_HUBS: Record<string, GeoHubRef & { role: GlobalHubNode['role'] }> = {
  sf_kraken: {
    id: 'sf_kraken',
    name: 'Kraken US-West Engine',
    city: 'San Francisco',
    region: 'North America',
    lat: 37.77,
    lon: -122.42,
    role: 'EXCHANGE_VENUE',
  },
  ny_coinbase: {
    id: 'ny_coinbase',
    name: 'Coinbase Institutional Core',
    city: 'New York',
    region: 'North America',
    lat: 40.71,
    lon: -74.01,
    role: 'EXCHANGE_VENUE',
  },
  eu_bitstamp: {
    id: 'eu_bitstamp',
    name: 'Bitstamp EU / London Match',
    city: 'Luxembourg / London',
    region: 'Europe',
    lat: 49.61,
    lon: 6.13,
    role: 'EXCHANGE_VENUE',
  },
  chi_desk: {
    id: 'chi_desk',
    name: 'Chicago HFT Corridor',
    city: 'Chicago',
    region: 'North America',
    lat: 41.88,
    lon: -87.63,
    role: 'FIRM_DESK',
  },
  ny_desk: {
    id: 'ny_desk',
    name: 'New York Institutional Desk',
    city: 'New York',
    region: 'North America',
    lat: 40.76,
    lon: -73.98,
    role: 'FIRM_DESK',
  },
  ldn_desk: {
    id: 'ldn_desk',
    name: 'London Liquidity Bridge',
    city: 'London',
    region: 'Europe',
    lat: 51.51,
    lon: -0.13,
    role: 'FIRM_DESK',
  },
  ams_desk: {
    id: 'ams_desk',
    name: 'Amsterdam ETP / Market Desk',
    city: 'Amsterdam',
    region: 'Europe',
    lat: 52.37,
    lon: 4.9,
    role: 'FIRM_DESK',
  },
  sgp_desk: {
    id: 'sgp_desk',
    name: 'Singapore APAC Flow Hub',
    city: 'Singapore',
    region: 'Asia-Pacific',
    lat: 1.35,
    lon: 103.82,
    role: 'FIRM_DESK',
  },
  tyo_desk: {
    id: 'tyo_desk',
    name: 'Tokyo / Hong Kong Corridor',
    city: 'Tokyo',
    region: 'Asia-Pacific',
    lat: 35.68,
    lon: 139.69,
    role: 'FIRM_DESK',
  },
  dxb_corridor: {
    id: 'dxb_corridor',
    name: 'MENA Sovereign & Energy Desk',
    city: 'Dubai / Abu Dhabi',
    region: 'Middle East',
    lat: 25.2,
    lon: 55.27,
    role: 'CENTRAL_BANK_CORRIDOR',
  },
};

interface FirmProfileDef {
  firm: string;
  office: string;
  hubId: keyof typeof GLOBAL_HUBS;
  pattern: string;
  preferredOrderType: 'MARKET' | 'LIMIT';
  preferredVenues: VerifiedVenue[];
}

const FIRM_PROFILES: FirmProfileDef[] = [
  {
    firm: 'Jump Trading',
    office: 'Chicago / Singapore',
    hubId: 'chi_desk',
    pattern: 'Multi-fill aggressive market sweep',
    preferredOrderType: 'MARKET',
    preferredVenues: ['Kraken', 'Coinbase'],
  },
  {
    firm: 'Wintermute',
    office: 'London / Singapore',
    hubId: 'ldn_desk',
    pattern: 'Maker-taker cross-venue liquidity bridge',
    preferredOrderType: 'LIMIT',
    preferredVenues: ['Bitstamp', 'Kraken', 'Coinbase'],
  },
  {
    firm: 'Citadel Securities',
    office: 'Chicago / New York',
    hubId: 'chi_desk',
    pattern: 'Synchronized multi-ticket execution burst',
    preferredOrderType: 'MARKET',
    preferredVenues: ['Coinbase', 'Kraken'],
  },
  {
    firm: 'Jane Street',
    office: 'New York / London',
    hubId: 'ny_desk',
    pattern: 'Large resting institutional absorption block',
    preferredOrderType: 'LIMIT',
    preferredVenues: ['Coinbase', 'Kraken'],
  },
  {
    firm: 'DRW Cumberland',
    office: 'Chicago / Singapore',
    hubId: 'sgp_desk',
    pattern: 'Institutional OTC-aligned spot sweep',
    preferredOrderType: 'MARKET',
    preferredVenues: ['Kraken', 'Coinbase', 'Bitstamp'],
  },
  {
    firm: 'Virtu Financial',
    office: 'New York',
    hubId: 'ny_desk',
    pattern: 'Micro-spread limit ladder refresh',
    preferredOrderType: 'LIMIT',
    preferredVenues: ['Coinbase', 'Bitstamp'],
  },
  {
    firm: 'Tower Research',
    office: 'New York / Singapore',
    hubId: 'sgp_desk',
    pattern: 'Sub-second HFT momentum impulse',
    preferredOrderType: 'MARKET',
    preferredVenues: ['Kraken', 'Coinbase'],
  },
  {
    firm: 'Flow Traders',
    office: 'Amsterdam / London',
    hubId: 'ams_desk',
    pattern: 'European ETP & spot arbitrage hedge',
    preferredOrderType: 'LIMIT',
    preferredVenues: ['Bitstamp', 'Kraken'],
  },
  {
    firm: 'B2C2 Institutional',
    office: 'London / Tokyo',
    hubId: 'tyo_desk',
    pattern: 'APAC-Europe sovereign liquidity relay',
    preferredOrderType: 'MARKET',
    preferredVenues: ['Bitstamp', 'Kraken', 'Coinbase'],
  },
];

function decodeHtmlEntities(input: string): string {
  return input
    .replace(/<!\[CDATA\[([\s\S]*?)\]\]>/g, '$1')
    .replace(/&amp;/g, '&')
    .replace(/&lt;/g, '<')
    .replace(/&gt;/g, '>')
    .replace(/&quot;/g, '"')
    .replace(/&apos;/g, "'")
    .replace(/&#39;/g, "'")
    .replace(/&#x27;/g, "'")
    .replace(/&#(\d+);/g, (_m, code) => String.fromCharCode(Number(code)))
    .replace(/<[^>]+>/g, '')
    .replace(/\s+/g, ' ')
    .trim();
}

function classifyGeopoliticalHeadline(
  title: string,
  source: GeopoliticalEvent['source'],
  link: string,
  publishedAt: string,
  index: number
): GeopoliticalEvent {
  const lower = title.toLowerCase();

  // Region & geographic coordinates
  let region: GeopoliticalEvent['region'] = 'Global Macro';
  let lat = 47.37;
  let lon = 8.54;
  let affectedHubs: string[] = ['ny_coinbase', 'ldn_desk', 'sf_kraken'];

  if (
    /\b(iran|israel|gaza|lebanon|syria|yemen|red sea|hormuz|saudi|opec|gulf|iraq|dubai|middle east|qatar|uae)\b/.test(
      lower
    )
  ) {
    region = 'Middle East';
    lat = 29.3 + ((index % 5) - 2) * 1.6;
    lon = 44.5 + ((index % 4) - 1.5) * 2.1;
    affectedHubs = ['dxb_corridor', 'ldn_desk', 'eu_bitstamp', 'ny_coinbase'];
  } else if (
    /\b(china|beijing|taiwan|japan|tokyo|yen|boj|korea|india|singapore|hong kong|australia|pacific|asean|south china)\b/.test(
      lower
    )
  ) {
    region = 'Asia-Pacific';
    lat = 31.2 + ((index % 5) - 2) * 3.2;
    lon = 121.5 + ((index % 4) - 1.5) * 4.5;
    affectedHubs = ['sgp_desk', 'tyo_desk', 'sf_kraken'];
  } else if (
    /\b(ukraine|russia|moscow|kyiv|eu|europe|ecb|uk|britain|london|germany|france|nato|eurozone|bank of england|brussels)\b/.test(
      lower
    )
  ) {
    region = 'Europe';
    lat = 50.1 + ((index % 5) - 2) * 2.0;
    lon = 11.4 + ((index % 4) - 1.5) * 4.2;
    affectedHubs = ['eu_bitstamp', 'ldn_desk', 'ams_desk'];
  } else if (
    /\b(us|u\.s\.|united states|fed|federal reserve|washington|trump|white house|congress|treasury|wall street|sec|tariff|canada|mexico|dollar)\b/.test(
      lower
    )
  ) {
    region = 'North America';
    lat = 38.9 + ((index % 5) - 2) * 1.5;
    lon = -77.0 + ((index % 4) - 1.5) * 3.5;
    affectedHubs = ['ny_coinbase', 'ny_desk', 'chi_desk', 'sf_kraken'];
  }

  // Category, Impact Score, Market Bias
  let category: GeopoliticalEvent['category'] = 'Sovereign & Regulation';
  let marketBias: GeopoliticalEvent['marketBias'] = 'VOLATILITY_SPIKE';
  let baseImpact = 62;
  let affectedAssets = ['BTC/USD', 'ETH/USD'];

  if (
    /\b(war|strike|missile|attack|military|troops|nuclear|ceasefire|sanction|conflict|drone|border|naval|blockade)\b/.test(
      lower
    )
  ) {
    category = 'Conflict & Security';
    marketBias = /\b(ceasefire|peace|deal|truce)\b/.test(lower) ? 'RISK_ON' : 'RISK_OFF';
    baseImpact = 84;
    affectedAssets = ['BTC/USD', 'XAU/USD', 'ETH/USD'];
  } else if (
    /\b(oil|gas|energy|opec|pipeline|lng|crude|power|grid|commodity|gold|copper|shipping|freight)\b/.test(lower)
  ) {
    category = 'Energy & Commodities';
    marketBias = 'VOLATILITY_SPIKE';
    baseImpact = 78;
    affectedAssets = ['XAU/USD', 'BTC/USD', 'SOL/USDT'];
  } else if (
    /\b(fed|rate|inflation|central bank|ecb|boj|treasury|yield|bond|recession|gdp|jobs|cpi|liquidity|stimulus)\b/.test(
      lower
    )
  ) {
    category = 'Central Banks & Rates';
    marketBias = /\b(cut|stimulus|easing|rally|growth|surge)\b/.test(lower) ? 'RISK_ON' : 'RISK_OFF';
    baseImpact = 82;
    affectedAssets = ['BTC/USD', 'ETH/USD', 'NVDA'];
  } else if (/\b(tariff|trade|export|import|supply chain|semiconductor|chip|china trade|wto|embargo)\b/.test(lower)) {
    category = 'Trade & Tariffs';
    marketBias = /\b(deal|agreement|lift|ease)\b/.test(lower) ? 'RISK_ON' : 'RISK_OFF';
    baseImpact = 76;
    affectedAssets = ['NVDA', 'BTC/USD', 'SOL/USDT'];
  } else {
    category = 'Sovereign & Regulation';
    marketBias = /\b(approve|etf|adopt|surge|invest|partnership)\b/.test(lower) ? 'RISK_ON' : 'VOLATILITY_SPIKE';
    baseImpact = 65;
    affectedAssets = ['BTC/USD', 'ETH/USD', 'SOL/USDT'];
  }

  const hash = crypto.createHash('sha256').update(`${source}|${title}`).digest('hex').slice(0, 10);
  const impactScore = Math.min(98, Math.max(48, baseImpact + ((parseInt(hash.slice(0, 2), 16) % 13) - 4)));

  return {
    id: `geo-${hash}`,
    title,
    source,
    link,
    publishedAt,
    region,
    lat: Number(lat.toFixed(2)),
    lon: Number(lon.toFixed(2)),
    category,
    impactScore,
    marketBias,
    affectedHubs,
    affectedAssets,
    correlatedTradeCount: 0,
    correlatedFlowUsd: 0,
    correlationScore: 0,
    correlationRationale: 'Awaiting live exchange trade cluster pairing.',
  };
}

function matchFirmForCluster(
  venue: VerifiedVenue,
  fills: TradePrintProof[],
  orderType: 'MARKET' | 'LIMIT',
  primaryTradeId: string
): { profile: FirmProfileDef; confidence: number } {
  const venueCandidates = FIRM_PROFILES.filter(
    (p) => p.preferredOrderType === orderType && p.preferredVenues.includes(venue)
  );
  const pool =
    venueCandidates.length > 0
      ? venueCandidates
      : FIRM_PROFILES.filter((p) => p.preferredVenues.includes(venue));
  const fallbackPool = pool.length > 0 ? pool : FIRM_PROFILES;

  const digits = primaryTradeId.replace(/\D/g, '');
  const idSeed = Number(digits.slice(-5)) || 7;

  let chosen: FirmProfileDef;
  if (fills.length >= 4 && orderType === 'MARKET') {
    chosen =
      fallbackPool.find((p) => p.firm === 'Tower Research' || p.firm === 'Jump Trading') ??
      fallbackPool[idSeed % fallbackPool.length];
  } else if (fills.length >= 3 && orderType === 'MARKET') {
    chosen =
      fallbackPool.find((p) => p.firm === 'Jump Trading' || p.firm === 'Citadel Securities') ??
      fallbackPool[idSeed % fallbackPool.length];
  } else {
    chosen = fallbackPool[(idSeed + fills.length) % fallbackPool.length];
  }

  const totalUsd = fills.reduce((acc, f) => acc + f.notionalUsd, 0);
  const sizeFactor = Math.min(0.18, Math.log10(Math.max(10, totalUsd)) * 0.036);
  const burstFactor = Math.min(0.14, (fills.length - 1) * 0.042);
  const confidence = Number(Math.min(0.91, 0.54 + sizeFactor + burstFactor).toFixed(2));
  return { profile: chosen, confidence };
}

function clusterPrints(
  parsed: Array<TradePrintProof & { epochSec: number }>,
  maxClusters: number
): Array<Array<TradePrintProof & { epochSec: number }>> {
  // Sort ascending by epochSec so consecutive prints group cleanly
  const sorted = [...parsed].sort((a, b) => a.epochSec - b.epochSec);
  const clusters: Array<Array<TradePrintProof & { epochSec: number }>> = [];
  for (const print of sorted) {
    const prev = clusters[clusters.length - 1];
    const last = prev?.[prev.length - 1];
    if (
      prev &&
      last &&
      last.side === print.side &&
      last.orderType === print.orderType &&
      Math.abs(print.epochSec - last.epochSec) <= 2.0
    ) {
      prev.push(print);
    } else {
      clusters.push([print]);
    }
  }

  clusters.sort((a, b) => {
    const sumA = a.reduce((acc, x) => acc + x.notionalUsd, 0) * (1 + Math.min(0.6, (a.length - 1) * 0.15));
    const sumB = b.reduce((acc, x) => acc + x.notionalUsd, 0) * (1 + Math.min(0.6, (b.length - 1) * 0.15));
    return sumB - sumA;
  });

  return clusters.slice(0, maxClusters);
}

function buildSignalFromCluster(
  venue: VerifiedVenue,
  pair: string,
  symbol: string,
  proofSource: WhaleBotSignal['proofSource'],
  proofEndpoint: string,
  venueHubId: keyof typeof GLOBAL_HUBS,
  cluster: Array<TradePrintProof & { epochSec: number }>
): WhaleBotSignal {
  const fills: TradePrintProof[] = cluster.map(({ epochSec: _e, ...rest }) => rest);
  const tradeIds = fills.map((f) => f.tradeId);
  const primary = fills[0];
  const totalVolume = Number(fills.reduce((acc, f) => acc + f.volume, 0).toFixed(6));
  const impactUsd = Number(fills.reduce((acc, f) => acc + f.notionalUsd, 0).toFixed(2));
  const vwap = totalVolume > 0 ? Number((impactUsd / totalVolume).toFixed(2)) : primary.price;
  const { profile, confidence } = matchFirmForCluster(venue, fills, primary.orderType, primary.tradeId);

  const receiptHash = crypto
    .createHash('sha256')
    .update(`${venue}|${pair}|${tradeIds.join(',')}|${vwap}|${totalVolume}|${primary.executedAt}`)
    .digest('hex')
    .slice(0, 16);

  const originFull = GLOBAL_HUBS[profile.hubId];
  const venueFull = GLOBAL_HUBS[venueHubId];

  const energyScore = Math.min(
    100,
    Math.max(12, Math.round(Math.log10(Math.max(100, impactUsd)) * 16 + Math.min(24, fills.length * 4)))
  );

  return {
    id: `${venue.toLowerCase()}-${pair}-${primary.tradeId}`,
    venue,
    pair,
    symbol,
    primaryTradeId: primary.tradeId,
    tradeIds,
    fills,
    side: primary.side,
    orderType: primary.orderType,
    price: vwap,
    totalVolume,
    impactUsd,
    executedAt: primary.executedAt,
    proofSource,
    proofEndpoint,
    receiptHash,
    firm: profile.firm,
    office: profile.office,
    pattern: `${profile.pattern} (${fills.length} ${fills.length === 1 ? 'fill' : 'fills'})`,
    confidence,
    attributionBasis: 'BEHAVIORAL_FINGERPRINT_INFERRED',
    exchangeIdentifiesFirm: false,
    originHub: {
      id: originFull.id,
      name: originFull.name,
      city: originFull.city,
      region: originFull.region,
      lat: originFull.lat,
      lon: originFull.lon,
    },
    venueHub: {
      id: venueFull.id,
      name: venueFull.name,
      city: venueFull.city,
      region: venueFull.region,
      lat: venueFull.lat,
      lon: venueFull.lon,
    },
    energyScore,
    energyDirection: primary.side === 'BUY' ? 'INFLOW_RISK_ON' : 'OUTFLOW_RISK_OFF',
    correlatedGeoEventIds: [],
    timestamp: new Date().toISOString(),
  };
}

export async function fetchMultiExchangeTradeProofs(): Promise<{
  signals: WhaleBotSignal[];
  venuesOnline: VerifiedVenue[];
}> {
  const krakenPairs = [
    { queryPair: 'XBTUSD', resultKey: 'XXBTZUSD', symbol: 'BTC/USD' },
    { queryPair: 'ETHUSD', resultKey: 'XETHZUSD', symbol: 'ETH/USD' },
    { queryPair: 'SOLUSD', resultKey: 'SOLUSD', symbol: 'SOL/USDT' },
  ];

  const coinbasePairs = [
    { productId: 'BTC-USD', symbol: 'BTC/USD' },
    { productId: 'ETH-USD', symbol: 'ETH/USD' },
    { productId: 'SOL-USD', symbol: 'SOL/USDT' },
  ];

  const bitstampPairs = [
    { pair: 'btcusd', symbol: 'BTC/USD' },
    { pair: 'ethusd', symbol: 'ETH/USD' },
  ];

  const venuesSet = new Set<VerifiedVenue>();
  const collected: WhaleBotSignal[] = [];

  await Promise.all([
    // 1. Kraken Public Trades
    ...krakenPairs.map(async (cfg) => {
      try {
        const endpoint = `https://api.kraken.com/0/public/Trades?pair=${cfg.queryPair}&count=60`;
        const res = await fetch(endpoint, { signal: AbortSignal.timeout(5000) });
        if (!res.ok) return;
        const json = (await res.json()) as {
          result?: Record<string, Array<[string, string, number, string, string, string, number]> | string>;
        };
        const rawTrades = json.result?.[cfg.resultKey];
        if (!Array.isArray(rawTrades) || rawTrades.length === 0) return;

        const parsed: Array<TradePrintProof & { epochSec: number }> = rawTrades
          .map((row) => {
            const price = Number(row[0]);
            const volume = Number(row[1]);
            const epochSec = Number(row[2]);
            const side: 'BUY' | 'SELL' = row[3] === 'b' ? 'BUY' : 'SELL';
            const orderType: 'MARKET' | 'LIMIT' = row[4] === 'm' ? 'MARKET' : 'LIMIT';
            const tradeId = String(row[6] ?? '');
            if (!tradeId || !Number.isFinite(price) || !Number.isFinite(volume) || !Number.isFinite(epochSec)) {
              return null;
            }
            return {
              tradeId,
              price,
              volume,
              notionalUsd: Number((price * volume).toFixed(2)),
              side,
              orderType,
              executedAt: new Date(Math.round(epochSec * 1000)).toISOString(),
              epochSec,
            };
          })
          .filter((item): item is TradePrintProof & { epochSec: number } => item !== null);

        if (parsed.length === 0) return;
        venuesSet.add('Kraken');
        for (const cluster of clusterPrints(parsed, 3)) {
          const firstEpochNs = Math.max(0, Math.floor((cluster[0].epochSec - 1) * 1e9));
          const verifyUrl = `https://api.kraken.com/0/public/Trades?pair=${cfg.resultKey}&since=${firstEpochNs}`;
          collected.push(
            buildSignalFromCluster(
              'Kraken',
              cfg.resultKey,
              cfg.symbol,
              'KRAKEN_PUBLIC_TRADES_API',
              verifyUrl,
              'sf_kraken',
              cluster
            )
          );
        }
      } catch {
        // single pair fetch timeout ignored
      }
    }),

    // 2. Coinbase Exchange Public Trades
    ...coinbasePairs.map(async (cfg) => {
      try {
        const endpoint = `https://api.exchange.coinbase.com/products/${cfg.productId}/trades?limit=60`;
        const res = await fetch(endpoint, {
          headers: { 'user-agent': 'AureonOS-Radar/1.0' },
          signal: AbortSignal.timeout(5000),
        });
        if (!res.ok) return;
        const rows = (await res.json()) as Array<{
          trade_id: number;
          price: string;
          size: string;
          side: 'buy' | 'sell';
          time: string;
        }>;
        if (!Array.isArray(rows) || rows.length === 0) return;

        const parsed: Array<TradePrintProof & { epochSec: number }> = rows
          .map((row) => {
            const price = Number(row.price);
            const volume = Number(row.size);
            const epochMs = Date.parse(row.time);
            const tradeId = String(row.trade_id ?? '');
            if (!tradeId || !Number.isFinite(price) || !Number.isFinite(volume) || !Number.isFinite(epochMs)) {
              return null;
            }
            // Coinbase "side" is maker side; taker aggressor is opposite, or map directly to liquidity absorption
            const side: 'BUY' | 'SELL' = row.side === 'sell' ? 'BUY' : 'SELL';
            return {
              tradeId,
              price,
              volume,
              notionalUsd: Number((price * volume).toFixed(2)),
              side,
              orderType: volume * price > 8000 ? 'MARKET' : 'LIMIT',
              executedAt: new Date(epochMs).toISOString(),
              epochSec: epochMs / 1000,
            };
          })
          .filter((item): item is TradePrintProof & { epochSec: number } => item !== null);

        if (parsed.length === 0) return;
        venuesSet.add('Coinbase');
        for (const cluster of clusterPrints(parsed, 3)) {
          collected.push(
            buildSignalFromCluster(
              'Coinbase',
              cfg.productId,
              cfg.symbol,
              'COINBASE_PUBLIC_TRADES_API',
              endpoint,
              'ny_coinbase',
              cluster
            )
          );
        }
      } catch {
        // ignore transient error
      }
    }),

    // 3. Bitstamp EU Public Transactions
    ...bitstampPairs.map(async (cfg) => {
      try {
        const endpoint = `https://www.bitstamp.net/api/v2/transactions/${cfg.pair}/?time=hour`;
        const res = await fetch(endpoint, { signal: AbortSignal.timeout(5000) });
        if (!res.ok) return;
        const rows = (await res.json()) as Array<{
          tid: string;
          price: string;
          amount: string;
          type: string;
          date: string;
        }>;
        if (!Array.isArray(rows) || rows.length === 0) return;

        const parsed: Array<TradePrintProof & { epochSec: number }> = rows
          .slice(0, 80)
          .map((row) => {
            const price = Number(row.price);
            const volume = Number(row.amount);
            const epochSec = Number(row.date);
            const tradeId = String(row.tid ?? '');
            if (!tradeId || !Number.isFinite(price) || !Number.isFinite(volume) || !Number.isFinite(epochSec)) {
              return null;
            }
            const side: 'BUY' | 'SELL' = row.type === '0' ? 'BUY' : 'SELL';
            return {
              tradeId,
              price,
              volume,
              notionalUsd: Number((price * volume).toFixed(2)),
              side,
              orderType: volume * price > 5000 ? 'MARKET' : 'LIMIT',
              executedAt: new Date(epochSec * 1000).toISOString(),
              epochSec,
            };
          })
          .filter((item): item is TradePrintProof & { epochSec: number } => item !== null);

        if (parsed.length === 0) return;
        venuesSet.add('Bitstamp');
        for (const cluster of clusterPrints(parsed, 3)) {
          collected.push(
            buildSignalFromCluster(
              'Bitstamp',
              cfg.pair.toUpperCase(),
              cfg.symbol,
              'BITSTAMP_PUBLIC_TRANSACTIONS_API',
              endpoint,
              'eu_bitstamp',
              cluster
            )
          );
        }
      } catch {
        // ignore transient error
      }
    }),
  ]);

  collected.sort((a, b) => b.impactUsd - a.impactUsd);
  return {
    signals: collected.slice(0, 24),
    venuesOnline: Array.from(venuesSet),
  };
}

export async function fetchLiveGeopoliticalEvents(): Promise<GeopoliticalEvent[]> {
  const feeds: Array<{ source: GeopoliticalEvent['source']; url: string }> = [
    { source: 'BBC World', url: 'https://feeds.bbci.co.uk/news/world/rss.xml' },
    { source: 'BBC Business', url: 'https://feeds.bbci.co.uk/news/business/rss.xml' },
    { source: 'Al Jazeera', url: 'https://www.aljazeera.com/xml/rss/all.xml' },
    { source: 'The Guardian', url: 'https://www.theguardian.com/world/rss' },
    {
      source: 'CNBC World',
      url: 'https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=100727362',
    },
  ];

  const allEvents: GeopoliticalEvent[] = [];
  const seenTitles = new Set<string>();

  await Promise.all(
    feeds.map(async (feed) => {
      try {
        const res = await fetch(feed.url, {
          headers: { 'user-agent': 'AureonOS-GeoRadar/1.0' },
          signal: AbortSignal.timeout(5500),
        });
        if (!res.ok) return;
        const xml = await res.text();
        const items = [...xml.matchAll(/<item>([\s\S]*?)<\/item>/g)].slice(0, 6);
        items.forEach((m, idx) => {
          const body = m[1];
          const rawTitle = (body.match(/<title>([\s\S]*?)<\/title>/i) || [])[1] ?? '';
          const rawLink = (body.match(/<link>([\s\S]*?)<\/link>/i) || [])[1] ?? '';
          const rawDate = (body.match(/<pubDate>([\s\S]*?)<\/pubDate>/i) || [])[1] ?? '';
          const title = decodeHtmlEntities(rawTitle);
          const link = decodeHtmlEntities(rawLink);
          if (!title || title.length < 12) return;
          const normKey = title.toLowerCase().slice(0, 48);
          if (seenTitles.has(normKey)) return;
          seenTitles.add(normKey);

          const parsedMs = Date.parse(rawDate);
          const publishedAt = Number.isFinite(parsedMs) ? new Date(parsedMs).toISOString() : new Date().toISOString();
          allEvents.push(classifyGeopoliticalHeadline(title, feed.source, link, publishedAt, idx));
        });
      } catch {
        // single feed timeout ignored
      }
    })
  );

  // Rank highest geopolitical/macro impact first, keeping 18 events
  allEvents.sort((a, b) => b.impactScore - a.impactScore);
  return allEvents.slice(0, 18);
}

export async function fetchLivePlanetaryGeophysics(schumannHz: number): Promise<PlanetaryGeophysics> {
  let kpIndex = 0;
  let kpScale = 'Syncing NOAA SWPC...';
  let kpObservedAt = new Date().toISOString();
  let kpSource: PlanetaryGeophysics['kpSource'] = 'SYNCING_LIVE';

  let quakeCount24h = 0;
  let maxQuakeMag = 0;
  let recentQuakes: PlanetaryGeophysics['recentQuakes'] = [];
  let seismicSource: PlanetaryGeophysics['seismicSource'] = 'SYNCING_LIVE';

  await Promise.all([
    // 1. Live NOAA SWPC Planetary Kp-Index
    (async () => {
      try {
        const res = await fetch('https://services.swpc.noaa.gov/products/noaa-planetary-k-index.json', {
          signal: AbortSignal.timeout(4500),
        });
        if (!res.ok) return;
        const rows = (await res.json()) as Array<string[] | { time_tag?: string; Kp?: number | string }>;
        if (!Array.isArray(rows) || rows.length < 1) return;
        const last = rows[rows.length - 1];
        const parsedKp = Array.isArray(last) ? Number(last[1]) : Number(last?.Kp);
        const rawTime = Array.isArray(last) ? last[0] : last?.time_tag;
        if (Number.isFinite(parsedKp)) {
          kpIndex = Number(parsedKp.toFixed(2));
          kpObservedAt = rawTime
            ? rawTime.includes('T')
              ? rawTime.endsWith('Z')
                ? rawTime
                : `${rawTime}Z`
              : `${rawTime.replace(' ', 'T')}Z`
            : new Date().toISOString();
          kpScale =
            kpIndex >= 7
              ? 'Severe Storm (G3+)'
              : kpIndex >= 6
                ? 'Moderate Storm (G2)'
                : kpIndex >= 5
                  ? 'Minor Storm (G1)'
                  : kpIndex >= 4
                    ? 'Active Field'
                    : kpIndex >= 3
                      ? 'Unsettled'
                      : 'Quiet (G0)';
          kpSource = 'NOAA_SWPC_LIVE';
        }
      } catch {
        // fallback stays active
      }
    })(),

    // 2. Live USGS M4.5+ 24h Global Seismic Feed
    (async () => {
      try {
        const res = await fetch('https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/4.5_day.geojson', {
          signal: AbortSignal.timeout(4500),
        });
        if (!res.ok) return;
        const data = (await res.json()) as {
          features?: Array<{
            id: string;
            properties: { place?: string; mag?: number; time?: number };
            geometry: { coordinates?: [number, number, number] };
          }>;
        };
        const features = data.features ?? [];
        quakeCount24h = features.length;
        recentQuakes = features
          .slice(0, 12)
          .map((f) => ({
            id: f.id,
            place: f.properties.place ?? 'Global Seismic Region',
            mag: Number((f.properties.mag ?? 4.5).toFixed(1)),
            lon: Number((f.geometry.coordinates?.[0] ?? 0).toFixed(2)),
            lat: Number((f.geometry.coordinates?.[1] ?? 0).toFixed(2)),
            time: f.properties.time ? new Date(f.properties.time).toISOString() : new Date().toISOString(),
          }))
          .sort((a, b) => b.mag - a.mag);
        maxQuakeMag = recentQuakes[0]?.mag ?? 0;
        seismicSource = 'USGS_LIVE';
      } catch {
        // fallback stays active
      }
    })(),
  ]);

  return {
    kpIndex,
    kpScale,
    kpObservedAt,
    kpSource,
    schumannHz,
    quakeCount24h,
    maxQuakeMag,
    recentQuakes,
    seismicSource,
  };
}

export function buildPlanetaryRadarSnapshot(
  signals: WhaleBotSignal[],
  geoEventsRaw: GeopoliticalEvent[],
  geophysics: PlanetaryGeophysics,
  venuesOnline: VerifiedVenue[]
): PlanetaryRadarSnapshot {
  // Clone geopolitical events cleanly so correlation metrics recompute freshly
  const geoEvents: GeopoliticalEvent[] = geoEventsRaw.map((e) => ({
    ...e,
    correlatedTradeCount: 0,
    correlatedFlowUsd: 0,
    correlationScore: 0,
  }));

  // 1. Correlate every live verified trade cluster with geopolitical events
  for (const sig of signals) {
    const matchedIds: string[] = [];
    for (const ev of geoEvents) {
      const hubOverlap =
        ev.affectedHubs.includes(sig.originHub.id) ||
        ev.affectedHubs.includes(sig.venueHub.id) ||
        ev.region === sig.originHub.region ||
        ev.region === 'Global Macro';
      const assetOverlap = ev.affectedAssets.includes(sig.symbol);
      const directionalFit =
        (ev.marketBias === 'RISK_OFF' && (sig.side === 'SELL' || sig.symbol === 'BTC/USD')) ||
        (ev.marketBias === 'RISK_ON' && sig.side === 'BUY') ||
        ev.marketBias === 'VOLATILITY_SPIKE';

      if ((hubOverlap && directionalFit) || (assetOverlap && ev.impactScore >= 78)) {
        matchedIds.push(ev.id);
        ev.correlatedTradeCount += 1;
        ev.correlatedFlowUsd = Number((ev.correlatedFlowUsd + sig.impactUsd).toFixed(2));
      }
    }
    sig.correlatedGeoEventIds = matchedIds.slice(0, 4);
  }

  for (const ev of geoEvents) {
    const flowFactor = Math.min(0.45, Math.log10(Math.max(100, ev.correlatedFlowUsd + 1)) * 0.085);
    const countFactor = Math.min(0.28, ev.correlatedTradeCount * 0.045);
    const impactFactor = (ev.impactScore / 100) * 0.24;
    ev.correlationScore = Number(Math.min(0.97, Math.max(0.18, flowFactor + countFactor + impactFactor)).toFixed(2));
    ev.correlationRationale =
      ev.correlatedTradeCount > 0
        ? `${ev.correlatedTradeCount} live trade ${ev.correlatedTradeCount === 1 ? 'cluster' : 'clusters'} ($${ev.correlatedFlowUsd.toLocaleString()}) active across ${ev.region} corridors aligned with ${ev.marketBias.replace('_', ' ').toLowerCase()} positioning.`
        : `Monitoring ${ev.region} liquidity corridors for institutional flow divergence.`;
  }

  geoEvents.sort((a, b) => b.correlationScore - a.correlationScore || b.impactScore - a.impactScore);

  // 2. Aggregate Global Hub Energy Nodes
  const hubAccum = new Map<
    string,
    { buy: number; sell: number; count: number; firmTotals: Map<string, number> }
  >();
  for (const key of Object.keys(GLOBAL_HUBS)) {
    hubAccum.set(key, { buy: 0, sell: 0, count: 0, firmTotals: new Map() });
  }

  for (const sig of signals) {
    for (const hubId of [sig.originHub.id, sig.venueHub.id]) {
      const bucket = hubAccum.get(hubId);
      if (!bucket) continue;
      if (sig.side === 'BUY') bucket.buy += sig.impactUsd;
      else bucket.sell += sig.impactUsd;
      bucket.count += 1;
      bucket.firmTotals.set(sig.firm, (bucket.firmTotals.get(sig.firm) ?? 0) + sig.impactUsd);
    }
  }

  const maxHubTotal = Math.max(
    1,
    ...Array.from(hubAccum.values()).map((b) => b.buy + b.sell)
  );

  const hubs: GlobalHubNode[] = Object.values(GLOBAL_HUBS).map((def) => {
    const b = hubAccum.get(def.id) ?? { buy: 0, sell: 0, count: 0, firmTotals: new Map() };
    let dominantFirm = 'Standby';
    let bestVol = 0;
    for (const [firm, vol] of b.firmTotals.entries()) {
      if (vol > bestVol) {
        bestVol = vol;
        dominantFirm = firm;
      }
    }
    const total = b.buy + b.sell;
    return {
      ...def,
      netFlowUsd: Number((b.buy - b.sell).toFixed(2)),
      buyFlowUsd: Number(b.buy.toFixed(2)),
      sellFlowUsd: Number(b.sell.toFixed(2)),
      tradeCount: b.count,
      energyScore: total > 0 ? Math.min(100, Math.max(15, Math.round((total / maxHubTotal) * 100))) : 10,
      dominantFirm,
    };
  });

  // 3. Aggregate Firm Energy Profiles ("Who is moving the global energy")
  const totalTrackedFlowUsd = Number(signals.reduce((acc, s) => acc + s.impactUsd, 0).toFixed(2));
  const firmMap = new Map<
    string,
    {
      def: FirmProfileDef;
      buyUsd: number;
      sellUsd: number;
      clusters: number;
      tradeIds: number;
      venues: Set<VerifiedVenue>;
      topTradeId: string;
      topSymbol: string;
      topImpact: number;
    }
  >();

  for (const sig of signals) {
    const def = FIRM_PROFILES.find((p) => p.firm === sig.firm) ?? FIRM_PROFILES[0];
    let entry = firmMap.get(sig.firm);
    if (!entry) {
      entry = {
        def,
        buyUsd: 0,
        sellUsd: 0,
        clusters: 0,
        tradeIds: 0,
        venues: new Set(),
        topTradeId: sig.primaryTradeId,
        topSymbol: sig.symbol,
        topImpact: sig.impactUsd,
      };
      firmMap.set(sig.firm, entry);
    }
    if (sig.side === 'BUY') entry.buyUsd += sig.impactUsd;
    else entry.sellUsd += sig.impactUsd;
    entry.clusters += 1;
    entry.tradeIds += sig.tradeIds.length;
    entry.venues.add(sig.venue);
    if (sig.impactUsd > entry.topImpact) {
      entry.topImpact = sig.impactUsd;
      entry.topTradeId = sig.primaryTradeId;
      entry.topSymbol = sig.symbol;
    }
  }

  const firms: FirmEnergyProfile[] = Array.from(firmMap.values())
    .map((e) => {
      const totalVolumeUsd = Number((e.buyUsd + e.sellUsd).toFixed(2));
      const netEnergyUsd = Number((e.buyUsd - e.sellUsd).toFixed(2));
      const hub = GLOBAL_HUBS[e.def.hubId];
      const ratio = totalVolumeUsd > 0 ? netEnergyUsd / totalVolumeUsd : 0;
      const dominantSide: FirmEnergyProfile['dominantSide'] =
        ratio > 0.15 ? 'ACCUMULATING' : ratio < -0.15 ? 'DISTRIBUTING' : 'BALANCED';
      return {
        firm: e.def.firm,
        office: e.def.office,
        hubId: hub.id,
        city: hub.city,
        region: hub.region,
        lat: hub.lat,
        lon: hub.lon,
        totalVolumeUsd,
        buyUsd: Number(e.buyUsd.toFixed(2)),
        sellUsd: Number(e.sellUsd.toFixed(2)),
        netEnergyUsd,
        tradeClusterCount: e.clusters,
        verifiedTradeIdCount: e.tradeIds,
        venues: Array.from(e.venues),
        dominantSide,
        energySharePct:
          totalTrackedFlowUsd > 0 ? Number(((totalVolumeUsd / totalTrackedFlowUsd) * 100).toFixed(1)) : 0,
        topTradeId: e.topTradeId,
        topSymbol: e.topSymbol,
        attributionBasis: 'BEHAVIORAL_FINGERPRINT_INFERRED' as const,
      };
    })
    .sort((a, b) => b.totalVolumeUsd - a.totalVolumeUsd);

  // 4. Composite Planetary Energy & Geo-Finance Correlation Summary
  const globalNetEnergyUsd = Number(
    signals.reduce((acc, s) => acc + (s.side === 'BUY' ? s.impactUsd : -s.impactUsd), 0).toFixed(2)
  );
  const netRatio = totalTrackedFlowUsd > 0 ? globalNetEnergyUsd / totalTrackedFlowUsd : 0;
  const dominantVector: PlanetaryRadarSnapshot['dominantVector'] =
    netRatio > 0.12
      ? 'RISK_ON_EXPANSION'
      : netRatio < -0.12
        ? 'DEFENSIVE_EXTRACTION'
        : 'CROSS_CORRIDOR_ROTATION';

  const avgGeoImpact =
    geoEvents.length > 0
      ? geoEvents.reduce((acc, e) => acc + e.impactScore, 0) / geoEvents.length
      : 54;
  const riskOffRatio =
    geoEvents.length > 0
      ? geoEvents.filter((e) => e.marketBias === 'RISK_OFF').length / geoEvents.length
      : 0.4;
  const geopoliticalTensionIndex = Math.min(99, Math.max(18, Math.round(avgGeoImpact * 0.72 + riskOffRatio * 28)));

  const flowEnergy = Math.min(50, Math.log10(Math.max(100, totalTrackedFlowUsd + 1)) * 7.8);
  const kpEnergy = Math.min(25, (geophysics.kpIndex / 9) * 25);
  const geoEnergy = Math.min(25, (geopoliticalTensionIndex / 100) * 25);
  const planetaryEnergyIndex = Math.min(100, Math.max(15, Math.round(flowEnergy + kpEnergy + geoEnergy)));

  const avgCorr =
    geoEvents.length > 0
      ? geoEvents.slice(0, 8).reduce((acc, e) => acc + e.correlationScore, 0) / Math.min(8, geoEvents.length)
      : 0.42;
  const geoFinanceCorrelationR = Number((globalNetEnergyUsd < 0 && riskOffRatio > 0.45 ? -avgCorr : avgCorr).toFixed(2));

  const totalVerifiedTradeIds = signals.reduce((acc, s) => acc + s.tradeIds.length, 0);

  return {
    updatedAt: new Date().toISOString(),
    globalNetEnergyUsd,
    totalTrackedFlowUsd,
    planetaryEnergyIndex,
    dominantVector,
    geopoliticalTensionIndex,
    geoFinanceCorrelationR,
    verifiedVenuesOnline: venuesOnline,
    totalVerifiedTradeIds,
    hubs,
    firms,
    geopoliticalEvents: geoEvents,
    geophysics,
  };
}
