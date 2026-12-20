from __future__ import annotations

from dataclasses import asdict, replace
from datetime import date, datetime, timedelta, timezone
import json
from pathlib import Path
import shutil
from zoneinfo import ZoneInfo

from .builder import JobsPageBuilder
from .collector import collect_jobs
from .models import JobItem

SEEN_RETENTION_DAYS = 60


def _attach_first_seen_dates(
    jobs: list[JobItem],
    seen_path: Path,
    *,
    today_iso: str,
) -> list[JobItem]:
    """Persistently track when each job listing was first discovered on Hessen Aktuell."""
    stored: dict[str, str] = {}
    if seen_path.is_file():
        try:
            raw = json.loads(seen_path.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                stored = {str(k): str(v) for k, v in raw.items() if isinstance(v, str)}
        except (OSError, json.JSONDecodeError):
            stored = {}

    enriched: list[JobItem] = []
    active_ids: set[str] = set()
    for job in jobs:
        key = (job.item_id or job.source_url or job.title).strip()
        active_ids.add(key)
        first_seen = stored.get(key) or today_iso
        stored[key] = first_seen
        enriched.append(replace(job, first_seen=first_seen))

    # Keep active jobs plus recently seen jobs within retention window
    cutoff = (
        date.fromisoformat(today_iso) - timedelta(days=SEEN_RETENTION_DAYS)
    ).isoformat()
    pruned = {
        k: v
        for k, v in stored.items()
        if k in active_ids or (len(v) == 10 and v >= cutoff)
    }
    seen_path.parent.mkdir(parents=True, exist_ok=True)
    seen_path.write_text(
        json.dumps(dict(sorted(pruned.items())), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return enriched


def _remove_legacy_job_item_overrides(root: Path) -> None:
    """Ensure curated studio category banners are never overridden by old per-job SD images."""
    legacy_dir = root / "shared" / "assets" / "jobs" / "items"
    if legacy_dir.is_dir():
        shutil.rmtree(legacy_dir, ignore_errors=True)


def run_jobs_generation(project_root: Path | None = None) -> dict[str, object]:
    root = project_root or Path(__file__).resolve().parents[3]
    local_now = datetime.now(ZoneInfo("Europe/Berlin"))
    today_iso = local_now.strftime("%Y-%m-%d")
    raw_jobs, source_counts = collect_jobs()
    data_dir = root / "shared" / "data" / "jobs"
    data_dir.mkdir(parents=True, exist_ok=True)
    jobs = _attach_first_seen_dates(
        raw_jobs, data_dir / "jobs_seen_dates.json", today_iso=today_iso
    )

    data_path = data_dir / "jobs_latest.json"
    data_path.write_text(
        json.dumps(
            {
                "generated_at_utc": datetime.now(timezone.utc).strftime(
                    "%Y-%m-%d %H:%M:%S UTC"
                ),
                "generated_at_local": local_now.strftime(
                    "%Y-%m-%d %H:%M:%S Europe/Berlin"
                ),
                "mode": "official_source_adapters",
                "count": len(jobs),
                "source_counts": source_counts,
                "items": [asdict(job) for job in jobs],
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    _remove_legacy_job_item_overrides(root)
    page_path = JobsPageBuilder().build(
        root,
        jobs,
        source_counts,
        generated_at=local_now.strftime("%d.%m.%Y, %H:%M Uhr"),
    )
    return {
        "mode": "official_source_adapters",
        "count": len(jobs),
        "source_counts": source_counts,
        "data_path": str(data_path),
        "page_path": str(page_path),
    }
