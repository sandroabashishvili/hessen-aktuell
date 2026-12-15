# Hessen Aktuell

[![CI](https://github.com/sandroabashishvili/hessen-aktuell/actions/workflows/ci.yml/badge.svg)](https://github.com/sandroabashishvili/hessen-aktuell/actions/workflows/ci.yml)

![Hessen Aktuell – regionales Nachrichtenportal](shared/assets/brand/social-card.png)

Ein deutschsprachiges regionales Informationsportal für Hessen, das
Nachrichten und Stellenangebote aus freigegebenen öffentlichen Quellen
automatisiert erfasst, strukturiert und als statische Website veröffentlicht.
Das Projekt verbindet Quellenverarbeitung, lokale Suche und Filter,
SEO-optimierte Themenseiten und einen wiederholbaren Publish-Prozess.

**Live:** [sandro-abashishvili.de/hessen-aktuell](https://sandro-abashishvili.de/hessen-aktuell/)

- automatische Hell-/Dunkeldarstellung nach Systemeinstellung
- gültiges PWA-Manifest mit projektspezifischen Installations-Icons

## Architektur

```mermaid
flowchart LR
    A["Offizielle Quellen<br/>12 News-Feeds · 7 Job-Portale"] --> B["Python-Adapter<br/>Normalisierung · Kategorisierung<br/>Deduplizierung"]
    B --> C["Lokale KI-Illustration<br/>WebP-Cache · Editorial Assets"]
    B --> D["Static Site Generator<br/>Startseite · Städte · Themen<br/>Jobs · Archiv · Sitemap & SEO"]
    C --> D
    D --> E["Diagnostics Gate<br/>Interne Links · SEO · Sitemap"]
    E --> F["GitHub Pages<br/>sandro-abashishvili.de/hessen-aktuell"]
```

## Vom Quellensystem zur Website

1. **Quellen erfassen:** Freigegebene Adapter lesen Metadaten aus offiziellen
   und etablierten Nachrichten- und Arbeitgeberportalen.
2. **Daten verarbeiten:** Die Python-Pipeline normalisiert, prüft, kategorisiert
   und ergänzt die Datensätze um eigene kurze Zusammenfassungen.
3. **Statisch veröffentlichen:** Aus den geprüften Daten entstehen
   indexierbare Nachrichten-, Stadt-, Themen-, Archiv- und Jobseiten.

## Was bereits funktioniert

- regionale Nachrichten für Kassel, Frankfurt, Darmstadt und Wiesbaden
- Themenbereiche für Politik, Verkehr, Polizei, Wirtschaft, Veranstaltungen
  und Sicherheit
- Adapter für freigegebene offizielle oder etablierte Quellen
- Quellenangabe und direkter Link zum Original bei jeder Meldung
- tägliche Archive sowie Stadt- und Themenseiten
- automatisch gepflegte Stellenangebote aus offiziellen Arbeitgeberportalen
  mit Suche, Orts- und Berufsfeldfiltern sowie Seitennavigation
- eigene indexierbare Jobs-Seiten für Kassel, Frankfurt, Wiesbaden, Darmstadt,
  Offenbach und Gießen
- sieben aktive offizielle Arbeitgeberquellen
- eigene lokale Jobs-Banner für berufliche Bereiche
- lokal erzeugte, thematisch passende Kartenbilder
- automatisierte Sitemap, `robots.txt`, Canonicals und Social-Media-Metadaten
- Diagnosen für Quellen, interne Links, SEO-Felder und Inhaltsverteilung
- statische Veröffentlichung ohne eigenes Produktions-Backend

## Inhaltliche Leitlinie

Hessen Aktuell kopiert keine vollständigen Fremdartikel. Die Pipeline übernimmt
nur notwendige Metadaten, erstellt kurze eigene Zusammenfassungen und verweist
für den vollständigen Inhalt auf die Originalquelle.

## Technik

- Python 3
- eigene Source-Adapter und Build-Pipeline
- statisches HTML, CSS und JavaScript
- JSON-Dateien für generierte Nachrichtendaten und Archive
- GitHub Pages als Veröffentlichungsziel

## Lokal erzeugen

```bash
git clone https://github.com/sandroabashishvili/hessen-aktuell.git
cd hessen-aktuell
python3 -m shared.py.news_pipeline
python3 -m shared.py.diagnostics
```

Für eine veröffentlichungsfähige Version mit korrekter Basis-URL:

```bash
HESSEN_AKTUELL_BASE_URL="https://sandro-abashishvili.de/hessen-aktuell" \
  bash scripts/build_publish.sh
```

Die generierte Website kann anschließend lokal bereitgestellt werden:

```bash
python3 -m http.server 8000
```

## Wichtige Bereiche

```text
.
├── shared/
│   ├── py/                 # Pipeline, Adapter und Diagnosen
│   ├── data/               # Registry, Nachrichten und Berichte
│   └── assets/             # gemeinsame Bilder und Styles
├── cities/                 # generierte Stadtseiten
├── topics/                 # generierte Themenseiten
├── archive/                # tägliche Archive
├── jobs/                   # generierte aktuelle Stellenangebote
├── service/                # nützliche offizielle Dienste
├── scripts/                # Build- und Automatisierungsskripte
└── index.html
```

## Status und nächste Ausbaustufe

Der aktuelle Stand ist ein funktionsfähiger Portfolio-MVP und noch kein
vollständiges redaktionelles Produkt. Nachrichten und Stellenangebote werden
aus freigegebenen Quellen erzeugt. Als Nächstes folgen weitere offizielle
Jobquellen, zusätzliche SEO-/Indexierungsarbeit und eine stabilere
langfristige Automatisierung.

## Autor

Sandro Abashishvili

[Portfolio](https://sandro-abashishvili.de/) ·
[GitHub](https://github.com/sandroabashishvili)
