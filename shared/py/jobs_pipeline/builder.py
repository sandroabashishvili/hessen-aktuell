from __future__ import annotations

from collections import Counter
from html import escape
import json
import os
from pathlib import Path
import re
import unicodedata

from ..news_pipeline.html import (
    CSS_VERSION,
    brand_mark,
    city_photo_asset_path,
    format_german_freshness,
    head_meta,
    page_nav,
    site_footer,
)
from .models import JobItem
from .sources import FALLBACK_JOB_PORTALS, JOB_SOURCES


CATEGORY_RULES = (
    (
        "Studium & Einstieg",
        "events",
        (
            "ausbildung",
            "duales",
            "praktik",
            "studium",
            "student",
            "werkstudent",
        ),
    ),
    (
        "IT & Digitales",
        "economy",
        (
            "administrator",
            "client ",
            "cyber",
            "datenanal",
            "digital",
            "dv-",
            "geodaten",
            "gis",
            "informat",
            "it-",
            "ki-",
            "m365",
            "netzwerk",
            "software",
            "system",
        ),
    ),
    (
        "Bau & Ingenieurwesen",
        "transport",
        (
            "architekt",
            "bauunterhalt",
            "bauingenieur",
            "baumaß",
            "ingenieur",
            "projektsteuer",
            "stadtplan",
            "vermess",
            "verkehrstechnik",
        ),
    ),
    (
        "Natur & Handwerk",
        "economy",
        (
            "forst",
            "friedhof",
            "gärtner",
            "garten",
            "grünfläche",
            "handwerk",
            "landschaftspflege",
            "park",
            "pflaster",
            "tierpfleg",
        ),
    ),
    (
        "Technik & Betrieb",
        "transport",
        (
            "abwassermeister",
            "bademeister",
            "elektromeister",
            "gärtnermeister",
            "geräte",
            "handwerksmeister",
            "hausmeister",
            "kfz",
            "liegenschaft",
            "messgehilfe",
            "platzwart",
            "straßenwärter",
            "straßenbetriebsdienst",
            "straßenmeister",
            "techniker",
            "wassermeister",
            "werkstatt",
        ),
    ),
    (
        "Gesundheit & Soziales",
        "safety",
        (
            "arzt",
            "ärzt",
            "facharzt",
            "gesundheit",
            "hygiene",
            "erzieher",
            "jugendhilfe",
            "kinderbetreuung",
            "kindertagesstätte",
            "kita",
            "pflege",
            "pädagog",
            "psycholog",
            "sozial",
        ),
    ),
    (
        "Kultur & Kommunikation",
        "events",
        (
            "akademie",
            "archiv",
            "ausstellung",
            "kommunikation",
            "kultur",
            "marketing",
            "museum",
            "protokoll",
            "publikation",
            "redaktion",
            "repräsentation",
            "tonkunst",
        ),
    ),
    (
        "Verwaltung & Organisation",
        "politics",
        (
            "controlling",
            "finanz",
            "haushalt",
            "kasse",
            "leitung",
            "fachassist",
            "jobcenter",
            "ordnungsamt",
            "projektmanager",
            "sachbearbeit",
            "sekretariat",
            "stadtpolizei",
            "standesbeam",
            "steuer",
            "verwaltung",
        ),
    ),
)

