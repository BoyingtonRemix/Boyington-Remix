#!/usr/bin/env python3
"""Refresh selected DJ WORLD sections from public RSS feeds."""
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from html import escape
from urllib.parse import quote
from urllib.request import Request, urlopen
import re
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent
HTML_FILE = ROOT / "dj-world.html"
UA = "BoyingtonRemix-DJWorldBot/1.0 (+https://boyingtonremix.github.io/Boyington-Remix/)"

TOP100 = [
"David Guetta","Martin Garrix","Anyma","Alok","Dimitri Vegas & Like Mike","Charlotte de Witte","Armin van Buuren","Timmy Trumpet","FISHER","Vintage Culture","Calvin Harris","Don Diablo","Peggy Gou","Black Coffee","Afrojack","Fred again..","Lost Frequencies","Steve Aoki","KSHMR","W&W","Reinier Zonneveld","Tiësto","Carl Cox","John Summit","Skrillex","Indira Paganotto","Nicky Romero","The Martinez Brothers","Hardwell","Illenium","Keinemusik","Alan Walker","Jamie Jones","Swedish House Mafia","Paul van Dyk","Korolova","Michael Bibi","Dom Dolla","Oliver Heldens","Josh Baker","Solomun","Mahmut Orhan","Claptone","Joel Corry","R3HAB","Mochakk","Amelie Lens","HUGEL","Lilly Palmer","GORDO","James Hype","Maddix","Marshmello","Zedd","Mau P","Alesso","Boris Brejcha","Bassjackers","Chris Stussy","DJ Snake","Miss Monique","Eric Prydz","ATB","Sara Landry","Kölsch","Ben Nicky","Sub Zero Project","Joseph Capriati","Liu","ARTBAT","Vini Vici","Wade","Nora En Pure","B Jones","Shimza","Quintino","Lucas & Steve","Giuseppe Ottaviani","Padre Guilherme","Sonny Fodera","Deborah De Luca","Nico Moreno","Ferry Corsten","Cloonee","Mosimann","PAWSA","Above & Beyond","Marnik","The Chainsmokers","Plastik Funk","deadmau5","MATTN","Nils van Zandt","Prospa","Yousuke Yukimatsu","Cuebrick","Marlon Hoffstadt","Honey Dijon","DubVision","KI:KI"
]

def google_news(query, limit=5):
    url = "https://news.google.com/rss/search?q=" + quote(query) + "&hl=en-US&gl=US&ceid=US:en"
    req = Request(url, headers={"User-Agent": UA})
    try:
        with urlopen(req, timeout=20) as response:
            data = response.read(2_000_000)
        root = ET.fromstring(data)
    except Exception as exc:
        print(f"RSS unavailable for {query}: {exc}")
        return []
    items = []
    for node in root.findall("./channel/item"):
        title = (node.findtext("title") or "").strip()
        link = (node.findtext("link") or "").strip()
        source = node.find("source")
        source_name = (source.text or "Actualité") if source is not None else "Actualité"
        pub = node.findtext("pubDate") or ""
        if not title or not link:
            continue
        try:
            dt = parsedate_to_datetime(pub).astimezone(timezone.utc)
            date_label = dt.strftime("%d/%m/%Y")
        except Exception:
            date_label = "Date non précisée"
        items.append({"title": title, "link": link, "source": source_name, "date": date_label})
        if len(items) >= limit:
            break
    return items

def cards(items, empty_text):
    if not items:
        return f'<article class="tile"><h3>Actualisation en attente</h3><p>{escape(empty_text)}</p></article>'
    out = []
    for item in items:
        out.append('<article class="tile">'
                   f'<h3>{escape(item["title"])}</h3>'
                   f'<p>{escape(item["source"])} · {escape(item["date"])}</p>'
                   f'<a href="{escape(item["link"], quote=True)}" target="_blank" rel="noopener noreferrer">Lire la publication ↗</a>'
                   '</article>')
    return "\n".join(out)

