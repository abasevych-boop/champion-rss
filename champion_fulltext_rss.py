#!/usr/bin/env python3
"""
Повнотекстовий RSS для champion.com.ua.

Джерело: офіційний фід https://champion.com.ua/ukr/rss (у ньому вже є
повний текст у <content:encoded>, але без HTML-розмітки, зі сміттям від
віджетів/ембедів, блоками «Читайте також», подвійно закодованими
сутностями та датами не у форматі RSS 2.0).

Скрипт:
  * завантажує офіційний фід;
  * чистить текст і розбиває його на абзаци <p>;
  * додає <description> (лід), коректний pubDate (RFC 822), guid, картинку;
  * накопичує архів (офіційний фід віддає лише ~14 останніх новин),
    щоб у вашому фіді було до MAX_ITEMS матеріалів;
  * записує валідний RSS 2.0 у файл.

Лише стандартна бібліотека Python 3.8+.

Використання:
  python3 champion_fulltext_rss.py                  # -> champion_full.xml
  python3 champion_fulltext_rss.py -o feed.xml --max-items 200
Запускайте за cron кожні 10–15 хвилин, а файл віддавайте будь-яким
веб-сервером (або GitHub Pages / Actions).
"""
import argparse
import email.utils
import html
import json
import os
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

SOURCE = "https://champion.com.ua/ukr/rss"
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
      "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36")
NS = {
    "content": "http://purl.org/rss/1.0/modules/content/",
    "media": "http://search.yahoo.com/mrss/",
    "dc": "http://purl.org/dc/elements/1.1/",
}

# Рядки-сміття, після яких/які треба відкинути
STOP_MARKERS = ("Читайте також",)
JUNK_LINE_RE = re.compile(
    r"^(Standings provided by Sofascore"
    r"|.*https?://t\.co/\S+.*—.*\(@\w+\).*"      # залишки вбудованих твітів
    r"|.*\(@\w+\)\s+\w+ \d{1,2}, \d{4}"          # «— Name (@nick) December 7, 2026»
    r"|Переглянути цей допис в Instagram.*"
    r"|A post shared by.*"
    r")$"
)