DEFAULT_CATEGORY = "Weitere Bereiche"
DEFAULT_VISUAL_TOPIC = "economy"
PAGE_SIZE = 8
FEATURED_JOB_CITIES = (
    ("Kassel", "kassel"),
    ("Frankfurt", "frankfurt"),
    ("Wiesbaden", "wiesbaden"),
    ("Darmstadt", "darmstadt"),
    ("Offenbach", "offenbach"),
    ("Gießen", "giessen"),
)
JOB_IMAGE_POOLS = {
    "Studium & Einstieg": (
        "jobs-studium-einstieg.webp",
        "jobs-studium-einstieg-02.webp",
    ),
    "IT & Digitales": (
        "jobs-it-digital.webp",
        "jobs-it-digital-02.webp",
    ),
    "Bau & Ingenieurwesen": (
        "jobs-bau-ingenieurwesen.webp",
        "jobs-bau-ingenieurwesen-02.webp",
    ),
    "Technik & Betrieb": (
        "jobs-technik-betrieb.webp",
        "jobs-technik-betrieb-02.webp",
    ),
    "Gesundheit & Soziales": (
        "jobs-gesundheit-soziales.webp",
        "jobs-gesundheit-soziales-02.webp",
    ),
    "Verwaltung & Organisation": (
        "jobs-verwaltung.webp",
        "jobs-verwaltung-02.webp",
    ),
    "Natur & Handwerk": (
        "jobs-natur-handwerk.webp",
        "jobs-natur-handwerk-02.webp",
    ),
    "Kultur & Kommunikation": (
        "jobs-kultur-kommunikation.webp",
        "jobs-kultur-kommunikation-02.webp",
    ),
    DEFAULT_CATEGORY: (
        "jobs-verwaltung.webp",
        "jobs-verwaltung-02.webp",
    ),
}


class JobsPageBuilder:
    def build(
        self,
        project_root: Path,
        jobs: list[JobItem],
        source_counts: dict[str, int],
        generated_at: str,
    ) -> Path:
        output_dir = project_root / "jobs"
        output_dir.mkdir(parents=True, exist_ok=True)
        output_path = output_dir / "index.html"
        decorated_jobs = _decorate_jobs(jobs)
        cards = _render_job_cards(
            decorated_jobs,
            prefix="../",
        )
        active_sources = [
            source for source in JOB_SOURCES
            if source_counts.get(source.source_id, 0)
        ]
        source_summary = (
            f"{len(active_sources)} offizielle Arbeitgeberportale"
        )
        source_names = ", ".join(source.name for source in active_sources)
        cities = sorted(
            {filter_city for _, _, _, filter_city, _ in decorated_jobs if filter_city},
            key=str.casefold,
        )
        category_counts = Counter(
            category for _, category, _, _, _ in decorated_jobs
        )
        categories = sorted(category_counts, key=str.casefold)
        city_counts = Counter(
            filter_city for _, _, _, filter_city, _ in decorated_jobs
        )
        featured_cities = [
            (city, slug, city_counts.get(city, 0))
            for city, slug in FEATURED_JOB_CITIES
            if city_counts.get(city, 0)
        ]
        output_path.write_text(
            _render_page(
                jobs_count=len(jobs),
                cards=cards,
                source_summary=source_summary,
                source_names=source_names,
                generated_at=generated_at,
                cities=cities,
                categories=categories,
                featured_cities=featured_cities,
                jobs=jobs,
            ),
            encoding="utf-8",
        )
        for city, slug in FEATURED_JOB_CITIES:
            city_jobs = [
                item for item in decorated_jobs
                if item[3] == city
            ]
            _write_city_page(
                output_dir=output_dir,
                city=city,
                slug=slug,
                decorated_jobs=city_jobs,
                generated_at=generated_at,
                featured_cities=featured_cities,
            )
        return output_path


