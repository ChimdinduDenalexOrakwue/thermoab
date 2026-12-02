import { useMemo, useRef, useState, type ChangeEvent } from 'react';
import {
  CLINICAL_PRESETS,
  GDPA1_REF_ZS_ACSINS_74_SEQ,
  GDPA1_REF_ZS_HIC_SEQ,
  GDPA1_REF_ZS_PR_SEQ,
  SAMPLE_AI_CSV,
  empiricalPercentile,
  ordinalSuffix,
  riskLevelFromPct,
  type ClinicalPreset,
} from '../engine/clinicalData.ts';
import { cleanFastaSequence, scoreAntibodySeq, segmentVh, segmentVl } from '../engine/thermoab.ts';
import { CdrLiabilityMap } from './CdrLiabilityMap.tsx';
import { InfoTooltip } from './InfoTooltip.tsx';

export type WorkbenchMode = 'check' | 'ai';

interface ParsedAiRow {
  antibody: string;
  ablang2: number;
  esm2: number;
  isotype: string;
  blendedClumping: number;
  blendedStickiness: number;
}

function parseAiCsv(raw: string, autoBalance: boolean): ParsedAiRow[] {
  const lines = raw
    .split(/\r?\n/)
    .map((l) => l.trim())
    .filter(Boolean);
  if (lines.length < 2) return [];
  const header = lines[0].toLowerCase().split(',').map((h) => h.trim());
  const iName = Math.max(0, header.indexOf('antibody'));
  const iAb = header.indexOf('ablang2');
  const iEsm = header.indexOf('esm2');
  const iIso = header.indexOf('isotype');

  const presetMap = new Map<string, ClinicalPreset>(CLINICAL_PRESETS.map((p) => [p.id, p]));
  const gAcsins = autoBalance ? 0.67 : 0.5;
  const gHic = autoBalance ? 0.77 : 0.5;

  const rows: ParsedAiRow[] = [];
  for (let r = 1; r < lines.length; r++) {
    const cols = lines[r].split(',').map((c) => c.trim());
    if (cols.length < 2) continue;
    const antibody = cols[iName] || `ab_${r}`;
    const ablang2 = Number.parseFloat(cols[iAb >= 0 ? iAb : 1] ?? '0.5');
    const esm2 = Number.parseFloat(cols[iEsm >= 0 ? iEsm : 2] ?? String(ablang2));
    if (!Number.isFinite(ablang2)) continue;
    const aiMean = Number.isFinite(esm2) ? 0.5 * (ablang2 + esm2) : ablang2;
    const isotype = (iIso >= 0 ? cols[iIso] : 'IgG1') || 'IgG1';

    const match = presetMap.get(antibody.toLowerCase());
    let physClump = 0.5;
    let physStick = 0.5;
    if (match) {
      const prof = scoreAntibodySeq(match.vh, match.vl, match.hcSubtype, match.lcSubtype);
      physClump = empiricalPercentile(prof.zs_acsins_74_seq, GDPA1_REF_ZS_ACSINS_74_SEQ) / 100;
      physStick = empiricalPercentile(prof.zs_hic_seq, GDPA1_REF_ZS_HIC_SEQ) / 100;
    }

    rows.push({
      antibody,
      ablang2,
      esm2: Number.isFinite(esm2) ? esm2 : ablang2,
      isotype,
      blendedClumping: gAcsins * physClump + (1 - gAcsins) * aiMean,
      blendedStickiness: gHic * physStick + (1 - gHic) * aiMean,
    });
  }
  return rows;
}

