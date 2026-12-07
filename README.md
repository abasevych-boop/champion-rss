# champion.com.ua — повнотекстовий RSS

Неофіційний фід із повними текстами новин champion.com.ua, побудований з
офіційного каналу https://champion.com.ua/ukr/rss (очищення тексту, абзаци,
картинки, валідний RSS 2.0, архів до 200 матеріалів).

**Фід:** `https://<користувач>.github.io/<репозиторій>/champion_full.xml`

- оновлюється GitHub Actions кожні ~15 хв (`.github/workflows/update-feed.yml`);
- ручний запуск: вкладка **Actions → Update champion… → Run workflow**;
- локально: `python3 champion_fulltext_rss.py -o feed.xml`.
