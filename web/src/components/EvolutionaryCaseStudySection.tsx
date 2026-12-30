import { InfoTooltip } from './InfoTooltip.tsx';

interface PartnerPullRow {
  label: string;
  count: string;
  nats: number;
  display: string;
  tone: 'vl-favored' | 'neutral' | 'vl-repulsive';
  tipTitle: string;
  tipContent: string;
}

const DOCKING_SPECTRUM: ReadonlyArray<PartnerPullRow> = [
  {
    label: 'Normal hippo',
    count: '18 models',
    nats: 1.16,
    display: '+1.16',
    tone: 'vl-favored',
    tipTitle: 'Normal hippo antibodies (18)',
    tipContent:
      'Standard hippo antibodies score +1.16, meaning their contact surface strongly prefers pairing with a light chain. Leaving that oily surface bare in water is unfavorable.',
  },
  {
    label: 'Early H1 (classic)',
    count: '6 models',
    nats: 0.67,
    display: '+0.67',
    tone: 'vl-favored',
    tipTitle: 'Early H1 with classic surface (6)',
    tipContent:
      'Six early hippo H1 variants keep the classic four-letter contact patch found in normal antibodies. They score +0.67 and still pair comfortably with a light chain.',
  },
  {
    label: 'Early H1 (loop bridge)',
    count: '6 models',
    nats: 0.59,
    display: '+0.59',
    tone: 'vl-favored',
    tipTitle: 'Early H1 with a cysteine bridge (6)',
    tipContent:
      'Six early H1 variants add a cysteine bridge without water-friendly surface edits. Scoring +0.59 shows this bridge alone does not stop light-chain pairing.',
  },
  {
    label: 'Cow control',
    count: '3 crystals',
    nats: 0.38,
    display: '+0.38',
    tone: 'vl-favored',
    tipTitle: 'Paired cow crystal structures (3)',
    tipContent:
      'Three real cow antibodies solved by X-ray crystallography carry the same cysteine bridge and still pair with a light chain. Their +0.38 score confirms the bridge allows normal pairing.',
  },
  {
    label: 'Polar hippo H1',
    count: '16 models',
    nats: 0.05,
    display: '+0.05',
    tone: 'neutral',
    tipTitle: 'Water-friendly hippo H1 (16)',
    tipContent:
      'Adding water-friendly surface edits drops partner pull almost to zero (+0.05). The surface becomes comfortable in water, though it does not strongly push partners away yet.',
  },
  {
    label: 'Solo-edited H1',
    count: '9 models',
    nats: -0.13,
    display: '−0.13',
    tone: 'vl-repulsive',
    tipTitle: 'H1 with partner-blocking edits (9)',
    tipContent:
      'Nine hippo H1 antibodies also mutate a conserved contact letter at position 103, nudging the score slightly negative (−0.13). That tips them gently away from pairing with a light chain.',
  },
  {
    label: 'Mature llama',
    count: '15 controls',
    nats: -1.09,
    display: '−1.09',
    tone: 'vl-repulsive',
    tipTitle: 'Mature llama mini-antibodies (15)',
    tipContent:
      'Real llama mini-antibodies score −1.09, strongly repelling partner light chains. They are fully adapted to fold and work on their own.',
  },
];

interface SurfaceUndoRow {
  cohort: string;
  count: string;
  surfaceEffect: string;
  coreLabel: string;
  coreDelta: string;
  tone: 'hippo' | 'llama' | 'neutral';
  subtle?: boolean;
  tipTitle: string;
  tipContent: string;
}

