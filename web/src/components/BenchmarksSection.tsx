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
              <span>Benchmarks</span>{' '}
              <InfoTooltip
                ariaLabel="About benchmark datasets and Spearman correlation"
                title="How we score accuracy"
                content="Accuracy is measured with rank correlation (ρ) from −1 to +1, where higher means better at sorting sticky antibodies from smooth ones. We tested 246 drug-stage antibodies from one major public study and 137 antibodies from a second lab. All numbers track lab prep behavior, not clinical trial results."
              />
            </h2>
          </div>

          <div className="section-right-tip desktop-only-inline-flex">
            <span>246 antibodies · rank score ρ</span>
            <InfoTooltip
              align="right"
              ariaLabel="About Spearman rank correlation"
              content="Rank correlation (ρ) runs from −1 to +1. Higher values mean the model puts clumpy and smooth antibodies in the right order."
            />
          </div>
        </div>

        {/* Top 2-column grid: Card A (Clumping with zero training) + Card B (5 lab tests) */}
        <div className="bench-grid">
          <div className="plate bench-card">
            <div className="bench-card-header">
              <h3 className="bench-card-title">
                <span>Clumping with zero training</span>
                <InfoTooltip
                  ariaLabel="About zero-shot self-clumping benchmark"
                  title="No training labels"
                  content="Without training on lab labels, 3D tip physics alone ranks clumping risk by measuring uneven surface charge and exposed oily patches on the antibody tip."
                />
              </h3>
              <span className="plate-meta mono">242 drugs · ρ</span>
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

          <div className="plate bench-card bench-card-b">
            <div className="bench-card-header">
              <h3 className="bench-card-title">
                <span>5 lab tests</span>
                <InfoTooltip
                  ariaLabel="About 5-fold cross-validation benchmark"
                  title="Held-out testing across 5 lab tests"
                  content="We split unrelated antibodies into five separate groups so close relatives never appear in both training and testing. Adding the lower stem type reaches 0.49 across five tests, while tips alone reach 0.46. The last column averages nine tests from a second lab."
                />
              </h3>
              <span className="plate-meta mono">Held-out · ρ</span>
            </div>

            <div className="bench-table-scroll bench-card-body">
              <table className="compact-table bench-b-table">
                <thead>
                  <tr>
                    <th>Model</th>
                    <th className="num hide-mobile-col">Clump</th>
                    <th className="num hide-mobile-col">Sticky</th>
                    <th className="num">5-test avg</th>
                    <th className="num">2nd lab</th>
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
          </div>
        </div>

        {/* Full-Width Card C: Testing across different labs */}
        <div className="plate bench-card-c">
          <div className="bench-card-header">
            <h3 className="bench-card-title">
              <span>Testing across different labs</span>
              <InfoTooltip
                ariaLabel="About cross-lab unseen antibody transfer"
                title="Unrelated antibodies across labs"
                content="Each model trains in one lab and tests in another after removing similar sequences. Sequence-trained AI struggles when moving to an unfamiliar lab assay, whereas physical surface traits stay consistent across labs."
              />
            </h3>
            <span className="plate-meta mono">&lt;90% similar</span>
          </div>

          <div className="bench-table-scroll">
            <table className="compact-table transfer-table">
              <thead>
                <tr>
                  <th>Lab test</th>
                  <th className="num hide-mobile-col">Count</th>
                  <th className="num hide-mobile-col">Mode</th>
                  <th className="num">AbLang2 AI</th>
                  <th className="num">ThermoAb</th>
                  <th className="num hide-mobile-col">Gain</th>
                </tr>
              </thead>
              <tbody>
                {BENCHMARK_CARD_C_ROWS.map((row) => (
                  <tr key={row.test}>
                    <td className="model-cell">
                      <span className="desktop-only-inline">{row.mobileTest}</span>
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

        {/* Full-Width Card D: Uncertainty-weighted physics & AI blending on unfamiliar sequences */}
        <div className="plate bench-card-c" style={{ marginTop: '14px' }}>
          <div className="bench-card-header">
            <h3 className="bench-card-title">
              <span>Uncertainty-weighted physics blending</span>
              <InfoTooltip
                ariaLabel="About inverse-variance Bayesian blending of physics and machine learning"
                title="Shifting Weight Automatically on Unfamiliar Antibodies"
                content="Fixed blends use the same mix of physics and machine learning for every antibody, even when a new sequence looks unfamiliar. Weighting each prediction by inverse variance (w ∝ σ⁻²) leans toward the more certain predictor per molecule—cutting held-out low-homology error by 7.29% on hydrophobic stickiness (HIC, 0.221 → 0.205 RMSE, and 13.1% below pure AI) and 4.01% on self-clumping (AC-SINS), as part of a +15.72% average reduction across five cross-domain holdout benchmarks."
              />
            </h3>
            <span className="plate-meta mono">w ∝ σ⁻² · low-homology</span>
          </div>

          <div className="bench-bar-list">
            <div className="bench-bar-row">
              <div className="bench-bar-label-wrap">
                <span className="bench-bar-name bold">
                  <span className="desktop-only-inline">Hydrophobic stickiness (HIC) error cut</span>
                  <span className="mobile-only-inline">HIC error cut</span>
                </span>
                <span className="bench-bar-val mono mobile-inline-val" style={{ color: '#16735B' }}>
                  −7.29%
                </span>
              </div>
              <div className="bench-bar-track" aria-hidden="true">
                <div className="bench-bar-fill" style={{ width: '73%', backgroundColor: '#16735B' }} />
              </div>
              <div className="bench-bar-val mono desktop-only-val" style={{ color: '#16735B' }}>
                −7.29%
              </div>
            </div>

            <div className="bench-bar-row">
              <div className="bench-bar-label-wrap">
                <span className="bench-bar-name bold">
                  <span className="desktop-only-inline">Self-clumping (AC-SINS) error cut</span>
                  <span className="mobile-only-inline">AC-SINS error cut</span>
                </span>
                <span className="bench-bar-val mono mobile-inline-val" style={{ color: '#2457C5' }}>
                  −4.01%
                </span>
              </div>
              <div className="bench-bar-track" aria-hidden="true">
                <div className="bench-bar-fill" style={{ width: '40%', backgroundColor: '#2457C5' }} />
              </div>
              <div className="bench-bar-val mono desktop-only-val" style={{ color: '#2457C5' }}>
                −4.01%
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