def _render_page(
    *,
    jobs_count: int,
    cards: str,
    source_summary: str,
    source_names: str,
    generated_at: str,
    cities: list[str],
    categories: list[str],
    featured_cities: list[tuple[str, str, int]],
    jobs: list[JobItem],
) -> str:
    description = (
        "Aktuelle Stellenangebote im öffentlichen Dienst in Hessen "
        "(Kassel, Frankfurt, Wiesbaden, Darmstadt, Offenbach, Gießen): "
        "Verwaltung, IT, Gesundheit, Bau, Kultur und Studium mit direktem Bewerbungslink."
    )
    city_options = "\n".join(
        f'          <option value="{escape(_filter_value(city), quote=True)}">{escape(_display_city_filter(city))}</option>'
        for city in cities
    )
    category_options = "\n".join(
        f'          <option value="{escape(_filter_value(category), quote=True)}">{escape(category)}</option>'
        for category in categories
    )
    portal_links = " · ".join(
        _portal_link(name, url)
        for name, _, url in FALLBACK_JOB_PORTALS
    )
    empty_message = (
        "Aktuell passen keine Stellen zu dieser Auswahl."
        if cards
        else "Zurzeit konnten keine Stellen automatisch geladen werden."
    )
    city_links = _city_links(featured_cities, prefix="./")
    structured_data = _jobs_structured_data(
        title="Jobs im öffentlichen Dienst Hessen – Stellenangebote | Hessen Aktuell",
        description=description,
        canonical_path="/jobs/",
        jobs=jobs,
    )
    return f"""<!doctype html>
<html lang="de">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
{head_meta(title="Jobs im öffentlichen Dienst Hessen – Stellenangebote | Hessen Aktuell", description=description, prefix="../", canonical_path="/jobs/")}
{structured_data}
  <link rel="stylesheet" href="../shared/css/styles.css?v={CSS_VERSION}">
</head>
<body data-page="jobs">
  <header class="site-header">
    <p class="eyebrow">Offizielle Quellen · Direkte Bewerbung</p>
    <h1><a class="hero-link" href="../jobs/">Jobs in Hessen</a></h1>
    <p class="lede">Öffentliche Stellenangebote in Hessen nach Ort und Bereich filtern — direkte Bewerbung beim Arbeitgeber.</p>
{page_nav('../')}
{brand_mark('../')}
  </header>
  <main class="page-shell jobs-page" aria-label="Jobs in Hessen">
    <section class="page-hero-banner" aria-label="Öffentlicher Dienst in Hessen">
      <img src="../shared/assets/brand/jobs-hero.webp" alt="Moderner öffentlicher Dienst in Hessen" loading="eager" fetchpriority="high" decoding="async" width="1400" height="788">
      <div class="page-hero-banner__content">
        <div>
          <p class="page-hero-banner__kicker">Karriereportal · {escape(source_summary)}</p>
          <h2 class="page-hero-banner__title">{jobs_count} aktuelle Stellen im öffentlichen Dienst</h2>
          <p class="page-hero-banner__sub">Verwaltung, IT, Gesundheit, Bau, Kultur und Studium — direkt von kommunalen und staatlichen Arbeitgebern.</p>
        </div>
      </div>
    </section>
{city_links}

    <section class="jobs-filter-bar" aria-label="Stellenangebote filtern">
      <label class="jobs-search">
        <span>Suche</span>
        <input id="job-search" type="search" placeholder="Beruf, Arbeitgeber oder Kennziffer" autocomplete="off">
      </label>
      <label>
        <span>Standort</span>
        <select id="job-city">
          <option value="">Alle Orte</option>
{city_options}
        </select>
      </label>
      <label>
        <span>Bereich</span>
        <select id="job-category">
          <option value="">Alle Berufsfelder</option>
{category_options}
        </select>
      </label>
      <label>
        <span>Sortierung</span>
        <select id="job-sort">
          <option value="default">Neueste zuerst</option>
          <option value="deadline">Frist bald ablaufend</option>
          <option value="title">Titel (A–Z)</option>
        </select>
      </label>
      <button id="job-filter-reset" class="jobs-filter-reset" type="button">Zurücksetzen</button>
    </section>

    <div class="jobs-result-line" aria-live="polite">
      <strong id="job-result-count">{jobs_count}</strong>
      <span id="job-result-label">Stellen gefunden</span>
    </div>

    <section class="jobs-feed" aria-label="Gefundene Stellenangebote">
      <div class="story-stack story-grid jobs-grid" id="jobs-list" data-page-size="{PAGE_SIZE}">
{cards}
      </div>
      <p class="jobs-empty" id="jobs-empty" hidden>{empty_message}</p>
      <nav class="jobs-pagination" id="job-pagination" aria-label="Seitennavigation">
        <button id="job-page-first" type="button" aria-label="Erste Seite">« Erste</button>
        <button id="job-page-prev" type="button">← Zurück</button>
        <span id="job-page-status">Seite 1</span>
        <button id="job-page-next" type="button">Weiter →</button>
        <button id="job-page-last" type="button" aria-label="Letzte Seite">Letzte »</button>
      </nav>
    </section>

    <section class="jobs-more">
      <h2>Weitere offizielle Portale</h2>
      <p>{portal_links}</p>
      <p class="jobs-source-note">Automatisch ausgewertete Quellen: {escape(source_names)}.</p>
    </section>

    <p class="jobs-disclaimer">Hessen Aktuell speichert keine Bewerbungsdaten und übernimmt keine vollständigen Ausschreibungstexte. Verbindlich sind Angaben und Fristen beim jeweiligen Arbeitgeber.</p>
  </main>
{site_footer('../')}
  <script src="../shared/js/main.js"></script>
</body>
</html>
"""


