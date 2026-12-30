import { useMemo, useState } from 'react';
import { CALVADOS_LAM, netCharge, residueCharge, type ChainRegions } from '../engine/thermoab.ts';
import { InfoTooltip } from './InfoTooltip.tsx';

interface CdrLiabilityMapProps {
  antibodyName: string;
  isotypeLabel: string;
  vhRegions: ChainRegions;
  vlRegions: ChainRegions;
  qCdr74: number;
}

interface LoopInfo {
  id: 'H1' | 'H2' | 'H3' | 'L1' | 'L2' | 'L3';
  seq: string;
  charge: number;
  tag: string;
  tagTone: 'hot' | 'muted';
  isPrimaryHotspot: boolean;
}

interface SelectedSite {
  loopId: LoopInfo['id'];
  index: number;
  pairIndex?: number;
}

function formatChargeShort(q: number): string {
  const rounded = Math.round(q * 10) / 10;
  if (Math.abs(rounded) < 0.05) return 'charge 0';
  return `charge ${rounded > 0 ? '+' : ''}${rounded.toFixed(1)}`;
}

function classifyLoopTag(loopId: LoopInfo['id'], seq: string, q: number): { tag: string; tone: 'hot' | 'muted' } {
  const aromCount = Array.from(seq).filter((c) => c === 'W' || c === 'Y' || c === 'F').length;
  const hasWr = seq.includes('WR') || seq.includes('RW') || seq.includes('YR') || seq.includes('RY');
  if (q >= 2.4) return { tag: `positive hotspot · ${formatChargeShort(q)}`, tone: 'hot' };
  if (loopId === 'L2' && seq.includes('YRY')) return { tag: `oily + positive · ${formatChargeShort(q)}`, tone: 'hot' };
  if (aromCount >= 3 && Math.abs(q) < 0.6) return { tag: `oily rings · ${formatChargeShort(q)}`, tone: 'hot' };
  if (hasWr && q >= 0.8) return { tag: `oily + positive · ${formatChargeShort(q)}`, tone: 'hot' };
  if (q >= 0.8) return { tag: `mild charge · ${formatChargeShort(q)}`, tone: 'muted' };
  if (q <= -1.2) return { tag: `negative · ${formatChargeShort(q)}`, tone: 'muted' };
  return { tag: `balanced · ${formatChargeShort(q)}`, tone: 'muted' };
}

function findPrimaryHotspot(loops: ReadonlyArray<LoopInfo>): SelectedSite {
  // Prefer adjacent W+R / R+W (cation-pi clumping anchor) first, then highest combined stickiness+charge motif
  for (const loop of loops) {
    for (let i = 0; i < loop.seq.length - 1; i++) {
      const a = loop.seq[i];
      const b = loop.seq[i + 1];
      if ((a === 'W' && b === 'R') || (a === 'R' && b === 'W')) {
        return { loopId: loop.id, index: i, pairIndex: i + 1 };
      }
    }
  }
  let best: SelectedSite = { loopId: loops[0]?.id ?? 'H1', index: 0 };
  let bestScore = -1;
  for (const loop of loops) {
    for (let i = 0; i < loop.seq.length; i++) {
      const aa = loop.seq[i];
      const lam = CALVADOS_LAM[aa] ?? 0.35;
      const q = Math.max(0, residueCharge(aa, 7.4));
      const s = lam + 0.25 * q;
      if (s > bestScore) {
        bestScore = s;
        best = { loopId: loop.id, index: i };
      }
    }
  }
  return best;
}

function tileVisualKind(aa: string): 'high' | 'mild' | 'neg' | 'neutral' {
  if (aa === 'W' || aa === 'Y' || aa === 'F') return 'high';
  if (aa === 'D' || aa === 'E') return 'neg';
  if (aa === 'I' || aa === 'L' || aa === 'R') return 'mild';
  return 'neutral';
}

