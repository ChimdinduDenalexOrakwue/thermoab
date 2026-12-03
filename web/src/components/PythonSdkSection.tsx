import { useState, type ReactNode } from 'react';
import { CheckIcon, ClipboardIcon } from './Icons.tsx';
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
    '',
    'profile = score_antibody_seq(vh_seq, vl_seq)',
    'print(profile["zs_acsins_74_seq"])  # clumping risk',
    'print(profile["zs_hic_seq"])        # surface stickiness',
    'print(profile["q_cdr_74"])          # tip charge balance',
  ].join('\n'),
  structure: [
    'from thermoab import score_antibody_3d',
    '',
    'profile = score_antibody_3d("bococizumab_fv.pdb")',
    'print(profile["dipole3d_fr_cdr_74"])  # axial 3D tip dipole',
    'print(profile["zs_acsins_74_3d"])     # 3D clumping risk',
    'print(profile["zs_hic_3d"])           # 3D surface stickiness',
  ].join('\n'),
};

export function PythonSdkSection() {
  const [pkgManager, setPkgManager] = useState<PkgManager>('uv');
  const [activeTab, setActiveTab] = useState<ConsoleTab>('sequence');
  const [copiedId, setCopiedId] = useState<string | null>(null);

  const activeTerminal = TERMINAL_COMMANDS.find((c) => c.id === pkgManager) ?? TERMINAL_COMMANDS[0];

  const copyText = (text: string, id: string) => {
    navigator.clipboard?.writeText(text).catch(() => {});
    setCopiedId(id);
    window.setTimeout(() => setCopiedId((cur) => (cur === id ? null : cur)), 1500);
  };

  return (
    <section id="python" className="band-section sdk-section">
      <div className="container">
        <div className="sdk-heading-row">
          <div className="section-heading-stack">
            <h2 className="section-title">
              <span>Use in Python</span>{' '}
              <InfoTooltip
                ariaLabel="About the ThermoAb Python package"
                content="Score sequences with zero extra packages, or add the optional 3D package to score PDB shapes."
              />
            </h2>
            <p className="section-lead">
              Install the pure-Python core in seconds, or add optional 3D surface physics for PDB files.
            </p>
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
                <span className="terminal-title mono">terminal</span>
                <InfoTooltip
                  darkSurface
                  ariaLabel="About Python dependencies and thermoab[3d]"
                  content="Core sequence scoring uses standard Python only. Add thermoab[3d] to score 3D PDB files."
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
                <div className="terminal-comment mono"># Sequence core (0 dependencies)</div>
                <div className="terminal-row">
                  <code className="terminal-cmd mono">
                    <span className="tok-kw">$ </span>
                    {activeTerminal.renderCmd()}
                  </code>
                  <button
                    type="button"
                    className="term-copy-btn"
                    aria-label="Copy core install command"
                    title={copiedId === activeTerminal.id ? 'Copied' : 'Copy'}
                    onClick={() => copyText(activeTerminal.cmd, activeTerminal.id)}
                  >
                    {copiedId === activeTerminal.id ? <CheckIcon /> : <ClipboardIcon />}
                  </button>
                </div>
              </div>

              <div className="terminal-block terminal-block-divider">
                <div className="terminal-comment mono"># Optional 3D atomic surface physics</div>
                <div className="terminal-row">
                  <code className="terminal-cmd mono">
                    <span className="tok-kw">$ </span>
                    {activeTerminal.renderCmd3d()}
                  </code>
                  <button
                    type="button"
                    className="term-copy-btn"
                    aria-label="Copy 3D install command"
                    title={copiedId === `${activeTerminal.id}-3d` ? 'Copied' : 'Copy'}
                    onClick={() => copyText(activeTerminal.cmd3d, `${activeTerminal.id}-3d`)}
                  >
                    {copiedId === `${activeTerminal.id}-3d` ? <CheckIcon /> : <ClipboardIcon />}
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
                  <span className="desktop-only-inline">3D Structure</span>
                  <span className="mobile-only-inline">3D</span>
                </button>
              </div>
              <button
                type="button"
                className="console-copy-icon-btn"
                aria-label="Copy Python code"
                title={copiedId === 'console' ? 'Copied' : 'Copy'}
                onClick={() => copyText(RAW_CODE[activeTab], 'console')}
              >
                {copiedId === 'console' ? <CheckIcon /> : <ClipboardIcon />}
              </button>
            </div>

            <pre className="console-pre desktop-only-block">
              {activeTab === 'sequence' ? (
                <code>
                  <span className="tok-kw">from</span> thermoab <span className="tok-kw">import</span>{' '}
                  score_antibody_seq
                  {'\n\n'}
                  profile = score_antibody_seq(vh_seq, vl_seq)
                  {'\n'}
                  print(profile[<span className="tok-str">&quot;zs_acsins_74_seq&quot;</span>]){'  '}
                  <span className="tok-com"># clumping risk</span>
                  {'\n'}
                  print(profile[<span className="tok-str">&quot;zs_hic_seq&quot;</span>]){'        '}
                  <span className="tok-com"># surface stickiness</span>
                  {'\n'}
                  print(profile[<span className="tok-str">&quot;q_cdr_74&quot;</span>]){'          '}
                  <span className="tok-com"># tip charge balance</span>
                </code>
              ) : (
                <code>
                  <span className="tok-kw">from</span> thermoab <span className="tok-kw">import</span>{' '}
                  score_antibody_3d
                  {'\n\n'}
                  profile = score_antibody_3d(<span className="tok-str">&quot;bococizumab_fv.pdb&quot;</span>)
                  {'\n'}
                  print(profile[<span className="tok-str">&quot;dipole3d_fr_cdr_74&quot;</span>]){'  '}
                  <span className="tok-com"># axial 3D tip dipole</span>
                  {'\n'}
                  print(profile[<span className="tok-str">&quot;zs_acsins_74_3d&quot;</span>]){'     '}
                  <span className="tok-com"># 3D clumping risk</span>
                  {'\n'}
                  print(profile[<span className="tok-str">&quot;zs_hic_3d&quot;</span>]){'           '}
                  <span className="tok-com"># 3D surface stickiness</span>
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
      </div>
    </section>
  );
}