def fetch(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": UA,
                                               "Accept": "application/rss+xml, application/xml, text/xml"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def clean_text(raw: str) -> list:
    """Повертає список абзаців (чистий текст)."""
    if not raw:
        return []
    # подвійне кодування: &#039; &mdash; &quot; всередині вже декодованого тексту
    t = html.unescape(html.unescape(raw))
    t = t.replace("\r", "").replace("\xa0", " ")
    paras = []
    for line in t.split("\n"):
        line = re.sub(r"[ \t]+", " ", line).strip()
        if not line:
            continue
        if any(line.startswith(m) for m in STOP_MARKERS):
            break                      # «Читайте також» і все, що далі, — сміття
        if JUNK_LINE_RE.match(line):
            continue
        paras.append(line)
    # розклеювання речень, злиплих без пробілу: «господарів.Зустріч»
    fixed = []
    for p in paras:
        p = re.sub(r"([а-яґєіїa-z0-9»\")][.!?])([А-ЯҐЄІЇA-Z«\"])", r"\1 \2", p)
        # злиплі рядки протоколів матчів: «7 грудняСевілья», «(2:1)Голи:»,
        # «РомероТурнірна», «Ла Ліга15-й тур» -> окремі рядки
        p = re.sub(r"([а-яґєії])([А-ЯҐЄІЇ])", r"\1\n\2", p)
        p = re.sub(r"(\))([А-ЯҐЄІЇ])", r"\1\n\2", p)
        p = re.sub(r"([А-ЯҐЄІЇа-яґєії])(\d+(?:-й)? тур)", r"\1\n\2", p)
        fixed.extend(s.strip() for s in p.split("\n") if s.strip())
    return fixed


def paras_to_html(paras: list) -> str:
    return "\n".join(f"<p>{html.escape(p, quote=False)}</p>" for p in paras)


def to_rfc822(s: str) -> str:
    s = (s or "").strip()
    try:
        dt = datetime.fromisoformat(s)
    except ValueError:
        try:
            dt = email.utils.parsedate_to_datetime(s)
        except Exception:
            dt = datetime.now(timezone.utc)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return email.utils.format_datetime(dt)


def sort_key(item: dict) -> float:
    try:
        return email.utils.parsedate_to_datetime(item["pubDate"]).timestamp()
    except Exception:
        return 0.0


def parse_source(xml_bytes: bytes) -> list:
    root = ET.fromstring(xml_bytes)
    items = []
    for it in root.iter("item"):
        link = (it.findtext("link") or "").strip()
        if not link:
            continue
        paras = clean_text(it.findtext("content:encoded", default="", namespaces=NS))
        media = it.find("media:content", NS)
        img = media.get("url") if media is not None else None
        lead = paras[0] if paras else ""
        items.append({
            "title": html.unescape((it.findtext("title") or "").strip()),
            "link": link,
            "category": (it.findtext("category") or "").strip(),
            "pubDate": to_rfc822(it.findtext("pubDate")),
            "description": lead[:500],
            "content": paras_to_html(paras),
            "image": img,
        })
    return items


def build_rss(items: list, self_url: str = "") -> bytes:
    ET.register_namespace("content", NS["content"])
    ET.register_namespace("media", NS["media"])
    ET.register_namespace("atom", "http://www.w3.org/2005/Atom")
    rss = ET.Element("rss", {"version": "2.0"})
    ch = ET.SubElement(rss, "channel")
    ET.SubElement(ch, "title").text = "Champion.com.ua — повні тексти"
    ET.SubElement(ch, "link").text = "https://champion.com.ua/ukr/"
    ET.SubElement(ch, "description").text = "Повнотекстові новини спорту з champion.com.ua"
    ET.SubElement(ch, "language").text = "uk"
    # дата найновішої новини: файл змінюється лише коли є нові матеріали
    ET.SubElement(ch, "lastBuildDate").text = (
        items[0]["pubDate"] if items else email.utils.format_datetime(datetime.now(timezone.utc)))
    if self_url:
        ET.SubElement(ch, "{http://www.w3.org/2005/Atom}link",
                      {"href": self_url, "rel": "self", "type": "application/rss+xml"})
    img = ET.SubElement(ch, "image")
    ET.SubElement(img, "url").text = "https://champion.com.ua/champion/img/logo-big.png"
    ET.SubElement(img, "title").text = "Champion.com.ua — повні тексти"
    ET.SubElement(img, "link").text = "https://champion.com.ua/ukr/"
    for d in items:
        it = ET.SubElement(ch, "item")
        ET.SubElement(it, "title").text = d["title"]
        ET.SubElement(it, "link").text = d["link"]
        ET.SubElement(it, "guid", {"isPermaLink": "true"}).text = d["link"]
        if d.get("category"):
            ET.SubElement(it, "category").text = d["category"]
        ET.SubElement(it, "pubDate").text = d["pubDate"]
        ET.SubElement(it, "description").text = d["description"]
        body = d["content"]
        if d.get("image"):
            body = f'<p><img src="{html.escape(d["image"])}" alt=""/></p>\n' + body
            ET.SubElement(it, "enclosure", {"url": d["image"], "type": "image/jpeg", "length": "0"})
            ET.SubElement(it, "{%s}content" % NS["media"],
                          {"url": d["image"], "medium": "image", "type": "image/jpeg"})
        ET.SubElement(it, "{%s}encoded" % NS["content"]).text = body
    ET.indent(rss) if hasattr(ET, "indent") else None
    return b'<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(rss, encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("-o", "--output", default="champion_full.xml")
    ap.add_argument("--state", default=None, help="JSON-архів (за замовчуванням <output>.json)")
    ap.add_argument("--max-items", type=int, default=100)
    ap.add_argument("--self-url", default="", help="публічна URL цього фіду (для atom:link)")
    a = ap.parse_args()
    state_path = a.state or os.path.splitext(a.output)[0] + ".json"

    archive = {}
    if os.path.exists(state_path):
        with open(state_path, encoding="utf-8") as f:
            archive = {d["link"]: d for d in json.load(f)}

    try:
        fresh = parse_source(fetch(SOURCE))
    except Exception as e:
        print(f"Помилка завантаження {SOURCE}: {e}", file=sys.stderr)
        if not archive:
            sys.exit(1)
        fresh = []
    for d in fresh:
        archive[d["link"]] = d          # свіжа версія перезаписує стару (виправлення редакції)

    items = sorted(archive.values(), key=sort_key, reverse=True)[: a.max_items]

    tmp = a.output + ".tmp"
    with open(tmp, "wb") as f:
        f.write(build_rss(items, a.self_url))
    os.replace(tmp, a.output)
    with open(state_path, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=1)
    print(f"OK: {len(fresh)} нових/оновлених, {len(items)} у фіді -> {a.output}")


if __name__ == "__main__":
    main()