function chargeSign(aa: string): '+' | '−' | null {
  if (aa === 'R' || aa === 'K') return '+';
  if (aa === 'D' || aa === 'E') return '−';
  return null;
}

function describeResidueRole(aa: string, nextAa?: string): { role: string; tooltip: string } {
  if ((aa === 'W' && nextAa === 'R') || (aa === 'R' && nextAa === 'W')) {
    return {
      role: 'Clumping anchor',
      tooltip: 'Tryptophan right next to arginine creates an oily, positively charged spot on the antibody tip. Pairs like this often act as anchors that pull nearby antibodies together.',
    };
  }
  if (aa === 'W' || aa === 'Y' || aa === 'F') {
    return {
      role: 'Oily ring hotspot',
      tooltip: 'Tryptophan, tyrosine, and phenylalanine have bulky, oily rings. When exposed on a binding loop, they make the antibody cling to oily lab filters and neighboring molecules.',
    };
  }
  if (aa === 'R') {
    return {
      role: 'Sticky positive site',
      tooltip: 'Arginine carries a +1 positive charge at blood pH and is unusually sticky compared with other charged letters. Extra arginines on the tip raise both clumping and off-target sticking.',
    };
  }
  if (aa === 'K') {
    return {
      role: 'Positive charge',
      tooltip: 'Lysine adds a +1 positive charge at blood pH, but it is much less sticky than arginine. It still adds to overall tip charge if many cluster together.',
    };
  }
  if (aa === 'D' || aa === 'E') {
    return {
      role: 'Balancing negative site',
      tooltip: 'Aspartate and glutamate carry a −1 negative charge at blood pH. They help cancel out excess positive spots on the tip and keep antibodies gently pushing apart.',
    };
  }
  if (aa === 'I' || aa === 'L' || aa === 'M' || aa === 'V') {
    return {
      role: 'Oily side chain',
      tooltip: 'These water-avoiding side chains act like tiny drops of oil on the surface. When left exposed on binding loops, they raise filter stickiness during lab prep.',
    };
  }
  return {
    role: 'Neutral loop site',
    tooltip: 'A mild, uncharged amino acid at blood pH 7.4. On its own, it adds little clumping or stickiness risk.',
  };
}