def section(section_id, heading, subtitle, content):
    return (f'<section class="panel" id="{section_id}"><div class="section-head"><h2>{heading}</h2>'
            f'<p>{subtitle}</p></div><div class="tiles">{content}</div>'
            f'<p class="source">Actualisé automatiquement le {datetime.now().strftime("%d/%m/%Y à %H:%M")} UTC. Sources externes, ouvre chaque publication pour consulter le contenu.</p></section>')

def replace_section(html, section_id, replacement):
    pattern = rf'<section\b(?=[^>]*\bid="{re.escape(section_id)}")[\s\S]*?</section>'
    updated, count = re.subn(pattern, lambda _: replacement, html, count=1)
    if count != 1:
        raise RuntimeError(f"Section #{section_id} introuvable, aucune modification enregistrée.")
    return updated

def main():
    html = HTML_FILE.read_text(encoding="utf-8")
    now = datetime.now(timezone.utc)

    tracks = google_news('electronic dance music new tracks releases Beatport 2026', 6)
    news = google_news('DJ electronic dance music industry news DJ Mag EDM.com', 6)
    tech = google_news('DJ equipment controller mixer software audio technology news', 6)
    agenda = google_news('electronic music festivals 2027 dates lineup announcement', 6)

    # Monthly artist spotlight rotates through the saved 2026 Top 100 list.
    month_index = (now.year * 12 + now.month) % len(TOP100)
    artist = TOP100[month_index]
    artist_news = google_news(f'"{artist}" DJ producer latest news music', 4)
    artist_cards = cards(artist_news, f"Aucune publication récente trouvée pour {artist}. La sélection sera retentée lors de la prochaine actualisation.")
    artist_section = (f'<section class="panel" id="djmois"><div class="section-head"><h2>DJ DU MOIS</h2>'
                      f'<p>Artiste à l’honneur · {now.strftime("%m/%Y")}</p></div>'
                      f'<div class="tiles"><article class="tile"><h3>{escape(artist)}</h3>'
                      '<p>Artiste sélectionné automatiquement ce mois-ci à partir de la liste DJ Mag Top 100 DJs 2026.</p>'
                      f'<a href="https://news.google.com/search?q={quote(artist + " DJ producer")}" target="_blank" rel="noopener noreferrer">Suivre les actualités de l’artiste ↗</a></article>'
                      f'{artist_cards}</div><p class="source">La mise à l’honneur change chaque mois. Le classement de référence reste celui de 2026 jusqu’à sa mise à jour officielle.</p></section>')

    html = replace_section(html, "tracks", section("tracks", "DJ TRACKS DU MOMENT", "Sorties et tendances électroniques", cards(tracks, "Aucune nouveauté n’a pu être récupérée. Les liens de référence restent disponibles après la prochaine actualisation.")))
    html = replace_section(html, "djmois", artist_section)
    html = replace_section(html, "actualites", section("actualites", "DJ WORLD · ACTUALITÉS", "Informations internationales", cards(news, "Aucune actualité n’a pu être récupérée. Nouvelle tentative automatique demain.")))
    html = replace_section(html, "technologies", section("technologies", "DJ TECHNOLOGIES", "Matériel, logiciels et audio", cards(tech, "Aucune actualité technologique n’a pu être récupérée. Nouvelle tentative automatique demain.")))
    html = replace_section(html, "agenda", section("agenda", "AGENDA ÉLECTRONIQUE", "Festivals et rendez-vous à venir", cards(agenda, "Aucune annonce d’événement n’a pu être récupérée. Nouvelle tentative automatique demain.")))

    HTML_FILE.write_text(html, encoding="utf-8")
    print("DJ WORLD updated successfully")
    print(f"Tracks={len(tracks)}, news={len(news)}, technology={len(tech)}, agenda={len(agenda)}, DJ of month={artist}")

if __name__ == "__main__":
    main()
