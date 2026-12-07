# Meble Taranko — новий сайт mebletaranko.ua

Повний редизайн сайту офіційного представника фабрики Meble Taranko в Україні.
Статичний сайт (HTML/CSS/JS без фреймворків) + один PHP-обробник заявок.

Увесь контент — колекції, модулі з розмірами, кольори, деталі, новини, галерея,
PDF-каталоги, тексти «Про нас» і контакти — перенесено з чинного сайту
mebletaranko.ua. Нових фактів, цифр, відгуків чи кейсів не додавалось.

## Структура

```
index.html              → редирект на /ua/
ua/                     → усі сторінки (згенеровані)
  kollektsii/           → каталог + фільтри: приміщення, бренд, стиль
  collection/{slug}/    → сторінки колекцій (URL збережено з оригіналу)
  module/{slug}/        → редиректи старих URL модулів на колекцію (#moduli)
  catalogs/ gallery/ news/ about/ contacts/ dyakuyemo/ {news-slug}/
assets/css/main.css     → дизайн-система (токени, компоненти)
assets/js/main.js       → інтерактив: мега-меню, пошук, форми, галереї, quick view
assets/media/           → оптимізовані WebP (адаптивні розміри)
assets/fonts/           → self-hosted шрифти (Cormorant Garamond, Onest, Marck Script)
assets/search.json      → індекс пошуку (колекції, модулі, новини, сторінки)
send.php                → обробник заявок (пошта + опційно Telegram)
sitemap.xml, robots.txt, 404.html
_build/                 → генератор сайту (Python)
```

## Збірка

Потрібен Python 3.10+ з `beautifulsoup4`, `lxml`, `Pillow`.

```bash
pip install beautifulsoup4 lxml pillow
python3 _build/scrape.py   # (опційно) оновити дані з чинного сайту → _build/data/site.json
python3 _build/media.py    # завантажити й конвертувати зображення → assets/media/
python3 _build/build.py    # згенерувати всі сторінки
```

Локальний перегляд: `python3 -m http.server 8080` у корені репозиторію → http://127.0.0.1:8080/ua/

## Розгортання

1. Хостинг з PHP (як зараз): скопіювати вміст репозиторію (крім `_build/`) у корінь сайту.
2. **Не видаляти `/wp-content/uploads/`** — PDF-каталоги (~166 МБ) і відео
   посилаються на чинні адреси `https://mebletaranko.ua/wp-content/uploads/...`.
3. Заявки: `send.php` надсилає лист на `mebletaranko.ua@gmail.com` через `mail()`
   (адресу можна змінити змінною оточення `LEAD_EMAIL`).
   Для дублювання в Telegram задайте змінні оточення `TG_BOT_TOKEN` і `TG_CHAT_ID`.
   Якщо `send.php` недоступний (наприклад, GitHub Pages) — форма пропонує
   відправити заявку листом або зателефонувати, тож лід не втрачається.
4. Google Tag Manager (`GTM-5JX5ZZJ`, як на чинному сайті) вмикається лише на
   домені mebletaranko.ua. Події `lead_form_open`, `lead_submit`, `lead_submit_fallback`,
   `module_view` і кліки по телефонах відправляються в `dataLayer`.

## Що не входить

- Російськомовна версія (`/ru/`) не переносилась — сайт зроблено українською.
