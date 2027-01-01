from __future__ import annotations

from datetime import date, datetime, timedelta
import hashlib
import json
from html import escape
import os
from pathlib import Path
import re
from zoneinfo import ZoneInfo

from .models import NewsItem


PROJECT_ROOT = Path(__file__).resolve().parents[3]
TOPIC_IMAGE_DIR = PROJECT_ROOT / "shared" / "assets" / "news" / "topics"
ITEM_IMAGE_DIR = PROJECT_ROOT / "shared" / "assets" / "news" / "items"
CITY_IMAGE_DIR = PROJECT_ROOT / "shared" / "assets" / "cities"
DEFAULT_SOCIAL_IMAGE = "/shared/assets/brand/social-card.png"
CSS_VERSION = "20261225b"


def ai_item_image_filename(source_url: str, item_id: str = "", title: str = "") -> str:
    identity = (
        (source_url or "").strip() or (item_id or "").strip() or (title or "").strip()
    )
    key = hashlib.sha256(identity.encode("utf-8")).hexdigest()[:12]
    return f"ai_{key}.webp"


def head_meta(*, title: str, description: str, prefix: str, canonical_path: str) -> str:
    canonical = (
        canonical_path if canonical_path.startswith("/") else f"/{canonical_path}"
    )
    canonical_url = _absolute_site_url(canonical)
    social_image_url = _absolute_site_url(DEFAULT_SOCIAL_IMAGE)
    structured_data = json.dumps(
        {
            "@context": "https://schema.org",
            "@type": "WebPage",
            "name": title,
            "url": canonical_url,
            "description": description,
            "isPartOf": {
                "@type": "WebSite",
                "name": "Hessen Aktuell",
                "url": _absolute_site_url("/"),
            },
        },
        ensure_ascii=False,
    )
    return f"""  <title>{escape(title)}</title>
  <meta name="description" content="{escape(description, quote=True)}">
  <link rel="canonical" href="{escape(canonical_url, quote=True)}">
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="Hessen Aktuell">
  <meta property="og:title" content="{escape(title, quote=True)}">
  <meta property="og:description" content="{escape(description, quote=True)}">
  <meta property="og:url" content="{escape(canonical_url, quote=True)}">
  <meta property="og:image" content="{escape(social_image_url, quote=True)}">
  <meta property="og:image:secure_url" content="{escape(social_image_url, quote=True)}">
  <meta property="og:image:type" content="image/png">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{escape(title, quote=True)}">
  <meta name="twitter:description" content="{escape(description, quote=True)}">
  <meta name="twitter:image" content="{escape(social_image_url, quote=True)}">
  <script type="application/ld+json">{structured_data}</script>
{favicon_links(prefix)}"""


def _absolute_site_url(path: str) -> str:
    base_url = os.environ.get(
        "HESSEN_AKTUELL_BASE_URL", "http://localhost:8090"
    ).rstrip("/")
    clean_path = path if path.startswith("/") else f"/{path}"
    return f"{base_url}{clean_path}"


def favicon_links(prefix: str) -> str:
    return f"""
  <link rel="icon" type="image/svg+xml" href="{prefix}shared/assets/brand/favicon.svg">
  <link rel="shortcut icon" type="image/svg+xml" href="{prefix}shared/assets/brand/favicon.svg">
  <link rel="apple-touch-icon" sizes="180x180" href="{prefix}shared/assets/brand/apple-touch-icon.png">
  <link rel="manifest" href="{prefix}manifest.webmanifest">"""


def brand_mark(prefix: str) -> str:
    return f"""
    <a class="site-brand-mark" href="{prefix}" aria-label="Hessen Aktuell Startseite">
      <img src="{prefix}shared/assets/brand/brand-mark.svg" alt="Hessen Aktuell">
    </a>"""