function PhysicsGateSpectrumSvg({
  autoBalance,
  includeIsotype,
}: {
  autoBalance: boolean;
  includeIsotype: boolean;
}) {
  const barX = 152;
  const barW = 540;
  const rows = [
    {
      name: 'Stickiness',
      assay: 'HIC',
      phys: autoBalance ? 77 : 50,
      ai: autoBalance ? 23 : 50,
      rho: autoBalance ? 'ρ = 0.68' : 'ρ = 0.66',
      y: 24,
      physLabel: autoBalance ? '77% physics' : '50% physics',
      aiLabel: autoBalance ? '23% AI' : '50% AI',
    },
    {
      name: 'Clumping',
      assay: 'AC-SINS',
      phys: autoBalance ? 67 : 50,
      ai: autoBalance ? 33 : 50,
      rho: autoBalance ? 'ρ = 0.65' : 'ρ = 0.66',
      y: 66,
      physLabel: autoBalance ? '67% physics' : '50% physics',
      aiLabel: autoBalance ? '33% AI' : '50% AI',
    },
    {
      name: 'Off-target',
      assay: 'PR-CHO',
      phys: autoBalance ? 39 : 50,
      ai: autoBalance ? 61 : 50,
      rho: autoBalance ? 'ρ = 0.58' : 'ρ = 0.58',
      y: 108,
      physLabel: autoBalance ? '39% physics' : '50% physics',
      aiLabel: autoBalance ? '61% AI' : '50% AI',
    },
    {
      name: 'Cell yield',
      assay: 'Titer',
      phys: autoBalance ? 27 : 50,
      ai: autoBalance ? 73 : 50,
      rho: autoBalance ? 'ρ = 0.35' : 'ρ = 0.34',
      y: 150,
      physLabel: autoBalance ? '27% phys' : '50% phys',
      aiLabel: autoBalance ? '73% AI' : '50% AI',
    },
  ];

  const tmFvPhys = autoBalance ? 21 : 50;
  const tmFvAi = 100 - tmFvPhys;
  const tmIsoFv = autoBalance ? 6 : 25;
  const tmIsoConst = autoBalance ? 68 : 25;
  const tmIsoAi = 100 - tmIsoFv - tmIsoConst;

  return (
    <svg
      viewBox="0 0 788 258"
      width="100%"
      style={{ display: 'block' }}
      role="img"
      aria-label="Physics-guided blending weight spectrum across all 5 clinical developability assays showing 3D physics, Antibody AI, and IgG isotype weights"
    >
      {/* Subtle vertical gridlines at 0, 25, 50, 75, 100% */}
      {[0, 0.25, 0.5, 0.75, 1].map((t) => {
        const gx = barX + barW * t;
        return (
          <g key={t}>
            <line
              x1={gx}
              y1={14}
              x2={gx}
              y2={232}
              stroke="#E6E3DA"
              strokeWidth="1"
              strokeDasharray={t === 0 || t === 1 ? undefined : '2.5 3'}
            />
            <text
              x={gx}
              y={248}
              textAnchor={t === 0 ? 'start' : t === 1 ? 'end' : 'middle'}
              fill="#646E7D"
              fontSize="10"
              fontFamily="IBM Plex Mono, monospace"
            >
              {`${Math.round(t * 100)}%`}
            </text>
          </g>
        );
      })}

      {/* First 4 clinical assays */}
      {rows.map((row) => {
        const wPhys = (row.phys / 100) * barW;
        const wAi = barW - wPhys;
        return (
          <g key={row.assay}>
            <text
              x="0"
              y={row.y + 15}
              fill="#14181F"
              fontSize="12.5"
              fontWeight="600"
              fontFamily="Instrument Sans, sans-serif"
            >
              {row.name}
            </text>
            <text
              x={row.name === 'Stickiness' ? 74 : row.name === 'Clumping' ? 70 : row.name === 'Off-target' ? 74 : 68}
              y={row.y + 15}
              fill="#646E7D"
              fontSize="10.5"
              fontFamily="IBM Plex Mono, monospace"
            >
              {row.assay}
            </text>

            <rect x={barX} y={row.y} width={wPhys} height={22} fill="#C84B31" />
            <rect x={barX + wPhys} y={row.y} width={wAi} height={22} fill="#2457C5" />

            <text
              x={barX + 9}
              y={row.y + 14.5}
              fill="#FFFFFF"
              fontSize="10.5"
              fontWeight="600"
              fontFamily="IBM Plex Mono, monospace"
            >
              {row.physLabel}
            </text>
            <text
              x={barX + barW - 9}
              y={row.y + 14.5}
              textAnchor="end"
              fill="#FFFFFF"
              fontSize="10.5"
              fontWeight="600"
              fontFamily="IBM Plex Mono, monospace"
            >
              {row.aiLabel}
            </text>

            <text
              x={784}
              y={row.y + 15}
              textAnchor="end"
              fill="#16735B"
              fontSize="12"
              fontWeight="600"
              fontFamily="IBM Plex Mono, monospace"
            >
              {row.rho}
            </text>
          </g>
        );
      })}

      {/* Row 5: Heat stability (Tm2) — Fv-only vs Full-IgG Isotype */}
      <g>
        <text x="0" y={208} fill="#14181F" fontSize="12.5" fontWeight="600" fontFamily="Instrument Sans, sans-serif">
          Heat stability
        </text>
        <text x="90" y={208} fill="#646E7D" fontSize="10.5" fontFamily="IBM Plex Mono, monospace">
          Tm2
        </text>

        {/* Upper Fv-only bar */}
        <rect x={barX} y={190} width={(tmFvPhys / 100) * barW} height={18} fill="#C84B31" opacity={includeIsotype ? 0.92 : 1} />
        <rect
          x={barX + (tmFvPhys / 100) * barW}
          y={190}
          width={(tmFvAi / 100) * barW}
          height={18}
          fill="#2457C5"
          opacity={includeIsotype ? 0.92 : 1}
        />
        <text x={barX + 8} y={202.5} fill="#FFFFFF" fontSize="10" fontWeight="600" fontFamily="IBM Plex Mono, monospace">
          {`${tmFvPhys}% Fv`}
        </text>
        <text
          x={barX + barW - 8}
          y={202.5}
          textAnchor="end"
          fill="#FFFFFF"
          fontSize="10"
          fontWeight="600"
          fontFamily="IBM Plex Mono, monospace"
        >
          {`${tmFvAi}% AI`}
        </text>
        <text
          x={784}
          y={203}
          textAnchor="end"
          fill="#646E7D"
          fontSize="11.5"
          fontFamily="IBM Plex Mono, monospace"
        >
          {autoBalance ? 'ρ = 0.02' : 'ρ = 0.03'}
        </text>

        {/* Lower Isotype bar (Full-IgG) */}
        <g opacity={includeIsotype ? 1 : 0.25}>
          <rect x={barX} y={211} width={(tmIsoFv / 100) * barW} height={18} fill="#C84B31" />
          <rect
            x={barX + (tmIsoFv / 100) * barW}
            y={211}
            width={(tmIsoConst / 100) * barW}
            height={18}
            fill="#16735B"
          />
          <rect
            x={barX + ((tmIsoFv + tmIsoConst) / 100) * barW}
            y={211}
            width={(tmIsoAi / 100) * barW}
            height={18}
            fill="#2457C5"
          />
          {!autoBalance && (
            <text
              x={barX + 8}
              y={223.5}
              fill="#FFFFFF"
              fontSize="10"
              fontWeight="600"
              fontFamily="IBM Plex Mono, monospace"
            >
              25% Fv
            </text>
          )}
          <text
            x={barX + (tmIsoFv / 100) * barW + 8}
            y={223.5}
            fill="#FFFFFF"
            fontSize="10"
            fontWeight="600"
            fontFamily="IBM Plex Mono, monospace"
          >
            {autoBalance ? '68% Isotype (IgG1/2/4)' : '25% Isotype'}
          </text>
          <text
            x={barX + barW - 8}
            y={223.5}
            textAnchor="end"
            fill="#FFFFFF"
            fontSize="10"
            fontWeight="600"
            fontFamily="IBM Plex Mono, monospace"
          >
            {`${tmIsoAi}% AI`}
          </text>
          <text
            x={784}
            y={224}
            textAnchor="end"
            fill="#16735B"
            fontSize="12"
            fontWeight="600"
            fontFamily="IBM Plex Mono, monospace"
          >
            {autoBalance ? 'ρ = 0.31' : 'ρ = 0.17'}
          </text>
        </g>
      </g>
    </svg>
  );
}

