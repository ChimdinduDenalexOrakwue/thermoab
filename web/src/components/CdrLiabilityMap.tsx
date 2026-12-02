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
  if (loopId === 'L2' && seq.includes('YRY')) return { tag: `aromatic+charged · ${formatChargeShort(q)}`, tone: 'hot' };
  if (aromCount >= 3 && Math.abs(q) < 0.6) return { tag: `aromatic · ${formatChargeShort(q)}`, tone: 'hot' };
  if (hasWr && q >= 0.8) return { tag: `aromatic+charged · ${formatChargeShort(q)}`, tone: 'hot' };
  if (q >= 0.8) return { tag: `mild · ${formatChargeShort(q)}`, tone: 'muted' };
  if (q <= -1.2) return { tag: `anionic · ${formatChargeShort(q)}`, tone: 'muted' };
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
      tooltip: 'Tryptophan beside arginine creates a hydrophobic + positively charged hotspot on the antibody binding tip.',
    };
  }
  if (aa === 'W' || aa === 'Y' || aa === 'F') {
    return {
      role: 'Aromatic sticky site',
      tooltip: 'Exposed aromatic ring (W/Y/F) raises hydrophobic retention (HIC) and engages in π-stacking / cation-π self-association.',
    };
  }
  if (aa === 'R') {
    return {
      role: 'Guanidinium cation',
      tooltip: 'Arginine combines positive pH 7.4 charge (+1.0 e) with high CALVADOS-2 stickiness (λ = 0.73), strongly driving off-target binding and self-clumping.',
    };
  }
  if (aa === 'K') {
    return {
      role: 'Positive charge',
      tooltip: 'Lysine contributes +1.0 e positive tip charge at pH 7.4 with lower hydrophobic stickiness than arginine (λ = 0.18).',
    };
  }
  if (aa === 'D' || aa === 'E') {
    return {
      role: 'Solubilizing anion',
      tooltip: 'Negatively charged carboxylate (−1.0 e at pH 7.4) buffers positive tip charge and resists head-to-tail clumping.',
    };
  }
  if (aa === 'I' || aa === 'L' || aa === 'M' || aa === 'V') {
    return {
      role: 'Aliphatic patch',
      tooltip: 'Exposed apolar side chain contributes to local hydrophobic surface area and HIC retention.',
    };
  }
  return {
    role: 'Neutral loop residue',
    tooltip: 'Low-stickiness polar or backbone residue with neutral charge at physiological pH 7.4.',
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
        <div className="heading-with-tip">
          <h3 className="section-title cdr-map-title">Sticky hotspots across all 6 binding loops</h3>
          <InfoTooltip
            ariaLabel="About the CDR Loop Liability Map"
            content="Each tile shows one antibody-numbered (AHo) binding-loop residue. Terracotta shades indicate hydrophobic stickiness (CALVADOS-2 scale); bottom ticks mark positive (+) and negative (−) pH 7.4 charge."
          />
        </div>
        <span className="cdr-map-meta mono">
          {antibodyName} · {isotypeLabel} · {totalCdrAa} CDR residues
        </span>
      </div>

      <div className="cdr-plate">
        {/* Heavy (VH) Row */}
        <div className="cdr-chain-row">
          <div className="cdr-chain-label">
            <span className="cdr-chain-name">Heavy (VH)</span>
            <span className="cdr-chain-count mono">{vhRegions.cdrs.length} loop residues</span>
          </div>
          <div className="cdr-loops-wrap">{heavyLoops.map(renderLoopGroup)}</div>
        </div>

        {/* Light (VL) Row + KEY */}
        <div className="cdr-chain-row cdr-chain-row-light">
          <div className="cdr-chain-label">
            <span className="cdr-chain-name">Light (VL)</span>
            <span className="cdr-chain-count mono">{vlRegions.cdrs.length} loop residues</span>
          </div>
          <div className="cdr-loops-light-grid">
            <div className="cdr-loops-wrap">{lightLoops.map(renderLoopGroup)}</div>
            <div className="cdr-key-box" aria-label="CDR heatmap key">
              <div className="cdr-key-title mono">KEY</div>
              <div className="cdr-key-item">
                <span className="cdr-key-swatch high" aria-hidden="true" />
                <span>High sticky (W, Y, F)</span>
              </div>
              <div className="cdr-key-item">
                <span className="cdr-key-swatch mild" aria-hidden="true" />
                <span>Mild sticky (I, L, R)</span>
              </div>
              <div className="cdr-key-item">
                <span className="cdr-key-bar" aria-hidden="true" />
                <span>
                  Positive (+) / <span className="cdr-key-neg">Negative (−)</span>
                </span>
              </div>
            </div>
          </div>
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