def site_footer(prefix: str) -> str:
    from datetime import datetime
    year = datetime.now().year
    return f"""
  <footer class="site-footer">
    <div class="site-footer__inner">
      <p class="site-footer__note">© {year} Hessen Aktuell</p>
      <div class="site-footer__creator">
        <div>
          <a href="https://sandro-abashishvili.de/" target="_blank" rel="noopener noreferrer">Portfolio</a>
          <a href="https://github.com/sandroabashishvili" target="_blank" rel="noopener noreferrer">GitHub</a>
          <a href="https://www.linkedin.com/in/sandro-abashishvili/" target="_blank" rel="noopener noreferrer">LinkedIn</a>
          <a href="https://www.youtube.com/@HessenAktuellDE" target="_blank" rel="noopener noreferrer">YouTube</a>
          <a href="https://github.com/sandroabashishvili/hessen-aktuell" target="_blank" rel="noopener noreferrer">Projekt</a>
        </div>
      </div>
      <nav class="site-footer__links" aria-label="Rechtliche Hinweise">
        <a href="{prefix}legal/impressum.html">Impressum</a>
        <a href="{prefix}legal/datenschutz.html">Datenschutz</a>
      </nav>
    </div>
  </footer>"""


def page_nav(prefix: str) -> str:
    return f"""
    <button class="nav-toggle" type="button" aria-expanded="false" aria-controls="site-nav">
      <span>Menü</span>
      <span class="nav-toggle-lines" aria-hidden="true"></span>
    </button>
    <nav class="site-nav" id="site-nav" aria-label="Hauptnavigation">
      <a href="{prefix}">Start</a>
      <div class="nav-dropdown">
        <a href="{prefix}cities/">Städte</a>
        <div class="nav-menu">
          <a href="{prefix}cities/kassel/">Kassel</a>
          <a href="{prefix}cities/frankfurt/">Frankfurt</a>
          <a href="{prefix}cities/darmstadt/">Darmstadt</a>
          <a href="{prefix}cities/wiesbaden/">Wiesbaden</a>
        </div>
      </div>
      <div class="nav-dropdown">
        <a href="{prefix}topics/">Themen</a>
        <div class="nav-menu">
          <a href="{prefix}topics/politics/">Politik</a>
          <a href="{prefix}topics/transport/">Verkehr</a>
          <a href="{prefix}topics/police/">Polizei</a>
          <a href="{prefix}topics/economy/">Wirtschaft</a>
          <a href="{prefix}topics/health/">Gesundheit &amp; Soziales</a>
          <a href="{prefix}topics/environment/">Energie &amp; Umwelt</a>
          <a href="{prefix}topics/events/">Veranstaltungen</a>
          <a href="{prefix}topics/safety/">Sicherheit</a>
        </div>
      </div>
      <div class="nav-dropdown">
        <a href="{prefix}jobs/">Jobs</a>
        <div class="nav-menu">
          <a href="{prefix}jobs/">Alle Jobs</a>
          <a href="{prefix}jobs/#job-city">Nach Ort</a>
          <a href="{prefix}jobs/#job-category">Nach Berufsfeld</a>
          <a href="{prefix}jobs/kassel/">Kassel</a>
          <a href="{prefix}jobs/frankfurt/">Frankfurt</a>
          <a href="{prefix}jobs/wiesbaden/">Wiesbaden</a>
        </div>
      </div>
      <a href="{prefix}service/">Nützliche Links</a>
      <a href="{prefix}about/">Über das Projekt</a>
      <a href="{prefix}archive/">Archiv</a>
    </nav>"""


def format_german_freshness(
    iso_day: str,
    *,
    reference_day: date | None = None,
    today_label: str = "Heute",
    older_prefix: str = "",
) -> str:
    """Format an ISO YYYY-MM-DD date with a crisp German Heute/Gestern badge."""
    raw = (iso_day or "").strip()
    if not raw:
        return ""
    try:
        parsed = date.fromisoformat(raw[:10])
    except ValueError:
        return f"<span>{escape(raw)}</span>"
    ref = reference_day or datetime.now(ZoneInfo("Europe/Berlin")).date()
    formatted = parsed.strftime("%d.%m.%Y")
    if parsed == ref:
        return f'<span class="fresh-badge fresh-today">{escape(today_label)}</span><span>{formatted}</span>'
    if parsed == ref - timedelta(days=1):
        return f'<span class="fresh-badge fresh-yesterday">Gestern</span><span>{formatted}</span>'
    label = f"{older_prefix}{formatted}" if older_prefix else formatted
    return f"<span>{escape(label)}</span>"