def _decorate_jobs(
    jobs: list[JobItem],
) -> list[tuple[JobItem, str, str, str, int]]:
    ordered = sorted(
        enumerate(jobs),
        key=lambda pair: (pair[1].first_seen or "", -pair[0]),
        reverse=True,
    )
    return [
        (job, *_classify_job(job), _job_city_label(job.location), new_index)
        for new_index, (_orig_idx, job) in enumerate(ordered)
    ]


def _write_city_page(
    *,
    output_dir: Path,
    city: str,
    slug: str,
    decorated_jobs: list[tuple[JobItem, str, str, str, int]],
    generated_at: str,
    featured_cities: list[tuple[str, str, int]],
) -> None:
    city_dir = output_dir / slug
    city_dir.mkdir(parents=True, exist_ok=True)
    cards = _render_job_cards(
        decorated_jobs,
        prefix="../../",
    )
    city_categories = sorted({category for _, category, _, _, _ in decorated_jobs}, key=str.casefold)
    city_dir.joinpath("index.html").write_text(
        _render_city_page(
            city=city,
            slug=slug,
            cards=cards,
            jobs=[item[0] for item in decorated_jobs],
            generated_at=generated_at,
            featured_cities=featured_cities,
            categories=city_categories,
        ),
        encoding="utf-8",
    )


