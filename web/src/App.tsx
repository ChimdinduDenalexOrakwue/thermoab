import { useState } from 'react';
import { AntibodyWorkbench } from './components/AntibodyWorkbench.tsx';
import { BenchmarksSection } from './components/BenchmarksSection.tsx';
import {
  GitHubIcon,
  HeroAntibodySvgDesktop,
  HeroAntibodySvgMobile,
  ThermoAbEmblem,
} from './components/Icons.tsx';
import { InfoTooltip } from './components/InfoTooltip.tsx';
import { PythonSdkSection } from './components/PythonSdkSection.tsx';
import { ReferenceDrawersAndFooter } from './components/ReferenceDrawers.tsx';

type ActiveNav = 'try-it' | 'benchmarks' | 'python';

export function App() {
  const [activeNav, setActiveNav] = useState<ActiveNav>('try-it');

  return (
    <div className="page-shell">
      {/* Header (60px Desktop / 52px Mobile) */}
      <header className="site-header">
        <div className="container header-inner">
          <div className="header-left">
            <a href="#top" className="brand-link" onClick={() => setActiveNav('try-it')}>
              <ThermoAbEmblem />
              <span>ThermoAb</span>
            </a>

            <nav className="nav-links" aria-label="Primary navigation">
              <a
                href="#try-it"
                className={`nav-link${activeNav === 'try-it' ? ' active' : ''}`}
                onClick={() => setActiveNav('try-it')}
              >
                Try it
              </a>
              <a
                href="#benchmarks"
                className={`nav-link${activeNav === 'benchmarks' ? ' active' : ''}`}
                onClick={() => setActiveNav('benchmarks')}
              >
                Benchmarks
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
            <a href="#try-it" className="mobile-nav-link" onClick={() => setActiveNav('try-it')}>
              Try it
            </a>
            <a
              href="https://doi.org/10.5281/zenodo.24727880"
              target="_blank"
              rel="noreferrer"
              className="mobile-nav-link"
            >
              Paper
            </a>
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
                <p className="hero-eyebrow mono">OPEN-SOURCE ANTIBODY PHYSICS ENGINE</p>
                <h1 className="hero-title">See which antibodies stay smooth — and which clump</h1>
                <p className="hero-subtitle">
                  <span className="desktop-only-inline">
                    Uneven charge and exposed hydrophobic patches at an antibody&apos;s tip are biophysical features
                    associated with colloidal self-interaction. ThermoAb scores both from sequence and 3D shape.
                  </span>
                  <span className="mobile-only-inline">
                    Measures tip charge imbalance and greasy patches from sequence and 3D shape.
                  </span>
                </p>

                <div className="hero-actions desktop-only-flex">
                  <a href="#try-it" className="primary-btn" onClick={() => setActiveNav('try-it')}>
                    Check an antibody ↓
                  </a>
                  <a
                    href="https://doi.org/10.5281/zenodo.24727880"
                    target="_blank"
                    rel="noreferrer"
                    className="paper-link"
                  >
                    Read the paper ↗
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

                <div className="hero-why-row">
                  <InfoTooltip
                    align="right"
                    ariaLabel="Why does antibody developability matter?"
                    triggerText="Why does antibody developability matter?"
                    content="Antibody therapeutics must remain monodisperse at high formulation concentrations. Elevated colloidal self-interaction (AC-SINS plasmon shift Δλ_max) or surface hydrophobicity (HIC) complicates formulation and purification, though biophysical assay scores measure lab developability rather than predicting clinical trial discontinuation."
                  />
                </div>

                <a
                  href="#try-it"
                  className="primary-btn mobile-hero-cta mobile-only-block"
                  onClick={() => setActiveNav('try-it')}
                >
                  Check an antibody ↓
                </a>
              </div>
            </div>
          </div>
        </section>

        {/* Interactive Antibody Workbench (Mode 1 + Mode 2 + Full Scan CDR Map) */}
        <AntibodyWorkbench />

        {/* Verified Benchmarks Section */}
        <BenchmarksSection />

        {/* Python SDK Section */}
        <PythonSdkSection />

        {/* Quiet Glossary Drawer + Centered Footer */}
        <ReferenceDrawersAndFooter />
      </main>
    </div>
  );
}
export default App;
