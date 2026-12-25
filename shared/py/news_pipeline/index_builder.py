from __future__ import annotations

from html import escape
from pathlib import Path

from .html import (
    CSS_VERSION,
    brand_mark,
    city_photo_asset_path,
    display_topic,
    grouped_counts,
    head_meta,
    page_nav,
    site_footer,
    story_card_list,
)
from .models import NewsItem


HOME_SERVICE_CARDS: tuple[tuple[str, str, str, str], ...] = (
    (
        "Notfälle",
        "Warnungen & Wetter",
        "Warnportal des Bundes, DWD, BBK und BSI.",
        "service/#warnungen-notfaelle",
    ),
    (
        "Verwaltung",
        "Behörden & Städte",
        "Hessen.de, Verwaltungsportal und Stadtportale.",
        "service/#behoerden-verwaltung",
    ),
    (
        "Sicherheit",
        "Polizei & Onlinewache",
        "Polizei Hessen, Onlinewache und BKA-Hinweise.",
        "service/#polizei-sicherheit",
    ),
    (
        "Gesundheit",
        "116117 & Verbraucher",
        "Ärztlicher Bereitschaftsdienst und Beratung.",
        "service/#gesundheit-verbraucher",
    ),
    (
        "Mobilität",
        "RMV, Bahn & Straßen",
        "ÖPNV-Verbindungen, Störungen und Baustellen.",
        "service/#verkehr-mobilitaet",
    ),
    (
        "Alltag",
        "Arbeit, Familie & Bildung",
        "Arbeitsagentur, Familienportal und Hochschulen.",
        "service/#arbeit-familie-integration",
    ),
)


class HomeIndexBuilder:
    def build(
        self,
        project_root: Path,
        day_iso: str,
        items: list[NewsItem],
        max_items: int,
        count_items: list[NewsItem] | None = None,
    ) -> Path:
        target = project_root / "index.html"
        target.write_text(
            _render_home(
                day_iso,
                count_items or items,
                _select_home_items(items, max(max_items, 7)),
            ),
            encoding="utf-8",
        )
        return target


def _select_home_items(items: list[NewsItem], max_items: int) -> list[NewsItem]:
    dated_items = sorted(
        items,
        key=lambda item: (
            item.published_date or "",
            item.city,
            item.source_name,
            item.title,
        ),
        reverse=True,
    )
    selected: list[NewsItem] = []
    selected_ids: set[str] = set()

    for city in ("Frankfurt", "Kassel", "Wiesbaden", "Darmstadt", "Hessen"):
        city_item = next(
            (
                item
                for item in dated_items
                if item.city == city and item.item_id not in selected_ids
            ),
            None,
        )
        if not city_item:
            continue
        selected.append(city_item)
        selected_ids.add(city_item.item_id)
        if len(selected) >= max_items:
            return selected

    for item in dated_items:
        if item.item_id in selected_ids:
            continue
        selected.append(item)
        if len(selected) >= max_items:
            break
    return selected


