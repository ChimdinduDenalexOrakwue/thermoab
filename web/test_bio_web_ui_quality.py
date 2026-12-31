"""Read-only UI quality, minimal-copy, and hygiene verification across all 6 bio web apps.

Strictly checks:
  - open_problems/thermoab_web/
  - open_problems/thermorna_web/
  - open_problems/thermoidp_web/
  - open_problems/openadmet_web/
  - open_problems/bbb_web/
  - open_problems/huntington_web/

Uses explicit `if ...: raise AssertionError(...)` checks (zero `ast.Assert` nodes)
so every verification executes identically under both `-B` and `PYTHONOPTIMIZE=1 -OB`.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

BIO_WEB_APPS = (
    "thermoab_web",
    "thermorna_web",
    "thermoidp_web",
    "openadmet_web",
    "bbb_web",
    "huntington_web",
)

OPEN_PROBLEMS_DIR = Path(__file__).resolve().parent.parent

FORBIDDEN_HYPE_PATTERNS = (
    r"\bbreakthroughs?\b",
    r"\brevolutionary\b",
    r"\bgroundbreaking\b",
    r"\bflagship\b",
    r"\bsota\b",
    r"\bstate[- ]of[- ]the[- ]art\b",
    r"\bfrontier\b",
    r"\bunprecedented\b",
    r"\bunlock(?:s|ed|ing)?\b",
    r"\bsupercharg(?:e|es|ed|ing)\b",
    r"\bgame[- ]changing\b",
    r"\bmagic(?:al)?\b",
    r"\bparadigm\b",
    r"\bcrush(?:es|ed|ing)?\b",
    r"\bdominat(?:es|ed|ing)\b",
    r"\bslam(?:s|med|ming)?\b",
    r"\bworld[- ]first\b",
)

FORBIDDEN_INTERNAL_PATTERNS = (
    r"\bwave\s*[1-9]\b",
    r"\bconj\.?\s*(?:26|45|111|188)\b",
    r"\bverified\s+logs?\b",
    r"\bv3\s+verified\b",
    r"\bv[23]\s+consensus\b",
    r"\bv0\.1\.0-tdc-5seed\b",
    r"\bswarm\b",
    r"\bsprint\s*[1-9]\b",
    r"\bkill[- ]gate\b",
    r"\brank\s*#\d+\b",
    r"\bbet\s*#\d+\b",
    r"\bgo/hold\b",
    r"\bzero[- ]trust\b",
    r"\blorem\s+ipsum\b",
    r"\bplaceholder\s+text\b",
)

FORBIDDEN_LEAK_PATTERNS = (
    r"/Users/[A-Za-z0-9._-]+",
    r"/home/[A-Za-z0-9._-]+",
    r"C:\\Users\\[A-Za-z0-9._-]+",
    r"\bAIza[0-9A-Za-z_-]{20,}\b",
    r"\bsk-[A-Za-z0-9]{20,}\b",
    r"\bghp_[A-Za-z0-9]{20,}\b",
    r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b",
)


def _check(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def _app_dir(app_name: str) -> Path:
    return OPEN_PROBLEMS_DIR / app_name


def _all_hype_scan_files(app_dir: Path) -> list[Path]:
    files: list[Path] = []
    for rel in ("index.html", "dist/index.html"):
        p = app_dir / rel
        if p.is_file():
            files.append(p)
    src_dir = app_dir / "src"
    if src_dir.is_dir():
        for ext in ("*.tsx", "*.ts", "*.css", "*.json"):
            files.extend(sorted(src_dir.rglob(ext)))
    dist_assets = app_dir / "dist" / "assets"
    if dist_assets.is_dir():
        for ext in ("*.js", "*.css"):
            for asset in sorted(dist_assets.glob(ext)):
                if not asset.name.startswith("react-vendor-"):
                    files.append(asset)
    return files


def _visible_source_files(app_dir: Path) -> list[Path]:
    files: list[Path] = []
    for rel in ("index.html", "dist/index.html"):
        p = app_dir / rel
        if p.is_file():
            files.append(p)
    src_dir = app_dir / "src"
    if src_dir.is_dir():
        files.extend(sorted(src_dir.rglob("*.tsx")))
        files.extend(sorted(src_dir.rglob("*.ts")))
    return files


def _strip_non_copy_syntax(text: str) -> str:
    no_block = re.sub(r"/\*[\s\S]*?\*/", " ", text)
    no_line = re.sub(r"(?m)^\s*//.*$", " ", no_block)
    # Exclude non-visible CSS className/id attributes, asset src paths, and external URLs
    no_attrs = re.sub(r'\b(?:className|id|src|href)=["\'][^"\']*["\']', " ", no_line)
    no_urls = re.sub(r"https?://[^\s'\"`<>]+", " ", no_attrs)
    no_gh_release = re.sub(r"gh\s+release\s+download\s+\S+", " ", no_urls)
    return no_gh_release


def test_zero_ast_assert_in_suite() -> None:
    tree = ast.parse(Path(__file__).read_text(encoding="utf-8"))
    assert_nodes = [node for node in ast.walk(tree) if isinstance(node, ast.Assert)]
    _check(
        len(assert_nodes) == 0,
        f"Found {len(assert_nodes)} ast.Assert statement(s); must be 0 for -OB parity.",
    )


def test_valid_builds_and_assets_across_all_six_apps() -> None:
    for app in BIO_WEB_APPS:
        app_dir = _app_dir(app)
        dist_dir = app_dir / "dist"
        dist_index = dist_dir / "index.html"
        _check(dist_index.is_file(), f"{app}: missing built dist/index.html")
        html = dist_index.read_text(encoding="utf-8")
        _check(len(html.strip()) > 200, f"{app}: dist/index.html unexpectedly small")

        asset_refs = re.findall(r'(?:src|href)="(/assets/[^"]+)"', html)
        _check(len(asset_refs) >= 2, f"{app}: expected built JS and CSS assets in dist/index.html")
        for ref in asset_refs:
            asset_path = dist_dir / ref.lstrip("/")
            _check(asset_path.is_file(), f"{app}: referenced built asset missing: {ref}")
            _check(asset_path.stat().st_size > 100, f"{app}: built asset empty: {ref}")


def test_inline_svg_favicons_and_no_favicon_ico() -> None:
    for app in BIO_WEB_APPS:
        app_dir = _app_dir(app)
        for rel in ("index.html", "dist/index.html"):
            html = (app_dir / rel).read_text(encoding="utf-8")
            has_svg_icon = bool(
                re.search(
                    r'<link[^>]+rel="icon"[^>]+data:image/svg\+xml',
                    html,
                    flags=re.IGNORECASE | re.DOTALL,
                )
            )
            _check(has_svg_icon, f"{app}/{rel}: missing inline SVG <link rel='icon'>")
            _check(
                "favicon.ico" not in html.lower(),
                f"{app}/{rel}: unexpected favicon.ico reference",
            )


def test_zero_local_path_or_secret_leaks() -> None:
    leaks: list[str] = []
    for app in BIO_WEB_APPS:
        app_dir = _app_dir(app)
        scan_files: list[Path] = []
        for rel in ("index.html", "dist/index.html"):
            p = app_dir / rel
            if p.is_file():
                scan_files.append(p)
        src_dir = app_dir / "src"
        if src_dir.is_dir():
            for ext in ("*.ts", "*.tsx", "*.css", "*.js"):
                scan_files.extend(sorted(src_dir.rglob(ext)))
        dist_assets = app_dir / "dist" / "assets"
        if dist_assets.is_dir():
            for ext in ("*.js", "*.css"):
                scan_files.extend(sorted(dist_assets.rglob(ext)))

        for path in scan_files:
            content = path.read_text(encoding="utf-8", errors="ignore")
            for pat in FORBIDDEN_LEAK_PATTERNS:
                match = re.search(pat, content)
                if match:
                    leaks.append(f"{app}/{path.relative_to(app_dir)}: {match.group(0)}")
    _check(len(leaks) == 0, f"Detected local path or credential leaks: {leaks}")


def test_zero_marketing_hype_copy() -> None:
    hits: list[str] = []
    for app in BIO_WEB_APPS:
        app_dir = _app_dir(app)
        for path in _all_hype_scan_files(app_dir):
            text = _strip_non_copy_syntax(path.read_text(encoding="utf-8", errors="ignore"))
            for pat in FORBIDDEN_HYPE_PATTERNS:
                for m in re.finditer(pat, text, flags=re.IGNORECASE):
                    hits.append(f"{app}/{path.relative_to(app_dir)}: '{m.group(0)}'")
    _check(len(hits) == 0, f"Forbidden marketing/hype copy detected: {hits}")


def test_zero_internal_jargon_in_visible_sources() -> None:
    hits: list[str] = []
    for app in BIO_WEB_APPS:
        app_dir = _app_dir(app)
        for path in _visible_source_files(app_dir):
            text = _strip_non_copy_syntax(path.read_text(encoding="utf-8"))
            for pat in FORBIDDEN_INTERNAL_PATTERNS:
                for m in re.finditer(pat, text, flags=re.IGNORECASE):
                    hits.append(f"{app}/{path.relative_to(app_dir)}: '{m.group(0)}'")
    _check(len(hits) == 0, f"Internal/private jargon detected: {hits}")


def test_edge_safe_question_tooltips_across_all_six_apps() -> None:
    for app in BIO_WEB_APPS:
        app_dir = _app_dir(app)
        tip_path = app_dir / "src" / "components" / "InfoTooltip.tsx"
        _check(tip_path.is_file(), f"{app}: missing InfoTooltip.tsx")
        tip_src = tip_path.read_text(encoding="utf-8")
        for token in ("createPortal", 'role="tooltip"', "aria-expanded", "Escape", "Math.min", "Math.max"):
            _check(token in tip_src, f"{app}/InfoTooltip.tsx missing edge-safety/a11y token: {token}")

        icons_path = app_dir / "src" / "components" / "Icons.tsx"
        _check(icons_path.is_file(), f"{app}: missing Icons.tsx")
        icons_src = icons_path.read_text(encoding="utf-8")
        info_icon_match = re.search(
            r"export function (?:InfoIcon|QuestionIcon)\b[\s\S]{0,700}",
            icons_src,
        )
        info_icon_body = info_icon_match.group(0) if info_icon_match else ""
        has_question_glyph = (
            ("QuestionIcon" in tip_src)
            or ("<path" in info_icon_body and "circle" in info_icon_body)
            or ("?" in info_icon_body)
        )
        _check(has_question_glyph, f"{app}: expected '?' glyph in InfoIcon/QuestionIcon")


def test_video_captions_disabled_by_default_and_mobile_ready() -> None:
    for app in BIO_WEB_APPS:
        ve_path = _app_dir(app) / "src" / "components" / "VideoExplainer.tsx"
        _check(ve_path.is_file(), f"{app}: missing src/components/VideoExplainer.tsx")
        src = ve_path.read_text(encoding="utf-8")
        _check(
            "<track" not in src,
            f"{app}/VideoExplainer.tsx: must contain 0 <track> tags (use programmatic webvttCaptions.ts)",
        )
        wc_path = _app_dir(app) / "src" / "components" / "webvttCaptions.ts"
        _check(wc_path.is_file(), f"{app}: missing src/components/webvttCaptions.ts")
        wc_src = wc_path.read_text(encoding="utf-8")
        _check(
            "prepareSafeWebVttCaptions" in src
            and "addTextTrack" in wc_src
            and "track.mode = 'disabled'" in wc_src
            and "onLoadedMetadata" in wc_src
            and "addtrack" in wc_src,
            f"{app}: must programmatically attach captions disabled via prepareSafeWebVttCaptions / webvttCaptions.ts",
        )
        _check(
            "playsInline" in src and ("webkit-playsinline" in src or "webkit-playsinline" in wc_src),
            f"{app}/VideoExplainer.tsx: must configure playsInline and webkit-playsinline for mobile playback",
        )
        _check(
            'crossOrigin="anonymous"' not in src,
            f"{app}/VideoExplainer.tsx: must omit crossOrigin='anonymous' for iOS mobile reliability",
        )


def test_zero_pdf_file_size_or_page_count_badges() -> None:
    pdf_meta_re = re.compile(
        r"(?:PDF|Paper)[^<\n]{0,40}(?:\d+(?:\.\d+)?\s*(?:KB|MB|GB|pages?|pp\.))"
        r"|(?:\d+(?:\.\d+)?\s*(?:KB|MB|GB|pages?|pp\.))[^<\n]{0,40}(?:PDF|Paper)",
        flags=re.IGNORECASE,
    )
    hits: list[str] = []
    for app in BIO_WEB_APPS:
        app_dir = _app_dir(app)
        for path in _visible_source_files(app_dir):
            text = _strip_non_copy_syntax(path.read_text(encoding="utf-8"))
            for m in pdf_meta_re.finditer(text):
                hits.append(f"{app}/{path.relative_to(app_dir)}: '{m.group(0)}'")
    _check(len(hits) == 0, f"PDF/Paper file-size or page-count badges detected: {hits}")


def test_zero_numbered_prefixes_in_nav_tabs_and_headings() -> None:
    numbered_ui_re = re.compile(
        r"(?:>\s*(?:0[1-9]\s*[·.\-—:]|[1-9]\.\s+[A-Z])"
        r"|['\"`](?:0[1-9]\s*[·.\-—:]|[1-9]\.\s+[A-Z]))"
    )
    hits: list[str] = []
    for app in BIO_WEB_APPS:
        src_dir = _app_dir(app) / "src"
        for path in sorted(src_dir.rglob("*.tsx")):
            text = path.read_text(encoding="utf-8")
            for idx, line in enumerate(text.splitlines(), 1):
                if line.strip().startswith("//"):
                    continue
                if numbered_ui_re.search(line):
                    hits.append(f"{app}/src/{path.relative_to(src_dir)}:{idx}: {line.strip()[:120]}")
    _check(len(hits) == 0, f"Superfluous numbered prefixes found in UI TSX: {hits}")


def test_zero_hero_marketing_kpi_strips_and_visualizers_preserved() -> None:
    banned_strip_classes = (
        "hero-metric-strip",
        "case-kpi-plate",
        "rnase-scorecard-grid",
        "win-strip-grid",
    )
    for app in BIO_WEB_APPS:
        app_dir = _app_dir(app)
        tsx_files = sorted((app_dir / "src").rglob("*.tsx"))
        combined_tsx = "\n".join(p.read_text(encoding="utf-8") for p in tsx_files)
        for cls in banned_strip_classes:
            _check(cls not in combined_tsx, f"{app}: removed marketing KPI strip class '{cls}' still present in TSX")

        dist_assets = app_dir / "dist" / "assets"
        if dist_assets.is_dir():
            for js_file in sorted(dist_assets.glob("*.js")):
                if js_file.name.startswith("react-vendor-"):
                    continue
                bundle = js_file.read_text(encoding="utf-8", errors="ignore")
                for cls in banned_strip_classes:
                    _check(
                        cls not in bundle,
                        f"{app}/{js_file.name}: removed marketing KPI strip class '{cls}' still present in bundle",
                    )

        # Unified navigation and real interactive visualizers must stay intact
        _check("ProjectSwitcher" in combined_tsx, f"{app}: missing ProjectSwitcher unified navigation")
        _check("FooterSuiteNav" in combined_tsx, f"{app}: missing FooterSuiteNav unified footer")
        _check(
            "denalex-computational-science.pages.dev" in combined_tsx,
            f"{app}: missing hub cross-navigation URL",
        )
        _check(
            "<svg" in combined_tsx or "<canvas" in combined_tsx,
            f"{app}: expected interactive SVG/canvas visualizers to be preserved",
        )
