# Hessen Aktuell

[![CI](https://github.com/sandroabashishvili/hessen-aktuell/actions/workflows/ci.yml/badge.svg)](https://github.com/sandroabashishvili/hessen-aktuell/actions/workflows/ci.yml)

![Hessen Aktuell – regionales Nachrichtenportal](shared/assets/brand/social-card.png)

Ein deutschsprachiges regionales Informations- und Karriereportal für Hessen,
das Nachrichten und öffentliche Stellenangebote aus freigegebenen offiziellen
Quellen zweimal täglich automatisiert erfasst, strukturiert, prüft und als
statische Website ohne Paywall veröffentlicht.

**Live:** [hessen-meldungen.de](https://hessen-meldungen.de/)

- automatische Hell-/Dunkeldarstellung nach Systemeinstellung
- gültiges PWA-Manifest mit projektspezifischen Installations-Icons
- 100 % statische Auslieferung über eigenen Linux-VPS (Caddy HTTPS) ohne Anwendungs-Backend

## Architektur

```mermaid
flowchart LR
    A["Offizielle Quellen<br/>12 News-Feeds · 7 Job-Portale"] --> B["Python-Adapter<br/>Normalisierung · 8 Themen<br/>Deduplizierung · Aktualität"]
    B --> C["Lokale Visuals<br/>KI-Symbolbilder (WebP)<br/>16 Jobs-Kategoriebilder"]
    B --> D["Static Site Generator<br/>Start · Städte · 8 Themen<br/>Jobs (Pagination) · 10-Tage-Archiv"]
    C --> D
    D --> E["Quality Gate & CI<br/>Unit-Tests · Site-Quality<br/>Links · SEO · Chromium-Layout-Audit"]
    E --> F["Hetzner VPS (Caddy HTTPS)<br/>hessen-meldungen.de"]
```

## Vom Quellensystem zur Website

1. **Quellen erfassen:** Eigene Python-Adapter lesen ausschließlich Metadaten
   aus 12 freigegebenen offiziellen Nachrichtenquellen (u. a. Stadt & Landkreis
   Kassel, Polizei-Presseportale Nordhessen/Frankfurt/Wiesbaden/Darmstadt, VGF,
   Mainova, Wiesbaden, Darmstadt, Land Hessen) sowie 7 kommunalen und
   staatlichen Arbeitgeberportalen.
2. **Daten verarbeiten:** Die Pipeline bereinigt Pressekürzel, dedupliziert,
   sortiert Meldungen nach Datum in **8 Themen** und **4 Städte**, pflegt ein
   rollierendes 10-Tage-Archiv inklusive automatischer Log-/Berichts-Bereinigung
   und erkennt neu erschienene Stellen (*Heute neu*).
3. **Qualität prüfen & veröffentlichen:** Vor jedem Publish laufen Unit-Tests,
   das Python-Diagnostics-Gate (Quellen, Aktualität, über 2.400 interne Links,
   SEO-Felder, Sitemap und `site_quality`) sowie ein Headless-Chromium-Layout-Audit
   über 12 Routen × 3 Viewports (36 Renders).

## Funktionsumfang

- **Regionale Nachrichten** für Kassel, Frankfurt, Darmstadt, Wiesbaden und Hessen
- **8 Themenbereiche:** Politik, Verkehr, Polizei, Wirtschaft, Gesundheit &
  Soziales, Energie & Umwelt, Veranstaltungen und Sicherheit
- **Quellentransparenz:** eindeutige Quellenangabe, deutsche Aktualitäts-Badges
  (*Heute*, *Gestern*) und direkter Link zum Original bei jeder Meldung
- **Öffentlicher Dienst (`/jobs/`):** 7 aktive offizielle Arbeitgeberportale
  (Kassel, Hessen Mobil, Frankfurt, Wiesbaden, Darmstadt, Offenbach, Gießen) mit
  Echtzeit-Suche, Orts- und Berufsfeldfilter, 8-Karten-Pagination und 6 eigenen
  indexierbaren Stadt-Jobseiten
- **Kuratierte Visuals:** 16 lokale WebP-Kategoriebilder für `/jobs/` (2
  alternierende Motive pro Berufsfeld) sowie lokal erzeugte `KI-Symbolbilder`
  für Nachrichten
- **Service & Archiv:** kuratiertes Behörden-/Serviceverzeichnis (`/service/`)
  und rollierendes 10-Tage-Archiv (`/archive/`)
- **Qualitätssicherung & CI:** `unittest`-Suite, GitHub Actions CI,
  `site_quality`-Prüfung (CSS-Cache-Parität, Footer-Konsistenz, Datenbudget)
  und automatisierter Playwright/Chromium-Layout-Audit (`scripts/layout_audit.mjs`)

## Inhaltliche Leitlinie

Hessen Aktuell kopiert keine vollständigen Fremdartikel und keine geschützten
Pressebilder. Die Pipeline übernimmt nur notwendige Metadaten, erstellt kurze
eigene Überblickstexte und verweist für den vollständigen Inhalt direkt auf die
offizielle Originalquelle.

## Technik

- Python 3 (Source-Adapter, Static Site Generator, Diagnostics, Unit-Tests)
- Statisches HTML5, modulares CSS (`tokens`, `layout`, `navigation`, `components`, `responsive`) und Vanilla JavaScript
- JSON-Datenhaltung mit automatischer Retention-Bereinigung
- Playwright / Headless Chromium für automatisierte Layout-Audits
- GitHub Actions CI & Linux-VPS (Caddy HTTPS, `systemd`)

## Lokal erzeugen & prüfen

```bash
git clone https://github.com/sandroabashishvili/hessen-aktuell.git
cd hessen-aktuell

# Unit-Tests ausführen
python3 -m unittest discover -s tests -v

# Website generieren und vollständige Diagnosen ausführen
HESSEN_AKTUELL_BASE_URL="https://hessen-meldungen.de" \
  bash scripts/build_publish.sh

# Optional: Headless-Chromium-Layout-Audit (36 Renders: 1440px, 980px, 390px)
node scripts/layout_audit.mjs

# Lokal im Browser ansehen
python3 -m http.server 8094
```

## Projektstruktur

```text
.
├── .github/workflows/ci.yml        # GitHub Actions CI (Compile, Tests, Links, SEO, Sitemap, Site Quality)
├── shared/
│   ├── py/
│   │   ├── news_pipeline/          # 12 News-Adapter, Klassifikation, HTML-Builder & Retention
│   │   ├── jobs_pipeline/          # 7 Job-Adapter, First-Seen-Tracking & 16-Foto-Rotation
│   │   └── diagnostics/            # Quellen, Aktualität, Links, SEO, Sitemap & site_quality
│   ├── css/                        # Modulares CSS mit automatischem Hell-/Dunkelmodus
│   ├── js/                         # Sticky-Navigation, Jobs-Suche, Filter & Pagination
│   ├── data/                       # Source-Registry, 10-Tage-News, Jobs & Diagnoseberichte
│   └── assets/                     # Brand-, Stadt-, Themen-, News- und 16 Jobs-WebP-Assets
├── cities/                         # Generierte Stadtseiten (Kassel, Frankfurt, Darmstadt, Wiesbaden)
├── topics/                         # Generierte 8 Themenseiten
├── jobs/                           # Stellenportal + 6 Stadt-Jobseiten
├── archive/                        # Rollierendes 10-Tage-Archiv
├── service/                        # Nützliche offizielle Links
├── about/                          # Projekt- & Architekturübersicht
├── legal/                          # Impressum & Datenschutz
├── scripts/                        # build_publish.sh & layout_audit.mjs
├── tests/                          # Python Unit-Tests (test_hessen_pipeline.py)
└── index.html
```

## Status

Hessen Aktuell läuft produktiv im zweimal täglichen automatisierten Betrieb
(morgens und abends) auf einem eigenen Linux-VPS (Caddy HTTPS) unter
[hessen-meldungen.de](https://hessen-meldungen.de/), mit grünem
GitHub-Actions-CI-Gate und angebundener täglicher Video-Erstellung für
[YouTube Shorts (@HessenAktuellDE)](https://www.youtube.com/@HessenAktuellDE)
und [Instagram Reels (@hessenaktuellde)](https://www.instagram.com/hessenaktuellde/).

## Autor

Sandro Abashishvili

[Portfolio](https://sandro-abashishvili.de/) ·
[GitHub](https://github.com/sandroabashishvili) ·
[LinkedIn](https://www.linkedin.com/in/sandro-abashishvili/) ·
[YouTube](https://www.youtube.com/@HessenAktuellDE) ·
[Instagram](https://www.instagram.com/hessenaktuellde/)
