# Semantische Suche – kirche-leipzig.de

Semantische Suchmaschine für [kirche-leipzig.de](https://www.kirche-leipzig.de). Findet Inhalte nach Bedeutung, nicht nur nach Stichworten. Läuft lokal auf einem Mac Mini M4 und bietet ein einbettbares Widget für die Website.

## Architektur

```
┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│   Crawler    │────▶│   Indexer    │────▶│  ChromaDB    │
│ (Webseiten   │     │ (Chunking +  │     │ (Vektor-     │
│  scrapen)    │     │  Embeddings) │     │  speicher)   │
└──────────────┘     └──────────────┘     └──────┬───────┘
                                                  │
                     ┌──────────────┐     ┌──────▼───────┐
                     │   Widget     │◀───▶│  FastAPI      │
                     │ (HTML/JS,    │     │  Server       │
                     │  einbettbar) │     │  /api/search  │
                     └──────────────┘     └──────────────┘
```

- **Crawler**: Durchsucht kirche-leipzig.de und extrahiert Textinhalte
- **Indexer**: Teilt Texte in Chunks, erzeugt Embeddings mit `paraphrase-multilingual-MiniLM-L12-v2`
- **ChromaDB**: Speichert Vektoren lokal (kein externer Dienst nötig)
- **FastAPI**: REST-API für Suchanfragen
- **Widget**: HTML/JS-Suchoberfläche, einbettbar per `<iframe>` oder `<script>`

## Setup (Mac Mini M4)

```bash
# 1. Python-Umgebung erstellen
python3 -m venv venv
source venv/bin/activate

# 2. Abhängigkeiten installieren
pip install -r requirements.txt

# 3. Website crawlen und Index aufbauen
python main.py build

# 4. Server starten
python main.py serve
```

Der Server läuft dann auf `http://localhost:8000`.

## Befehle

| Befehl | Beschreibung |
|--------|-------------|
| `python main.py crawl` | Website crawlen und Seiten als JSON speichern |
| `python main.py index` | Suchindex aus gecrawlten Seiten erstellen |
| `python main.py build` | Crawl + Index in einem Schritt |
| `python main.py serve` | Such-Server starten (API + Widget) |
| `python main.py search` | Interaktive Suche im Terminal |

### Optionen

```bash
python main.py crawl --max-pages 100   # Nur 100 Seiten crawlen
python main.py serve --port 9000       # Anderen Port verwenden
```

## Einbettung auf der Website

### Option 1: Script-Tag (empfohlen)

```html
<div id="kirche-suche"></div>
<script src="https://IHR-SERVER:8000/static/embed.js"></script>
```

### Option 2: iframe

```html
<iframe
  src="https://IHR-SERVER:8000/widget"
  style="width:100%;min-height:500px;border:none;"
  title="Suche">
</iframe>
```

### Option 3: Nur API nutzen

```
GET /api/search?q=Gottesdienst&limit=5
```

Antwort:
```json
{
  "query": "Gottesdienst",
  "results": [
    {
      "url": "https://www.kirche-leipzig.de/...",
      "title": "Gottesdienste in Leipzig",
      "snippet": "...",
      "score": 0.87
    }
  ],
  "count": 5
}
```

## Konfiguration

Über Umgebungsvariablen oder `.env`-Datei (siehe `.env.example`):

| Variable | Standard | Beschreibung |
|----------|----------|-------------|
| `SEARCH_BASE_URL` | `https://www.kirche-leipzig.de` | Zu crawlende Basis-URL |
| `SEARCH_MAX_PAGES` | `500` | Maximale Seitenanzahl |
| `SEARCH_CRAWL_DELAY` | `1.0` | Sekunden zwischen Anfragen |
| `SEARCH_PORT` | `8000` | Server-Port |
| `SEARCH_EMBEDDING_MODEL` | `paraphrase-multilingual-MiniLM-L12-v2` | Embedding-Modell |

## Technologie

- **Python 3.11+**
- **FastAPI** – Leichtgewichtiger API-Server
- **sentence-transformers** – Lokale Embeddings (kein API-Key nötig, läuft auf M4)
- **ChromaDB** – Lokaler Vektorspeicher
- **BeautifulSoup** – HTML-Parsing

**Projektleitung:** Sebastian Keller
