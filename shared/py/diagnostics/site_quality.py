from __future__ import annotations

from datetime import datetime
import json
from pathlib import Path
import re
from zoneinfo import ZoneInfo

from shared.py.news_pipeline.html import CSS_VERSION


PROJECT_ROOT = Path(__file__).resolve().parents[3]
IGNORED_PARTS = {".git", "docs", "shared", "__pycache__"}
REQUIRED_FOOTER_TOKENS = (
    "https://sandro-abashishvili.de/",
    "https://github.com/sandroabashishvili",
    "https://www.linkedin.com/in/sandro-abashishvili/",
    "https://www.youtube.com/@HessenAktuellDE",
    "legal/impressum.html",
    "legal/datenschutz.html",
)
FORBIDDEN_LEGACY_TOKENS = (
    "CryptoNewsGeorgia",
    "x.com/SAbashishvili",
    "twitter.com/SAbashishvili",
)
MAX_DATA_DIR_MB = 30.0
_WIRE_PREFIX_RE = re.compile(r"<p[^>]*>\s*(?:\((?:de|en|ots|pl)\)\s+)", re.IGNORECASE)
_STRAY_GENDER_SPACE_RE = re.compile(
    r"<h[1-4][^>]*>[^<]*\s+:(?:in|innen)\b", re.IGNORECASE
)
_CSS_LINK_RE = re.compile(r"styles\.css\?v=([A-Za-z0-9._-]+)")
_CSS_IMPORT_RE = re.compile(r'@import\s+["\'](\./[^"\']+\.css(?:\?v=[^"\']+)?)["\']')


def run_site_quality_diagnostics(
    project_root: Path = PROJECT_ROOT,
) -> dict[str, object]:
    now = datetime.now(ZoneInfo("Europe/Berlin"))
    issues: list[dict[str, str]] = []
    pages = sorted(_public_html_pages(project_root))

    # 1. Check styles.css @import cache-busting versions
    styles_path = project_root / "shared" / "css" / "styles.css"
    if styles_path.is_file():
        styles_text = styles_path.read_text(encoding="utf-8")
        for imp in _CSS_IMPORT_RE.findall(styles_text):
            expected_suffix = f"?v={CSS_VERSION}"
            if not imp.endswith(expected_suffix):
                issues.append(
                    {
                        "check": "css_import_version",
                        "path": "shared/css/styles.css",
                        "detail": f"@import '{imp}' missing expected '{expected_suffix}'",
                    }
                )

    # 2. Check every public HTML page for CSS version, footer links, legacy refs, and copy hygiene
    for page in pages:
        rel = page.relative_to(project_root).as_posix()
        html = page.read_text(encoding="utf-8", errors="ignore")

        css_versions = _CSS_LINK_RE.findall(html)
        if not css_versions or any(ver != CSS_VERSION for ver in css_versions):
            issues.append(
                {
                    "check": "css_version_mismatch",
                    "path": rel,
                    "detail": f"Expected styles.css?v={CSS_VERSION}, found {css_versions or 'none'}",
                }
            )

        for token in REQUIRED_FOOTER_TOKENS:
            if token not in html:
                issues.append(
                    {
                        "check": "footer_missing_link",
                        "path": rel,
                        "detail": f"Missing required footer link token: {token}",
                    }
                )

        for forbidden in FORBIDDEN_LEGACY_TOKENS:
            if forbidden in html:
                issues.append(
                    {
                        "check": "legacy_brand_reference",
                        "path": rel,
                        "detail": f"Found legacy handle/reference: {forbidden}",
                    }
                )

        if _WIRE_PREFIX_RE.search(html):
            issues.append(
                {
                    "check": "wire_prefix_leak",
                    "path": rel,
                    "detail": "Found unstripped wire prefix like '(de) ' or '(ots) ' in paragraph text",
                }
            )

        if _STRAY_GENDER_SPACE_RE.search(html):
            issues.append(
                {
                    "check": "gender_colon_space",
                    "path": rel,
                    "detail": "Found stray space before gender colon (' :in' / ' :innen') in heading",
                }
            )

    # 3. Check shared/data directory size budget
    data_dir = project_root / "shared" / "data"
    data_bytes = (
        sum(p.stat().st_size for p in data_dir.rglob("*") if p.is_file())
        if data_dir.exists()
        else 0
    )
    data_mb = round(data_bytes / (1024 * 1024), 2)
    if data_mb > MAX_DATA_DIR_MB:
        issues.append(
            {
                "check": "data_dir_bloat",
                "path": "shared/data",
                "detail": f"shared/data is {data_mb} MB (limit {MAX_DATA_DIR_MB} MB)",
            }
        )

    status = "ok" if not issues else "attention_required"
    report = {
        "generated_at": now.strftime("%Y-%m-%d %H:%M:%S Europe/Berlin"),
        "pages_checked": len(pages),
        "css_version": CSS_VERSION,
        "data_dir_mb": data_mb,
        "issues_count": len(issues),
        "status": status,
        "issues": issues,
    }
    out_path = (
        project_root
        / "shared"
        / "data"
        / "diagnostics"
        / f"site_quality_report_{now:%Y-%m-%d}.json"
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return {**report, "report_path": str(out_path)}


def _public_html_pages(project_root: Path) -> list[Path]:
    pages: list[Path] = []
    for path in project_root.rglob("*.html"):
        if path.name == "404.html" or path.name.startswith("google"):
            continue
        rel_parts = set(path.relative_to(project_root).parts)
        if rel_parts.intersection(IGNORED_PARTS):
            continue
        pages.append(path)
    return pages
