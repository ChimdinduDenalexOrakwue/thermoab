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

function PhysicsGateSpectrum({
  autoBalance,
  includeIsotype,
}: {
  autoBalance: boolean;
  includeIsotype: boolean;
}) {
  const rows = [
    {
      name: 'Stickiness',
      assay: 'HIC',
      phys: autoBalance ? 77 : 50,
      ai: autoBalance ? 23 : 50,
      rho: autoBalance ? 'ρ = 0.68' : 'ρ = 0.66',
      physLabel: autoBalance ? '77% physics' : '50% physics',
      physShort: autoBalance ? '77% phys' : '50% phys',
      aiLabel: autoBalance ? '23% AI' : '50% AI',
    },
    {
      name: 'Clumping',
      assay: 'AC-SINS',
      phys: autoBalance ? 67 : 50,
      ai: autoBalance ? 33 : 50,
      rho: autoBalance ? 'ρ = 0.65' : 'ρ = 0.66',
      physLabel: autoBalance ? '67% physics' : '50% physics',
      physShort: autoBalance ? '67% phys' : '50% phys',
      aiLabel: autoBalance ? '33% AI' : '50% AI',
    },
    {
      name: 'Off-target',
      assay: 'PR-CHO',
      phys: autoBalance ? 39 : 50,
      ai: autoBalance ? 61 : 50,
      rho: autoBalance ? 'ρ = 0.58' : 'ρ = 0.58',
      physLabel: autoBalance ? '39% physics' : '50% physics',
      physShort: autoBalance ? '39% phys' : '50% phys',
      aiLabel: autoBalance ? '61% AI' : '50% AI',
    },
    {
      name: 'Cell yield',
      assay: 'Titer',
      phys: autoBalance ? 27 : 50,
      ai: autoBalance ? 73 : 50,
      rho: autoBalance ? 'ρ = 0.35' : 'ρ = 0.34',
      physLabel: autoBalance ? '27% phys' : '50% phys',
      physShort: autoBalance ? '27% phys' : '50% phys',
      aiLabel: autoBalance ? '73% AI' : '50% AI',
    },
  ];

  const tmFvPhys = autoBalance ? 21 : 50;
  const tmFvAi = 100 - tmFvPhys;
  const tmIsoFv = autoBalance ? 6 : 25;
  const tmIsoConst = autoBalance ? 68 : 25;
  const tmIsoAi = 100 - tmIsoFv - tmIsoConst;

  return (
    <div
      className="gate-spectrum"
      role="img"
      aria-label="Physics-guided blending weights across all 5 lab tests showing 3D physics, Antibody AI, and IgG isotype shares"
    >
      {rows.map((row) => (
        <div key={row.assay} className="gate-row">
          <div className="gate-row-label">
            <span className="gate-assay-name">{row.name}</span>
            <span className="gate-assay-code mono">{row.assay}</span>
            <span className="gate-row-rho mono mobile-only-inline">{row.rho}</span>
          </div>
          <div className="gate-bar-track">
            <div className="gate-seg phys" style={{ width: `${row.phys}%` }}>
              <span className="desktop-only-inline">{row.physLabel}</span>
              <span className="mobile-only-inline">{row.physShort}</span>
            </div>
            <div className="gate-seg ai" style={{ width: `${row.ai}%` }}>
              <span>{row.aiLabel}</span>
            </div>
          </div>
          <span className="gate-row-rho mono desktop-only-inline">{row.rho}</span>
        </div>
      ))}

      {/* Row 5: Heat stability (Tm2) — Fv-only vs Full-IgG Isotype */}
      <div className="gate-row gate-row-tm2">
        <div className="gate-row-label">
          <span className="gate-assay-name">Heat stability</span>
          <span className="gate-assay-code mono">Tm2</span>
        </div>
        <div className="gate-tm2-stack">
          <div className="gate-tm2-line">
            <div className="gate-bar-track gate-bar-slim">
              <div className="gate-seg phys" style={{ width: `${tmFvPhys}%` }}>
                <span>{`${tmFvPhys}% Fv`}</span>
              </div>
              <div className="gate-seg ai" style={{ width: `${tmFvAi}%` }}>
                <span>{`${tmFvAi}% AI`}</span>
              </div>
            </div>
            <span className="gate-row-rho mono muted-rho">{autoBalance ? 'ρ = 0.02' : 'ρ = 0.03'}</span>
          </div>

          <div className={`gate-tm2-line${includeIsotype ? '' : ' is-dimmed'}`}>
            <div className="gate-bar-track gate-bar-slim">
              <div className="gate-seg phys" style={{ width: `${tmIsoFv}%` }}>
                {!autoBalance && <span>25% Fv</span>}
              </div>
              <div className="gate-seg iso" style={{ width: `${tmIsoConst}%` }}>
                <span className="desktop-only-inline">
                  {autoBalance ? '68% Isotype (IgG1/2/4)' : '25% Isotype'}
                </span>
                <span className="mobile-only-inline">{autoBalance ? '68% IgG type' : '25% IgG'}</span>
              </div>
              <div className="gate-seg ai" style={{ width: `${tmIsoAi}%` }}>
                <span>{`${tmIsoAi}% AI`}</span>
              </div>
            </div>
            <span className="gate-row-rho mono">{autoBalance ? 'ρ = 0.31' : 'ρ = 0.17'}</span>
          </div>
        </div>
      </div>

      <div className="gate-axis-row" aria-hidden="true">
        <span className="gate-axis-spacer" />
        <div className="gate-axis-ticks mono">
          <span>0%</span>
          <span>25%</span>
          <span>50%</span>
          <span>75%</span>
          <span>100%</span>
        </div>
        <span className="gate-axis-spacer-right" />
      </div>
    </div>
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
      setInputError('Paste a heavy chain (at least 70 letters) and a light chain (at least 65 letters).');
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
          <div className="section-heading-stack">
            <h2 className="section-title">
              <span>{mode === 'check' ? 'Check an antibody' : 'Combine physics and AI'}</span>{' '}
              {mode === 'check' ? (
                <InfoTooltip
                  ariaLabel="How to check an antibody"
                  content="Pick one of three real antibodies or paste any heavy (VH) and light (VL) chain sequence. ThermoAb scores tip charge and oily patches right in your browser."
                />
              ) : (
                <InfoTooltip
                  ariaLabel="How physics-guided blending works"
                  content="ThermoAb shifts the mix for each test. Surface tests like clumping and stickiness lean on 3D physics. Cell yield and heat stability lean on AI and antibody type."
                />
              )}
            </h2>
            <p className="section-lead">
              {mode === 'check'
                ? 'Pick a clinical drug below, or paste any heavy (VH) and light (VL) chain to score its lab prep risk.'
                : 'See how ThermoAb blends 3D physics with AI scores across 5 lab tests, or upload your own CSV.'}
            </p>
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
                      content="Lab self-clumping risk at blood pH 7.4 (AC-SINS). Uneven tip charge is a proposed cause of antibodies pulling together in dense liquid."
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
                      content="Surface oiliness in a lab filter test (HIC). Exposed greasy patches on loops H1, L2, and L3 make antibodies cling to columns."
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
                      content="Unwanted sticking to cells (PR-CHO). Extra positive tip charge pulls the antibody onto negative cell membranes."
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
                      content="Net charge on the six binding loops at pH 7.4, plus pI (the pH where the tip has zero net charge). Strong positive tips raise clumping risk."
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
                    content="Ranked against 246 drug-stage antibodies in the GDPa1 lab dataset. Higher percentile means higher lab prep risk."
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
                      content="Uses smooth learned blend weights, not a hard pass/fail cutoff. On tips alone (Fv-only), learned and 50/50 mixes tie (mean ρ = 0.4561 vs. 0.4562). On Full-IgG heat stability (Tm2), learned weights lift ρ from 0.1724 to 0.3112."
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
                      ariaLabel="About IgG constant-region physics"
                      content="Adds constant-region (CH3) physics for Full-IgG antibodies. This lifts heat stability (Tm2) rank correlation ρ from 0.02 to 0.31."
                    />
                  </div>
                </div>
              </div>

              {/* Right Card: 2. Blend weights across 5 lab tests */}
              <div className="plate fusion-right-card">
                <div className="fusion-card-top">
                  <h3 className="plate-title">
                    <span>2. Blend weights across 5 lab tests</span>{' '}
                    <InfoTooltip
                      ariaLabel="About the 5-test blending weights"
                      content="Learned 5-fold cluster-CV blend weights on GDPa1. Surface tests lean on 3D physics, cell yield leans on AI, and heat stability (Tm2) leans on IgG type."
                    />
                  </h3>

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
                  <PhysicsGateSpectrum autoBalance={autoBalance} includeIsotype={includeIsotype} />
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
