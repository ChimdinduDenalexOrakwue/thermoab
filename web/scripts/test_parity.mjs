/**
 * Automated Cross-Language Parity Test: Python `thermoab` vs TypeScript `src/engine/thermoab.ts`.
 *
 * Verifies < 1e-12 exact floating-point parity across:
 *   - All 3 clinical presets (Bococizumab, Adalimumab, Trastuzumab) — both Track A (Fv-only) and Track B (Full-IgG)
 *   - Synthetic point-mutant & multi-mutant VH/VL variants (including free Cys, Lambda light chain, IgG1/IgG2/IgG4)
 *   - Exact AHo/IMGT CDR segmentation (H1-H3, L1-L3 spans & anchors)
 *   - Every single numerical key returned by `score_antibody_seq`
 */

import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { AA20, scoreAntibodySeq, segmentVh, segmentVl } from '../src/engine/thermoab.ts';
import { BENCHMARK_CARD_C_ROWS, CLINICAL_PRESETS } from '../src/engine/clinicalData.ts';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const standaloneSrc = path.resolve(__dirname, '../../src');
const workspaceSrc = path.resolve(__dirname, '../../thermoab/src');
const pyPkgSrc = fs.existsSync(path.join(standaloneSrc, 'thermoab')) ? standaloneSrc : workspaceSrc;
const summaryPath = fs.existsSync(path.resolve(__dirname, '../../results/benchmark_summary.json'))
  ? path.resolve(__dirname, '../../results/benchmark_summary.json')
  : path.resolve(__dirname, '../../thermoab/results/benchmark_summary.json');