def story_card(
    item: NewsItem,
    prefix: str = "./",
    visual_index: int | None = None,
    used_images: set[str] | None = None,
    eager: bool = False,
) -> str:
    media_html = _story_media(
        item, prefix, visual_index, used_images=used_images, eager=eager
    )
    summary = _public_summary(item)
    title = _public_title(item.title)
    summary_html = f"\n          <p>{escape(summary)}</p>" if summary else ""
    date_html = format_german_freshness(item.published_date)
    return f"""
        <article class="story-card">
          {media_html}
          <p class="story-kicker">{escape(item.city)} · {escape(display_topic(item.topic))}</p>
          <h3><a href="{escape(item.source_url)}" rel="nofollow noopener" target="_blank" title="{escape(title, quote=True)}">{escape(title)}</a></h3>{summary_html}
          <div class="meta-row">
            {date_html}
            <span>{escape(item.source_name)}</span>
            <a class="story-source-cta" href="{escape(item.source_url)}" rel="nofollow noopener" target="_blank">Quelle ↗</a>
          </div>
        </article>"""


def story_card_list(
    items: list[NewsItem], prefix: str = "./", eager_first: bool = False
) -> list[str]:
    topic_counts: dict[str, int] = {}
    used_images: set[str] = set()
    cards: list[str] = []
    for idx, item in enumerate(items):
        topic_key = item.topic.strip().lower()
        visual_index = topic_counts.get(topic_key, 0)
        topic_counts[topic_key] = visual_index + 1
        cards.append(
            story_card(
                item,
                prefix,
                visual_index,
                used_images=used_images,
                eager=(eager_first and idx == 0),
            )
        )
    return cards


def city_photo_asset_path(city: str) -> str | None:
    slug = city.strip().lower().replace("ß", "ss")
    candidate = CITY_IMAGE_DIR / f"{slug}.webp"
    return f"shared/assets/cities/{slug}.webp" if candidate.is_file() else None


def city_route_media(
    city: str, prefix: str, fallback_topic: str, fallback_image: str
) -> str:
    rel = city_photo_asset_path(city)
    if rel:
        return (
            '<span class="route-card-media">'
            f'<img src="{escape(prefix + rel, quote=True)}" alt="{escape(city, quote=True)} Stadtansicht" '
            'loading="eager" decoding="async" width="1200" height="675" />'
            "</span>"
        )
    return route_media_asset(fallback_topic, prefix, city, fallback_image)


def route_media(topic: str, prefix: str, label: str) -> str:
    topic_image = _topic_image_name(topic, label)
    topic_class = _topic_class(topic)
    if topic_image:
        image_src = f"{prefix}shared/assets/news/topics/{topic_image}"
        return (
            f'<span class="route-card-media story-media-generated {topic_class}">'
            f'<img src="{escape(image_src, quote=True)}" alt="{escape(label, quote=True)} Bild" loading="eager" decoding="async" width="1100" height="619" />'
            "</span>"
        )
    return (
        f'<span class="route-card-media story-media-placeholder {topic_class}">'
        f"<span>{escape(label)}</span>"
        f"<strong>{escape(topic)}</strong>"
        "</span>"
    )