const SURFACE_UNDO_ROWS: ReadonlyArray<SurfaceUndoRow> = [
  {
    cohort: 'Hippo H1 (all)',
    count: '25 models',
    surfaceEffect: '+43.3 Å²',
    coreLabel: 'Stronger',
    coreDelta: '−0.63',
    tone: 'hippo',
    tipTitle: 'All 25 reverted hippo H1 antibodies',
    tipContent:
      'Undoing the water-friendly surface edits re-exposes 43.3 square angstroms of oily patch, making the outside stickier. Surprisingly, it makes the inner fold core stronger by 0.63 kcal/mol.',
  },
  {
    cohort: 'Unique H1 families',
    count: '20 models',
    surfaceEffect: '+47.9 Å²',
    coreLabel: 'Stronger',
    coreDelta: '−0.68',
    tone: 'neutral',
    subtle: true,
    tipTitle: 'Check with near-duplicates removed (20)',
    tipContent:
      'Removing five antibodies with shared tail sequences leaves the pattern untouched. Undoing the edits re-exposes 47.9 square angstroms of oily patch while strengthening the core by 0.68 kcal/mol.',
  },
  {
    cohort: 'Polar hippo H1',
    count: '16 models',
    surfaceEffect: '+47.9 Å²',
    coreLabel: 'Stronger',
    coreDelta: '−0.53',
    tone: 'neutral',
    tipTitle: 'Water-friendly H1 subgroup (16)',
    tipContent:
      'In the 16 hippo antibodies with water-friendly surface edits, reverting them re-exposes 47.9 square angstroms of oily patch. Their inner cores still get 0.53 kcal/mol stronger.',
  },
  {
    cohort: 'Early H1 (bridge)',
    count: '6 models',
    surfaceEffect: '+26.3 Å²',
    coreLabel: 'Stronger',
    coreDelta: '−0.60',
    tone: 'neutral',
    tipTitle: 'Early H1 with cysteine bridge (6)',
    tipContent:
      'Six early H1 variants carry only the cysteine bridge. Undoing that edit re-exposes 26.3 square angstroms of oily surface, yet still makes the inner core 0.60 kcal/mol stronger.',
  },
  {
    cohort: 'Mature llama',
    count: '15 models',
    surfaceEffect: '+40.7 Å²',
    coreLabel: 'Weaker',
    coreDelta: '+0.76',
    tone: 'llama',
    tipTitle: 'Mature llama mini-antibodies (15)',
    tipContent:
      'Undoing llama surface edits re-exposes 40.7 square angstroms of oily patch and weakens the inner core by 0.76 kcal/mol. Llamas rebuilt a core support letter at position 37 so their surface and core reinforce each other.',
  },
];

