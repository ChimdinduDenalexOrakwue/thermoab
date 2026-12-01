import { useState } from 'react';
import { GLOSSARY_ITEMS } from '../engine/clinicalData.ts';
import { BookIcon, DocIcon, GitHubIcon, XLogoIcon } from './Icons.tsx';

export function ReferenceDrawersAndFooter() {
  const [glossaryOpen, setGlossaryOpen] = useState(false);

  return (
    <>
      <section className="glossary-drawer-section">
        <div className="container">
          <div className="glossary-card">
            <button
              type="button"
              className="drawer-trigger"
              aria-expanded={glossaryOpen}
              onClick={() => setGlossaryOpen((v) => !v)}
            >
              <span className="drawer-title-wrap">
                <BookIcon />
                <span className="drawer-title">Words you&apos;ll see</span>
              </span>
              <span className="drawer-icon" aria-hidden="true">
                {glossaryOpen ? '−' : '+'}
              </span>
            </button>

            {glossaryOpen && (
              <div className="drawer-body">
                <div className="glossary-grid">
                  {GLOSSARY_ITEMS.map((item) => (
                    <div key={item.term}>
                      <div className="glossary-term">{item.term}</div>
                      <div className="glossary-def">{item.definition}</div>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>
      </section>

      <footer className="site-footer">
        <div className="container">
          <div className="footer-ants-row">
            <a
              href="https://doi.org/10.5281/zenodo.24727881"
              target="_blank"
              rel="noreferrer"
              className="footer-icon-link"
            >
              <DocIcon color="currentColor" />
              <span>Paper (Zenodo)</span>
            </a>
            <span className="footer-vrule" aria-hidden="true" />
            <a
              href="https://github.com/ChimdinduDenalexOrakwue/thermoab"
              target="_blank"
              rel="noreferrer"
              className="footer-icon-link"
            >
              <GitHubIcon />
              <span>GitHub</span>
            </a>
            <span className="footer-vrule" aria-hidden="true" />
            <a href="https://thermoidp.com" target="_blank" rel="noreferrer" className="footer-icon-link">
              <span>ThermoIDP</span>
            </a>
            <span className="footer-vrule" aria-hidden="true" />
            <a href="https://thermorna.com" target="_blank" rel="noreferrer" className="footer-icon-link">
              <span>ThermoRNA</span>
            </a>
            <span className="footer-vrule" aria-hidden="true" />
            <a
              href="https://x.com/denalexorakwue"
              target="_blank"
              rel="noreferrer"
              className="footer-icon-link"
            >
              <XLogoIcon />
              <span>Denalex Orakwue</span>
            </a>
          </div>
        </div>
      </footer>
    </>
  );
}