def route_media_asset(topic: str, prefix: str, label: str, image_name: str) -> str:
    topic_class = _topic_class(topic)
    resolved_name = image_name
    image_path = TOPIC_IMAGE_DIR / resolved_name
    if resolved_name and not image_path.exists() and resolved_name.endswith(".png"):
        webp_name = resolved_name[:-4] + ".webp"
        if (TOPIC_IMAGE_DIR / webp_name).exists():
            resolved_name = webp_name
            image_path = TOPIC_IMAGE_DIR / resolved_name
    if resolved_name and image_path.exists():
        image_src = f"{prefix}shared/assets/news/topics/{resolved_name}"
        return (
            f'<span class="route-card-media story-media-generated {topic_class}">'
            f'<img src="{escape(image_src, quote=True)}" alt="{escape(label, quote=True)} Bild" loading="eager" decoding="async" width="768" height="432" />'
            "</span>"
        )
    return route_media(topic, prefix, label)


def grouped_counts(items: list[NewsItem], field: str) -> dict[str, int]:
    counts: dict[str, int] = {}
    for item in items:
        key = str(getattr(item, field))
        counts[key] = counts.get(key, 0) + 1
    return dict(sorted(counts.items()))


def display_topic(topic: str) -> str:
    return {
        "politics": "Politik",
        "transport": "Verkehr",
        "police": "Polizei",
        "economy": "Wirtschaft",
        "health": "Gesundheit & Soziales",
        "environment": "Energie & Umwelt",
        "events": "Veranstaltungen",
        "safety": "Sicherheit",
    }.get(topic.strip().lower(), topic)


def _story_media(
    item: NewsItem,
    prefix: str,
    visual_index: int | None = None,
    used_images: set[str] | None = None,
    eager: bool = False,
) -> str:
    topic_class = _topic_class(item.topic)
    load_attrs = (
        'loading="eager" fetchpriority="high" decoding="async"'
        if eager
        else 'loading="lazy" decoding="async"'
    )
    if item.media_type == "youtube" and item.media_url:
        return (
            f'<div class="story-media story-media-youtube">'
            f'<iframe src="{escape(item.media_url, quote=True)}" title="{escape(item.title, quote=True)}" loading="lazy" allowfullscreen></iframe>'
            "</div>"
        )
    if item.media_type == "image" and item.media_url:
        return (
            f'<a class="story-media" href="{escape(item.source_url, quote=True)}" rel="nofollow noopener" target="_blank">'
            f'<img src="{escape(item.media_url, quote=True)}" alt="{escape(item.title, quote=True)}" {load_attrs} />'
            "</a>"
        )
    ai_name = ai_item_image_filename(item.source_url, item.item_id, item.title)
    ai_path = ITEM_IMAGE_DIR / ai_name
    if ai_path.is_file() and ai_path.stat().st_size > 2048:
        if used_images is not None:
            used_images.add(f"items/{ai_name}")
        image_src = f"{prefix}shared/assets/news/items/{ai_name}"
        return (
            f'<a class="story-media story-media-generated {topic_class}" href="{escape(item.source_url, quote=True)}" rel="nofollow noopener" target="_blank">'
            f'<img src="{escape(image_src, quote=True)}" alt="{escape(item.city)} {escape(display_topic(item.topic))} Symbolbild" {load_attrs} width="768" height="432" />'
            '<span class="story-ai-badge" aria-hidden="true">KI-Symbolbild</span>'
            "</a>"
        )
    topic_image = _pick_non_repeating_topic_image(item, visual_index, used_images)
    if topic_image:
        if used_images is not None:
            used_images.add(f"topics/{topic_image}")
        image_src = f"{prefix}shared/assets/news/topics/{topic_image}"
        return (
            f'<a class="story-media story-media-generated {topic_class}" href="{escape(item.source_url, quote=True)}" rel="nofollow noopener" target="_blank">'
            f'<img src="{escape(image_src, quote=True)}" alt="{escape(item.city)} {escape(display_topic(item.topic))} Symbolbild" {load_attrs} width="768" height="432" />'
            '<span class="story-ai-badge" aria-hidden="true">KI-Symbolbild</span>'
            "</a>"
        )
    return (
        f'<div class="story-media story-media-placeholder {topic_class}">'
        f"<span>{escape(item.city)}</span>"
        f"<strong>{escape(display_topic(item.topic))}</strong>"
        "</div>"
    )


