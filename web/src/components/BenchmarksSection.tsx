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
          <div className="section-heading-stack">
            <h2 className="section-title">
              <span className="desktop-only-inline">How well does physics predict lab tests?</span>
              <span className="mobile-only-inline">Lab accuracy</span>{' '}
              <InfoTooltip
                ariaLabel="About benchmark datasets"
                content="Tested on 246 drugs in GDPa1 and 137 uniform-IgG1 drugs in Jain 2017 (135 shared sequences, 133 matched 3D models from GDPa1). Cross-lab tests use strict <90% match splits. Jetha 2018 tests 97 variants of one parent scaffold."
              />
            </h2>
            <p className="section-lead">
              Tested across 246 drug-stage antibodies and external labs, with strict checks against data leaks. Scores track lab prep tests, not clinical trial outcomes.
            </p>
          </div>

          <div className="section-right-tip desktop-only-inline-flex">
            <span>Rank correlation (ρ)</span>
            <InfoTooltip
              align="right"
              ariaLabel="About Spearman rank correlation"
              content="Spearman rank correlation ρ runs from −1 to +1. Higher means better ranking of sticky vs. smooth antibodies."
            />
          </div>
        </div>

        {/* Top 2-column grid: Card A (Self-clumping without training) + Card B (All 5 clinical tests) */}
        <div className="bench-grid">
          {/* Card A: Self-clumping without training */}
          <div className="plate bench-card">
            <div className="bench-card-header">
              <h3 className="bench-card-title">
                <span className="desktop-only-inline">Self-clumping without training</span>
                <span className="mobile-only-inline">Clumping without training</span>
                <InfoTooltip
                  ariaLabel="About zero-shot self-clumping benchmark"
                  content="With 0 training labels, ThermoAb-ZS (3D) scores +0.5518 (95% CI +0.458 to +0.636). It beats all 13 official GDPa1 baselines reporting AC-SINS (best AI AbLang2 +0.5344; commercial MOE 3D +0.4656). The raw 3D tip dipole alone (+0.5095) beats 12 of 13 and trails AbLang2."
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

            <div className="bench-card-foot mono">
              0 labels · ThermoAb-ZS (3D) +0.5518 · raw axial dipole +0.5095
            </div>
          </div>

          {/* Card B: All 5 clinical tests */}
          <div className="plate bench-card bench-card-b">
            <div className="bench-card-header">
              <h3 className="bench-card-title">
                <span>All 5 lab tests</span>
                <InfoTooltip
                  ariaLabel="About 5-fold cross-validation benchmark"
                  content="Uses 5-fold cluster CV on GDPa1 Full-IgG (tip + IgG type, matching ESM2+TAP). Fv-only scores 0.4561 mean and 0.6765 HIC. Jain 2017 is a 9-test mean on uniform IgG1."
                />
              </h3>
              <span className="plate-meta mono">
                <span className="desktop-only-inline">GDPa1 Full-IgG · Jain 2017</span>
                <span className="mobile-only-inline">Full-IgG · Jain 2017</span>
              </span>
            </div>

            <div className="bench-table-scroll bench-card-body">
              <table className="compact-table bench-b-table">
                <thead>
                  <tr>
                    <th>Model</th>
                    <th className="num hide-mobile-col">Clump</th>
                    <th className="num hide-mobile-col">Sticky</th>
                    <th className="num">Full-IgG</th>
                    <th className="num">Jain 2017</th>
                  </tr>
                </thead>
                <tbody>
                  {BENCHMARK_CARD_B_ROWS.map((row) => (
                    <tr key={row.model} className={row.highlight ? 'highlight-pine-row' : undefined}>
                      <td className={row.highlight ? 'model-cell bold' : 'model-cell'}>{row.model}</td>
                      <td className={`num mono hide-mobile-col${row.highlight ? ' gain-pine' : ''}`}>{row.clumping}</td>
                      <td className={`num mono hide-mobile-col${row.highlight ? ' gain-pine' : ''}`}>{row.stickiness}</td>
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

            <div className="bench-card-foot mono">
              5-fold cluster CV · Full-IgG mean ρ = 0.4938 (Fv-only 0.4561)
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
                content="Models train in one lab and test in another below 90% global NW match. AbLang2 drops to +0.02–0.03 on stickiness. ThermoAb holds +0.51–0.69 across four HIC stickiness transfers and +0.6203 on 3D Jain 2017 clumping. Sequence-only Jain 2024 clumping (n = 37) is +0.2302 best. Jetha 2018 tests 97 variants of one scaffold."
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

          <div className="bench-card-foot mono">
            Strict &lt;90% NW: +0.51–0.69 on four HIC stickiness transfers &amp; +0.6203 on 3D Jain 2017 clumping · Sequence-only Jain 2024 clumping +0.2302 best
          </div>
        </div>
      </div>
    </section>
  );
}