def _render_city_page(
    *,
    city: str,
    slug: str,
    cards: str,
    jobs: list[JobItem],
    generated_at: str,
    featured_cities: list[tuple[str, str, int]],
    categories: list[str],
) -> str:
    title = f"Jobs in {city} – Öffentlicher Dienst & Stellenangebote | Hessen Aktuell"
    description = (
        f"Aktuelle Stellenangebote im öffentlichen Dienst in {city} aus offiziellen "
        "Arbeitgeberportalen: Verwaltung, IT, Gesundheit, Bau und Kultur mit direktem Bewerbungslink."
    )
    city_links = _city_links(featured_cities, prefix="../", current_slug=slug)
    empty_message = (
        f"Zurzeit sind keine automatisch erfassten Stellen in {city} verfügbar. "
        "Bitte prüfen Sie später erneut die Übersicht."
    )
    structured_data = _jobs_structured_data(
        title=title,
        description=description,
        canonical_path=f"/jobs/{slug}/",
        jobs=jobs,
    )
    hero_rel = city_photo_asset_path(city) or "shared/assets/brand/jobs-hero.webp"
    return f"""<!doctype html>
<html lang="de">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
{head_meta(title=title, description=description, prefix="../../", canonical_path=f"/jobs/{slug}/")}
{structured_data}
  <link rel="stylesheet" href="../../shared/css/styles.css?v={CSS_VERSION}">
</head>
<body data-page="jobs-city">
  <header class="site-header">
    <p class="eyebrow">Offizielle Quellen · Direkte Bewerbung</p>
    <h1><a class="hero-link" href="./">Jobs in {escape(city)}</a></h1>
    <p class="lede">Aktuelle kommunale und öffentliche Stellenangebote für {escape(city)} kompakt an einem Ort.</p>
{page_nav('../../')}
{brand_mark('../../')}
  </header>
  <main class="page-shell jobs-page" aria-label="Jobs in {escape(city)}">
    <section class="page-hero-banner" aria-label="Jobs in {escape(city)}">
      <img src="../../{escape(hero_rel, quote=True)}" alt="{escape(city)} Ansicht" loading="eager" fetchpriority="high" decoding="async" width="1200" height="675">
      <div class="page-hero-banner__content">
        <div>
          <p class="page-hero-banner__kicker">Karriere vor Ort · {escape(city)}</p>
          <h2 class="page-hero-banner__title">{len(jobs)} aktuelle Stellen in {escape(city)}</h2>
          <p class="page-hero-banner__sub">Geprüfte kommunale und öffentliche Ausschreibungen mit direktem Link zum Arbeitgeber.</p>
        </div>
        <div class="page-hero-banner__actions">
          <a class="hero-btn" href="../">Alle Jobs in Hessen</a>
        </div>
      </div>
    </section>
{city_links}

    <section class="jobs-filter-bar" aria-label="Stellenangebote filtern">
      <label class="jobs-search">
        <span>Suche</span>
        <input id="job-search" type="search" placeholder="Beruf oder Arbeitgeber" autocomplete="off">
      </label>
      <label>
        <span>Standort</span>
        <select id="job-city">
          <option value="">Alle Orte</option>
          <option value="{escape(_filter_value(city), quote=True)}" selected>{escape(_display_city_filter(city))}</option>
        </select>
      </label>
      <label>
        <span>Bereich</span>
        <select id="job-category">
          <option value="">Alle Bereiche</option>
{''.join(f'          <option value="{escape(_filter_value(category), quote=True)}">{escape(category)}</option>\n' for category in categories)}
        </select>
      </label>
      <label>
        <span>Sortierung</span>
        <select id="job-sort">
          <option value="default">Neueste zuerst</option>
          <option value="deadline">Frist bald ablaufend</option>
          <option value="title">Titel (A–Z)</option>
        </select>
      </label>
      <button id="job-filter-reset" class="jobs-filter-reset" type="button">Zurücksetzen</button>
    </section>

    <div class="jobs-result-line" aria-live="polite">
      <strong id="job-result-count">{len(jobs)}</strong>
      <span id="job-result-label">Stellen gefunden</span>
    </div>

    <section class="jobs-feed" aria-label="Stellenangebote in {escape(city)}">
      <div class="story-stack story-grid jobs-grid" id="jobs-list" data-page-size="{PAGE_SIZE}">
{cards}
      </div>
      <p class="jobs-empty" id="jobs-empty"{'' if not jobs else ' hidden'}>{escape(empty_message)}</p>
      <nav class="jobs-pagination" id="job-pagination" aria-label="Seitennavigation">
        <button id="job-page-first" type="button" aria-label="Erste Seite">« Erste</button>
        <button id="job-page-prev" type="button">← Zurück</button>
        <span id="job-page-status">Seite 1</span>
        <button id="job-page-next" type="button">Weiter →</button>
        <button id="job-page-last" type="button" aria-label="Letzte Seite">Letzte »</button>
      </nav>
    </section>

    <p class="jobs-disclaimer">Hessen Aktuell speichert keine Bewerbungsdaten. Verbindlich sind ausschließlich die Angaben und Fristen in der verlinkten Originalausschreibung.</p>
  </main>
{site_footer('../../')}
  <script src="../../shared/js/main.js"></script>
</body>
</html>
"""


def _city_links(
    featured_cities: list[tuple[str, str, int]],
    *,
    prefix: str,
    current_slug: str = "",
) -> str:
    if not featured_cities:
        return ""
    links = "\n".join(
        (
            f'      <span aria-current="page">{escape(city)} <b>{count}</b></span>'
            if slug == current_slug
            else f'      <a href="{prefix}{escape(slug, quote=True)}/">{escape(city)} <b>{count}</b></a>'
        )
        for city, slug, count in featured_cities
    )
    return f"""
    <nav class="jobs-city-links" aria-label="Jobs nach Stadt">
      <strong>Direkt nach Stadt:</strong>
{links}
    </nav>"""