def _render_home(day_iso: str, all_items: list[NewsItem], items: list[NewsItem]) -> str:
    rendered_cards = story_card_list(items[:7], "./", eager_first=True)
    lead_card = rendered_cards[0] if rendered_cards else ""
    latest_cards = "\n".join(rendered_cards[1:7])
    city_cards = _city_photo_cards(grouped_counts(all_items, "city"))
    topic_chips = _topic_chips(
        grouped_counts(all_items, "topic"),
        (
            "Politics",
            "Transport",
            "Police",
            "Economy",
            "Health",
            "Environment",
            "Events",
            "Safety",
        ),
    )
    service_cards = _home_service_cards()
    total_count = len(all_items)
    return f"""<!DOCTYPE html>
<html lang="de">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
{
        head_meta(
            title="Hessen Aktuell | Nachrichten & Öffentliche Jobs",
            description="Regionale Meldungen (8 Themen) und öffentliche Stellenangebote aus Kassel, Frankfurt, Wiesbaden, Darmstadt und Hessen – kompakt & ohne Paywall.",
            prefix="./",
            canonical_path="/",
        )
    }
  <link rel="stylesheet" href="./shared/css/styles.css?v={CSS_VERSION}">
</head>
<body data-page="home">
  <header class="site-header">
{brand_mark("./")}
    <p class="eyebrow">Hessen Aktuell · Stand {escape(day_iso)}</p>
    <h1><a class="hero-link" href="./">Hessen Nachrichten</a></h1>
    <p class="lede">Regionale Meldungen und öffentliche Stellenangebote aus Kassel, Frankfurt, Wiesbaden und Darmstadt.</p>
{page_nav("./")}
  </header>
  <main class="page-shell" aria-label="Startseite">
    <section class="page-hero-banner" aria-label="Regionalportal Hessen">
      <img src="./shared/assets/brand/hessen-hero.webp" alt="Blick über die hessische Landschaft" loading="eager" fetchpriority="high" decoding="async" width="1400" height="788">
      <div class="page-hero-banner__content">
        <div>
          <p class="page-hero-banner__kicker">Regionalüberblick · {
        total_count
    } aktuelle Meldungen</p>
          <h2 class="page-hero-banner__title">Verlässliche Quellen aus ganz Hessen an einem Ort</h2>
          <p class="page-hero-banner__sub">Städte, Themen, öffentliche Stellenangebote und das tägliche Archiv — kompakt, klar und ohne Paywall.</p>
        </div>
        <div class="page-hero-banner__actions">
          <a class="hero-btn hero-btn--primary" href="#aktuell">Aktuelle Meldungen</a>
          <a class="hero-btn" href="./jobs/">Jobs in Hessen</a>
          <a class="hero-btn" href="./cities/">Alle Städte</a>
          <a class="hero-btn" href="./archive/">Archiv</a>
        </div>
      </div>
    </section>

    <div class="home-layout">
      <section class="home-top-grid">
        <article class="panel lead-panel home-lead-panel">
          <div class="panel-head compact-head">
            <div>
              <p class="section-label">Topmeldung</p>
              <h2>Aktuelle Meldung aus Hessen</h2>
            </div>
            <a href="./archive/">Archiv</a>
          </div>
          <div class="story-stack">
{lead_card}
          </div>
        </article>

        <aside class="panel home-dashboard-panel">
          <section class="dashboard-section">
            <div class="panel-head compact-head">
              <div>
                <p class="section-label">Städte</p>
                <h2>Nach Stadt lesen</h2>
              </div>
              <a href="./cities/">Alle</a>
            </div>
            <div class="city-photo-grid">
{city_cards}
            </div>
          </section>

          <section class="dashboard-section">
            <div class="panel-head compact-head">
              <div>
                <p class="section-label">Themen</p>
                <h2>Nach Thema filtern</h2>
              </div>
              <a href="./topics/">Alle</a>
            </div>
            <div class="topic-chip-grid">
{topic_chips}
            </div>
          </section>
        </aside>
      </section>

      <section class="panel latest-panel home-latest-panel" id="aktuell">
        <div class="panel-head">
          <div>
            <p class="section-label">Aktuell</p>
            <h2>Weitere regionale Meldungen</h2>
          </div>
          <a href="./archive/">Alle Tage im Archiv</a>
        </div>
        <div class="story-stack story-grid story-grid--three">
{latest_cards}
        </div>
      </section>

      <section class="jobs-spotlight-banner" aria-label="Jobs im öffentlichen Dienst in Hessen">
        <img src="./shared/assets/brand/jobs-hero.webp" alt="Moderner öffentlicher Dienst in Hessen" loading="lazy" decoding="async" width="1400" height="788">
        <div class="jobs-spotlight-banner__content">
          <p class="section-label">Karriere in Hessen</p>
          <h2>Aktuelle Jobs im öffentlichen Dienst</h2>
          <p>Geprüfte Stellenangebote aus Kassel, Frankfurt, Wiesbaden, Darmstadt, Offenbach und Gießen — filterbar nach Ort und Berufsfeld mit direktem Link zum Arbeitgeber.</p>
          <a class="hero-btn hero-btn--primary" href="./jobs/">Alle Stellenangebote entdecken →</a>
        </div>
      </section>

      <section class="panel">
        <div class="panel-head compact-head">
          <div>
            <p class="section-label">Service</p>
            <h2>Nützliche offizielle Links</h2>
          </div>
          <a href="./service/">Alle 30+ Portale</a>
        </div>
        <div class="service-home-grid">
{service_cards}
        </div>
      </section>
    </div>
  </main>
{site_footer("./")}
  <script src="./shared/js/main.js"></script>
</body>
</html>
"""


def _city_photo_cards(counts: dict[str, int]) -> str:
    cards: list[str] = []
    for name in ("Kassel", "Frankfurt", "Wiesbaden", "Darmstadt"):
        count = counts.get(name, 0)
        slug = name.lower()
        img_rel = city_photo_asset_path(name) or f"shared/assets/cities/{slug}.webp"
        cards.append(
            f'              <a class="city-photo-card" href="./cities/{slug}/">'
            f'<img src="./{escape(img_rel, quote=True)}" alt="{escape(name)} Ansicht" loading="eager" decoding="async" width="1200" height="675">'
            f'<span class="city-photo-card__info"><strong>{escape(name)}</strong><span>{count}</span></span>'
            "</a>"
        )
    return "\n".join(cards)


def _topic_chips(counts: dict[str, int], ordered_names: tuple[str, ...]) -> str:
    chips: list[str] = []
    for name in ordered_names:
        count = counts.get(name, 0)
        slug = name.lower().replace(" ", "-")
        label = display_topic(name)
        chips.append(
            f'              <a class="topic-chip" href="./topics/{slug}/">'
            f"<span>{escape(label)}</span><strong>{count}</strong>"
            "</a>"
        )
    return "\n".join(chips)


def _home_service_cards() -> str:
    return "\n".join(
        f'          <a class="quick-link" href="./{escape(href, quote=True)}">'
        f"<span>{escape(kicker)}</span><strong>{escape(title)}</strong><em>{escape(desc)}</em>"
        "</a>"
        for kicker, title, desc, href in HOME_SERVICE_CARDS
    )
