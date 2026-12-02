import {
  BENCHMARK_CARD_A_ROWS,
  BENCHMARK_CARD_B_ROWS,
  BENCHMARK_CARD_C_ROWS,
} from '../engine/clinicalData.ts';
import { InfoTooltip } from './InfoTooltip.tsx';

export function BenchmarksSection() {
  return (
    <section id="benchmarks" className="band-section">
      <div className="container">
        <div className="section-header-row">
          <div className="heading-with-tip">
            <h2 className="section-title">
              <span className="desktop-only-inline">How well does physics predict lab results?</span>
              <span className="mobile-only-inline">Lab accuracy</span>
            </h2>
            <InfoTooltip
              ariaLabel="About benchmark datasets"
              content="Evaluated across 246 clinical antibodies in GDPa1, cross-lab reassay on 137 uniform-IgG1 Jain 2017 antibodies (135/137 shared sequences, 133 ABB3 structures joined from GDPa1), and strict <90% Needleman-Wunsch external transfers (Jetha 2018 comprises 97 variants of one parental scaffold)."
            />
          </div>

          <div className="section-right-tip desktop-only-inline-flex">
            <span>Rank correlation</span>
            <InfoTooltip
              align="right"
              ariaLabel="About Spearman rank correlation"
              content="Spearman rank correlation ρ (higher is better)."
            />
          </div>
        </div>

        {/* Top 2-column grid: Card A (Self-clumping zero-shot) + Card B (All 5 clinical tests) */}
        <div className="bench-grid">
          {/* Card A: Self-clumping without training */}
          <div className="plate bench-card">
            <div className="bench-card-header">
              <h3 className="bench-card-title">
                <span className="desktop-only-inline">Self-clumping without training</span>
                <span className="mobile-only-inline">Clumping without training</span>
                <InfoTooltip
                  ariaLabel="About zero-shot self-clumping benchmark"
                  content="Zero-shot composite physics ThermoAb-ZS (3D) (+0.5518, 95% CI [+0.458, +0.636]) uses 0 developability training labels and surpasses all 13 official GDPa1 comparators reporting AC-SINS (out of 17 total, including 1 random predictor; best official AbLang2 +0.5344, commercial MOE 3D +0.4656). The unfitted raw 3D axial Fv dipole alone (+0.5095) surpasses 12 of 13 and does not beat AbLang2."
                />
              </h3>
              <span className="plate-meta mono">
                <span className="desktop-only-inline">AC-SINS · n = 242</span>
                <span className="mobile-only-inline">AC-SINS</span>
              </span>
            </div>

            <div className="bench-bar-list">
              {BENCHMARK_CARD_A_ROWS.map((row) => {
                const fillPct = Math.min(100, Math.max(4, (row.value / 0.62) * 100));
                return (
                  <div
                    key={row.label}
                    className={`bench-bar-row${row.hideOnMobile ? ' hide-mobile-row' : ''}`}
                  >
                    <div className="bench-bar-label-wrap">
                      <span className={`bench-bar-name${row.bold ? ' bold' : ''}`}>
                        <span className="desktop-only-inline">{row.label}</span>
                        <span className="mobile-only-inline">{row.mobileLabel}</span>
                      </span>
                      <span className="bench-bar-val mono mobile-inline-val" style={{ color: row.valColor }}>
                        {row.display}
                      </span>
                    </div>
                    <div className="bench-bar-track" aria-hidden="true">
                      <div
                        className="bench-bar-fill"
                        style={{ width: `${fillPct}%`, backgroundColor: row.color }}
                      />
                    </div>
                    <div className="bench-bar-val mono desktop-only-val" style={{ color: row.valColor }}>
                      {row.display}
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Card B: All 5 clinical tests */}
          <div className="plate bench-card bench-card-b">
            <div className="bench-card-header">
              <h3 className="bench-card-title">
                <span>All 5 clinical tests</span>
                <InfoTooltip
                  ariaLabel="About 5-fold cross-validation benchmark"
                  content="Strict 5-fold hierarchical-cluster CV on GDPa1 Full-IgG (variable region + constant isotype, matching official ESM2+TAP inputs; Fv-only Blended 3D scores 0.46 5-assay mean / 0.68 HIC) and uniform-IgG1 Jain 2017 (9-assay mean, nested inner cross-validation)."
                />
              </h3>
              <span className="plate-meta mono">
                <span className="desktop-only-inline">GDPa1 Full-IgG · Jain 2017</span>
                <span className="mobile-only-inline">Full-IgG · Jain 2017</span>
              </span>
            </div>

            <div className="bench-table-scroll">
              <table className="compact-table">
                <thead>
                  <tr>
                    <th>Model</th>
                    <th className="num">Clumping</th>
                    <th className="num">Stickiness</th>
                    <th className="num">Full-IgG Avg</th>
                    <th className="num">
                      <span className="desktop-only-inline">Jain 2017 (9-assay)</span>
                      <span className="mobile-only-inline">Jain 2017</span>
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {BENCHMARK_CARD_B_ROWS.map((row) => (
                    <tr key={row.model} className={row.highlight ? 'highlight-pine-row' : undefined}>
                      <td className={row.highlight ? 'model-cell bold' : 'model-cell'}>{row.model}</td>
                      <td className={`num mono${row.highlight ? ' gain-pine' : ''}`}>{row.clumping}</td>
                      <td className={`num mono${row.highlight ? ' gain-pine' : ''}`}>{row.stickiness}</td>
                      <td
                        className={`num mono${
                          row.highlight ? ' gain-pine bold' : row.boldAvg5 ? ' bold-ink' : ''
                        }`}
                      >
                        {row.avg5}
                      </td>
                      <td className={`num mono${row.highlight ? ' gain-pine bold' : ' muted-num'}`}>
                        {row.jain2017}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>

        {/* Full-Width Card C: Unseen antibody transfer (<90% match) */}
        <div className="plate bench-card-c">
          <div className="bench-card-header">
            <h3 className="bench-card-title">
              <span className="desktop-only-inline">Unseen antibody transfer (&lt;90% match)</span>
              <span className="mobile-only-inline">Unseen transfer (&lt;90%)</span>
              <InfoTooltip
                ariaLabel="About cross-lab unseen antibody transfer"
                content="Models trained in one lab and evaluated on sequence-disjoint antibodies in external labs after strict <90% Needleman-Wunsch global Fv sequence-identity filtering (match +1, mismatch -1, gap -2). Compares AbLang2 against ThermoAb (Sequence physics without 3D models, Blended 1D, or Blended 3D when Fv structures exist); Jetha 2018 tests 97 variants of one parental scaffold. MultiLM scores +0.20 to +0.26 on the first three HIC transfers while ThermoAb holds +0.51 to +0.64 on HIC and clumping."
              />
            </h3>
            <span className="plate-meta mono">
              <span className="desktop-only-inline">Cross-lab transfer</span>
              <span className="mobile-only-inline">AbLang2 vs. ThermoAb</span>
            </span>
          </div>

          <div className="bench-table-scroll">
            <table className="compact-table transfer-table">
              <thead>
                <tr>
                  <th>
                    <span className="desktop-only-inline">Cross-Lab Test</span>
                    <span className="mobile-only-inline">Lab Test</span>
                  </th>
                  <th className="num hide-mobile-col">Cohort</th>
                  <th className="num hide-mobile-col">Variant</th>
                  <th className="num">AbLang2</th>
                  <th className="num">ThermoAb</th>
                  <th className="num hide-mobile-col">Gain</th>
                </tr>
              </thead>
              <tbody>
                {BENCHMARK_CARD_C_ROWS.map((row) => (
                  <tr
                    key={row.test}
                    className={!row.showOnCompactMobile ? 'hide-mobile-transfer-row' : undefined}
                  >
                    <td className="model-cell">
                      <span className="desktop-only-inline">{row.test}</span>
                      <span className="mobile-only-inline">{row.mobileTest}</span>
                    </td>
                    <td className="num mono muted-num hide-mobile-col">{row.cohort}</td>
                    <td className="num mono muted-num hide-mobile-col">{row.thermoabVariant}</td>
                    <td className={`num mono${row.aiCollapsed ? ' gain-copper' : ' muted-num'}`}>{row.ai}</td>
                    <td className="num mono gain-pine bold">{row.thermoab}</td>
                    <td className="num mono gain-pine bold hide-mobile-col">{row.gain}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </section>
  );
}
