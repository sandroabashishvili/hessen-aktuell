from __future__ import annotations

from dataclasses import asdict
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from zoneinfo import ZoneInfo

from ..jobs_pipeline import run_jobs_generation
from .archive_builder import ArchiveBuilder
from .city_builder import CityPageBuilder
from .collector import collect_news_items
from .config import HessenNewsPipelineConfig, load_config
from .html import ai_item_image_filename
from .index_builder import HomeIndexBuilder, _select_home_items
from .models import NewsItem
from .service_builder import ServicePageBuilder
from .sitemap_builder import build_sitemap
from .sources import NEWS_SOURCES
from .topic_builder import TopicPageBuilder

ARCHIVE_RETENTION_DAYS = 10
DIAGNOSTICS_RETENTION_DAYS = 7
AUTOMATION_LOG_RETENTION = 14
MAX_CRON_LOG_LINES = 600
DEFAULT_ILLUSTRATOR_SCRIPT = (
    Path.home() / "workspace_tools" / "video_studio" / "run_illustrate.sh"
)
MAX_DAILY_AI_NEWS_IMAGES = 60


def run_news_generation(
    config: HessenNewsPipelineConfig | None = None,
) -> dict[str, str | int]:
    resolved = config or load_config()
    local_now = datetime.now(ZoneInfo("Europe/Berlin"))
    day_iso = local_now.strftime("%Y-%m-%d")

    resolved.data_dir.mkdir(parents=True, exist_ok=True)
    items = collect_news_items(day_iso)

    daily_json_path = resolved.data_dir / f"news_items_{day_iso}.json"
    daily_json_path.write_text(
        json.dumps(
            {
                "day_iso": day_iso,
                "generated_at_utc": datetime.now(timezone.utc).strftime(
                    "%Y-%m-%d %H:%M:%S UTC"
                ),
                "generated_at_local": local_now.strftime(
                    "%Y-%m-%d %H:%M:%S Europe/Berlin"
                ),
                "mode": "source_adapter_mvp",
                "count": len(items),
                "items": [asdict(item) for item in items],
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    _prune_archive_history(resolved, keep_days=ARCHIVE_RETENTION_DAYS)
    _purge_resolved_missing_person_notices(resolved, current_items=items)
    _prune_diagnostics_and_logs(resolved.project_root)
    if items and not os.environ.get("HESSEN_SKIP_AI_IMAGES"):
        _generate_local_news_illustrations(items, resolved)
    _prune_unused_item_images(resolved, current_items=items)

    archive_builder = ArchiveBuilder()
    daily_archive_path = archive_builder.build_day(resolved.archive_dir, day_iso, items)
    _rebuild_stored_daily_archives(resolved, archive_builder, current_day=day_iso)
    archive_index_path = archive_builder.build_index(
        resolved.archive_dir,
        day_iso,
        items,
        archive_counts=_load_archive_counts(
            resolved, current_day=day_iso, current_count=len(items)
        ),
    )
    home_index_path = HomeIndexBuilder().build(
        resolved.project_root,
        day_iso,
        items,
        resolved.max_home_items,
        count_items=items,
    )
    city_builder = CityPageBuilder()
    city_names = _known_city_names()
    city_paths = {
        city: str(city_builder.build(resolved.project_root, city, day_iso, items))
        for city in city_names
    }
    city_paths["index"] = str(
        city_builder.build_index(resolved.project_root, city_names, items)
    )
    topic_paths = TopicPageBuilder().build_all(resolved.project_root, day_iso, items)
    service_path = ServicePageBuilder().build(resolved.project_root)
    jobs_result = run_jobs_generation(resolved.project_root)
    sitemap_result = build_sitemap(
        resolved.project_root, base_url=resolved.site_base_url
    )

    return {
        "mode": "source_adapter_mvp",
        "count": len(items),
        "daily_json_path": str(daily_json_path),
        "daily_archive_path": str(daily_archive_path),
        "archive_index_path": str(archive_index_path),
        "home_index_path": str(home_index_path),
        "city_pages": city_paths,
        "topic_pages": topic_paths,
        "service_page": str(service_path),
        "jobs": jobs_result,
        "sitemap_path": str(sitemap_result.sitemap_path),
        "robots_path": str(sitemap_result.robots_path),
        "sitemap_url_count": sitemap_result.url_count,
    }


def _known_city_names() -> list[str]:
    cities = {
        source.city
        for source in NEWS_SOURCES
        if source.city and source.city.lower() != "hessen"
    }
    return sorted(cities)


_MISSING_RETRACT_TERMS = (
    "rücknahme",
    "ruecknahme",
    "wohlbehalten",
    "aufgefunden",
    "entwarnung",
    "erledigt",
    "wieder da",
)
_MISSING_SEARCH_TERMS = ("vermisst", "vermisstenfahndung", "fahndung nach")


def _purge_resolved_missing_person_notices(
    config: HessenNewsPipelineConfig,
    *,
    current_items: list[NewsItem],
) -> int:
    """Remove prior missing-person notices from stored archives when a police retraction arrives."""
    retracted_cities: set[str] = set()
    for item in current_items:
        blob = f"{item.title} {item.summary}".lower()
        if any(t in blob for t in _MISSING_RETRACT_TERMS) and any(
            m in blob for m in ("vermisst", "fahndung", "suchmeldung")
        ):
            retracted_cities.add((item.city or "").strip().lower())
    if not retracted_cities or not config.data_dir.is_dir():
        return 0
    removed_total = 0
    for json_path in sorted(config.data_dir.glob("news_items_*.json")):
        try:
            payload = json.loads(json_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        raw_items = payload.get("items")
        if not isinstance(raw_items, list):
            continue
        kept: list[dict[str, object]] = []
        changed = False
        for entry in raw_items:
            if not isinstance(entry, dict):
                continue
            blob = f"{entry.get('title', '')} {entry.get('summary', '')}".lower()
            city = str(entry.get("city") or "").strip().lower()
            is_missing = any(m in blob for m in _MISSING_SEARCH_TERMS)
            is_retraction = any(t in blob for t in _MISSING_RETRACT_TERMS)
            if (
                is_missing
                and not is_retraction
                and (city in retracted_cities or "" in retracted_cities)
            ):
                changed = True
                removed_total += 1
                continue
            kept.append(entry)
        if changed:
            payload["items"] = kept
            payload["count"] = len(kept)
            json_path.write_text(
                json.dumps(payload, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
    return removed_total


def _rebuild_stored_daily_archives(
    config: HessenNewsPipelineConfig,
    archive_builder: ArchiveBuilder,
    *,
    current_day: str,
) -> None:
    for json_path in sorted(config.data_dir.glob("news_items_*.json")):
        day_iso = json_path.stem.removeprefix("news_items_")
        if day_iso == current_day:
            continue
        items = _load_news_items(json_path)
        if items:
            archive_builder.build_day(config.archive_dir, day_iso, items)


def _load_news_items(json_path) -> list[NewsItem]:
    try:
        payload = json.loads(json_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    items = []
    for raw_item in payload.get("items", []):
        try:
            items.append(NewsItem(**raw_item))
        except TypeError:
            continue
    return items


def _load_unique_news_items(
    config: HessenNewsPipelineConfig,
    *,
    current_items: list[NewsItem],
) -> list[NewsItem]:
    unique_items: dict[str, NewsItem] = {}
    for json_path in sorted(config.data_dir.glob("news_items_*.json")):
        for item in _load_news_items(json_path):
            unique_items[item.item_id] = item
    for item in current_items:
        unique_items[item.item_id] = item
    return list(unique_items.values())


def _load_archive_counts(
    config: HessenNewsPipelineConfig,
    *,
    current_day: str,
    current_count: int,
) -> dict[str, int]:
    counts: dict[str, int] = {}
    for json_path in sorted(config.data_dir.glob("news_items_*.json")):
        day_iso = json_path.stem.removeprefix("news_items_")
        items = _load_news_items(json_path)
        if items:
            counts[day_iso] = len(items)
    counts[current_day] = current_count
    return counts


def _prune_archive_history(config: HessenNewsPipelineConfig, *, keep_days: int) -> None:
    json_paths = sorted(config.data_dir.glob("news_items_*.json"), reverse=True)
    keep_stems = {
        path.stem.removeprefix("news_items_") for path in json_paths[:keep_days]
    }
    for old_json_path in json_paths[keep_days:]:
        old_json_path.unlink(missing_ok=True)

    if not config.archive_dir.exists():
        return
    for archive_day_dir in config.archive_dir.iterdir():
        if not archive_day_dir.is_dir():
            continue
        if not _is_archive_day_name(archive_day_dir.name):
            continue
        if archive_day_dir.name not in keep_stems:
            shutil.rmtree(archive_day_dir)


def _generate_local_news_illustrations(
    items: list[NewsItem], config: HessenNewsPipelineConfig
) -> None:
    """Invoke Universal Video Studio's local GPU illustrator for priority Hessen stories (fail-open)."""
    script = DEFAULT_ILLUSTRATOR_SCRIPT
    if not script.is_file():
        return
    priority_items = _select_home_items(items, MAX_DAILY_AI_NEWS_IMAGES)
    out_dir = config.project_root / "shared" / "assets" / "news" / "items"
    with tempfile.NamedTemporaryFile(
        "w", suffix=".json", encoding="utf-8", delete=False
    ) as tf:
        json.dump(
            {"items": [asdict(it) for it in priority_items]}, tf, ensure_ascii=False
        )
        tmp_path = Path(tf.name)
    try:
        subprocess.run(
            [
                str(script),
                "--input",
                str(tmp_path),
                "--output-dir",
                str(out_dir),
                "--site-type",
                "hessen_news",
                "--max-items",
                str(MAX_DAILY_AI_NEWS_IMAGES),
                "--non-blocking",
            ],
            check=False,
            timeout=1800,
        )
    except Exception:
        pass
    finally:
        tmp_path.unlink(missing_ok=True)


def _prune_unused_item_images(
    config: HessenNewsPipelineConfig, *, current_items: list[NewsItem]
) -> None:
    items_dir = config.project_root / "shared" / "assets" / "news" / "items"
    if not items_dir.is_dir():
        return
    retained_items = _load_unique_news_items(config, current_items=current_items)
    keep_names = {
        ai_item_image_filename(item.source_url, item.item_id, item.title)
        for item in retained_items
    }
    for img in items_dir.glob("ai_*.webp"):
        if img.name not in keep_names:
            img.unlink(missing_ok=True)


def _prune_diagnostics_and_logs(project_root: Path) -> None:
    """Keep local diagnostics and automation logs bounded so shared/data never bloats."""
    diag_dir = project_root / "shared" / "data" / "diagnostics"
    if diag_dir.is_dir():
        dated_reports: dict[str, list[Path]] = {}
        for report in diag_dir.glob("*_report_*.json"):
            prefix = report.stem.rsplit("_", 1)[0]
            dated_reports.setdefault(prefix, []).append(report)
        for paths in dated_reports.values():
            for old in sorted(paths, reverse=True)[DIAGNOSTICS_RETENTION_DAYS:]:
                old.unlink(missing_ok=True)
        cron_log = diag_dir / "hessen_publish_cron.log"
        if cron_log.is_file() and cron_log.stat().st_size > 200_000:
            try:
                lines = cron_log.read_text(
                    encoding="utf-8", errors="replace"
                ).splitlines()
                if len(lines) > MAX_CRON_LOG_LINES:
                    cron_log.write_text(
                        "\n".join(lines[-MAX_CRON_LOG_LINES:]) + "\n", encoding="utf-8"
                    )
            except OSError:
                pass

    auto_dir = project_root / "shared" / "data" / "automation_logs"
    if auto_dir.is_dir():
        logs = sorted(auto_dir.glob("update_*.log"), reverse=True)
        for old_log in logs[AUTOMATION_LOG_RETENTION:]:
            old_log.unlink(missing_ok=True)


def _is_archive_day_name(value: str) -> bool:
    parts = value.split("-")
    return (
        len(parts) == 3
        and len(parts[0]) == 4
        and len(parts[1]) == 2
        and len(parts[2]) == 2
        and all(part.isdigit() for part in parts)
    )
