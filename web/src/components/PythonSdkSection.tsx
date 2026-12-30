import { useEffect, useRef, useState, type ReactNode } from 'react';
import { CheckIcon, ClipboardIcon, CopyErrorIcon } from './Icons.tsx';
import { InfoTooltip } from './InfoTooltip.tsx';

type PkgManager = 'uv' | 'pip';
type ConsoleTab = 'sequence' | 'structure';

interface TerminalCmdSpec {
  id: PkgManager;
  label: string;
  cmd: string;
  cmd3d: string;
  renderCmd: () => ReactNode;
  renderCmd3d: () => ReactNode;
}

const TERMINAL_COMMANDS: ReadonlyArray<TerminalCmdSpec> = [
  {
    id: 'uv',
    label: 'uv',
    cmd: 'uv add thermoab',
    cmd3d: 'uv add "thermoab[3d]"',
    renderCmd: () => (
      <>
        uv add <span className="tok-str">thermoab</span>
      </>
    ),
    renderCmd3d: () => (
      <>
        uv add <span className="tok-str">&quot;thermoab[3d]&quot;</span>
      </>
    ),
  },
  {
    id: 'pip',
    label: 'pip',
    cmd: 'pip install thermoab',
    cmd3d: 'pip install "thermoab[3d]"',
    renderCmd: () => (
      <>
        pip install <span className="tok-str">thermoab</span>
      </>
    ),
    renderCmd3d: () => (
      <>
        pip install <span className="tok-str">&quot;thermoab[3d]&quot;</span>
      </>
    ),
  },
];

const RAW_CODE: Record<ConsoleTab, string> = {
  sequence: [
    'from thermoab import score_antibody_seq',
    'p = score_antibody_seq(vh_seq, vl_seq)',
    'print(p["zs_acsins_74_seq"], p["zs_hic_seq"], p["q_cdr_74"])',
  ].join('\n'),
  structure: [
    'from thermoab import score_antibody_3d',
    'p = score_antibody_3d("bococizumab_fv.pdb")',
    'print(p["dipole3d_fr_cdr_74"], p["zs_acsins_74_3d"], p["zs_hic_3d"])',
  ].join('\n'),
};

type CopyStatus = 'idle' | 'copied' | 'failed';

function fallbackExecCommandCopy(text: string): boolean {
  if (typeof document === 'undefined' || typeof document.execCommand !== 'function') {
    return false;
  }
  const textarea = document.createElement('textarea');
  textarea.value = text;
  textarea.setAttribute('readonly', '');
  textarea.style.position = 'fixed';
  textarea.style.top = '-9999px';
  textarea.style.left = '-9999px';
  textarea.style.opacity = '0';
  document.body.appendChild(textarea);
  textarea.focus();
  textarea.select();
  let ok = false;
  try {
    ok = document.execCommand('copy') === true;
  } catch {
    ok = false;
  } finally {
    document.body.removeChild(textarea);
  }
  return ok;
}

