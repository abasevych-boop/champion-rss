# champion.com.ua — повнотекстовий RSS

Неофіційний фід із повними текстами новин champion.com.ua, побудований з
офіційного каналу https://champion.com.ua/ukr/rss (очищення тексту, абзаци,
картинки, валідний RSS 2.0, архів до 200 матеріалів).

**Фід:** `https://<користувач>.github.io/<репозиторій>/champion_full.xml`

- оновлюється GitHub Actions кожні ~15 хв (`.github/workflows/update-feed.yml`);
- ручний запуск: вкладка **Actions → Update champion… → Run workflow**;
- локально: `python3 champion_fulltext_rss.py -o feed.xml`.

## Дзеркало фідів Yahoo Sports

Yahoo обмежує запити (HTTP 429) з IP деяких хостингів. Workflow
`.github/workflows/mirror.yml` кожні ~15 хв забирає фіди зі списку
`mirror/feeds.txt` і публікує їхні копії на GitHub Pages:

- `https://abasevych-boop.github.io/champion-rss/yahoo/all.xml` — усі новини
- `.../yahoo/nfl.xml`, `nba.xml`, `mlb.xml`, `nhl.xml`, `soccer.xml`, `tennis.xml`, `boxing.xml`

Щоб додати фід, допишіть рядок у `mirror/feeds.txt`. Копії не комітяться в
репозиторій, а публікуються як артефакт Pages, тож історія не роздувається.
