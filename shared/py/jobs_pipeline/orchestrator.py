from __future__ import annotations

from dataclasses import asdict
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
from zoneinfo import ZoneInfo

from .builder import JobsPageBuilder
from .collector import collect_jobs

DEFAULT_ILLUSTRATOR_SCRIPT = Path.home() / "workspace_tools" / "video_studio" / "run_illustrate.sh"
MAX_DAILY_AI_JOB_IMAGES = 12


def _job_ai_filename(job) -> str:
    identity = (job.source_url or "").strip() or (job.item_id or "").strip() or (job.title or "").strip()
    return f"ai_{hashlib.sha256(identity.encode('utf-8')).hexdigest()[:12]}.webp"


def _generate_and_prune_job_illustrations(root: Path, data_path: Path, jobs: list) -> None:
    out_dir = root / "shared" / "assets" / "jobs" / "items"
    if jobs and not os.environ.get("HESSEN_SKIP_AI_IMAGES") and DEFAULT_ILLUSTRATOR_SCRIPT.is_file():
        try:
            subprocess.run(
                [
                    str(DEFAULT_ILLUSTRATOR_SCRIPT),
                    "--input", str(data_path),
                    "--output-dir", str(out_dir),
                    "--site-type", "hessen_jobs",
                    "--max-items", str(MAX_DAILY_AI_JOB_IMAGES),
                    "--non-blocking",
                ],
                check=False,
                timeout=900,
            )
        except Exception:
            pass
    if out_dir.is_dir():
        keep = {_job_ai_filename(job) for job in jobs}
        for img in out_dir.glob("ai_*.webp"):
            if img.name not in keep:
                img.unlink(missing_ok=True)


def run_jobs_generation(project_root: Path | None = None) -> dict[str, object]:
    root = project_root or Path(__file__).resolve().parents[3]
    local_now = datetime.now(ZoneInfo("Europe/Berlin"))
    jobs, source_counts = collect_jobs()
    data_dir = root / "shared" / "data" / "jobs"
    data_dir.mkdir(parents=True, exist_ok=True)
    data_path = data_dir / "jobs_latest.json"
    data_path.write_text(
        json.dumps(
            {
                "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
                "generated_at_local": local_now.strftime("%Y-%m-%d %H:%M:%S Europe/Berlin"),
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
    _generate_and_prune_job_illustrations(root, data_path, jobs)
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
