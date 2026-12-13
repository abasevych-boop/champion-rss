#!/usr/bin/env python3
"""
Дзеркало RSS-фідів: завантажує фіди з feeds.txt і кладе їх копії в каталог
сайту для GitHub Pages. Якщо фід не завантажився або не є валідним RSS,
бере попередню копію з уже опублікованого сайту, щоб дзеркало не порожніло.

  python3 mirror/mirror_feeds.py --out _site --base https://user.github.io/repo
"""
import argparse
import os
import sys
import time
import urllib.request
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
UA = "sport-news-mirror/1.0 (+https://github.com/abasevych-boop/champion-rss)"


def get(url, tries=3):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA,
                                                       "Accept": "application/rss+xml, application/xml, text/xml"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read()
        except Exception as e:          # noqa: BLE001
            last = e
            time.sleep(5 * (i + 1))
    raise last


def valid_rss(data):
    root = ET.fromstring(data)
    return root.tag in ("rss", "{http://www.w3.org/2005/Atom}feed") and len(list(root.iter("item"))) + len(
        list(root.iter("{http://www.w3.org/2005/Atom}entry"))) > 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--base", required=True, help="адреса опублікованого сайту (для запасних копій)")
    a = ap.parse_args()

    ok = fail = 0
    with open(os.path.join(HERE, "feeds.txt"), encoding="utf-8") as f:
        lines = [l.split("#", 1)[0].strip() for l in f]
    for line in filter(None, lines):
        path, url = line.split(None, 1)
        dest = os.path.join(a.out, path)
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        try:
            data = get(url)
            if not valid_rss(data):
                raise ValueError("не RSS або без новин")
            ok += 1
            print(f"OK    {path} <- {url} ({len(data)} байт)")
        except Exception as e:          # noqa: BLE001
            fail += 1
            print(f"FAIL  {path} <- {url}: {e}", file=sys.stderr)
            try:
                data = get(a.base.rstrip("/") + "/" + path, tries=1)
                print(f"      беру попередню копію з {a.base}")
            except Exception:           # noqa: BLE001
                print("      попередньої копії немає, файл пропущено", file=sys.stderr)
                continue
        with open(dest, "wb") as out:
            out.write(data)
    print(f"Готово: {ok} оновлено, {fail} з помилкою")
    if ok == 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