export function CdrLiabilityMap({
  antibodyName,
  isotypeLabel,
  vhRegions,
  vlRegions,
  qCdr74,
}: CdrLiabilityMapProps) {
  const { heavyLoops, lightLoops, allLoops, defaultSite } = useMemo(() => {
    const raw: Array<{ id: LoopInfo['id']; seq: string }> = [
      { id: 'H1', seq: vhRegions.cdr1 },
      { id: 'H2', seq: vhRegions.cdr2 },
      { id: 'H3', seq: vhRegions.cdr3 },
      { id: 'L1', seq: vlRegions.cdr1 },
      { id: 'L2', seq: vlRegions.cdr2 },
      { id: 'L3', seq: vlRegions.cdr3 },
    ];
    const prelim: LoopInfo[] = raw.map((item) => {
      const q = netCharge(item.seq, 7.4);
      const { tag, tone } = classifyLoopTag(item.id, item.seq, q);
      return {
        id: item.id,
        seq: item.seq,
        charge: q,
        tag,
        tagTone: tone,
        isPrimaryHotspot: false,
      };
    });
    const best = findPrimaryHotspot(prelim);
    const loops = prelim.map((l) => ({
      ...l,
      isPrimaryHotspot: l.id === best.loopId,
    }));
    return {
      heavyLoops: loops.slice(0, 3),
      lightLoops: loops.slice(3, 6),
      allLoops: loops,
      defaultSite: best,
    };
  }, [vhRegions, vlRegions]);

  const seqSignature = `${vhRegions.cdrs}|${vlRegions.cdrs}`;
  const [userSelection, setUserSelection] = useState<{ sig: string; site: SelectedSite } | null>(null);

  const selected = userSelection && userSelection.sig === seqSignature ? userSelection.site : defaultSite;
  const selectedLoop = allLoops.find((l) => l.id === selected.loopId) ?? allLoops[0];
  const primaryAa = selectedLoop?.seq[selected.index] ?? 'W';
  const partnerAa = selected.pairIndex !== undefined ? selectedLoop?.seq[selected.pairIndex] : undefined;

  const selectedChipText = partnerAa
    ? `Selected: ${selected.loopId} · ${primaryAa}–${partnerAa}`
    : `Selected: ${selected.loopId} · ${primaryAa}${selected.index + 1}`;

  const stickinessVal = partnerAa
    ? Math.max(CALVADOS_LAM[primaryAa] ?? 0, CALVADOS_LAM[partnerAa] ?? 0)
    : CALVADOS_LAM[primaryAa] ?? 0;

  const siteCharge =
    residueCharge(primaryAa, 7.4) + (partnerAa ? residueCharge(partnerAa, 7.4) : 0);

  const siteChargeFmt =
    Math.abs(siteCharge) < 0.05
      ? '0.0 e'
      : `${siteCharge > 0 ? '+' : '−'}${Math.abs(siteCharge).toFixed(1)} e`;

  const netTipChargeFmt =
    Math.abs(qCdr74) < 0.05
      ? '0.0 e'
      : `${qCdr74 > 0 ? '+' : '−'}${Math.abs(qCdr74).toFixed(1)} e`;

  const roleMeta = describeResidueRole(primaryAa, partnerAa);

  const totalCdrAa = vhRegions.cdrs.length + vlRegions.cdrs.length;

  const handleTileClick = (loop: LoopInfo, idx: number) => {
    // If user clicks W or R of an adjacent W-R pair, keep pair highlight for seamless inspection
    const aa = loop.seq[idx];
    const nextAa = loop.seq[idx + 1];
    const prevAa = loop.seq[idx - 1];
    if ((aa === 'W' && nextAa === 'R') || (aa === 'R' && nextAa === 'W')) {
      setUserSelection({ sig: seqSignature, site: { loopId: loop.id, index: idx, pairIndex: idx + 1 } });
      return;
    }
    if ((prevAa === 'W' && aa === 'R') || (prevAa === 'R' && aa === 'W')) {
      setUserSelection({ sig: seqSignature, site: { loopId: loop.id, index: idx - 1, pairIndex: idx } });
      return;
    }
    setUserSelection({ sig: seqSignature, site: { loopId: loop.id, index: idx } });
  };

  const renderLoopGroup = (loop: LoopInfo) => (
    <div key={loop.id} className={`cdr-loop-group${loop.isPrimaryHotspot ? ' primary-hotspot' : ''}`}>
      <div className="cdr-loop-header">
        <span className={`cdr-loop-name${loop.isPrimaryHotspot ? ' hot' : ''}`}>
          {loop.id}
          {loop.isPrimaryHotspot ? ' · PRIMARY HOTSPOT' : ''}
        </span>
        <span className={`cdr-loop-tag mono${loop.tagTone === 'hot' || loop.isPrimaryHotspot ? ' hot' : ''}`}>
          {loop.isPrimaryHotspot ? formatChargeShort(loop.charge) : loop.tag}
        </span>
      </div>
      <div className="cdr-tile-row" role="group" aria-label={`CDR loop ${loop.id}`}>
        {Array.from(loop.seq).map((aa, idx) => {
          const kind = tileVisualKind(aa);
          const sign = chargeSign(aa);
          const isSelected =
            selected.loopId === loop.id && (selected.index === idx || selected.pairIndex === idx);
          return (
            <button
              key={`${loop.id}-${idx}`}
              type="button"
              className={`cdr-tile ${kind}${isSelected ? ' selected' : ''}`}
              aria-pressed={isSelected}
              aria-label={`${loop.id} position ${idx + 1} ${aa}`}
              onClick={() => handleTileClick(loop, idx)}
            >
              <span className="cdr-tile-letter mono">{aa}</span>
              {sign && (
                <span
                  className={`cdr-charge-tick ${sign === '+' ? 'pos' : 'neg'}`}
                  aria-hidden="true"
                >
                  <span className="cdr-charge-bar" />
                  <span className="cdr-charge-sign mono">{sign}</span>
                </span>
              )}
            </button>
          );
        })}
      </div>
    </div>
  );

  return (
    <div className="cdr-map-section" id="cdr-map">
      <div className="cdr-map-top">
        <h3 className="section-title cdr-map-title">
          <span>Hotspots on the 6 binding loops</span>{' '}
          <InfoTooltip
            ariaLabel="About the binding loop map"
            content="Each tile is one amino acid along the antibody's six target-binding loops. Deeper red marks oilier, stickier letters, and the ticks underneath show positive (+) or negative (−) charge at blood pH."
          />
        </h3>
        <span className="cdr-map-meta mono">
          {antibodyName} · {isotypeLabel} · {totalCdrAa} loop sites
        </span>
      </div>

      <div className="cdr-plate">
        {/* Compact Horizontal Key Bar */}
        <div className="cdr-key-strip" aria-label="Binding loop color key">
          <span className="cdr-key-title mono">KEY</span>
          <span className="cdr-key-item">
            <span className="cdr-key-swatch high" aria-hidden="true" />
            <span>Very oily (W, Y, F)</span>
          </span>
          <span className="cdr-key-item">
            <span className="cdr-key-swatch mild" aria-hidden="true" />
            <span>Mildly oily (I, L, R)</span>
          </span>
          <span className="cdr-key-item">
            <span className="cdr-key-bar" aria-hidden="true" />
            <span>
              Positive (+) / <span className="cdr-key-neg">Negative (−)</span>
            </span>
          </span>
        </div>

        {/* Heavy (VH) Row */}
        <div className="cdr-chain-row">
          <div className="cdr-chain-label">
            <span className="cdr-chain-name">Heavy (VH)</span>
            <span className="cdr-chain-count mono">{vhRegions.cdrs.length} loop sites</span>
          </div>
          <div className="cdr-loops-wrap">{heavyLoops.map(renderLoopGroup)}</div>
        </div>

        {/* Light (VL) Row */}
        <div className="cdr-chain-row cdr-chain-row-light">
          <div className="cdr-chain-label">
            <span className="cdr-chain-name">Light (VL)</span>
            <span className="cdr-chain-count mono">{vlRegions.cdrs.length} loop sites</span>
          </div>
          <div className="cdr-loops-wrap">{lightLoops.map(renderLoopGroup)}</div>
        </div>

        {/* Structured Hotspot Inspector Bar */}
        <div className="cdr-inspector-bar">
          <div className="cdr-inspector-left">
            <span className="cdr-selected-chip mono">{selectedChipText}</span>
            <span className="cdr-inspector-stat">
              Stickiness <strong className="mono stat-hot">{stickinessVal.toFixed(2)}</strong>
            </span>
            <span className="cdr-inspector-stat">
              Charge{' '}
              <strong
                className={`mono ${siteCharge > 0.05 ? 'stat-hot' : siteCharge < -0.05 ? 'stat-cool' : 'stat-ink'}`}
              >
                {siteChargeFmt}
              </strong>
            </span>
            <span className="cdr-inspector-role">
              <span>{roleMeta.role}</span>
              <InfoTooltip ariaLabel={`About ${roleMeta.role}`} content={roleMeta.tooltip} />
            </span>
          </div>
          <div className="cdr-inspector-right mono">
            Net tip charge{' '}
            <strong className={qCdr74 >= 3.0 ? 'stat-hot' : qCdr74 <= -1.5 ? 'stat-cool' : 'stat-ink'}>
              {netTipChargeFmt}
            </strong>
          </div>
        </div>
      </div>
    </div>
  );
}