def _topic_class(topic: str) -> str:
    normalized = topic.strip().lower()
    if normalized in {
        "police",
        "transport",
        "events",
        "economy",
        "politics",
        "safety",
        "health",
        "environment",
    }:
        return f"story-media-{normalized}"
    return "story-media-general"


def _pick_non_repeating_topic_image(
    item: NewsItem,
    visual_index: int | None,
    used_images: set[str] | None,
) -> str | None:
    normalized = item.topic.strip().lower()
    candidates = list(_topic_image_candidates(normalized))
    if not candidates:
        return None
    start = (
        visual_index % len(candidates)
        if visual_index is not None
        else (
            int(hashlib.sha1(item.item_id.encode("utf-8")).hexdigest()[:8], 16)
            % len(candidates)
        )
    )
    rotated = candidates[start:] + candidates[:start]
    if used_images is not None:
        for cand in rotated:
            if f"topics/{cand}" not in used_images:
                return cand
    return rotated[0]


def _topic_image_name(topic: str, stable_key: str) -> str | None:
    normalized = topic.strip().lower()
    candidates = _topic_image_candidates(normalized)
    if not candidates:
        return None
    digest = hashlib.sha1(stable_key.encode("utf-8")).hexdigest()
    index = int(digest[:8], 16) % len(candidates)
    return candidates[index]


def _topic_image_candidates(normalized_topic: str) -> tuple[str, ...]:
    webp = tuple(
        path.name for path in sorted(TOPIC_IMAGE_DIR.glob(f"{normalized_topic}-*.webp"))
    )
    if webp:
        return webp
    return tuple(
        path.name for path in sorted(TOPIC_IMAGE_DIR.glob(f"{normalized_topic}-*.png"))
    )


def _public_summary(item: NewsItem) -> str:
    if (
        item.summary.startswith("Source watch entry for ")
        or "The MVP stores attribution" in item.summary
    ):
        return (
            f"Aktuelle Meldungen zu {display_topic(item.topic)} in {item.city}. "
            "Die Karte verweist auf die vollständige Originalmeldung mit weiteren Details."
        )
    summary = item.summary.strip()
    summary = re.sub(r"^\([a-z]{2,4}\)\s+", "", summary, flags=re.IGNORECASE)
    summary = re.sub(
        r"^[A-ZÄÖÜ][A-Za-zÄÖÜäöüß\-\s/]{1,35}\s*\(ots\)\s*[-–—:]\s*", "", summary
    )
    summary = re.sub(r"^\d+\.\s+", "", summary)
    summary = re.sub(r"\(([a-z]{1,4})\)([A-ZÄÖÜ])", r" \2", summary)
    summary = re.sub(r"\s+", " ", summary).strip()
    if summary and len(summary) < 120:
        if summary[-1] not in ".!?":
            summary = f"{summary}."
        return (
            f"{summary} Weitere Details, Hintergründe und vollständige Angaben stehen "
            "in der verlinkten Originalmeldung."
        )
    return summary


def _public_title(title: str) -> str:
    cleaned = " ".join(title.replace("+++", " · ").split())
    # Strip raw police / press-release bureau prefixes (e.g. "POL-F: 261213 - 1535 ", "POL-WI-KvD: ")
    cleaned = re.sub(r"^(?:POL|FW|BPOL)[A-ZÄÖÜa-zäöü0-9\-]*:\s*", "", cleaned)
    cleaned = re.sub(r"^\d{6}\s*[-–—]\s*\d{3,5}\s+", "", cleaned)
    cleaned = re.sub(r"\s*\(ots\)\s*[-–—]?\s*", " ", cleaned, flags=re.IGNORECASE)
    cleaned = " ".join(cleaned.split()).strip(" -–—·:")
    if not cleaned:
        cleaned = " ".join(title.split())
    if len(cleaned) <= 125:
        return cleaned
    shortened = cleaned[:122].rsplit(" ", 1)[0].rstrip(" ,·:-")
    return f"{shortened}..."
