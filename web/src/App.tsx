import { useState } from 'react';
import { AntibodyWorkbench } from './components/AntibodyWorkbench.tsx';
import { BenchmarksSection } from './components/BenchmarksSection.tsx';
import { EvolutionaryCaseStudySection } from './components/EvolutionaryCaseStudySection.tsx';
import {
  GitHubIcon,
  HeroAntibodySvgDesktop,
  HeroAntibodySvgMobile,
  ThermoAbEmblem,
} from './components/Icons.tsx';
import { InfoTooltip } from './components/InfoTooltip.tsx';
import { ProjectSwitcher, RESEARCH_HUB_URL } from './components/ProjectSwitcher.tsx';
import { PythonSdkSection } from './components/PythonSdkSection.tsx';
import { ReferenceDrawersAndFooter } from './components/ReferenceDrawers.tsx';
import { VideoExplainer } from './components/VideoExplainer.tsx';

type ActiveNav = 'try-it' | 'benchmarks' | 'case-study' | 'python';

export function App() {
  const [activeNav, setActiveNav] = useState<ActiveNav>('try-it');

  return (
    <div className="page-shell">
      {/* Header (60px Desktop / 52px Mobile) */}
      <header className="site-header">
        <div className="container header-inner">
          <div className="header-left">
            <div className="header-brand-group">
              <a href={RESEARCH_HUB_URL} className="header-hub-link">
                <span aria-hidden="true">←</span>
                <span>All Research</span>
              </a>
              <span className="header-hub-sep" aria-hidden="true" />
              <a href="#top" className="brand-link" onClick={() => setActiveNav('try-it')}>
                <ThermoAbEmblem />
                <span>ThermoAb</span>
              </a>
            </div>

            <nav className="nav-links" aria-label="Primary navigation">
              <a
                href="#try-it"
                className={`nav-link${activeNav === 'try-it' ? ' active' : ''}`}
                onClick={() => setActiveNav('try-it')}
              >
                Scorer
              </a>
              <a
                href="#benchmarks"
                className={`nav-link${activeNav === 'benchmarks' ? ' active' : ''}`}
                onClick={() => setActiveNav('benchmarks')}
              >
                Benchmarks
              </a>
              <a
                href="#case-study"
                className={`nav-link${activeNav === 'case-study' ? ' active' : ''}`}
                onClick={() => setActiveNav('case-study')}
              >
                Evolution
              </a>
              <a
                href="#python"
                className={`nav-link${activeNav === 'python' ? ' active' : ''}`}
                onClick={() => setActiveNav('python')}
              >
                Python
              </a>
              <a
                href="https://doi.org/10.5281/zenodo.24727880"
                target="_blank"
                rel="noreferrer"
                className="nav-link"
              >
                Paper
              </a>
            </nav>
          </div>

          <div className="header-right">
            <ProjectSwitcher currentId="thermoab" />
            <a
              href="https://github.com/ChimdinduDenalexOrakwue/thermoab"
              target="_blank"
              rel="noreferrer"
              className="header-ext"
            >
              <GitHubIcon />
              <span>GitHub</span>
            </a>
          </div>

          <div className="mobile-header-links">
            <a
              href={RESEARCH_HUB_URL}
              className="mobile-hub-link"
              aria-label="All Research Hub"
            >
              <span aria-hidden="true">←</span>
              <span>Hub</span>
            </a>
            <ProjectSwitcher currentId="thermoab" compact />
            <a
              href="https://github.com/ChimdinduDenalexOrakwue/thermoab"
              target="_blank"
              rel="noreferrer"
              className="mobile-nav-icon"
              aria-label="ThermoAb on GitHub"
            >
              <GitHubIcon />
            </a>
          </div>
        </div>
      </header>

      <main id="top">
        {/* Serene Visual Hero */}
        <section className="hero-section">
          <div className="container">
            <div className="hero-grid">
              <div className="hero-copy-col">
                <h1 className="hero-title">
                  Predict antibody clumping and stickiness{' '}
                  <InfoTooltip
                    ariaLabel="What ThermoAb scores and lab scope"
                    title="How ThermoAb works"
                    content="Concentrated antibody medicines need to stay separate in liquid instead of clumping together. ThermoAb checks each antibody's tip charge and oily surface patches from its sequence or 3D shape. These scores predict lab stability tests, not clinical trial results."
                  />
                </h1>

                <div className="hero-actions desktop-only-flex">
                  <a href="#try-it" className="primary-btn" onClick={() => setActiveNav('try-it')}>
                    Score ↓
                  </a>
                  <a
                    href="https://doi.org/10.5281/zenodo.24727880"
                    target="_blank"
                    rel="noreferrer"
                    className="paper-link"
                  >
                    Paper ↗
                  </a>
                </div>
              </div>

              <div className="hero-visual-col">
                <div className="hero-diagram-frame">
                  <div className="desktop-only-block">
                    <HeroAntibodySvgDesktop />
                  </div>
                  <div className="mobile-only-block">
                    <HeroAntibodySvgMobile />
                  </div>
                </div>

                <a
                  href="#try-it"
                  className="primary-btn mobile-hero-cta mobile-only-block"
                  onClick={() => setActiveNav('try-it')}
                >
                  Score ↓
                </a>
              </div>
            </div>
          </div>
        </section>

        {/* Visual Explainer Video */}
        <VideoExplainer
          slug="thermoab_antibodies"
          title="Why Antibodies Clump — and How Physics Keeps Them Separate"
          duration="3:05"
          version="db52f6d8"
        />

        {/* Interactive Antibody Workbench (Mode 1 + Mode 2 + Full Scan CDR Map) */}
        <AntibodyWorkbench />

        {/* Verified Benchmarks Section */}
        <BenchmarksSection />

        {/* Evolutionary Biophysics Case Study: Hippo Mini-Antibodies */}
        <EvolutionaryCaseStudySection />

        {/* Python SDK Section */}
        <PythonSdkSection />

        {/* Quiet Glossary Drawer + Centered Footer */}
        <ReferenceDrawersAndFooter />
      </main>
    </div>
  );
}
export default App;