function mulberry32(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function mutateSeq(seq, rng, nMuts, protectedIndices) {
  const arr = seq.split('');
  let applied = 0;
  let guard = 0;
  while (applied < nMuts && guard < 200) {
    guard++;
    const idx = Math.floor(rng() * arr.length);
    if (protectedIndices.has(idx)) continue;
    const nextAa = AA20[Math.floor(rng() * 20)];
    if (nextAa !== arr[idx]) {
      arr[idx] = nextAa;
      applied++;
    }
  }
  return arr.join('');
}

const rng = mulberry32(20261201);

const testCases = [];

// 1. All 3 clinical presets (Track A + Track B)
for (const p of CLINICAL_PRESETS) {
  testCases.push({
    name: `${p.id}_trackA`,
    vh: p.vh,
    vl: p.vl,
    hcSubtype: null,
    lcSubtype: null,
  });
  testCases.push({
    name: `${p.id}_trackB_${p.hcSubtype}`,
    vh: p.vh,
    vl: p.vl,
    hcSubtype: p.hcSubtype,
    lcSubtype: p.lcSubtype,
  });
}

// 2. Synthetic Lambda + IgG4 clinical-like variant + unpaired Cys & liability motifs (NG/DG/N-glyco)
const boco = CLINICAL_PRESETS[0];
const syntheticLambdaVl =
  'QSVLTQPPSVSGAPGQRVTISCTGSSSNIGAGYDVHWYQQLPGTAPKLLIYGNSNRPSGVPDRFSGSKSGTSASLAITGLQAEDEADYYCQSYDSSLSGSVFGGGTKLTVL';
testCases.push({
  name: 'synthetic_lambda_igg4',
  vh: boco.vh,
  vl: syntheticLambdaVl,
  hcSubtype: 'IgG4',
  lcSubtype: null,
});

// 3. 18 synthetic mutant VH/VL pairs across the 3 clinical scaffolds (including CDR charge/aromatic/Cys swaps)
for (let i = 0; i < 18; i++) {
  const base = CLINICAL_PRESETS[i % CLINICAL_PRESETS.length];
  const vhR = segmentVh(base.vh);
  const vlR = segmentVl(base.vl);
  // Keep conserved anchors intact on most mutants, allow CDR & framework substitutions
  const protVh = new Set([vhR.cys23Idx, vhR.trp43Idx, vhR.cys106Idx, vhR.jAnchorIdx, vhR.jAnchorIdx + 1, vhR.jAnchorIdx + 3]);
  const protVl = new Set([vlR.cys23Idx, vlR.trp43Idx, vlR.cys106Idx, vlR.jAnchorIdx, vlR.jAnchorIdx + 1, vlR.jAnchorIdx + 3]);
  const mutVh = mutateSeq(base.vh, rng, 3 + (i % 5), protVh);
  const mutVl = mutateSeq(base.vl, rng, 3 + ((i + 2) % 4), protVl);
  const isotypes = [null, 'IgG1', 'IgG2', 'IgG4'];
  testCases.push({
    name: `mutant_${base.id}_${i + 1}`,
    vh: mutVh,
    vl: mutVl,
    hcSubtype: isotypes[i % isotypes.length],
    lcSubtype: null,
  });
}

const pyCode = `
import json, sys
from thermoab import score_antibody_seq, segment_vh, segment_vl

cases = json.loads(sys.stdin.read())
out = []
for c in cases:
    vh_r = segment_vh(c["vh"])
    vl_r = segment_vl(c["vl"])
    prof = score_antibody_seq(c["vh"], c["vl"], hc_subtype=c["hcSubtype"], lc_subtype=c["lcSubtype"])
    out.append({
        "name": c["name"],
        "vh_cdrs": [vh_r.cdr1, vh_r.cdr2, vh_r.cdr3],
        "vl_cdrs": [vl_r.cdr1, vl_r.cdr2, vl_r.cdr3],
        "is_lambda": vl_r.is_lambda,
        "profile": prof,
    })
print(json.dumps(out))
`;

const pyRaw = execFileSync('python3', ['-c', pyCode], {
  input: JSON.stringify(testCases),
  env: { ...process.env, PYTHONPATH: pyPkgSrc },
  encoding: 'utf-8',
  maxBuffer: 16 * 1024 * 1024,
});
const pyResults = JSON.parse(pyRaw);

const TOL = 1e-12;
let maxErr = 0.0;
let totalFields = 0;

for (let i = 0; i < testCases.length; i++) {
  const c = testCases[i];
  const py = pyResults[i];
  const tsVh = segmentVh(c.vh);
  const tsVl = segmentVl(c.vl);
  const tsProf = scoreAntibodySeq(c.vh, c.vl, c.hcSubtype, c.lcSubtype);

  const tsVhCdrs = [tsVh.cdr1, tsVh.cdr2, tsVh.cdr3];
  const tsVlCdrs = [tsVl.cdr1, tsVl.cdr2, tsVl.cdr3];
  if (JSON.stringify(tsVhCdrs) !== JSON.stringify(py.vh_cdrs)) {
    throw new Error(`VH CDR mismatch on ${c.name}: TS=${JSON.stringify(tsVhCdrs)} vs PY=${JSON.stringify(py.vh_cdrs)}`);
  }
  if (JSON.stringify(tsVlCdrs) !== JSON.stringify(py.vl_cdrs)) {
    throw new Error(`VL CDR mismatch on ${c.name}: TS=${JSON.stringify(tsVlCdrs)} vs PY=${JSON.stringify(py.vl_cdrs)}`);
  }
  if (tsVl.isLambda !== py.is_lambda) {
    throw new Error(`is_lambda mismatch on ${c.name}: TS=${tsVl.isLambda} vs PY=${py.is_lambda}`);
  }

  const pyKeys = Object.keys(py.profile).sort();
  const tsKeys = Object.keys(tsProf).sort();
  if (JSON.stringify(tsKeys) !== JSON.stringify(pyKeys)) {
    throw new Error(`Key set mismatch on ${c.name}: TS(${tsKeys.length}) vs PY(${pyKeys.length})`);
  }

  for (const k of pyKeys) {
    const err = Math.abs(tsProf[k] - py.profile[k]);
    if (err > maxErr) maxErr = err;
    if (!(err < TOL)) {
      throw new Error(`PARITY FAILURE [${c.name}.${k}]: TS=${tsProf[k]} vs PY=${py.profile[k]} (err=${err})`);
    }
    totalFields++;
  }
}

// 4. Verify Card C strict <90% NW external transfer rows against results/benchmark_summary.json
const summary = JSON.parse(fs.readFileSync(summaryPath, 'utf-8'));
const xfer = summary.cross_dataset_zero_overlap_transfer;
const fmtSigned2 = (v) => `${v >= 0 ? '+' : '−'}${Math.abs(v).toFixed(2)}`;
const expectedCardC = [
  {
    entry: xfer.GDPa1_to_Jain2024_strict_lt90_seq_only.HIC_to_HIC,
    modelKey: 'ThermoAb_Seq',
    variant: 'Sequence',
  },
  {
    entry: xfer.GDPa1_to_Jetha2019_HIC,
    modelKey: 'ThermoAb_Gate_Seq',
    variant: 'Blended 1D',
  },
  {
    entry: xfer.Jain2017_to_GDPa1_disjoint_lt90.HIC_to_HIC,
    modelKey: 'ThermoAb_Gate_3D',
    variant: 'Blended 3D',
  },
  {
    entry: xfer.GDPa1_disjoint_lt90_to_Jain2017.HIC_to_HIC,
    modelKey: 'ThermoAb_Gate_3D',
    variant: 'Blended 3D',
  },
  {
    entry: xfer.GDPa1_disjoint_lt90_to_Jain2017['AC-SINS_pH7.4_to_ACSINS'],
    modelKey: 'ThermoAb_Gate_3D',
    variant: 'Blended 3D',
  },
];

if (BENCHMARK_CARD_C_ROWS.length !== expectedCardC.length) {
  throw new Error(`Card C row count mismatch: got ${BENCHMARK_CARD_C_ROWS.length}, expected ${expectedCardC.length}`);
}

for (let i = 0; i < expectedCardC.length; i++) {
  const row = BENCHMARK_CARD_C_ROWS[i];
  const { entry, modelKey, variant } = expectedCardC[i];
  if (!row.test.includes('<90% NW')) {
    throw new Error(`Card C row ${i + 1} missing strict <90% NW label: ${row.test}`);
  }
  if (row.cohort.includes('43')) {
    throw new Error(`Card C row ${i + 1} must not include non-<90% n = 43 cohort: ${row.cohort}`);
  }
  const expCohort = `n = ${entry.AbLang2.n}`;
  const expAi = fmtSigned2(entry.AbLang2.spearman);
  const expThermo = fmtSigned2(entry[modelKey].spearman);
  const expGain = fmtSigned2(entry[modelKey].spearman - entry.AbLang2.spearman);
  if (
    row.cohort !== expCohort ||
    row.thermoabVariant !== variant ||
    row.ai !== expAi ||
    row.thermoab !== expThermo ||
    row.gain !== expGain
  ) {
    throw new Error(
      `Card C row ${i + 1} parity mismatch: got ${JSON.stringify(row)} vs expected cohort=${expCohort} variant=${variant} ai=${expAi} thermoab=${expThermo} gain=${expGain}`,
    );
  }
}

// 5. Verify all 5 strict <90% NW Card C rows remain visible on mobile (no .hide-mobile-transfer-row hiding)
const benchmarksSrc = fs.readFileSync(path.resolve(__dirname, '../src/components/BenchmarksSection.tsx'), 'utf-8');
const stylesSrc = fs.readFileSync(path.resolve(__dirname, '../src/styles.css'), 'utf-8');
if (benchmarksSrc.includes('hide-mobile-transfer-row') || benchmarksSrc.includes('showOnCompactMobile')) {
  throw new Error('BenchmarksSection.tsx must not hide Card C rows on mobile via hide-mobile-transfer-row / showOnCompactMobile');
}
if (stylesSrc.includes('hide-mobile-transfer-row')) {
  throw new Error('styles.css must not define .hide-mobile-transfer-row');
}
const cardCBlockMatch = benchmarksSrc.match(/BENCHMARK_CARD_C_ROWS\.map\(\(row\)\s*=>\s*\(([\s\S]*?)<\/tr>/);
if (!cardCBlockMatch) {
  throw new Error('Could not locate BENCHMARK_CARD_C_ROWS map block in BenchmarksSection.tsx');
}
if (/hide-mobile-row|display:\s*['"]none['"]/.test(cardCBlockMatch[1])) {
  throw new Error('Card C row template in BenchmarksSection.tsx must not hide any of the 5 strict <90% NW rows on mobile');
}

// 6. Verify retracted Bayesian OOD fusion strings are absent across src/
const srcRoot = path.resolve(__dirname, '../src');
const retractedThermoabPatterns = [
  /7\.29%/,
  /4\.01%/,
  /15\.72%/,
  /0\.221\s*→\s*0\.205/,
  /w\s*∝\s*σ/,
  /\bBayesian\b/i,
];
function scanDir(dir) {
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) scanDir(full);
    else if (/\.(ts|tsx|css|json)$/.test(entry.name)) {
      const txt = fs.readFileSync(full, 'utf-8');
      for (const re of retractedThermoabPatterns) {
        if (re.test(txt)) {
          throw new Error(`Retracted Bayesian OOD pattern ${re} found in ${path.relative(srcRoot, full)}`);
        }
      }
    }
  }
}
scanDir(srcRoot);

console.log(
  `CROSS-LANGUAGE PARITY PASSED: ${testCases.length} antibodies (${totalFields} biophysical features + exact AHo CDR loops) + 5/5 strict <90% NW Card C rows (mobile-visible) + 0 retracted strings | max_err = ${maxErr.toExponential(2)} (< 1e-12)`,
);