export function AntibodyWorkbench() {
  const [mode, setMode] = useState<WorkbenchMode>('check');
  const [activePresetId, setActivePresetId] = useState<ClinicalPreset['id'] | 'custom'>('bococizumab');
  const [vhInput, setVhInput] = useState<string>(CLINICAL_PRESETS[0].vh);
  const [vlInput, setVlInput] = useState<string>(CLINICAL_PRESETS[0].vl);
  const [scoredVh, setScoredVh] = useState<string>(CLINICAL_PRESETS[0].vh);
  const [scoredVl, setScoredVl] = useState<string>(CLINICAL_PRESETS[0].vl);
  const [inputError, setInputError] = useState<string | null>(null);
  const [showCdrMap, setShowCdrMap] = useState<boolean>(false);

  // Mode 2 state
  const [csvText, setCsvText] = useState<string>(SAMPLE_AI_CSV);
  const [csvEdited, setCsvEdited] = useState<boolean>(false);
  const [autoBalance, setAutoBalance] = useState<boolean>(true);
  const [includeIsotype, setIncludeIsotype] = useState<boolean>(true);
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const vhFieldRef = useRef<HTMLInputElement | null>(null);

  const activePreset = useMemo(
    () => (activePresetId === 'custom' ? null : CLINICAL_PRESETS.find((p) => p.id === activePresetId) ?? null),
    [activePresetId],
  );

  const handleSelectPreset = (preset: ClinicalPreset) => {
    setActivePresetId(preset.id);
    setVhInput(preset.vh);
    setVlInput(preset.vl);
    setScoredVh(preset.vh);
    setScoredVl(preset.vl);
    setInputError(null);
  };

  const handleSelectCustom = () => {
    setActivePresetId('custom');
    setInputError(null);
    window.setTimeout(() => {
      vhFieldRef.current?.focus();
      vhFieldRef.current?.select();
    }, 0);
  };

  const handleScoreSubmit = () => {
    const cleanVh = cleanFastaSequence(vhInput);
    const cleanVl = cleanFastaSequence(vlInput);
    if (cleanVh.length < 70 || cleanVl.length < 65) {
      setInputError('Enter valid VH (≥70 amino acids) and VL (≥65 amino acids) variable-region sequences.');
      return;
    }
    setInputError(null);
    setVhInput(cleanVh);
    setVlInput(cleanVl);
    setScoredVh(cleanVh);
    setScoredVl(cleanVl);

    const matched = CLINICAL_PRESETS.find((p) => p.vh === cleanVh && p.vl === cleanVl);
    setActivePresetId(matched ? matched.id : 'custom');
  };

  const analysis = useMemo(() => {
    const vhR = segmentVh(scoredVh);
    const vlR = segmentVl(scoredVl);
    const hcSub = activePreset?.hcSubtype ?? null;
    const lcSub = activePreset?.lcSubtype ?? null;
    const profile = scoreAntibodySeq(scoredVh, scoredVl, hcSub, lcSub);

    const clumpPct = empiricalPercentile(profile.zs_acsins_74_seq, GDPA1_REF_ZS_ACSINS_74_SEQ);
    const stickPct = empiricalPercentile(profile.zs_hic_seq, GDPA1_REF_ZS_HIC_SEQ);
    const offTargetPct = empiricalPercentile(profile.zs_pr_seq, GDPA1_REF_ZS_PR_SEQ);

    const clumpRisk = riskLevelFromPct(clumpPct);
    const stickRisk = riskLevelFromPct(stickPct);
    const offTargetRisk = riskLevelFromPct(offTargetPct);

    const qCdr = profile.q_cdr_74;
    const piFv = profile.pi_fv;
    const qCdrFormatted =
      Math.abs(qCdr) < 0.05 ? '0.0 e' : `${qCdr > 0 ? '+' : '−'}${Math.abs(qCdr).toFixed(1)} e`;

    // Center-zero bar geometry for tip charge balance (clamped to [-8, +8] e)
    const chargeNorm = Math.max(-1, Math.min(1, qCdr / 8.0));
    const chargeBarLeftPct = chargeNorm >= 0 ? 50 : 50 + chargeNorm * 50;
    const chargeBarWidthPct = Math.max(3, Math.abs(chargeNorm) * 50);
    const chargeTone: 'high' | 'moderate' | 'low' =
      qCdr >= 3.5 ? 'high' : qCdr <= -1.5 ? 'low' : 'moderate';

    const lightKind = vlR.isLambda ? 'λ' : 'κ';
    const isotypeLabel = activePreset ? activePreset.isotypeShort : `Fv · ${lightKind}`;

    return {
      vhR,
      vlR,
      profile,
      clumpPct,
      stickPct,
      offTargetPct,
      clumpRisk,
      stickRisk,
      offTargetRisk,
      qCdr,
      piFv,
      qCdrFormatted,
      chargeBarLeftPct,
      chargeBarWidthPct,
      chargeTone,
      isotypeLabel,
      antibodyName: activePreset ? activePreset.name : 'Custom Fv',
    };
  }, [scoredVh, scoredVl, activePreset]);

  const parsedCsvRows = useMemo(() => parseAiCsv(csvText, autoBalance), [csvText, autoBalance]);

  const handleFileChange = (e: ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {
      if (typeof reader.result === 'string') {
        setCsvText(reader.result.trim());
        setCsvEdited(true);
      }
    };
    reader.readAsText(file);
    e.target.value = '';
  };

  return (
    <section id="try-it" className="workbench-section">
      <div className="container">
        {/* Top Row: Heading + ⓘ + Segmented Mode Switcher */}
        <div className="workbench-top-row">
          <div className="heading-with-tip">
            <h2 className="section-title">
              {mode === 'check' ? 'Check an antibody' : 'Balance physics and AI automatically'}
            </h2>
            {mode === 'check' ? (
              <InfoTooltip
                ariaLabel="How to check an antibody"
                content="Pick a clinical-stage antibody preset or paste any heavy (VH) and light (VL) variable-region amino-acid sequences."
              />
            ) : (
              <InfoTooltip
                ariaLabel="How physics-guided blending balances physics and AI"
                content="A continuous learned blend weight shifts automatically by assay: surface tests (stickiness and self-clumping) rely mostly on 3D surface physics, while internal folding stability and cell yield lean on antibody language models and IgG isotype."
              />
            )}
          </div>

          <div className="mode-switch" role="tablist" aria-label="Workbench mode">
            <button
              type="button"
              role="tab"
              aria-selected={mode === 'check'}
              className={`mode-tab${mode === 'check' ? ' active' : ''}`}
              onClick={() => setMode('check')}
            >
              Check an antibody
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={mode === 'ai'}
              className={`mode-tab${mode === 'ai' ? ' active' : ''}`}
              onClick={() => setMode('ai')}
            >
              Combine with AI
            </button>
          </div>
        </div>

        {/* MODE 1: CHECK AN ANTIBODY */}
        {mode === 'check' && (
          <>
            {/* 4 Clinical Preset Cards */}
            <div className="preset-grid" role="group" aria-label="Clinical antibody presets">
              {CLINICAL_PRESETS.map((preset) => {
                const isActive = activePresetId === preset.id;
                return (
                  <button
                    key={preset.id}
                    type="button"
                    className={`preset-card${isActive ? ' active' : ''}`}
                    aria-pressed={isActive}
                    onClick={() => handleSelectPreset(preset)}
                  >
                    <div className="preset-card-top">
                      <span className="preset-card-title">{preset.name}</span>
                      <span className={`preset-risk-tag ${preset.riskTone}`}>{preset.riskTag}</span>
                    </div>
                    <div className="preset-card-meta">{preset.clinicalMeta}</div>
                  </button>
                );
              })}

              <button
                type="button"
                className={`preset-card dashed${activePresetId === 'custom' ? ' active' : ''}`}
                aria-pressed={activePresetId === 'custom'}
                onClick={handleSelectCustom}
              >
                <div className="preset-card-top">
                  <span className="preset-card-title">+ Paste custom</span>
                </div>
                <div className="preset-card-meta">Any VH + VL sequences</div>
              </button>
            </div>

            {/* Inline VH + VL Sequence Bar */}
            <form
              className={`seq-input-bar${activePresetId === 'custom' ? ' is-custom-open' : ''}`}
              onSubmit={(e) => {
                e.preventDefault();
                handleScoreSubmit();
              }}
            >
              <div className="seq-col">
                <div className="seq-col-head">
                  <label htmlFor="vh-input" className="seq-col-label mono">
                    HEAVY CHAIN (VH)
                  </label>
                  <span className="seq-col-len mono">{cleanFastaSequence(vhInput).length} aa</span>
                </div>
                <input
                  ref={vhFieldRef}
                  id="vh-input"
                  type="text"
                  className="seq-inline-input mono"
                  value={vhInput}
                  onChange={(e) => {
                    setVhInput(e.target.value);
                    setActivePresetId('custom');
                  }}
                  spellCheck={false}
                  autoComplete="off"
                  aria-label="Heavy chain VH amino acid sequence"
                />
              </div>

              <div className="seq-col seq-col-vl">
                <div className="seq-col-head">
                  <label htmlFor="vl-input" className="seq-col-label mono">
                    LIGHT CHAIN (VL)
                  </label>
                  <span className="seq-col-len mono">{cleanFastaSequence(vlInput).length} aa</span>
                </div>
                <input
                  id="vl-input"
                  type="text"
                  className="seq-inline-input mono"
                  value={vlInput}
                  onChange={(e) => {
                    setVlInput(e.target.value);
                    setActivePresetId('custom');
                  }}
                  spellCheck={false}
                  autoComplete="off"
                  aria-label="Light chain VL amino acid sequence"
                />
              </div>

              <div className="seq-action-col">
                <button type="submit" className="primary-btn score-btn">
                  Score
                </button>
              </div>
            </form>

            {inputError && (
              <div className="inline-error" role="alert">
                {inputError}
              </div>
            )}

            {/* Plain-English 4-Column Scorecard (ZERO inline commentary lines below bars!) */}
            <div className="scorecard-plate">
              <div className="scorecard-grid">
                {/* 1. Clumping risk */}
                <div className="scorecard-cell">
                  <div className="scorecard-label-row">
                    <span>Clumping risk</span>
                    <InfoTooltip
                      ariaLabel="About Clumping risk"
                      content="Colloidal self-interaction risk at physiological pH 7.4 (AC-SINS), estimated from tip dipole polarity and charge asymmetry (proposed biophysical mechanism)."
                    />
                  </div>
                  <div className="scorecard-value-row">
                    <span className={`scorecard-verdict ${analysis.clumpRisk.tone}`}>{analysis.clumpRisk.label}</span>
                    <span className={`scorecard-pct mono ${analysis.clumpRisk.tone}`}>
                      <span className="desktop-only-inline">{ordinalSuffix(analysis.clumpPct)} percentile</span>
                      <span className="mobile-only-inline">{ordinalSuffix(analysis.clumpPct)}</span>
                    </span>
                  </div>
                  <div className="score-bar-track" aria-hidden="true">
                    <div
                      className={`score-bar-fill ${analysis.clumpRisk.tone}`}
                      style={{ width: `${analysis.clumpPct}%` }}
                    />
                  </div>
                </div>

                {/* 2. Stickiness */}
                <div className="scorecard-cell">
                  <div className="scorecard-label-row">
                    <span>Stickiness</span>
                    <InfoTooltip
                      ariaLabel="About Stickiness"
                      content="Hydrophobic interaction chromatography (HIC) retention driven by exposed aromatic and aliphatic patches on H1, L2, and L3."
                    />
                  </div>
                  <div className="scorecard-value-row">
                    <span className={`scorecard-verdict ${analysis.stickRisk.tone}`}>{analysis.stickRisk.label}</span>
                    <span className={`scorecard-pct mono ${analysis.stickRisk.tone}`}>
                      <span className="desktop-only-inline">{ordinalSuffix(analysis.stickPct)} percentile</span>
                      <span className="mobile-only-inline">{ordinalSuffix(analysis.stickPct)}</span>
                    </span>
                  </div>
                  <div className="score-bar-track" aria-hidden="true">
                    <div
                      className={`score-bar-fill ${analysis.stickRisk.tone}`}
                      style={{ width: `${analysis.stickPct}%` }}
                    />
                  </div>
                </div>

                {/* 3. Off-target binding */}
                <div className="scorecard-cell">
                  <div className="scorecard-label-row">
                    <span className="desktop-only-inline">Off-target binding</span>
                    <span className="mobile-only-inline">Off-target</span>
                    <InfoTooltip
                      ariaLabel="About Off-target binding"
                      content="Non-specific polyreactivity (PR-CHO) caused by excess positive tip charge attracting negatively charged cell membranes."
                    />
                  </div>
                  <div className="scorecard-value-row">
                    <span className={`scorecard-verdict ${analysis.offTargetRisk.tone}`}>
                      {analysis.offTargetRisk.label}
                    </span>
                    <span className={`scorecard-pct mono ${analysis.offTargetRisk.tone}`}>
                      <span className="desktop-only-inline">{ordinalSuffix(analysis.offTargetPct)} percentile</span>
                      <span className="mobile-only-inline">{ordinalSuffix(analysis.offTargetPct)}</span>
                    </span>
                  </div>
                  <div className="score-bar-track" aria-hidden="true">
                    <div
                      className={`score-bar-fill ${analysis.offTargetRisk.tone}`}
                      style={{ width: `${analysis.offTargetPct}%` }}
                    />
                  </div>
                </div>

                {/* 4. Tip charge balance */}
                <div className="scorecard-cell">
                  <div className="scorecard-label-row">
                    <span className="desktop-only-inline">Tip charge balance</span>
                    <span className="mobile-only-inline">Tip charge</span>
                    <InfoTooltip
                      align="right"
                      ariaLabel="About Tip charge balance"
                      content="Heavily positive binding tip vs. neutral framework base: net binding-loop (CDR) charge at pH 7.4 and variable-region isoelectric point (pI)."
                    />
                  </div>
                  <div className="scorecard-value-row">
                    <span className={`scorecard-verdict mono-verdict ${analysis.chargeTone}`}>
                      {analysis.qCdrFormatted}
                    </span>
                    <span className="scorecard-pct mono muted">pI {analysis.piFv.toFixed(1)}</span>
                  </div>
                  <div className="score-bar-track diverging" aria-hidden="true">
                    <span className="score-bar-midline" />
                    <div
                      className={`score-bar-fill ${analysis.chargeTone}`}
                      style={{
                        left: `${analysis.chargeBarLeftPct}%`,
                        width: `${analysis.chargeBarWidthPct}%`,
                        position: 'absolute',
                      }}
                    />
                  </div>
                </div>
              </div>

              {/* Scorecard Footer Strip */}
              <div className="scorecard-footer">
                <span className="scorecard-footer-left">
                  <span className="desktop-only-inline">Clinical percentile rank</span>
                  <span className="mobile-only-inline">Clinical rank</span>
                  <InfoTooltip
                    ariaLabel="About clinical percentile rank"
                    content="Percentiles ranked against 246 clinical-stage antibodies in GDPa1."
                  />
                </span>
                <button
                  type="button"
                  className="inspect-loops-btn"
                  aria-expanded={showCdrMap}
                  aria-controls="cdr-map"
                  onClick={() => setShowCdrMap((v) => !v)}
                >
                  <span className="desktop-only-inline">
                    {showCdrMap ? 'Hide binding loops ↑' : 'Inspect all 6 binding loops →'}
                  </span>
                  <span className="mobile-only-inline">
                    {showCdrMap ? 'Hide 6 loops ↑' : 'Inspect 6 loops →'}
                  </span>
                </button>
              </div>
            </div>

            {/* Full Scan View: CDR Loop Liability Map */}
            {showCdrMap && (
              <CdrLiabilityMap
                antibodyName={analysis.antibodyName}
                isotypeLabel={analysis.isotypeLabel}
                vhRegions={analysis.vhR}
                vlRegions={analysis.vlR}
                qCdr74={analysis.qCdr}
              />
            )}
          </>
        )}

        {/* MODE 2: COMBINE WITH AI (Physics-Guided Blending Spectrum) */}
        {mode === 'ai' && (
          <div className="ai-fusion-wrap">
            <div className="fusion-grid">
              {/* Left Card (388px): Paste or upload AI scores */}
              <div className="plate fusion-left-card">
                <div className="fusion-card-top">
                  <h3 className="plate-title">1. Paste or upload AI scores</h3>
                  <span className="plate-meta mono">CSV</span>
                </div>

                <textarea
                  className="fusion-textarea mono"
                  value={csvText}
                  onChange={(e) => {
                    setCsvText(e.target.value);
                    setCsvEdited(true);
                  }}
                  spellCheck={false}
                  aria-label="Paste CSV of AI antibody scores"
                />

                <input
                  ref={fileInputRef}
                  type="file"
                  accept=".csv,.txt,text/csv"
                  style={{ display: 'none' }}
                  onChange={handleFileChange}
                />

                <div className="fusion-btn-row">
                  <button
                    type="button"
                    className="primary-btn fusion-action-btn"
                    onClick={() => fileInputRef.current?.click()}
                  >
                    Upload CSV ↑
                  </button>
                  <button
                    type="button"
                    className="secondary-btn fusion-action-btn"
                    onClick={() => {
                      setCsvText(SAMPLE_AI_CSV);
                      setCsvEdited(false);
                    }}
                  >
                    Load sample
                  </button>
                </div>

                <div className="fusion-toggles">
                  <div className="fusion-option-row">
                    <label className="fusion-check">
                      <input
                        type="checkbox"
                        checked={autoBalance}
                        onChange={(e) => setAutoBalance(e.target.checked)}
                      />
                      <span>Auto-balance physics vs. AI</span>
                    </label>
                    <InfoTooltip
                      ariaLabel="About auto-balancing physics vs AI"
                      content="Uses continuous physics-guided blend weights fitted via nested cross-validation (not a hard pass/fail filter). On Fv-only inputs, learned blending and an equal 50/50 split perform similarly (5-assay mean ρ = 0.4561 vs. 0.4562), while learned blending is decisive for Full-IgG heat stability Tm2 (ρ = 0.3112 vs. 0.1724 for equal weights)."
                    />
                  </div>

                  <div className="fusion-option-row">
                    <label className="fusion-check isotype-check">
                      <input
                        type="checkbox"
                        checked={includeIsotype}
                        onChange={(e) => setIncludeIsotype(e.target.checked)}
                      />
                      <span>Include IgG1 / IgG2 / IgG4 type</span>
                    </label>
                    <InfoTooltip
                      ariaLabel="About IgG isotype constant-domain physics"
                      content="Adds constant-domain (CH3) isotype physics for Full-IgG antibodies, lifting heat stability (Tm2) Spearman ρ from 0.02 to 0.31."
                    />
                  </div>
                </div>
              </div>

              {/* Right Card: 2. How physics-guided blending splits weight across all 5 clinical tests */}
              <div className="plate fusion-right-card">
                <div className="fusion-card-top">
                  <div className="plate-title-with-tip">
                    <h3 className="plate-title">2. How physics-guided blending splits weight across all 5 clinical tests</h3>
                    <InfoTooltip
                      ariaLabel="About the 5-assay physics-guided blending weights"
                      content="Mean nested 5-fold cluster-CV blend weights on GDPa1 (Fv-only for HIC–Titer and upper Tm2; Full-IgG for lower Tm2): surface assays lean on 3D physics, cell yield leans on AI, and Tm2 blending (ρ = 0.31 vs. 0.17) relies on IgG isotype."
                    />
                  </div>

                  <div className="gate-legend mono">
                    <span className="gate-legend-item">
                      <span className="gate-swatch phys" />
                      3D physics
                    </span>
                    <span className="gate-legend-item">
                      <span className="gate-swatch ai" />
                      Antibody AI
                    </span>
                    <span className="gate-legend-item">
                      <span className="gate-swatch iso" />
                      Isotype
                    </span>
                  </div>
                </div>

                <div className="gate-svg-wrap">
                  <PhysicsGateSpectrumSvg autoBalance={autoBalance} includeIsotype={includeIsotype} />
                </div>
              </div>
            </div>

            {/* Live blended CSV preview appears cleanly when the user uploads or edits custom CSV rows */}
            {csvEdited && parsedCsvRows.length > 0 && (
              <div className="plate fusion-preview-plate">
                <div className="fusion-card-top">
                  <h3 className="plate-title">Blended score preview</h3>
                  <span className="plate-meta mono">{parsedCsvRows.length} antibodies</span>
                </div>
                <div className="bench-table-scroll">
                  <table className="compact-table">
                    <thead>
                      <tr>
                        <th>Antibody</th>
                        <th>Isotype</th>
                        <th className="num">AbLang2</th>
                        <th className="num">ESM-2</th>
                        <th className="num">Blended clumping</th>
                        <th className="num">Blended stickiness</th>
                      </tr>
                    </thead>
                    <tbody>
                      {parsedCsvRows.map((row) => (
                        <tr key={row.antibody}>
                          <td className="model-cell">{row.antibody}</td>
                          <td className="mono muted-num">{includeIsotype ? row.isotype : 'Fv-only'}</td>
                          <td className="num mono">{row.ablang2.toFixed(2)}</td>
                          <td className="num mono">{row.esm2.toFixed(2)}</td>
                          <td className="num mono gain-pine">{row.blendedClumping.toFixed(2)}</td>
                          <td className="num mono gain-pine">{row.blendedStickiness.toFixed(2)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </section>
  );
}
