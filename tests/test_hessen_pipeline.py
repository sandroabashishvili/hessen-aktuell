from __future__ import annotations

from datetime import date
import json
from pathlib import Path
import tempfile
import unittest

from shared.py.jobs_pipeline.builder import (
    JOB_IMAGE_POOLS,
    _classify_job,
    _render_job_cards,
)
from shared.py.jobs_pipeline.models import JobItem
from shared.py.jobs_pipeline.orchestrator import _attach_first_seen_dates
from shared.py.news_pipeline.adapters import (
    _map_general_topic,
    _map_kassel_category,
    _map_landkreis_topic,
    _preview_text,
)
from shared.py.news_pipeline.html import (
    _public_summary,
    _public_title,
    format_german_freshness,
)
from shared.py.news_pipeline.models import NewsItem
from shared.py.news_pipeline.orchestrator import _prune_diagnostics_and_logs
from shared.py.news_pipeline.topic_builder import TOPIC_COVERS


class HessenPipelineTests(unittest.TestCase):
    def test_topic_classification_handles_edge_cases(self) -> None:
        self.assertEqual(
            _map_general_topic(
                "POL-WI: Einbrecher zugange - Autoaufbrecher in der Straße", "Politics"
            ),
            "Police",
        )
        self.assertEqual(
            _map_general_topic(
                "Letzte Eisdisco des Jahres auf der Henkell-Kunsteisbahn", "Politics"
            ),
            "Events",
        )
        self.assertEqual(
            _map_kassel_category(
                "",
                "Verwaltung in Weihnachtsferien eingeschränkt erreichbar",
                "Politics",
            ),
            "Politics",
        )
        self.assertEqual(
            _map_landkreis_topic(
                "Landkreis-Veterinäramt: Tiere sind kein Weihnachtsgeschenk", "Politics"
            ),
            "Environment",
        )
        self.assertEqual(
            _map_landkreis_topic(
                "Kreisklinik Hofgeismar: Fünf neue OP-Tische angeschafft", "Politics"
            ),
            "Health",
        )
        self.assertEqual(
            _map_general_topic(
                "Magistrat beschließt Darmstadts Beteiligung am hessischen Telenotarztsystem",
                "Politics",
            ),
            "Health",
        )
        self.assertEqual(
            _map_general_topic(
                "Vorsicht vor unseriösen Smart-Meter-Angeboten", "Economy"
            ),
            "Safety",
        )
        self.assertEqual(
            _map_general_topic(
                "Der Lerchesberg wird Frankfurts erstes Energiewendeviertel",
                "Transport",
            ),
            "Environment",
        )
        self.assertEqual(
            _map_general_topic(
                "Europas digitales Herz: Zukunftsagenda Rechenzentren stärkt Wettbewerbsfähigkeit",
                "Politics",
            ),
            "Economy",
        )
        self.assertEqual(
            _map_general_topic(
                "U5 verkürzt: Neuer Fahrplan für die Straßenbahn ab Sonntag", "Politics"
            ),
            "Transport",
        )

    def test_all_eight_topic_covers_exist(self) -> None:
        topics_dir = (
            Path(__file__).resolve().parents[1]
            / "shared"
            / "assets"
            / "news"
            / "topics"
        )
        self.assertEqual(len(TOPIC_COVERS), 8)
        for topic, filename in TOPIC_COVERS.items():
            self.assertTrue(
                (topics_dir / filename).is_file(),
                f"Missing cover for {topic}: {filename}",
            )

    def test_wire_prefix_and_title_sanitization(self) -> None:
        raw = "Wiesbaden (ots) - 1. Einbrecher zugange, Wiesbaden (pl)Im Verlauf des Abends..."
        cleaned = _preview_text(raw)
        self.assertNotIn("(ots)", cleaned)
        self.assertNotIn("(pl)", cleaned)
        self.assertIn("Im Verlauf", cleaned)
        self.assertEqual(
            _preview_text(
                "(de) Gestern Abend soll ein Zeuge den Notruf gewählt haben."
            ),
            "Gestern Abend soll ein Zeuge den Notruf gewählt haben.",
        )

        self.assertEqual(
            _public_title("POL-F: 261214 - 1541 Frankfurt-Innenstadt: Festnahme"),
            "Frankfurt-Innenstadt: Festnahme",
        )

        short_item = NewsItem(
            item_id="t1",
            title="Ausbau",
            summary="Ausbau der Jägertorstraße abgeschlossen",
            source_name="Stadt Darmstadt",
            source_url="https://example.org",
            source_family="official",
            city="Darmstadt",
            topic="Transport",
            published_date="2026-12-15",
            summary_status="ok",
            image_rights_status="ok",
            media_type="placeholder",
            media_url=None,
            media_source="local",
            media_rights_status="ok",
            image_download_allowed=False,
            youtube_embed_allowed=False,
        )
        summary = _public_summary(short_item)
        self.assertIn("abgeschlossen. Weitere Details", summary)

    def test_german_freshness_badges(self) -> None:
        ref = date(2026, 12, 15)
        today_html = format_german_freshness("2026-12-15", reference_day=ref)
        self.assertIn("fresh-today", today_html)
        self.assertIn("Heute", today_html)
        self.assertIn("15.12.2026", today_html)

        yest_html = format_german_freshness("2026-12-14", reference_day=ref)
        self.assertIn("fresh-yesterday", yest_html)
        self.assertIn("Gestern", yest_html)

        older_html = format_german_freshness(
            "2026-12-10", reference_day=ref, older_prefix="Seit "
        )
        self.assertNotIn("fresh-badge", older_html)
        self.assertIn("Seit 10.12.2026", older_html)

    def test_jobs_first_seen_persistence_and_retention(self) -> None:
        job_a = JobItem(
            item_id="job-a",
            title="IT Admin",
            employer="Stadt Kassel",
            location="Kassel",
            employment_type="Vollzeit",
            contract_type="Unbefristet",
            pay_grade="TVöD E11",
            department="IT",
            deadline="31.12.2026",
            reference="1",
            source_name="Stadt Kassel",
            source_url="https://example.org/a",
            source_id="kassel",
        )
        job_b = JobItem(
            item_id="job-b",
            title="Bauingenieur",
            employer="Stadt Frankfurt",
            location="Frankfurt",
            employment_type="Vollzeit",
            contract_type="Unbefristet",
            pay_grade="TVöD E12",
            department="Bauamt",
            deadline="31.12.2026",
            reference="2",
            source_name="Stadt Frankfurt",
            source_url="https://example.org/b",
            source_id="ffm",
        )
        with tempfile.TemporaryDirectory() as tmp:
            seen_path = Path(tmp) / "jobs_seen_dates.json"
            seen_path.write_text(
                json.dumps({"job-a": "2026-12-14", "expired-ancient": "2026-01-01"}),
                encoding="utf-8",
            )
            enriched = _attach_first_seen_dates(
                [job_a, job_b], seen_path, today_iso="2026-12-15"
            )
            by_id = {j.item_id: j.first_seen for j in enriched}
            self.assertEqual(by_id["job-a"], "2026-12-14")
            self.assertEqual(by_id["job-b"], "2026-12-15")
            saved = json.loads(seen_path.read_text(encoding="utf-8"))
            self.assertNotIn("expired-ancient", saved)

    def test_diagnostics_and_log_retention_pruning(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            diag = root / "shared" / "data" / "diagnostics"
            logs = root / "shared" / "data" / "automation_logs"
            diag.mkdir(parents=True)
            logs.mkdir(parents=True)
            for day in range(1, 16):
                (diag / f"seo_report_2026-12-{day:02d}.json").write_text(
                    "{}", encoding="utf-8"
                )
            for idx in range(1, 22):
                (logs / f"update_2026-12-{idx:02d}_17-30-00.log").write_text(
                    "ok\n", encoding="utf-8"
                )
            _prune_diagnostics_and_logs(root)
            self.assertEqual(len(list(diag.glob("seo_report_*.json"))), 7)
            self.assertEqual(len(list(logs.glob("update_*.log"))), 14)

    def test_jobs_image_pools_have_two_variants_and_alternate(self) -> None:
        assets_dir = Path(__file__).resolve().parents[1] / "shared" / "assets" / "jobs"
        for category, pool in JOB_IMAGE_POOLS.items():
            self.assertEqual(len(pool), 2, f"Expected 2 photos for {category}")
            for filename in pool:
                self.assertTrue(
                    (assets_dir / filename).is_file(), f"Missing {filename}"
                )

        sample_jobs = [
            (
                JobItem(
                    item_id=f"it-{idx}",
                    title=f"IT Admin {idx}",
                    employer="Stadt Kassel",
                    location="Kassel",
                    employment_type="Vollzeit",
                    contract_type="Unbefristet",
                    pay_grade="TVöD E11",
                    department="IT",
                    deadline="31.12.2026",
                    reference=str(idx),
                    source_name="Stadt Kassel",
                    source_url=f"https://example.org/{idx}",
                    source_id="kassel",
                ),
                "IT & Digitales",
                "economy",
                "Kassel",
                idx,
            )
            for idx in range(2)
        ]
        html = _render_job_cards(sample_jobs, prefix="../")
        self.assertIn("jobs-it-digital.webp", html)
        self.assertIn("jobs-it-digital-02.webp", html)

    def test_oberbuergermeister_not_misclassified_as_technik(self) -> None:
        job = JobItem(
            item_id="ob-1",
            title="Sachbearbeiter/in (w/m/d) Vorzimmer im Büro des Oberbürgermeisters beim Dezernat I",
            employer="Wissenschaftsstadt Darmstadt",
            location="Darmstadt",
            employment_type="Vollzeit",
            contract_type="Unbefristet",
            pay_grade="TVöD",
            department="Dezernat I",
            deadline="15.12.2026",
            reference="1",
            source_name="Stadt Darmstadt",
            source_url="https://example.org/ob",
            source_id="darmstadt",
        )
        category, _ = _classify_job(job)
        self.assertEqual(category, "Verwaltung & Organisation")

    def test_evergreen_sitemap_excludes_rolling_daily_archives(self) -> None:
        from shared.py.news_pipeline.sitemap_builder import _public_html_pages

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "index.html").write_text("<html></html>", encoding="utf-8")
            (root / "archive").mkdir()
            (root / "archive" / "index.html").write_text(
                "<html></html>", encoding="utf-8"
            )
            (root / "archive" / "2026-12-15").mkdir()
            (root / "archive" / "2026-12-15" / "index.html").write_text(
                "<html></html>", encoding="utf-8"
            )
            rels = {p.relative_to(root).as_posix() for p in _public_html_pages(root)}
            self.assertIn("index.html", rels)
            self.assertIn("archive/index.html", rels)
            self.assertNotIn("archive/2026-12-15/index.html", rels)


if __name__ == "__main__":
    unittest.main()