def _jobs_structured_data(
    *,
    title: str,
    description: str,
    canonical_path: str,
    jobs: list[JobItem],
) -> str:
    base_url = os.environ.get(
        "HESSEN_AKTUELL_BASE_URL",
        "http://localhost:8090",
    ).rstrip("/")
    canonical_url = f"{base_url}/{canonical_path.strip('/')}/"
    payload = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": title,
        "description": description,
        "url": canonical_url,
        "mainEntity": {
            "@type": "ItemList",
            "numberOfItems": len(jobs),
            "itemListElement": [
                {
                    "@type": "ListItem",
                    "position": position,
                    "name": job.title,
                    "url": job.source_url,
                }
                for position, job in enumerate(jobs, start=1)
            ],
        },
    }
    serialized = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    return f'  <script type="application/ld+json">{serialized}</script>'


def _render_job_cards(
    decorated_jobs: list[tuple[JobItem, str, str, str, int]],
    *,
    prefix: str,
) -> str:
    seen_per_category: Counter[str] = Counter()
    rendered: list[str] = []
    for position, (job, category, visual_topic, filter_city, _index) in enumerate(decorated_jobs):
        category_slot = seen_per_category[category]
        seen_per_category[category] += 1
        rendered.append(
            _job_card(
                job,
                category,
                visual_topic,
                filter_city,
                category_slot,
                prefix=prefix,
                initially_hidden=position >= PAGE_SIZE,
            )
        )
    return "\n".join(rendered)


_GERMAN_MONTH_NUMS = {
    "januar": 1, "februar": 2, "märz": 3, "maerz": 3, "april": 4,
    "mai": 5, "juni": 6, "juli": 7, "august": 8,
    "september": 9, "oktober": 10, "november": 11, "dezember": 12,
}


def _deadline_sort_key(raw: str) -> str:
    text = (raw or "").strip()
    if not text:
        return "9999-12-31"
    m = re.search(r"\b(\d{1,2})\.(\d{1,2})\.(\d{4})\b", text)
    if m:
        return f"{int(m.group(3)):04d}-{int(m.group(2)):02d}-{int(m.group(1)):02d}"
    m_de = re.search(r"\b(\d{1,2})\.\s*([A-Za-zÄÖÜäöüß]+)\s+(\d{4})\b", text)
    if m_de:
        month = _GERMAN_MONTH_NUMS.get(m_de.group(2).lower())
        if month:
            return f"{int(m_de.group(3)):04d}-{month:02d}-{int(m_de.group(1)):02d}"
    return "9999-12-31"


def _format_german_deadline(raw: str) -> str:
    text = (raw or "").strip()
    if not text:
        return ""
    iso = _deadline_sort_key(text)
    if iso != "9999-12-31":
        year, month, day = iso.split("-")
        return f"{day}.{month}.{year}"
    return text


def _job_card(
    job: JobItem,
    category: str,
    visual_topic: str,
    filter_city: str,
    index: int,
    *,
    prefix: str,
    initially_hidden: bool,
) -> str:
    search_text = " ".join(
        (
            job.title,
            job.employer,
            job.location,
            job.department,
            job.reference,
            category,
        )
    )
    formatted_deadline = _format_german_deadline(job.deadline)
    details = [
        job.location,
        job.employment_type,
        job.contract_type,
        job.pay_grade,
        f"Frist: {formatted_deadline}" if formatted_deadline else "",
        f"Kennziffer: {job.reference}" if job.reference else "",
    ]
    detail_line = " · ".join(escape(value) for value in details if value)
    department = (
        f'<p class="job-department">{escape(job.department)}</p>'
        if job.department
        else ""
    )
    clean_title = re.sub(r"\s*([:*_])\s*(in|innen|r|n)\b", r"\1\2", job.title or "", flags=re.IGNORECASE)
    image_name = _job_image_name(job, category, visual_topic, index)
    img_src = f"{prefix}shared/assets/jobs/{escape(image_name, quote=True)}"
    ai_badge = '\n            <span class="story-ai-badge" aria-hidden="true">KI-Symbolbild</span>'
    img_dims = 'width="960" height="540"'
    freshness_html = format_german_freshness(
        job.first_seen,
        today_label="Heute neu",
        older_prefix="Seit ",
    )
    meta_html = f'\n            <div class="meta-row job-meta-row">{freshness_html}</div>' if freshness_html else ""
    hidden_attribute = " hidden" if initially_hidden else ""
    deadline_iso = _deadline_sort_key(job.deadline)
    return f"""
        <article class="story-card job-card"{hidden_attribute}
          data-job-city="{escape(_filter_value(filter_city), quote=True)}"
          data-job-category="{escape(_filter_value(category), quote=True)}"
          data-job-search="{escape(_filter_value(search_text), quote=True)}"
          data-job-title="{escape(_filter_value(clean_title), quote=True)}"
          data-job-deadline="{escape(deadline_iso, quote=True)}"
          data-job-first-seen="{escape(job.first_seen or '', quote=True)}">
          <a class="story-media story-media-generated job-media" href="{escape(job.source_url, quote=True)}" rel="nofollow noopener" target="_blank" aria-label="{escape(clean_title, quote=True)} – Originalausschreibung">
            <img src="{img_src}" alt="" loading="lazy" decoding="async" {img_dims}>{ai_badge}
          </a>
          <div class="job-card-content">
            <p class="story-kicker">{escape(category)} · {escape(job.employer)}</p>
            <h3><a href="{escape(job.source_url, quote=True)}" rel="nofollow noopener" target="_blank">{escape(clean_title)}</a></h3>
{department}
            <p class="job-facts">{detail_line}</p>{meta_html}
            <a class="cta-link job-apply-link" href="{escape(job.source_url, quote=True)}" rel="nofollow noopener" target="_blank">Originalausschreibung öffnen ↗</a>
          </div>
        </article>"""