export function PythonSdkSection() {
  const [pkgManager, setPkgManager] = useState<PkgManager>('uv');
  const [activeTab, setActiveTab] = useState<ConsoleTab>('sequence');
  const [copyFeedback, setCopyFeedback] = useState<{ id: string; status: 'copied' | 'failed' } | null>(null);
  const copyTimerRef = useRef<number | null>(null);

  useEffect(() => {
    return () => {
      if (copyTimerRef.current !== null) {
        window.clearTimeout(copyTimerRef.current);
      }
    };
  }, []);

  const activeTerminal = TERMINAL_COMMANDS.find((c) => c.id === pkgManager) ?? TERMINAL_COMMANDS[0];

  const getCopyStatus = (id: string): CopyStatus => (copyFeedback?.id === id ? copyFeedback.status : 'idle');

  const getCopyTitle = (status: CopyStatus): string =>
    status === 'copied' ? 'Copied' : status === 'failed' ? 'Copy failed' : 'Copy';

  const copyText = async (text: string, id: string) => {
    let ok = false;
    if (
      typeof navigator !== 'undefined' &&
      navigator.clipboard &&
      typeof navigator.clipboard.writeText === 'function'
    ) {
      try {
        await navigator.clipboard.writeText(text);
        ok = true;
      } catch {
        ok = false;
      }
    } else {
      ok = fallbackExecCommandCopy(text);
    }

    if (copyTimerRef.current !== null) {
      window.clearTimeout(copyTimerRef.current);
    }
    setCopyFeedback({ id, status: ok ? 'copied' : 'failed' });
    copyTimerRef.current = window.setTimeout(() => {
      setCopyFeedback((cur) => (cur?.id === id ? null : cur));
      copyTimerRef.current = null;
    }, 1800);
  };

  const renderCopyContent = (status: CopyStatus) => {
    if (status === 'copied') {
      return (
        <>
          <CheckIcon />
          <span className="copy-btn-label">Copied</span>
        </>
      );
    }
    if (status === 'failed') {
      return (
        <>
          <CopyErrorIcon />
          <span className="copy-btn-label">Copy failed</span>
        </>
      );
    }
    return <ClipboardIcon />;
  };

  const getCopyClass = (base: string, status: CopyStatus) =>
    `${base}${status === 'copied' ? ' is-copied' : status === 'failed' ? ' is-failed' : ''}`;

  const coreCopyId = activeTerminal.id;
  const threeDCopyId = `${activeTerminal.id}-3d`;
  const coreStatus = getCopyStatus(coreCopyId);
  const threeDStatus = getCopyStatus(threeDCopyId);
  const consoleStatus = getCopyStatus('console');

  return (
    <section id="python" className="band-section sdk-section">
      <div className="container">
        <div className="sdk-heading-row">
          <div className="section-heading-stack">
            <h2 className="section-title">
              <span>Python</span>{' '}
              <InfoTooltip
                ariaLabel="About the ThermoAb Python package"
                content="Run sequence scoring with standard Python and zero extra libraries. Install the optional [3d] add-on to score 3D antibody structure files."
              />
            </h2>
          </div>
        </div>

        <div className="sdk-grid">
          {/* Dark #161A21 Terminal with Single-Row Segmented [ uv | pip ] Switcher */}
          <div className="terminal-box">
            <div className="terminal-chrome">
              <div className="terminal-chrome-left">
                <span className="terminal-dots" aria-hidden="true">
                  <span className="terminal-dot" />
                  <span className="terminal-dot" />
                  <span className="terminal-dot" />
                </span>
                <InfoTooltip
                  darkSurface
                  ariaLabel="About Python dependencies and thermoab[3d]"
                  content="Plain thermoab scores amino-acid sequences using standard Python only. Add [3d] if you also want to score 3D PDB structure files."
                />
              </div>

              <div className="terminal-switcher" role="tablist" aria-label="Package manager">
                {TERMINAL_COMMANDS.map((item) => {
                  const isActive = pkgManager === item.id;
                  return (
                    <button
                      key={item.id}
                      type="button"
                      role="tab"
                      aria-selected={isActive}
                      className={`terminal-switch-tab mono${isActive ? ' active' : ''}`}
                      onClick={() => setPkgManager(item.id)}
                    >
                      {item.label}
                    </button>
                  );
                })}
              </div>
            </div>

            <div className="terminal-body" role="tabpanel" aria-label={`${activeTerminal.label} install commands`}>
              <div className="terminal-block">
                <div className="terminal-row">
                  <code className="terminal-cmd mono">
                    <span className="tok-kw">$ </span>
                    {activeTerminal.renderCmd()}
                  </code>
                  <button
                    type="button"
                    className={getCopyClass('term-copy-btn', coreStatus)}
                    aria-label="Copy core install command"
                    title={getCopyTitle(coreStatus)}
                    data-copy-status={coreStatus}
                    onClick={() => void copyText(activeTerminal.cmd, coreCopyId)}
                  >
                    {renderCopyContent(coreStatus)}
                  </button>
                </div>
              </div>

              <div className="terminal-block terminal-block-divider">
                <div className="terminal-comment mono"># 3D</div>
                <div className="terminal-row">
                  <code className="terminal-cmd mono">
                    <span className="tok-kw">$ </span>
                    {activeTerminal.renderCmd3d()}
                  </code>
                  <button
                    type="button"
                    className={getCopyClass('term-copy-btn', threeDStatus)}
                    aria-label="Copy 3D install command"
                    title={getCopyTitle(threeDStatus)}
                    data-copy-status={threeDStatus}
                    onClick={() => void copyText(activeTerminal.cmd3d, threeDCopyId)}
                  >
                    {renderCopyContent(threeDStatus)}
                  </button>
                </div>
              </div>
            </div>
          </div>

          {/* Dark #161A21 Python Code Console */}
          <div className="console-box">
            <div className="console-tabs-bar">
              <div className="console-tabs" role="tablist" aria-label="Python example mode">
                <button
                  type="button"
                  role="tab"
                  aria-selected={activeTab === 'sequence'}
                  className={`console-tab${activeTab === 'sequence' ? ' active' : ''}`}
                  onClick={() => setActiveTab('sequence')}
                >
                  Sequence
                </button>
                <button
                  type="button"
                  role="tab"
                  aria-selected={activeTab === 'structure'}
                  className={`console-tab${activeTab === 'structure' ? ' active' : ''}`}
                  onClick={() => setActiveTab('structure')}
                >
                  3D
                </button>
              </div>
              <button
                type="button"
                className={getCopyClass('console-copy-icon-btn', consoleStatus)}
                aria-label="Copy Python code"
                title={getCopyTitle(consoleStatus)}
                data-copy-status={consoleStatus}
                onClick={() => void copyText(RAW_CODE[activeTab], 'console')}
              >
                {renderCopyContent(consoleStatus)}
              </button>
            </div>

            <pre className="console-pre desktop-only-block">
              {activeTab === 'sequence' ? (
                <code>
                  <span className="tok-kw">from</span> thermoab <span className="tok-kw">import</span>{' '}
                  score_antibody_seq
                  {'\n'}
                  p = score_antibody_seq(vh_seq, vl_seq)
                  {'\n'}
                  print(p[<span className="tok-str">&quot;zs_acsins_74_seq&quot;</span>], p[
                  <span className="tok-str">&quot;zs_hic_seq&quot;</span>], p[
                  <span className="tok-str">&quot;q_cdr_74&quot;</span>])
                </code>
              ) : (
                <code>
                  <span className="tok-kw">from</span> thermoab <span className="tok-kw">import</span>{' '}
                  score_antibody_3d
                  {'\n'}
                  p = score_antibody_3d(<span className="tok-str">&quot;bococizumab_fv.pdb&quot;</span>)
                  {'\n'}
                  print(p[<span className="tok-str">&quot;dipole3d_fr_cdr_74&quot;</span>], p[
                  <span className="tok-str">&quot;zs_acsins_74_3d&quot;</span>], p[
                  <span className="tok-str">&quot;zs_hic_3d&quot;</span>])
                </code>
              )}
            </pre>

            <pre className="console-pre mobile-only-block">
              {activeTab === 'sequence' ? (
                <code>
                  <span className="tok-kw">from</span> thermoab <span className="tok-kw">import</span>{' '}
                  score_antibody_seq
                  {'\n'}
                  p = score_antibody_seq(vh, vl)
                  {'\n'}
                  print(p[<span className="tok-str">&quot;zs_acsins_74_seq&quot;</span>])
                  {'\n'}
                  print(p[<span className="tok-str">&quot;zs_hic_seq&quot;</span>], p[
                  <span className="tok-str">&quot;q_cdr_74&quot;</span>])
                </code>
              ) : (
                <code>
                  <span className="tok-kw">from</span> thermoab <span className="tok-kw">import</span>{' '}
                  score_antibody_3d
                  {'\n'}
                  p = score_antibody_3d(<span className="tok-str">&quot;fv.pdb&quot;</span>)
                  {'\n'}
                  print(p[<span className="tok-str">&quot;dipole3d_fr_cdr_74&quot;</span>])
                  {'\n'}
                  print(p[<span className="tok-str">&quot;zs_acsins_74_3d&quot;</span>], p[
                  <span className="tok-str">&quot;zs_hic_3d&quot;</span>])
                </code>
              )}
            </pre>
          </div>
        </div>
        <span className="sr-only" role="status" aria-live="polite">
          {copyFeedback ? (copyFeedback.status === 'copied' ? 'Copied' : 'Copy failed') : ''}
        </span>
      </div>
    </section>
  );
}