export function EvolutionaryCaseStudySection() {
  return (
    <section id="case-study" className="band-section">
      <div className="container">
        <div className="section-header-row">
          <div className="section-heading-stack">
            <h2 className="section-title">
              <span>Do hippos make mini-antibodies?</span>{' '}
              <InfoTooltip
                ariaLabel="Hippo mini-antibody evolution study overview and methods"
                title="How solo antibodies evolve"
                content="Llamas and camels make tiny single-chain antibodies that work without a partner chain, and hippos carry a similar gene (H1). Folding 3D models from hippos, llamas, cows, and humans shows hippo H1 cleaned up its sticky surface, but has not yet rebuilt its inner core the way llamas did."
              />
            </h2>
          </div>

          <div className="case-verdict-badge mono">
            Halfway evolved
          </div>
        </div>

        {/* Simultaneous Two-Column Plates: 7-Bar Partner-Pull Spectrum + Reversion Table */}
        <div className="bench-grid case-detail-grid">
          <div className="plate bench-card">
            <div className="bench-card-header">
              <h3 className="bench-card-title">
                <span>Partner-chain pull</span>
                <InfoTooltip
                  ariaLabel="About the 3D partner-chain test"
                  title="Does it still want a partner chain?"
                  content="We folded each heavy chain both alone and paired with a native hippo light chain, then scored how well the contact surface fits each state. Positive scores mean it still prefers a partner chain, and negative scores mean it prefers working solo."
                />
              </h3>
              <span className="plate-meta mono">Partner fit · score</span>
            </div>

            <div className="docking-axis-row" aria-hidden="true">
              <div className="docking-axis-spacer" />
              <div className="docking-axis mono">
                <span>← Solo</span>
                <span>0</span>
                <span>Partner →</span>
              </div>
              <div className="docking-axis-spacer" />
            </div>

            <div className="docking-spectrum-list">
              {DOCKING_SPECTRUM.map((row) => {
                const maxAbs = 1.25;
                const widthPct = Math.min(48, (Math.abs(row.nats) / maxAbs) * 48);
                const leftPct = row.nats >= 0 ? 50 : 50 - widthPct;
                return (
                  <div key={row.label} className="docking-row">
                    <div className="docking-label-col">
                      <span className="docking-name-row">
                        <span className="docking-name">{row.label}</span>
                        <InfoTooltip
                          ariaLabel={`Exact 3D partner-chain stats for ${row.label}`}
                          title={row.tipTitle}
                          content={row.tipContent}
                        />
                      </span>
                      <span className="docking-sub mono">{row.count}</span>
                    </div>
                    <div className="docking-bar-track" aria-hidden="true">
                      <div className="docking-midline" />
                      <div
                        className={`docking-bar-fill ${row.tone}`}
                        style={{ left: `${leftPct}%`, width: `${Math.max(2.5, widthPct)}%` }}
                      />
                    </div>
                    <div className={`docking-val mono ${row.tone}`}>{row.display}</div>
                  </div>
                );
              })}
            </div>
          </div>

          <div className="plate bench-card">
            <div className="bench-card-header">
              <h3 className="bench-card-title">
                <span>Undoing water-friendly edits</span>
                <InfoTooltip
                  align="right"
                  ariaLabel="About the 3D surface reversion experiment"
                  title="What happens when we undo the edits"
                  content="We digitally changed four solo surface sites back to normal two-chain letters and refolded 40 antibodies in 3D. Both hippo and llama surfaces turn oily again, yet their inner cores react in opposite ways."
                />
              </h3>
              <span className="plate-meta mono">40 refolded models · kcal/mol</span>
            </div>

            <div className="bench-table-scroll bench-card-body">
              <table className="compact-table case-rev-table">
                <thead>
                  <tr>
                    <th>Antibody</th>
                    <th className="num">Sticky patch</th>
                    <th className="num">Inner core</th>
                  </tr>
                </thead>
                <tbody>
                  {SURFACE_UNDO_ROWS.map((row) => (
                    <tr
                      key={row.cohort}
                      className={
                        row.tone === 'llama'
                          ? 'highlight-pine-row'
                          : row.tone === 'hippo'
                            ? 'highlight-copper-row'
                            : undefined
                      }
                    >
                      <td className={`model-cell${row.tone !== 'neutral' ? ' bold' : ''}`}>
                        <span className="case-cohort-head">
                          <span>{row.cohort}</span>
                          <InfoTooltip
                            ariaLabel={`Exact Wilcoxon test results for ${row.cohort}`}
                            title={row.tipTitle}
                            content={row.tipContent}
                          />
                        </span>
                        <span className="case-cohort-count mono">{row.count}</span>
                      </td>
                      <td className="num mono case-rev-cell">{row.surfaceEffect}</td>
                      <td className="num case-rev-cell">
                        <span
                          className={
                            row.tone === 'llama'
                              ? 'gain-pine bold'
                              : row.tone === 'hippo'
                                ? 'gain-copper bold'
                                : ''
                          }
                        >
                          {row.coreLabel}
                        </span>
                        <span className="case-cohort-count mono">{row.coreDelta}</span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>

              <div className="case-takeaway-box">
                <strong>Why opposite?</strong> Llamas rebuilt a key inner-core support to match their solo surface, while 22 of 28 hippo H1 antibodies have not made that{' '}
                <span className="case-inline-tip">
                  second step
                  <InfoTooltip
                    align="right"
                    ariaLabel="About the missing inner-core rebuild step"
                    title="Missing inner-core rebuild"
                    content="Most hippo H1 antibodies (22 of 28) still have the classic letter (valine) at core spot 37 instead of the bulky llama letter (phenylalanine). The rare hippo versions that did swap spot 37 act just like llamas when undone."
                  />
                </span>{' '}
                yet.
              </div>
            </div>
          </div>
        </div>

        {/* Full-Width 4-Panel Research Figure */}
        <div className="plate case-figure-plate">
          <div className="bench-card-header">
            <h3 className="bench-card-title">
              <span>3D structure comparison</span>
              <InfoTooltip
                ariaLabel="Panels A–D legend and controls"
                title="How to read Panels A–D"
                content="Panel A compares surface stickiness and loop shielding across species. Panel B shows how water-friendly edits lower partner pull, Panel C shows the opposite inner-core response in hippos vs. llamas, and Panel D tests whether breaking the cysteine loop bridge unfolds the antibody."
              />
            </h3>
            <div className="case-checks-tips">
              <InfoTooltip
                triggerText="Checks"
                align="right"
                ariaLabel="Sensitivity checks and lab limits"
                title="Extra checks & limits"
                content="Removing near-duplicate sequences gives the same clear results on surface area, loop shielding, and core stability. Breaking the cysteine bridge trims loop shielding slightly without unfolding the antibody. Final proof of whether full-length hippo H1 travels solo in blood still awaits direct wet-lab testing."
              />
            </div>
          </div>

          <figure className="case-figure">
            <img
              src="/conj111_biophysics.png"
              alt="Four-panel research chart comparing 85 3D-folded antibodies from hippos, llamas, cows, and humans across surface stickiness, partner-chain preference, surface-reversion stability, and loop-bridge knockout tests"
              className="case-figure-img"
            />
          </figure>
        </div>
      </div>
    </section>
  );
}