def _classify_job(job: JobItem) -> tuple[str, str]:
    title_haystack = _filter_value(job.title)
    for category, visual_topic, keywords in CATEGORY_RULES:
        if any(_filter_value(keyword) in title_haystack for keyword in keywords):
            return category, visual_topic
    full_haystack = _filter_value(
        " ".join((job.title, job.department, job.reference))
    )
    for category, visual_topic, keywords in CATEGORY_RULES:
        if any(_filter_value(keyword) in full_haystack for keyword in keywords):
            return category, visual_topic
    return DEFAULT_CATEGORY, DEFAULT_VISUAL_TOPIC


def _job_image_name(
    job: JobItem,
    category: str,
    visual_topic: str,
    fallback_index: int,
) -> str:
    candidates = JOB_IMAGE_POOLS.get(category)
    if not candidates:
        return f"{visual_topic}-{(fallback_index % 4) + 1:02d}.webp"
    return candidates[fallback_index % len(candidates)]


def _job_city_label(location: str) -> str:
    cleaned = " ".join(location.split())
    lowered = cleaned.casefold()
    if lowered.startswith(("strassenmeisterei ", "straßenmeisterei ")):
        return re.sub(
            r"^stra(?:ß|ss)enmeisterei\s+",
            "",
            cleaned,
            flags=re.I,
        )
    if lowered.startswith("sm "):
        return cleaned[3:]
    if lowered.startswith("wahlweise "):
        choices = cleaned[len("wahlweise "):].replace(" oder ", " / ")
        return choices[:1].upper() + choices[1:]
    # Keep the location filter compact and avoid near-duplicate city entries.
    if lowered.startswith("kassel /"):
        return "Kassel"
    if lowered.startswith("wiesbaden ("):
        return "Wiesbaden"
    if "," in cleaned or " oder " in lowered:
        return "Mehrere Orte"
    return cleaned


def _filter_value(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value.casefold())
    without_marks = "".join(
        char for char in normalized if not unicodedata.combining(char)
    )
    return re.sub(r"\s+", " ", without_marks).strip()


def _display_city_filter(value: str) -> str:
    """Keep the select readable while retaining the full value for filtering."""
    cleaned = " ".join(value.split())
    if "," in cleaned or " oder " in cleaned.casefold():
        return "Mehrere Orte"
    if len(cleaned) > 28:
        return f"{cleaned[:25].rstrip()}…"
    return cleaned


def _portal_link(name: str, url: str) -> str:
    return (
        f'<a href="{escape(url, quote=True)}" rel="nofollow noopener" '
        f'target="_blank">{escape(name)} ↗</a>'
    )
