import { useState } from 'react';
import { GLOSSARY_ITEMS, TECHNICAL_NOTES } from '../engine/clinicalData.ts';
import { BookIcon, DocIcon, GitHubIcon, XLogoIcon } from './Icons.tsx';
import { FooterSuiteNav } from './ProjectSwitcher.tsx';

export function ReferenceDrawersAndFooter() {
  const [glossaryOpen, setGlossaryOpen] = useState(false);
  const [techOpen, setTechOpen] = useState(false);

  return (
    <>
      <section className="glossary-drawer-section">
        <div className="container">
          <div className="drawers-stack">
            <div className="glossary-card">
              <button
                type="button"
                className="drawer-trigger"
                aria-expanded={glossaryOpen}
                onClick={() => setGlossaryOpen((v) => !v)}
              >
                <span className="drawer-title-wrap">
                  <BookIcon />
                  <span className="drawer-title">Glossary</span>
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

            <div className="glossary-card">
              <button
                type="button"
                className="drawer-trigger"
                aria-expanded={techOpen}
                onClick={() => setTechOpen((v) => !v)}
              >
                <span className="drawer-title-wrap">
                  <DocIcon color="#646E7D" />
                  <span className="drawer-title">Methods</span>
                </span>
                <span className="drawer-icon" aria-hidden="true">
                  {techOpen ? '−' : '+'}
                </span>
              </button>

              {techOpen && (
                <div className="drawer-body">
                  <div className="glossary-grid">
                    {TECHNICAL_NOTES.map((note) => (
                      <div key={note.heading}>
                        <div className="glossary-term">{note.heading}</div>
                        <div className="glossary-def">{note.body}</div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>
      </section>

      <footer className="site-footer">
        <div className="container">
          <FooterSuiteNav currentId="thermoab" />
          <div className="footer-ants-row">
            <a
              href="https://doi.org/10.5281/zenodo.24727880"
              target="_blank"
              rel="noreferrer"
              className="footer-icon-link"
            >
              <DocIcon color="currentColor" />
              <span>Paper</span>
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
