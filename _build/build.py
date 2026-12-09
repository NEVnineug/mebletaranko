"""Static site generator for the redesigned mebletaranko.ua.
Run: python3 _build/build.py   (after _build/media.py)
Writes HTML into the repository root (ua/…, 404.html, sitemap.xml, …).
"""
import datetime
import json
import os
import re
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import content as C  # noqa: E402
from content import esc, plain, clip, COMPANY, COLLECTIONS, ROOMS, BRANDS, STYLES, U  # noqa: E402
from icons import sprite, icon  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SITE_URL = 'https://mebletaranko.ua/'
MEDIA = json.load(open(os.path.join(HERE, 'data', 'media.json')))
VERSION = datetime.datetime.now().strftime('%Y%m%d%H%M')
GTM_ID = 'GTM-5JX5ZZJ'  # the container used by the original site

PREFIX = ''
SITEMAP = []


def r(path=''):
    """Relative URL from the current page to a root-relative path."""
    return PREFIX + path


def write(path, html, sitemap=True, priority='0.6'):
    """path like 'ua/about/' or '404.html'."""
    full = os.path.join(ROOT, path, 'index.html') if path.endswith('/') or path == '' else os.path.join(ROOT, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, 'w', encoding='utf-8') as f:
        f.write(html)
    if sitemap:
        SITEMAP.append((path, priority))


def set_page(path):
    global PREFIX
    depth = len([p for p in path.split('/') if p]) if path.endswith('/') else len(path.split('/')) - 1
    PREFIX = '../' * depth


# ---------------------------------------------------------------- images
def norm(u):
    return (u or '').replace('http://', 'https://')


def img(url, alt='', sizes='100vw', cls='', eager=False, prefer=None):
    info = MEDIA.get(norm(url))
    alt = esc(alt)
    c = f' class="{cls}"' if cls else ''
    if not info:
        if not url:
            return ''
        return f'<img src="{esc(url)}" alt="{alt}"{c} loading="lazy" decoding="async">'
    vs = sorted(((int(w), p) for w, p in info['v'].items()))
    W, H = info['w'], info['h']
    big_w = vs[-1][0]
    srcset = ', '.join(f'{r(p)} {w}w' for w, p in vs)
    src = r(vs[0][1] if prefer == 'small' else (vs[-1][1] if len(vs) == 1 else vs[min(1, len(vs) - 1)][1]))
    h = round(H * big_w / W)
    load = ' fetchpriority="high"' if eager else ' loading="lazy"'
    return (f'<img src="{src}" srcset="{srcset}" sizes="{sizes}" width="{big_w}" height="{h}" alt="{alt}"{c}'
            f'{load} decoding="async">')


def img_url(url, want=1280):
    info = MEDIA.get(norm(url))
    if not info:
        return url
    vs = sorted(((int(w), p) for w, p in info['v'].items()))
    best = vs[-1]
    for w, p in vs:
        if w >= want:
            best = (w, p)
            break
    return best[1]


def abs_img(url):
    p = img_url(url, 1280)
    return SITE_URL + p if p and not p.startswith('http') else p


# ---------------------------------------------------------------- shared data
def phone_link(i=0, cls=''):
    tel, label = COMPANY['phones'][i]
    return f'<a href="tel:{tel}"{f" class={chr(34)}{cls}{chr(34)}" if cls else ""} data-track="phone">{label}</a>'


ROOM_COUNTS = {rm[0]: sum(1 for c in COLLECTIONS.values() if rm[0] in c.rooms) for rm in ROOMS}
BRAND_COUNTS = {b[0]: sum(1 for c in COLLECTIONS.values() if c.brand == b[0] and not c.family) for b in BRANDS}
STYLE_COUNTS = {s[0]: sum(1 for c in COLLECTIONS.values() if c.style == s[0] and not c.family) for s in STYLES}
FAMILY_COUNT = sum(1 for c in COLLECTIONS.values() if not c.family)


def plural(n, one, few, many):
    n = abs(n)
    if n % 10 == 1 and n % 100 != 11:
        return one
    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
        return few
    return many


def n_col(n):
    return f'{n} {plural(n, "колекція", "колекції", "колекцій")}'


def cover(c, i=0):
    if c.images:
        return c.images[min(i, len(c.images) - 1)]
    if c.modules and c.modules[0].get('img'):
        return c.modules[0]['img']
    return None


# ---------------------------------------------------------------- layout
NAV = [
    ('catalog', 'Каталог', U['catalog']),
    ('catalogs', 'PDF-каталоги', U['catalogs']),
    ('gallery', 'Галерея', U['gallery']),
    ('about', 'Про нас', U['about']),
    ('news', 'Новини', U['news']),
    ('contacts', 'Контакти', U['contacts']),
]


def mega_menu():
    rooms = ''.join(
        f'<li><a href="{r(C.u_facet(s))}">{esc(lbl)} <small>{ROOM_COUNTS[s]}</small></a></li>' for s, lbl, _, _ in ROOMS)
    brands = ''.join(
        f'<li><a href="{r(C.u_facet(s))}">{lbl} <small>{BRAND_COUNTS[s]}</small></a></li>' for s, lbl, _ in BRANDS)
    styles = ''.join(
        f'<li><a href="{r(C.u_facet(s))}">{lbl} <small>{STYLE_COUNTS[s]}</small></a></li>' for s, lbl, _ in STYLES)
    promo_img = img(cover(COLLECTIONS['wersal-gostinaya']), '', '320px', prefer='small')
    return f'''<div class="mega" id="mega-catalog" role="region" aria-label="Каталог">
  <div class="mega__grid">
    <div class="mega__col"><p class="mega__title">За приміщенням</p><ul class="mega__list">{rooms}</ul></div>
    <div class="mega__col"><p class="mega__title">Бренди</p><ul class="mega__list">{brands}</ul>
      <p class="mega__title" style="margin-top:26px">Стиль Taranko</p><ul class="mega__list">{styles}</ul></div>
    <div class="mega__col"><p class="mega__title">Популярне</p><ul class="mega__list">
      <li><a href="{r(C.u_collection('wersal'))}">Wersal</a></li>
      <li><a href="{r(C.u_collection('verona'))}">Verona</a></li>
      <li><a href="{r(C.u_collection('zefir'))}">Zefir</a></li>
      <li><a href="{r(C.u_collection('lagos'))}">Lagos</a></li>
      <li><a href="{r(C.u_collection('milano'))}">Milano</a></li>
      <li><a href="{r(C.u_collection('florencja'))}">Florencja</a></li>
    </ul></div>
    <div class="mega__promo">{promo_img}<div class="mega__promo-in">
      <p class="h4">Не знаєте, що обрати?</p>
      <p>Залиште заявку — консультант допоможе з колекцією, модулями та кольором.</p>
      <button class="btn btn--light btn--sm" type="button" data-lead="Консультація з вибору (меню каталогу)">Отримати консультацію</button>
    </div></div>
  </div>
  <div class="mega__foot"><a class="link-arrow" href="{r(U['catalog'])}">Усі колекції ({FAMILY_COUNT}) {icon('arrow')}</a>
    <a class="link-arrow" href="{r(U['catalogs'])}">Завантажити PDF-каталоги {icon('download')}</a></div>
</div>'''


def header(active):
    items = []
    for key, label, url in NAV:
        cur = ' is-active' if key == active else ''
        aria = ' aria-current="page"' if key == active else ''
        if key == 'catalog':
            items.append(f'''<li class="nav__item" data-mega>
  <a class="nav__link{cur}" href="{r(url)}"{aria} aria-expanded="false" aria-controls="mega-catalog">{label} {icon('chevron')}</a>
  {mega_menu()}
</li>''')
        else:
            items.append(f'<li class="nav__item"><a class="nav__link{cur}" href="{r(url)}"{aria}>{label}</a></li>')
    return f'''<a class="skip-link" href="#main">Перейти до змісту</a>
<div class="topbar"><div class="container topbar__in">
  <p class="topbar__claim"><span class="topbar__dot" aria-hidden="true"></span><span><b>Офіційний представник фабрики Meble Taranko</b><span class="long"> в Україні</span></span></p>
  <div class="topbar__meta">
    <a href="{r(U['contacts'])}">Салон: Луцьк, ТЦ «Глобус», 3 поверх</a><span class="sep" aria-hidden="true"></span>
    <a class="t-mail" href="mailto:{COMPANY['email']}">{COMPANY['email']}</a><span class="sep" aria-hidden="true"></span>
    {phone_link(1)}
  </div>
</div></div>
<header class="header" id="header">
  <div class="container header__in">
    <a class="logo" href="{r(U['home'])}" aria-label="Meble Taranko — на головну">
      <img src="{r('assets/img/logo.svg')}" width="400" height="195" alt="Meble Taranko">
      <span class="logo__txt"><span class="script">Марка поколінь</span><small>Офіційний представник</small></span>
    </a>
    <nav class="nav" aria-label="Головне меню"><ul class="nav" style="margin:0">{''.join(items)}</ul></nav>
    <div class="header__actions">
      <div class="header__phone">{phone_link(0)}<span>Дзвінок або онлайн-консультація</span></div>
      <button class="icon-btn" type="button" data-search aria-label="Пошук по колекціях">{icon('search')}</button>
      <a class="icon-btn icon-btn--call" href="tel:{COMPANY['phones'][0][0]}" aria-label="Зателефонувати" data-track="phone">{icon('phone')}</a>
      <button class="btn btn--sm header__cta" type="button" data-lead="Заявка з шапки сайту">Залишити заявку</button>
      <button class="icon-btn burger" type="button" aria-label="Відкрити меню" aria-expanded="false" aria-controls="drawer" data-drawer-open>{icon('menu')}</button>
    </div>
  </div>
</header>'''


def drawer():
    rooms = ''.join(f'<a href="{r(C.u_facet(s))}">{esc(lbl)} <small>{ROOM_COUNTS[s]}</small></a>' for s, lbl, _, _ in ROOMS)
    brands = ''.join(f'<a href="{r(C.u_facet(s))}">{lbl} <small>{BRAND_COUNTS[s]}</small></a>' for s, lbl, _ in BRANDS)
    styles = ''.join(f'<a href="{r(C.u_facet(s))}">{lbl} <small>{STYLE_COUNTS[s]}</small></a>' for s, lbl, _ in STYLES)
    rest = ''.join(f'<li><a href="{r(url)}">{label} {icon("arrow")}</a></li>' for key, label, url in NAV if key != 'catalog')
    return f'''<div class="drawer" id="drawer" aria-hidden="true">
  <div class="drawer__overlay" data-drawer-close></div>
  <div class="drawer__panel" role="dialog" aria-modal="true" aria-label="Меню">
    <div class="drawer__head"><img src="{r('assets/img/logo.svg')}" width="400" height="195" alt="Meble Taranko">
      <button class="icon-btn" type="button" data-drawer-close aria-label="Закрити меню">{icon('close')}</button></div>
    <div class="drawer__body">
      <ul class="drawer__nav">
        <li><details open><summary>Каталог {icon('plus')}</summary><div class="drawer__sub">
          <a href="{r(U['catalog'])}"><b>Усі колекції</b> <small>{FAMILY_COUNT}</small></a>
          <p>За приміщенням</p>{rooms}<p>Бренди</p>{brands}<p>Стиль Taranko</p>{styles}</div></details></li>
        {rest}
      </ul>
    </div>
    <div class="drawer__foot">
      <div class="drawer__phones">{phone_link(0)}{phone_link(1)}</div>
      <button class="btn btn--block" type="button" data-lead="Заявка з мобільного меню">Залишити заявку</button>
    </div>
  </div>
</div>'''


def footer():
    rooms = ''.join(f'<li><a href="{r(C.u_facet(s))}">{esc(lbl)}</a></li>' for s, lbl, _, _ in ROOMS)
    brands = ''.join(f'<li><a href="{r(C.u_facet(s))}">{lbl}</a></li>' for s, lbl, _ in BRANDS)
    socials = ''.join(
        f'<a href="{u}" target="_blank" rel="noopener" aria-label="{lbl}">{icon(k)}</a>' for k, u, lbl in COMPANY['socials'])
    year = datetime.date.today().year
    return f'''<footer class="footer">
  <div class="container footer__top">
    <div class="footer__brand">
      <a class="footer__logo" href="{r(U['home'])}" aria-label="На головну"><img src="{r('assets/img/logo.svg')}" width="400" height="195" alt="Meble Taranko" loading="lazy"></a>
      <p class="script">Марка поколінь</p>
      <p>Офіційний представник фабрики «Meble Taranko» в Україні. Польські меблі для вітальні, спальні, їдальні, кабінету та готелів.</p>
      <div class="socials">{socials}</div>
    </div>
    <div><h3>Приміщення</h3><ul class="footer__links">{rooms}</ul></div>
    <div><h3>Компанія</h3><ul class="footer__links">
      <li><a href="{r(U['catalog'])}">Усі колекції</a></li>{brands}
      <li><a href="{r(U['catalogs'])}">PDF-каталоги</a></li>
      <li><a href="{r(U['gallery'])}">Галерея</a></li>
      <li><a href="{r(U['about'])}">Про нас</a></li>
      <li><a href="{r(U['news'])}">Новини</a></li>
      <li><a href="{r(U['contacts'])}">Контакти</a></li></ul></div>
    <div class="footer__contact"><h3>Контакти</h3>
      {phone_link(0, 'ph')}{phone_link(1, 'ph')}
      <a href="mailto:{COMPANY['email']}">{COMPANY['email']}</a>
      <p>Салон: м. Луцьк, вул. Єршова, 11,<br>ТЦ «Глобус», 3 поверх</p>
      <p>Офіс: м. Луцьк, вул. Євгена Сверстюка, 1, оф. 316</p>
      <button class="btn btn--teal btn--sm" type="button" data-lead="Заявка з футера" style="justify-self:start;margin-top:6px">Замовити дзвінок</button>
    </div>
  </div>
  <div class="container footer__bottom">
    <p>© {year} MEBLE TARANKO® Усі права захищені.</p>
    <p class="rating"><span class="rating__stars" aria-hidden="true">★★★★★</span> Рейтинг {COMPANY['rating']['value'].replace('.', ',')} з 5 на основі {COMPANY['rating']['count']} оцінок</p>
  </div>
</footer>'''


def lead_form(context='', title='Отримати консультацію', sub='Залиште номер — ми зателефонуємо, відповімо на запитання та розповімо про ціни.', idp='lf', show_msg=True, btn='Надіслати заявку'):
    msg = f'''<div class="field"><label for="{idp}-msg">Коментар <span class="muted">(необов’язково)</span></label>
      <textarea class="textarea" id="{idp}-msg" name="message" rows="3" placeholder="Що вас цікавить: колекція, модулі, колір…"></textarea></div>''' if show_msg else ''
    return f'''<div class="form-card" data-form-wrap>
  <h2 class="form-card__title">{title}</h2>
  <p class="form-card__sub">{sub}</p>
  <form class="form" data-lead-form novalidate>
    <div class="form__context" data-context hidden></div>
    <input type="hidden" name="context" value="{esc(context)}">
    <div class="form__row">
      <div class="field"><label for="{idp}-name">Ваше ім’я</label>
        <input class="input" id="{idp}-name" name="name" type="text" autocomplete="name" placeholder="Ім’я" maxlength="80"></div>
      <div class="field"><label for="{idp}-phone">Телефон <span class="req">*</span></label>
        <input class="input" id="{idp}-phone" name="phone" type="tel" inputmode="tel" autocomplete="tel" placeholder="+38 (0__) ___-__-__" required>
        <span class="field__err">Вкажіть номер телефону повністю</span></div>
    </div>
    {msg}
    <div class="hp" aria-hidden="true"><label>Не заповнюйте<input type="text" name="website" tabindex="-1" autocomplete="off"></label></div>
    <div class="form-status" role="alert" data-status></div>
    <button class="btn btn--lg btn--block" type="submit">{btn} {icon('arrow')}</button>
    <p class="form__legal">Натискаючи кнопку, ви погоджуєтеся на обробку контактних даних для зв’язку з вами.</p>
    <p class="form__alt">Або телефонуйте: {phone_link(0)}</p>
  </form>
  <div class="form-success" role="status">
    <div class="form-success__ic">{icon('check')}</div>
    <h3>Дякуємо, заявку отримано!</h3>
    <p>Ми зв’яжемося з вами найближчим часом. Якщо питання термінове — телефонуйте {phone_link(0)}.</p>
  </div>
</div>'''


def modals():
    return f'''<dialog class="modal" id="lead-modal" aria-labelledby="lead-modal-title">
  <div class="modal__box">
    <button class="modal__close" type="button" data-close aria-label="Закрити">{icon('close')}</button>
    {lead_form(idp='lm', title='<span id="lead-modal-title">Отримати консультацію</span>')}
  </div>
</dialog>
<dialog class="modal" id="search-modal" aria-label="Пошук">
  <div class="modal__box search-box">
    <button class="modal__close" type="button" data-close aria-label="Закрити">{icon('close')}</button>
    <div class="search-box__field">{icon('search')}<input type="search" placeholder="Назва колекції або модуля: Wersal, вітрина, стілець…" aria-label="Пошук" autocomplete="off" data-search-input></div>
    <div class="search-res" data-search-results><p>Почніть вводити назву колекції, модуля або статті.</p></div>
    <div class="search-hint"><span>↑↓ — вибір</span><span>Enter — відкрити</span><span>Esc — закрити</span></div>
  </div>
</dialog>
<dialog class="modal" id="qv-modal" aria-label="Модуль">
  <div class="modal__box modal__box--wide">
    <button class="modal__close" type="button" data-close aria-label="Закрити">{icon('close')}</button>
    <div class="qv" data-qv></div>
  </div>
</dialog>
<div class="lb" id="lightbox" role="dialog" aria-modal="true" aria-label="Перегляд фото" hidden>
  <div class="lb__top"><span data-lb-count></span><button class="lb__btn" type="button" data-lb-close aria-label="Закрити">{icon('close')}</button></div>
  <div class="lb__stage" data-lb-stage></div>
  <button class="lb__btn lb__prev" type="button" data-lb-prev aria-label="Попереднє фото">{icon('arrow-left')}</button>
  <button class="lb__btn lb__next" type="button" data-lb-next aria-label="Наступне фото">{icon('arrow')}</button>
  <div class="lb__bottom"><button class="btn btn--teal btn--sm" type="button" data-lb-lead>Дізнатися ціну</button></div>
</div>
<div class="mbar" data-mbar>
  <a class="btn btn--ghost" href="tel:{COMPANY['phones'][0][0]}" data-track="phone">{icon('phone')} Дзвінок</a>
  <button class="btn" type="button" data-lead="Заявка з мобільної панелі">Залишити заявку</button>
</div>'''


def org_schema():
    s = COMPANY['salon']
    data = {
        '@context': 'https://schema.org', '@type': 'FurnitureStore', 'name': 'Meble Taranko — офіційний представник в Україні',
        'url': SITE_URL + 'ua/', 'logo': SITE_URL + 'assets/img/logo.svg', 'image': SITE_URL + img_url(C.DATA['slides'][0], 1600),
        'telephone': [p[0] for p in COMPANY['phones']], 'email': COMPANY['email'],
        'address': {'@type': 'PostalAddress', 'streetAddress': 'вул. Єршова, 11, ТЦ «Глобус», 3 поверх',
                    'addressLocality': 'Луцьк', 'postalCode': s['postal'], 'addressCountry': 'UA'},
        'sameAs': [u for _, u, _ in COMPANY['socials']],
        'aggregateRating': {'@type': 'AggregateRating', 'ratingValue': COMPANY['rating']['value'], 'bestRating': '5',
                            'ratingCount': str(COMPANY['rating']['count'])},
        'brand': [{'@type': 'Brand', 'name': b[1]} for b in BRANDS],
    }
    return json.dumps(data, ensure_ascii=False)


def crumbs_schema(items):
    data = {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': i + 1, 'name': n, 'item': SITE_URL + p} for i, (n, p) in enumerate(items)]}
    return json.dumps(data, ensure_ascii=False)


def crumbs(items):
    """items: [(label, path or None)] — first is home."""
    lis = []
    for i, (lbl, p) in enumerate(items):
        if i == len(items) - 1:
            lis.append(f'<li><span aria-current="page">{esc(lbl)}</span></li>')
        else:
            lis.append(f'<li><a href="{r(p)}">{esc(lbl)}</a></li>')
    sch = crumbs_schema([(lbl, p or '') for lbl, p in items if p is not None] + ([(items[-1][0], CUR_PATH)] if items[-1][1] is None else []))
    return f'<nav aria-label="Навігаційний ланцюжок"><ol class="crumbs">{"".join(lis)}</ol></nav><script type="application/ld+json">{sch}</script>'


CUR_PATH = ''


def page(path, title, desc, body, active='', og_image=None, extra_head='', schema='', priority='0.6', sitemap=True,
         body_cls=''):
    global CUR_PATH
    CUR_PATH = path
    set_page(path)
    canonical = SITE_URL + path
    ogi = abs_img(og_image) if og_image else SITE_URL + img_url(C.DATA['slides'][0], 1600)
    body_html = body() if callable(body) else body
    html = f'''<!DOCTYPE html>
<html lang="uk">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{canonical}">
<meta name="theme-color" content="#034493">
<meta property="og:type" content="website">
<meta property="og:locale" content="uk_UA">
<meta property="og:site_name" content="Meble Taranko — офіційний представник в Україні">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{ogi}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="{r('assets/img/favicon.svg')}" type="image/svg+xml">
<link rel="icon" href="{r('favicon.ico')}" sizes="any">
<link rel="apple-touch-icon" href="{r('assets/img/apple-touch-icon.png')}">
<link rel="preload" href="{r('assets/fonts/onest-cyrillic-400-normal.woff2')}" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="{r('assets/fonts/cormorant-garamond-cyrillic-600-normal.woff2')}" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{r('assets/css/main.css')}?v={VERSION}">
<script>document.documentElement.classList.add('js')</script>
{extra_head}
<script type="application/ld+json">{org_schema()}</script>
{f'<script type="application/ld+json">{schema}</script>' if schema else ''}
</head>
<body class="{body_cls}" data-root="{PREFIX}" data-endpoint="{r('send.php')}" data-gtm="{GTM_ID}" data-ver="{VERSION}">
{sprite()}
{header(active)}
<main id="main">
{body_html}
</main>
{footer()}
{drawer()}
{modals()}
<script src="{r('assets/js/main.js')}?v={VERSION}" defer></script>
</body>
</html>'''
    html = re.sub(r'\n\s*\n', '\n', html)
    write(path, html, sitemap=sitemap, priority=priority)


# ---------------------------------------------------------------- components
def ccard(c, sizes='(max-width:560px) 100vw, (max-width:1024px) 50vw, 33vw', show_cta=True, extra_attrs=''):
    tag = {'mebin': '<span class="ccard__tag ccard__tag--mebin">Mebin</span>',
           'befame': '<span class="ccard__tag ccard__tag--befame">Befame</span>'}.get(c.brand, '')
    if c.brand == 'taranko' and c.style:
        tag = f'<span class="ccard__tag">{"Класика" if c.style == "klasyka" else "Сучасна"}</span>'
    i1 = img(cover(c, 0), f'Колекція {c.title}', sizes, prefer='small')
    i2 = img(cover(c, 1), '', sizes, prefer='small') if len(c.images) > 1 else ''
    rooms = c.all_rooms if not c.family else c.rooms
    meta_parts = [', '.join(C.ROOM_LABEL[x] for x in rooms[:3])] if rooms else []
    if c.modules:
        meta_parts.append(f'{len(c.modules)} {plural(len(c.modules), "модуль", "модулі", "модулів")}')
    meta = ' · '.join(p for p in meta_parts if p) or f'{C.BRAND_LABEL[c.brand]}'
    cta = f'<button class="btn btn--light btn--sm ccard__cta" type="button" data-lead="Колекція {esc(c.title)}" data-lead-img="{r(img_url(cover(c), 640))}">Дізнатися ціну</button>' if show_cta else ''
    return f'''<article class="ccard"{extra_attrs}>
  <div class="ccard__media">{i1}{i2}{tag}{cta}</div>
  <div class="ccard__body"><div><h3 class="ccard__title"><a href="{r(C.u_collection(c.slug))}">{esc(c.title)}</a></h3>
    <p class="ccard__meta">{esc(meta)}</p></div><span class="ccard__arrow" aria-hidden="true">{icon('arrow')}</span></div>
</article>'''


def cta_band(title='Не знайшли потрібне або маєте запитання?', text='Залиште заявку — консультант зв’яжеться з вами, допоможе обрати колекцію, модулі та колір і повідомить ціну.', ctx='CTA-блок'):
    return f'''<section class="section section--tight"><div class="container"><div class="cta-band reveal"><div class="cta-band__in">
  <div><h2>{title}</h2><p>{text}</p></div>
  <div class="cta-band__btns"><button class="btn btn--light btn--lg" type="button" data-lead="{esc(ctx)}">Отримати консультацію {icon('arrow')}</button>
    <a class="btn btn--outline-light btn--lg" href="tel:{COMPANY['phones'][0][0]}" data-track="phone">{icon('phone')} {COMPANY['phones'][0][1]}</a></div>
</div></div></div></section>'''


def ncard(n, sizes='(max-width:620px) 100vw, (max-width:960px) 50vw, 33vw'):
    im = img(n['imgs'][0], n['title'], sizes, prefer='small') if n['imgs'] else ''
    ex = clip(plain(C.clean_html(n['html'], drop_h1=True)), 170)
    return f'''<article class="ncard reveal">
  <div class="ncard__media">{im}</div>
  <p class="ncard__date"><time datetime="{iso(n['date'])}">{n['date']}</time></p>
  <h3 class="ncard__title"><a href="{r('ua/' + n['slug'] + '/')}">{esc(n['title'])}</a></h3>
  <p class="ncard__ex">{esc(ex)}</p>
</article>'''


def iso(d):
    try:
        dd, mm, yy = d.split('.')
        return f'{yy}-{mm}-{dd}'
    except Exception:
        return ''


def chip_link(label, path, count=None, active=False):
    cnt = f' <small>{count}</small>' if count is not None else ''
    cur = ' is-active' if active else ''
    aria = ' aria-current="page"' if active else ''
    return f'<a class="chip{cur}" href="{r(path)}"{aria}>{esc(label)}{cnt}</a>'


# ---------------------------------------------------------------- HOME
def build_home():
    set_page(U['home'])
    slides = C.DATA['slides']
    slide_meta = {
        'Nicea-jadalnia': ('nicea-stolovaya', 'Nicea · їдальня'),
        'MONACO': ('3118-2', 'Monaco · кабінет'),
        'zoom': ('zoom-stolovaya', 'Zoom · їдальня'),
        'FLORENCJA': ('florencja', 'Florencja'),
        'klasyczne': ('wersal', 'Класичні колекції'),
        'Via_salon': (None, ''),
    }
    sl_html, dots = [], []
    for i, u in enumerate(slides):
        meta = next((v for k, v in slide_meta.items() if k in u), (None, ''))
        link = f' data-link="{r(C.u_collection(meta[0]))}" data-label="{esc(meta[1])}"' if meta[0] else ' data-label=""'
        sl_html.append(f'<div class="hero__slide{" is-active" if i == 0 else ""}"{link}>{img(u, "Інтер’єр з меблями Taranko" + (" — " + meta[1] if meta[1] else ""), "100vw", eager=(i == 0))}</div>')
        dots.append(f'<button type="button" aria-label="Слайд {i + 1}"{" aria-current=" + chr(34) + "true" + chr(34) if i == 0 else ""}></button>')

    room_imgs = {
        'vitalnya': ('verona-gostinaya', 'room--a'), 'spalnya': ('florencja-spalnya', 'room--b'),
        'idalnya': ('nicea-stolovaya', 'room--c'), 'kabinet': ('barcelona', 'room--d'),
        'myaki-mebli': ('anton', 'room--e'), 'stoly-i-stiltsi': ('stoly', 'room--f'),
        'garderob': ('verona-garderob', 'room--g'), 'hoteli': ('wersal-dlya-gostinits', 'room--h'),
    }
    rooms_html = []
    for i, (s, lbl, _, _) in enumerate(ROOMS):
        cs, cls = room_imgs[s]
        sizes = '(max-width:560px) 100vw, 50vw' if cls in ('room--a', 'room--d') else '(max-width:560px) 50vw, 25vw'
        rooms_html.append(f'''<a class="room {cls} reveal" style="--d:{i * 0.05:.2f}s" href="{r(C.u_facet(s))}">
  {img(cover(COLLECTIONS[cs]), '', sizes, prefer='small' if cls not in ('room--a', 'room--d') else None)}
  <span class="room__body"><span><span class="room__name">{esc(lbl)}</span><span class="room__count">{n_col(ROOM_COUNTS[s])}</span></span><span class="room__go">{icon('arrow')}</span></span>
</a>''')

    rec = [COLLECTIONS[x['slug']] for x in C.DATA['recommended'] if x['slug'] in COLLECTIONS]
    rec_html = ''.join(ccard(c, '(max-width:560px) 85vw, 400px') for c in rec)

    classic = [c for c in COLLECTIONS.values() if c.style == 'klasyka' and not c.family]
    modern = [c for c in COLLECTIONS.values() if c.style == 'suchasni' and not c.family]

    def split_half(slug_style, title, num, text, cols, img_c):
        links = ''.join(f'<a href="{r(C.u_collection(c.slug))}">{esc(c.title)}</a>' for c in cols[:8])
        return f'''<div class="split__half">{img(cover(COLLECTIONS[img_c]), '', '(max-width:860px) 100vw, 50vw')}
  <div class="split__body reveal"><span class="split__num">{num}</span><h3 class="split__title">{title}</h3><p>{text}</p>
  <div class="split__list">{links}</div>
  <a class="link-arrow" href="{r(C.u_facet(slug_style))}" style="margin-top:10px;justify-self:start">{n_col(len(cols))} {icon('arrow')}</a></div></div>'''

    brands_img = {'taranko': 'wersal-gostinaya', 'mebin': 'corino', 'befame': 'anton'}
    brands_html = ''.join(f'''<article class="brand reveal" style="--d:{i * 0.08:.2f}s">
  <div class="brand__media">{img(cover(COLLECTIONS[brands_img[s]]), '', '(max-width:960px) 100vw, 33vw', prefer='small')}</div>
  <div class="brand__body"><h3 class="brand__name"><a class="stretched" href="{r(C.u_facet(s))}">{lbl}</a><small>{n_col(BRAND_COUNTS[s])}</small></h3>
    <p>{esc(txt)}</p><span class="link-arrow brand__link">Дивитися колекції {icon('arrow')}</span></div>
</article>''' for i, (s, lbl, txt) in enumerate(BRANDS))

    pdfs = ''.join(pdf_card(cat) for cat in C.CATALOGS[:4])
    news = ''.join(ncard(n) for n in C.NEWS[:3])

    seo_html = '''<h2 class="h3">Меблі Таранко</h2>
<p>Спеціально для тих, хто прагне створити унікальний натуральний інтер’єр, існують витончені, якісні і неймовірно довговічні меблі Таранко. Продукція ТМ TARANKO виготовляється згідно сучасних технологій і вже давно радує своєю практичністю покупців по всьому світу. Польські меблі ТМ TARANKO в Україні представлені на нашому сайті; щоб купити меблі Таранко в Україні, просто зв’яжіться з нами. Ми — офіційні представники цієї торгової марки, у нас завжди найновіші колекції і кращі ціни.</p>
<p>Яким би не було призначення приміщення (вітальня чи спальня), його оформлення визначає те, як ми будемо почуватися в його стінах. До того ж інтер’єр багато що може сказати про власника квартири чи будинку. Тому важливо уважно обирати модель меблів з асортименту колекцій Таранко — адже вона є найбільш функціональною складовою дизайну спальні або вітальні. ТМ TARANKO подбала про різні смаки своїх клієнтів і створює як класичні, так і сучасні колекції, тож купити меблі Таранко може будь-який клієнт під свої індивідуальні ідеї в інтер’єрі.</p>
<h2 class="h3">Офіційний сайт представника фабрики «MEBLE TARANKO»</h2>
<p>Компанія ТМ Meble Taranko є фабрикою з виробництва дизайнерських меблів преміального класу. Кожен її виріб поєднує в собі класичну красу форм, чудову стилістику і виконання. Це найкраще рішення, якщо потрібно не просто оформити кімнату, а створити сучасний інтер’єр. Польські меблі виготовляються з якісних матеріалів, що дають можливість довговічного їх використання. Такі меблі надзвичайно функціональні, практичні і якісні — завдяки чому ви зможете користуватися ними багато років. Різноманітність форм і кольорів meble taranko дозволяє зробити їх деталлю дизайну інтер’єру. Купити меблі Таранко ви можете не тільки в представленому на фото кольорі і матеріалі, а й у запропонованих варіантах на сторінці опису кожної колекції.</p>
<p>Купити меблі Таранко в Україні: ''' + COMPANY['cities'] + '.</p>'

    body = f'''
<section class="hero" aria-label="Meble Taranko">
  <div class="hero__bg" data-hero aria-hidden="true">
    {''.join(sl_html)}
  </div>
  <div class="container hero__in">
    <div class="hero__content">
      <p class="eyebrow eyebrow--light">Офіційний представник фабрики в Україні</p>
      <p class="hero__slogan script" aria-hidden="true">Марка поколінь</p>
      <h1 class="hero__title">Польські меблі Taranko з&nbsp;<em>натурального дерева</em></h1>
      <p class="hero__lead">Класичні та сучасні колекції для вітальні, спальні, їдальні, кабінету й готелів. Професійна консультація, найкращі ціни та найновіші колекції — у фірмовому салоні в Луцьку та онлайн.</p>
      <div class="hero__cta">
        <button class="btn btn--light btn--lg" type="button" data-lead="Консультація (головний екран)">Отримати консультацію {icon('arrow')}</button>
        <a class="btn btn--outline-light btn--lg" href="{r(U['catalog'])}">Переглянути каталог</a>
      </div>
      <p class="hero__note">{icon('phone')} Або зателефонуйте: {phone_link(0)}</p>
    </div>
    <div class="hero__bar">
      <a class="hero__badge" href="{r(U['contacts'])}"><span class="hero__badge-ic">{icon('store')}</span><span><b>Фірмовий салон у Луцьку</b><span>ТЦ «Глобус», 3 поверх · понад 18 років</span></span></a>
      <div class="hero__caption"><a class="hero__label" href="#" data-hero-label>{icon('arrow-up-right')} <span></span></a><div class="hero__dots" data-hero-dots>{''.join(dots)}</div></div>
    </div>
  </div>
</section>

<section class="trust" aria-label="Чому нам довіряють"><div class="container"><ul class="trust__list">
  <li class="trust__item reveal"><span class="trust__num">18+</span><p><b>років</b>працює фірмовий салон у Луцьку</p></li>
  <li class="trust__item reveal" style="--d:.06s"><span class="trust__num">30+</span><p><b>країн</b>куди експортується продукція фабрики</p></li>
  <li class="trust__item reveal" style="--d:.12s"><span class="trust__ic">{icon('award')}</span><p><b>Золоті медалі</b>міжнародних меблевих виставок</p></li>
  <li class="trust__item reveal" style="--d:.18s"><span class="trust__num">4,9</span><p><b>з 5 балів</b>рейтинг на основі {COMPANY['rating']['count']} оцінок</p></li>
</ul></div></section>

<section class="section" id="rooms"><div class="container">
  <div class="sec-head sec-head--row reveal">
    <div style="display:grid;gap:18px"><p class="eyebrow">Каталог</p><h2 class="h2">Меблі для кожного <em>простору</em></h2></div>
    <a class="link-arrow" href="{r(U['catalog'])}">Усі {FAMILY_COUNT} колекцій {icon('arrow')}</a>
  </div>
  <div class="rooms">{''.join(rooms_html)}</div>
</div></section>

<section class="section section--white" id="recommended"><div class="container">
  <div class="sec-head sec-head--row reveal">
    <div style="display:grid;gap:18px"><p class="eyebrow">Ми рекомендуємо</p><h2 class="h2">Колекції, які <em>обирають</em> найчастіше</h2></div>
    <div class="rail-ctrl"><button class="rail-btn" type="button" data-rail-prev aria-label="Назад">{icon('arrow-left')}</button><button class="rail-btn" type="button" data-rail-next aria-label="Вперед">{icon('arrow')}</button></div>
  </div>
  <div class="rail-wrap"><div class="rail" data-rail>{rec_html}</div></div>
</div></section>

<section class="split" aria-label="Стилі">
  {split_half('klasyka', 'Класика', '01', 'Різьблення, патина, вітрини та масив — колекції, що стали бестселерами фабрики: Verona, Wersal, Zefir.', classic, 'wersal-spalnya')}
  {split_half('suchasni', 'Сучасні колекції', '02', 'Лаконічні форми, натуральний шпон і металеві акценти для світлих відкритих інтер’єрів.', modern, 'como-gostinaya')}
</section>

<section class="section section--navy on-dark" id="brands"><div class="container">
  <div class="sec-head reveal"><p class="eyebrow">Бренди</p><h2 class="h2">Taranko, Mebin і Befame — <em>в одному салоні</em></h2>
    <p class="lead">Окрім колекцій Meble Taranko, у нас можна придбати польські корпусні меблі Mebin та м’які меблі Befame.</p></div>
  <div class="brands">{brands_html}</div>
</div></section>

<section class="section" id="why"><div class="container why">
  <div class="why__media reveal">
    <div class="arch">{img('https://mebletaranko.ua/wp-content/themes/main/img/initial.jpg', 'Спальня Taranko', '(max-width:960px) 100vw, 45vw')}</div>
    <div class="why__stamp"><div><span class="script">Марка поколінь</span><small>Meble Taranko</small></div></div>
  </div>
  <div>
    <div class="sec-head reveal"><p class="eyebrow">Чому ми</p><h2 class="h2">Купуйте в <em>офіційного</em> представника</h2>
      <p class="lead">Фабрика «Meble Taranko» — один з найбільш конкурентоспроможних і відомих виробників меблів у Польщі, який заслужив довіру в усьому світі.</p></div>
    <ol class="nlist">
      <li class="nlist__item reveal"><div><h3>Найновіші колекції та кращі ціни</h3><p>Ми — офіційний представник фабрики «Meble Taranko» в Україні. У нас завжди найновіші колекції фабрики та найкращі ціни.</p></div></li>
      <li class="nlist__item reveal"><div><h3>Колір і матеріал — на ваш вибір</h3><p>Меблі можна замовити не лише в кольорі та матеріалі з фото, а й в інших варіантах, запропонованих для кожної колекції. Зразки кольорів і каталоги завжди доступні в салоні.</p></div></li>
      <li class="nlist__item reveal"><div><h3>Натуральне дерево і європейські стандарти</h3><p>Натуральне дерево і шпон, лаки й фарби на водній основі провідних європейських виробників. Меблі відповідають міжнародним стандартам якості та є екологічно чистими.</p></div></li>
      <li class="nlist__item reveal"><div><h3>Фірмовий салон і професійна консультація</h3><p>Понад 18 років наш салон у Луцьку відвідують тисячі клієнтів з різних регіонів України. Консультуємо і онлайн — за телефоном або через заявку на сайті.</p></div></li>
    </ol>
  </div>
</div></section>

<section class="section section--white" id="how"><div class="container">
  <div class="sec-head sec-head--center reveal"><p class="eyebrow">Як замовити</p><h2 class="h2">Чотири кроки до <em>нових меблів</em></h2></div>
  <ol class="steps">
    <li class="step reveal"><span class="step__n">1</span><div><h3>Оберіть колекцію</h3><p>У <a href="{r(U['catalog'])}">каталозі на сайті</a> або в <a href="{r(U['catalogs'])}">PDF-каталогах</a> фабрики.</p></div></li>
    <li class="step reveal" style="--d:.08s"><span class="step__n">2</span><div><h3>Залиште заявку</h3><p>Або зателефонуйте {phone_link(0)} — ми зв’яжемося з вами.</p></div></li>
    <li class="step reveal" style="--d:.16s"><span class="step__n">3</span><div><h3>Узгодьте деталі</h3><p>Модулі, колір і матеріал з варіантів, запропонованих для колекції, та вартість комплекту.</p></div></li>
    <li class="step reveal" style="--d:.24s"><span class="step__n">4</span><div><h3>Завітайте до салону</h3><p>Подивіться меблі, зразки кольорів і каталоги наживо: Луцьк, ТЦ «Глобус», 3 поверх.</p></div></li>
  </ol>
</div></section>

{lead_section('Головна — форма заявки')}

<section class="section" id="pdf"><div class="container">
  <div class="sec-head sec-head--row reveal">
    <div style="display:grid;gap:18px"><p class="eyebrow">Каталоги фабрики</p><h2 class="h2">Гортайте каталоги <em>у PDF</em></h2></div>
    <a class="link-arrow" href="{r(U['catalogs'])}">Усі каталоги {icon('arrow')}</a>
  </div>
  <div class="pdfs">{pdfs}</div>
</div></section>

{salon_section()}

<section class="section" id="news"><div class="container">
  <div class="sec-head sec-head--row reveal">
    <div style="display:grid;gap:18px"><p class="eyebrow">Новини</p><h2 class="h2">Новинки та <em>події</em></h2></div>
    <a class="link-arrow" href="{r(U['news'])}">Усі новини {icon('arrow')}</a>
  </div>
  <div class="ncards ncards--row">{news}</div>
</div></section>

<section class="section section--tight" style="padding-top:0"><div class="container container--narrow">
  <div class="seo" data-seo><div class="seo__body prose">{seo_html}</div>
  <button class="link-arrow seo__toggle" type="button" data-seo-toggle aria-expanded="false">Читати повністю {icon('chevron')}</button></div>
</div></section>
'''
    redirect = '''<script>(function(){var m=location.search.match(/collection_cat=([\\w-]+)/);if(!m)return;var map=''' + json.dumps(
        {**{old: C.u_facet(new) for old, new in C.ROOM_BY_OLD.items()}, 'mebin': C.u_facet('mebin'), 'befame': C.u_facet('befame'),
         'galameble': C.u_facet('hoteli')}) + ''';location.replace("../"+(map[m[1]]||"ua/kollektsii/"));})();</script>'''
    page(U['home'], 'Meble Taranko — польські меблі від офіційного представника в Україні',
         'Купити меблі Taranko в Україні від офіційного представника фабрики: класичні та сучасні колекції для вітальні, спальні, їдальні, кабінету. Mebin, Befame. Салон у Луцьку, консультація онлайн.',
         body, active='home', extra_head=redirect, priority='1.0',
         og_image=C.DATA['slides'][0])


def lead_section(ctx):
    return f'''<section class="lead-sec section" id="lead">
  <div class="lead-sec__bg" aria-hidden="true">{img(C.DATA['slides'][4], '', '100vw', prefer='small')}</div>
  <div class="container lead-sec__grid">
    <div class="lead-sec__text reveal on-dark">
      <p class="eyebrow">Консультація</p>
      <h2 class="h2">Залиште заявку — <em>ми зв’яжемося</em> з вами</h2>
      <p class="lead">Розповімо про колекції, модулі та кольори, повідомимо ціни й допоможемо скласти комплект під ваш інтер’єр.</p>
      <ul class="lead-sec__points">
        <li>{icon('check-circle')}<span>Консультація щодо колекцій Taranko, Mebin та Befame</span></li>
        <li>{icon('check-circle')}<span>Вибір кольору й матеріалу з варіантів, запропонованих фабрикою</span></li>
        <li>{icon('check-circle')}<span>Зразки кольорів і каталоги — у салоні в Луцьку</span></li>
      </ul>
      <div class="lead-sec__contact">
        <a href="tel:{COMPANY['phones'][0][0]}" data-track="phone">{icon('phone')} {COMPANY['phones'][0][1]}</a>
        <a href="tel:{COMPANY['phones'][1][0]}" data-track="phone">{icon('phone')} {COMPANY['phones'][1][1]}</a>
      </div>
    </div>
    <div class="reveal" style="--d:.1s">{lead_form(ctx, title='Отримати консультацію', idp='ls')}</div>
  </div>
</section>'''


def salon_section():
    s, o = COMPANY['salon'], COMPANY['office']
    from urllib.parse import quote
    return f'''<section class="section section--sand" id="salon"><div class="container contacts">
  <div class="reveal">
    <div class="sec-head"><p class="eyebrow">Фірмовий салон</p><h2 class="h2">Приходьте подивитися <em>наживо</em></h2>
      <p class="lead">Меблі, зразки кольорів і каталоги — у фірмовому салоні Meble Taranko в Луцьку.</p></div>
    <div class="cbox">
      <div class="cbox__row"><span class="cbox__ic">{icon('store')}</span><div><h3>Салон меблів</h3><p>м. Луцьк, {s['street']}<br>{s['place']}</p>
        <a class="link-arrow" href="https://www.google.com/maps/search/?api=1&query={quote(s['map_q'])}" target="_blank" rel="noopener">Прокласти маршрут {icon('arrow-up-right')}</a></div></div>
      <div class="cbox__row"><span class="cbox__ic">{icon('phone')}</span><div><h3>Телефони</h3>{phone_link(0, 'big')}{phone_link(1, 'big')}</div></div>
      <div class="cbox__row"><span class="cbox__ic">{icon('mail')}</span><div><h3>Пошта</h3><a class="big" href="mailto:{COMPANY['email']}">{COMPANY['email']}</a></div></div>
    </div>
  </div>
  <div class="reveal" style="--d:.1s">
    <div class="map" data-map data-src="https://www.google.com/maps?q={quote(s['map_q'])}&amp;z=16&amp;output=embed">
      <button class="btn btn--light" type="button" data-map-load style="position:absolute;left:50%;top:50%;transform:translate(-50%,-50%)">{icon('pin')} Показати карту</button>
    </div>
  </div>
</div></section>'''


def pdf_card(cat):
    return f'''<article class="pdf reveal">
  <div class="pdf__cover">{img(cat['cover'], cat['title'], '(max-width:760px) 50vw, 25vw')}<span class="pdf__badge">PDF</span></div>
  <h3 class="pdf__title"><a href="{esc(cat['pdf'])}" target="_blank" rel="noopener" data-track="pdf">{esc(cat['title'])}</a></h3>
  <span class="pdf__dl">{icon('download')} Відкрити каталог</span>
</article>'''


# ---------------------------------------------------------------- CATALOG / FACETS
FACETS = []
for s, lbl, old, long in ROOMS:
    FACETS.append({'slug': s, 'kind': 'room', 'label': lbl, 'h1': long,
                   'items': [c for c in COLLECTIONS.values() if s in c.rooms],
                   'lead': f'{long} від офіційного представника Meble Taranko в Україні: класичні та сучасні колекції, модулі, кольори та фото в інтер’єрі.'})
for s, lbl, txt in BRANDS:
    items = [c for c in COLLECTIONS.values() if c.brand == s and not c.family]
    h1 = {'taranko': 'Меблі Meble Taranko', 'mebin': 'Корпусні меблі Mebin', 'befame': 'М’які меблі Befame'}[s]
    FACETS.append({'slug': s, 'kind': 'brand', 'label': lbl, 'h1': h1, 'items': items, 'lead': txt})
for s, lbl, _ in STYLES:
    items = [c for c in COLLECTIONS.values() if c.style == s and not c.family]
    h1 = {'klasyka': 'Класичні колекції Taranko', 'suchasni': 'Сучасні колекції Taranko'}[s]
    lead = {'klasyka': 'Класичні меблі Taranko з натурального дерева: вітрини, комоди, спальні гарнітури, столи та стільці. Серед них — бестселери фабрики Verona, Wersal і Zefir.',
            'suchasni': 'Сучасні колекції Taranko: лаконічні форми, натуральний шпон, металеві ніжки та ручки для світлих відкритих інтер’єрів.'}[s]
    FACETS.append({'slug': s, 'kind': 'style', 'label': lbl, 'h1': h1, 'items': items, 'lead': lead})


def facet_nav(active):
    rooms = ''.join(chip_link(lbl, C.u_facet(s), ROOM_COUNTS[s], active == s) for s, lbl, _, _ in ROOMS)
    brands = ''.join(chip_link(lbl, C.u_facet(s), BRAND_COUNTS[s], active == s) for s, lbl, _ in BRANDS)
    styles = ''.join(chip_link(lbl, C.u_facet(s), STYLE_COUNTS[s], active == s) for s, lbl, _ in STYLES)
    return f'''<div class="filters" aria-label="Фільтр каталогу"><div class="container filters__in">
  <div class="filters__group">{chip_link('Усі', U['catalog'], FAMILY_COUNT, active == 'all')}</div>
  <div class="filters__group"><span class="filters__label">Приміщення</span>{rooms}</div>
  <div class="filters__group"><span class="filters__label">Бренд</span>{brands}</div>
  <div class="filters__group"><span class="filters__label">Стиль</span>{styles}</div>
</div></div>'''


def catalog_page(path, h1, lead, items, active, crumbs_items, title, desc, note=''):
    global CUR_PATH
    set_page(path)
    CUR_PATH = path
    items = sorted(items, key=lambda c: c.order)
    cards = ''.join(ccard(c, '(max-width:560px) 50vw, (max-width:1024px) 50vw, 33vw', extra_attrs=f' data-name="{esc(c.title.lower())}"') for c in items)
    body = f'''<section class="phero"><div class="container phero__in">
  {crumbs(crumbs_items)}
  <div class="phero__row">
    <div style="display:grid;gap:16px"><h1 class="h1">{esc(h1)}</h1><p class="lead">{esc(lead)}</p></div>
    <div class="flex-gap" style="justify-content:flex-end">
      <button class="btn" type="button" data-lead="Підбір меблів: {esc(h1)}">Допомогти з вибором {icon('arrow')}</button>
      <a class="btn btn--ghost" href="{r(U['catalogs'])}">{icon('download')} PDF-каталоги</a>
    </div>
  </div>
</div></section>
{facet_nav(active)}
<section class="section" style="padding-top:0"><div class="container">
  <div class="catalog-bar"><p><b data-count>{len(items)}</b> {plural(len(items), 'колекція', 'колекції', 'колекцій')}{note}</p>
    <div class="mods-search" style="width:min(300px,100%)">{icon('search')}<input class="input" type="search" placeholder="Знайти за назвою" aria-label="Знайти колекцію за назвою" data-filter-input></div></div>
  <div class="cards cards--cat" data-filter-list>{cards}</div>
  <p class="empty" data-empty hidden>Нічого не знайдено. Спробуйте іншу назву або <button class="reset" type="button" data-lead="Пошук колекції в каталозі">запитайте консультанта</button>.</p>
</div></section>
{cta_band()}'''
    page(path, title, desc, body, active='catalog', priority='0.8',
         og_image=cover(items[0]) if items else None)


def build_catalog():
    fam = [c for c in COLLECTIONS.values() if not c.family]
    catalog_page(U['catalog'], 'Каталог колекцій',
                 'Класичні та сучасні колекції Meble Taranko, корпусні меблі Mebin та м’які меблі Befame. Оберіть приміщення, бренд чи стиль — або скористайтеся пошуком.',
                 fam, 'all', [('Головна', U['home']), ('Каталог', None)],
                 'Каталог меблів Taranko, Mebin, Befame — усі колекції | Meble Taranko',
                 'Каталог польських меблів Taranko, Mebin та Befame від офіційного представника в Україні: колекції для вітальні, спальні, їдальні, кабінету. Модулі, кольори, фото.',
                 note=' · кімнатні варіанти колекцій — у розділах приміщень')
    for f in FACETS:
        catalog_page(C.u_facet(f['slug']), f['h1'], f['lead'], f['items'], f['slug'],
                     [('Головна', U['home']), ('Каталог', U['catalog']), (f['label'], None)],
                     f"{f['h1']} — купити від офіційного представника | Meble Taranko",
                     clip(f"{f['h1']}: {n_col(len(f['items']))}. {f['lead']} Консультація, ціни та замовлення — Meble Taranko в Україні.", 300))


# ---------------------------------------------------------------- COLLECTION
def module_dims(m):
    d = {k.lower(): v for k, v in m['dims']}
    parts = []
    for key, short in (('висота', 'В'), ('ширина', 'Ш'), ('глибина', 'Г')):
        if key in d:
            parts.append(f'{short} {d[key].replace(" см", "")}')
    return ' × '.join(parts) + (' см' if parts else '')


def build_collection(c):
    global CUR_PATH
    path = C.u_collection(c.slug)
    set_page(path)
    CUR_PATH = path
    desc_html = C.clean_html(c.raw['desc_html'], link_map=lambda h: (lambda m: r(m) if m and not m.startswith(('http', 'tel:', 'mailto:')) else m)(C.map_link(h)))
    # drop leading heading that just repeats the title
    desc_html = re.sub(r'^\s*<h2>[^<]{0,60}</h2>', '', desc_html)
    intro = C.collection_intro(c)
    brand = C.BRAND_LABEL[c.brand]
    if not plain(desc_html):
        desc_html = f'<p>Колекція {esc(c.title)} від {brand}. Повну інформацію про склад колекції, доступні кольори, матеріали та ціни ви можете отримати в консультанта — залиште заявку або зателефонуйте.</p>'
    if not intro:
        intro = f'Колекція {c.title} від {brand} — фото в інтер’єрі, кольори та ціни уточнюйте в консультанта.'

    imgs = c.images or [m['img'] for m in c.modules[:1] if m.get('img')]
    main = ''.join(
        f'<div class="gal__slide" data-i="{i}"{" hidden" if i else ""}>{img(u, f"{c.title} — фото {i + 1}", "(max-width:1024px) 100vw, 58vw", eager=(i == 0))}</div>'
        for i, u in enumerate(imgs))
    thumbs = ''.join(
        f'<button type="button" data-i="{i}" aria-label="Фото {i + 1}"{" aria-current=" + chr(34) + "true" + chr(34) if i == 0 else ""}>{img(u, "", "120px", prefer="small")}</button>'
        for i, u in enumerate(imgs)) if len(imgs) > 1 else ''
    gallery_json = json.dumps([r(img_url(u, 1280)) for u in imgs])
    nav_btns = f'''<button class="gal__nav gal__nav--prev" type="button" data-gal-prev aria-label="Попереднє фото">{icon('arrow-left')}</button>
<button class="gal__nav gal__nav--next" type="button" data-gal-next aria-label="Наступне фото">{icon('arrow')}</button>''' if len(imgs) > 1 else ''

    tags = []
    tags.append(f'<a class="tag" href="{r(C.u_facet(c.brand))}">{brand}</a>')
    if c.style:
        tags.append(f'<a class="tag" href="{r(C.u_facet(c.style))}">{C.STYLE_LABEL[c.style]}</a>')
    for rm in (c.all_rooms if not c.family else c.rooms):
        tags.append(f'<a class="tag" href="{r(C.u_facet(rm))}">{C.ROOM_LABEL[rm]}</a>')

    facts = []
    if c.modules:
        facts.append((len(c.modules), plural(len(c.modules), 'модуль', 'модулі', 'модулів')))
    if c.colors:
        facts.append((len(c.colors), 'варіантів кольору' if len(c.colors) > 4 else plural(len(c.colors), 'фото кольору', 'фото кольорів', 'фото кольорів')))
    if imgs:
        facts.append((len(imgs), plural(len(imgs), 'фото', 'фото', 'фото') + ' в інтер’єрі'))
    facts_html = ''.join(f'<div><b>{n}</b><span>{t}</span></div>' for n, t in facts[:3])
    facts_html = f'<div class="cl-facts" style="grid-template-columns:repeat({len(facts[:3])},1fr)">{facts_html}</div>' if facts else ''

    lead_img = r(img_url(cover(c), 640)) if cover(c) else ''
    ctx = f'Колекція {c.title}'

    # family links
    fam_html = ''
    family = None
    if c.variants:
        family = [c] + [COLLECTIONS[v] for v in c.variants]
    elif c.family:
        base = COLLECTIONS[c.family]
        family = [base] + [COLLECTIONS[v] for v in base.variants]
    if family:
        chips = ''.join(
            f'<a class="tag{" is-active" if f.slug == c.slug else ""}" href="{r(C.u_collection(f.slug))}"{" aria-current=" + chr(34) + "page" + chr(34) if f.slug == c.slug else ""} style="{"background:var(--ink);color:#fff;border-color:var(--ink)" if f.slug == c.slug else ""}">{esc(f.title if f.slug != (c.family or c.slug) or f.variants == [] else f.title + " — уся колекція")}</a>'
            for f in family)
        fam_html = f'<div style="display:grid;gap:10px"><p class="eyebrow">Колекція в інших приміщеннях</p><div class="tags">{chips}</div></div>'

    sections = [('opys', 'Опис', None)]
    if c.modules:
        sections.append(('moduli', 'Модулі', len(c.modules)))
    if c.colors:
        sections.append(('kolory', 'Кольори', len(c.colors)))
    if c.details:
        sections.append(('detali', 'Деталі', len(c.details)))
    sections.append(('shozhi', 'Схожі колекції', None))
    subnav = ''.join(f'<a href="#{k}">{lbl}{f" <small>{n}</small>" if n else ""}</a>' for k, lbl, n in sections)

    # modules
    mods_html, mods_json = '', []
    if c.modules:
        cards = []
        for i, m in enumerate(c.modules):
            dims = module_dims(m)
            mods_json.append({'t': m['title'], 'i': r(img_url(m['img'], 520)) if m.get('img') else '',
                              's': [[k, v] for k, v in m['specs'] if k.lower() not in ('виробник',) and v],
                              'd': [[k, v] for k, v in m['dims']]})
            hidden = ' data-more hidden' if i >= 12 else ''
            cards.append(f'''<article class="mod" data-name="{esc(m['title'].lower())}"{hidden}>
  <div class="mod__media">{img(m.get('img'), m['title'], '(max-width:760px) 50vw, 25vw')}</div>
  <div class="mod__body"><h3 class="mod__title"><button type="button" data-qv-open="{i}">{esc(m['title'])}</button></h3>
    {f'<p class="mod__dims">{dims}</p>' if dims else ''}
    <button class="mod__ask" type="button" data-lead="Модуль: {esc(m['title'])} (колекція {esc(c.title)})" data-lead-img="{r(img_url(m.get('img'), 520)) if m.get('img') else ''}">Дізнатися ціну</button></div>
</article>''')
        search = f'<div class="mods-search">{icon("search")}<input class="input" type="search" placeholder="Пошук модуля: вітрина, комод, стіл…" aria-label="Пошук модуля" data-mods-input></div>' if len(c.modules) > 8 else ''
        more = f'<div class="mods-more"><button class="btn btn--ghost" type="button" data-mods-more>Показати всі модулі ({len(c.modules)})</button></div>' if len(c.modules) > 12 else ''
        mods_html = f'''<section class="cl-block" id="moduli"><div class="container">
  <div class="mods-bar"><div style="display:grid;gap:12px"><p class="eyebrow">Склад колекції</p><h2 class="h2">Модулі {esc(c.title)}</h2></div>{search}</div>
  <div class="mods" data-mods>{''.join(cards)}</div>
  <p class="empty" data-mods-empty hidden>Модуль не знайдено. <button class="reset" type="button" data-lead="Пошук модуля в колекції {esc(c.title)}">Запитайте консультанта</button></p>
  {more}
</div></section>
<script type="application/json" id="mods-data">{json.dumps({'c': c.title, 'm': mods_json}, ensure_ascii=False).replace('</', '<\\/')}</script>'''

    def grid(urls, kind):
        return ''.join(
            f'<a class="swatch" href="{r(img_url(u, 1280))}" data-lb="{kind}" aria-label="Збільшити фото {i + 1}">{img(u, f"{c.title} — {"колір" if kind == "colors" else "деталь"} {i + 1}", "(max-width:560px) 50vw, 240px", prefer="small")}</a>'
            for i, u in enumerate(urls))

    colors_html = f'''<section class="cl-block" id="kolory"><div class="container">
  <div class="sec-head sec-head--row"><div style="display:grid;gap:12px"><p class="eyebrow">Кольори та оздоблення</p><h2 class="h2">Доступні <em>кольори</em></h2></div>
    <p class="muted" style="max-width:420px">Зразки кольорів можна побачити наживо в салоні. Підберемо колір і матеріал з варіантів, запропонованих фабрикою.</p></div>
  <div class="swatches">{grid(c.colors, 'colors')}</div>
</div></section>''' if c.colors else ''
    details_html = f'''<section class="cl-block" id="detali"><div class="container">
  <div class="sec-head"><p class="eyebrow">Якість у дрібницях</p><h2 class="h2">Деталі <em>{esc(c.title)}</em></h2></div>
  <div class="details">{grid(c.details, 'details')}</div>
</div></section>''' if c.details else ''

    # related
    rel = []
    pool = sorted(COLLECTIONS.values(), key=lambda x: x.order)
    for x in pool:
        if x.slug == c.slug or (family and x in family):
            continue
        same_room = set(x.rooms) & set(c.rooms or c.all_rooms)
        if (same_room and x.brand == c.brand) or (not c.rooms and not c.all_rooms and x.brand == c.brand):
            if not x.family or same_room:
                rel.append(x)
    rel = rel[:3] or [x for x in pool if x.slug != c.slug and x.brand == c.brand][:3]
    rel_html = ''.join(ccard(x, '(max-width:560px) 50vw, (max-width:1024px) 50vw, 33vw') for x in rel)

    first_room = (c.rooms or c.all_rooms or [None])[0]
    cr = [('Головна', U['home']), ('Каталог', U['catalog'])]
    if first_room:
        cr.append((C.ROOM_LABEL[first_room], C.u_facet(first_room)))
    elif c.brand != 'taranko':
        cr.append((brand, C.u_facet(c.brand)))
    cr.append((c.title, None))

    body = f'''<section class="cl-hero"><div class="container">
  {crumbs(cr)}
  <div class="cl-hero__grid">
    <div class="gal" data-gallery='{gallery_json}'>
      <div class="gal__main" data-gal-main role="button" tabindex="0" aria-label="Відкрити фото на весь екран">{main}
        <span class="gal__zoom">{icon('zoom')} {len(imgs)} фото</span>{nav_btns}</div>
      <div class="gal__thumbs" data-gal-thumbs>{thumbs}</div>
    </div>
    <aside class="cl-info">
      <div class="tags">{''.join(tags)}</div>
      <h1 class="cl-info__title">{esc(c.title)}<small>Колекція {brand}</small></h1>
      <p class="cl-info__intro">{esc(clip(intro, 260))} <a class="link-arrow" href="#opys" style="font-size:14px;border:0;padding:0">Детальніше</a></p>
      {facts_html}
      <div class="cl-info__cta">
        <button class="btn btn--lg btn--block" type="button" data-lead="{esc(ctx)}" data-lead-img="{lead_img}">Дізнатися ціну на колекцію {icon('arrow')}</button>
        <div class="row"><a class="btn btn--ghost" href="tel:{COMPANY['phones'][0][0]}" data-track="phone">{icon('phone')} Зателефонувати</a>
          <a class="btn btn--ghost" href="{r(U['catalogs'])}">{icon('download')} Каталоги</a></div>
      </div>
      <div class="cl-info__note">{icon('palette')}<p><b>Колір і матеріал — на вибір.</b> Меблі можна замовити не лише у варіанті з фото, а й в інших кольорах, запропонованих для колекції.</p></div>
    </aside>
  </div>
</div></section>
<nav class="subnav" aria-label="Розділи сторінки"><div class="container subnav__in" data-subnav>{subnav}
  <button class="btn btn--sm subnav__cta" type="button" data-lead="{esc(ctx)}" data-lead-img="{lead_img}">Запитати ціну</button></div></nav>
<section class="cl-block" id="opys"><div class="container cl-desc">
  <div style="display:grid;gap:24px;align-content:start"><p class="eyebrow">Про колекцію</p><h2 class="h2">{esc(c.title)}</h2>{fam_html}</div>
  <div class="prose">{desc_html}</div>
</div></section>
{mods_html}
{colors_html}
{details_html}
<section class="cl-block" id="shozhi"><div class="container">
  <div class="sec-head sec-head--row"><div style="display:grid;gap:12px"><p class="eyebrow">Також подивіться</p><h2 class="h2">Схожі <em>колекції</em></h2></div>
    <a class="link-arrow" href="{r(C.u_facet(first_room) if first_room else U['catalog'])}">Більше колекцій {icon('arrow')}</a></div>
  <div class="cards cards--3 cards--cat">{rel_html}</div>
</div></section>
{cta_band(f'Сподобалася колекція {esc(c.title)}?', 'Залиште заявку — розповімо про модулі, кольори та ціни і допоможемо скласти комплект.', ctx)}'''
    rooms_txt = ', '.join(C.ROOM_LABEL[x].lower() for x in (c.all_rooms or c.rooms))
    title = f'{c.title} — меблі {brand} купити в Україні | Meble Taranko'
    desc = clip(f'Колекція {c.title} ({brand}){": " + rooms_txt if rooms_txt else ""}. {intro}', 158)
    page(path, title, desc, body, active='catalog', og_image=cover(c), priority='0.7')


# ---------------------------------------------------------------- PDF CATALOGS
def build_catalogs():
    global CUR_PATH
    set_page(U['catalogs']); CUR_PATH = U['catalogs']
    groups = {}
    for cat in C.CATALOGS:
        groups.setdefault(cat['group'], []).append(cat)
    blocks = ''.join(f'''<section class="section{" section--tight" if i else ""}" style="{"padding-top:0" if i == 0 else ""}"><div class="container">
  <div class="sec-head"><h2 class="h3">{esc(g)}</h2></div><div class="pdfs">{''.join(pdf_card(x) for x in items)}</div></div></section>'''
                     for i, (g, items) in enumerate(groups.items()))
    body = f'''<section class="phero"><div class="container phero__in">
  {crumbs([('Головна', U['home']), ('PDF-каталоги', None)])}
  <div class="phero__row"><div style="display:grid;gap:16px"><h1 class="h1">Каталоги <em>Taranko</em> у PDF</h1>
    <p class="lead">Загальні каталоги фабрики, каталог кабінетів і каталог тканин. Відкрийте онлайн або збережіть, щоб обрати модулі та кольори.</p></div>
    <div class="flex-gap" style="justify-content:flex-end"><button class="btn" type="button" data-lead="Консультація після перегляду PDF-каталогу">Допомогти з вибором {icon('arrow')}</button></div></div>
</div></section>
{blocks}
{cta_band('Обрали модулі в каталозі?', 'Надішліть заявку з назвами моделей — ми зв’яжемося з вами, повідомимо ціни та допоможемо оформити замовлення.', 'Заявка після перегляду PDF-каталогу')}'''
    page(U['catalogs'], 'Каталоги меблів Taranko у PDF — завантажити | Meble Taranko',
         'Каталоги меблів Meble Taranko у PDF: загальні каталоги фабрики, каталог кабінетів, каталог тканин. Відкрийте онлайн та залиште заявку на консультацію.',
         body, active='catalogs', og_image=C.CATALOGS[0]['cover'])


# ---------------------------------------------------------------- NEWS
def build_news():
    global CUR_PATH
    set_page(U['news']); CUR_PATH = U['news']
    cards = ''.join(ncard(n) for n in C.NEWS)
    body = f'''<section class="phero"><div class="container phero__in">
  {crumbs([('Головна', U['home']), ('Новини', None)])}
  <div class="phero__row"><div style="display:grid;gap:16px"><h1 class="h1">Новини та <em>статті</em></h1>
    <p class="lead">Нові колекції, виставки, події нашого салону та поради з вибору меблів.</p></div></div>
</div></section>
<section class="section" style="padding-top:0"><div class="container"><div class="ncards">{cards}</div></div></section>
{cta_band()}'''
    page(U['news'], 'Новини та статті про меблі Taranko | Meble Taranko',
         'Новини Meble Taranko: нові колекції Taranko та Mebin, міжнародні меблеві виставки, події салону в Луцьку, поради з вибору меблів.',
         body, active='news')
    for i, n in enumerate(C.NEWS):
        path = 'ua/' + n['slug'] + '/'
        set_page(path)
        CUR_PATH = path

        def lm(h):
            m = C.map_link(h)
            return r(m) if m and not m.startswith(('http', 'tel:', 'mailto:')) else m

        def ic(src, tag):
            info = MEDIA.get(norm(src)) or MEDIA.get(norm(re.sub(r'-\d+x\d+(?=\.\w+$)', '', src)))
            if info:
                vs = sorted(((int(w), p) for w, p in info['v'].items()))
                tag['src'] = r(vs[-1][1])
                tag['srcset'] = ', '.join(f'{r(p)} {w}w' for w, p in vs)
                tag['sizes'] = '(max-width:1024px) 100vw, 760px'
                tag['width'] = str(vs[-1][0])
                tag['height'] = str(round(info['h'] * vs[-1][0] / info['w']))
            return True
        html = C.clean_html(n['html'], link_map=lm, drop_buy=False, drop_h1=True, img_cb=ic)
        # remove "Всі наші статті/новини" link lines
        html = re.sub(r'<p>\s*(<a[^>]*>)?\s*Всі наші статті/новини\s*(</a>)?\s*</p>', '', html)
        others = [x for x in C.NEWS if x is not n][:5]
        aside_list = ''.join(f'<a href="{r("ua/" + x["slug"] + "/")}">{esc(x["title"])}<small>{x["date"]}</small></a>' for x in others)
        schema = json.dumps({'@context': 'https://schema.org', '@type': 'NewsArticle', 'headline': n['title'],
                             'datePublished': iso(n['date']), 'image': [abs_img(n['imgs'][0])] if n['imgs'] else [],
                             'publisher': {'@type': 'Organization', 'name': 'Meble Taranko', 'logo': {'@type': 'ImageObject', 'url': SITE_URL + 'assets/img/logo.svg'}}},
                            ensure_ascii=False)
        body = f'''<section class="phero"><div class="container phero__in">
  {crumbs([('Головна', U['home']), ('Новини', U['news']), (clip(n['title'], 50), None)])}
  <div style="display:grid;gap:16px;max-width:900px"><p class="ncard__date"><time datetime="{iso(n['date'])}">{n['date']}</time></p><h1 class="h1">{esc(n['title'])}</h1></div>
</div></section>
<section class="section" style="padding-top:0"><div class="container article">
  <article class="prose">{html}</article>
  <aside class="article__aside">
    <div class="aside-card" style="background:var(--navy);color:#fff;border:0"><h3>Сподобались меблі?</h3><p style="color:#C6D0E2">Залиште заявку — розповімо про колекцію, кольори та ціни.</p>
      <button class="btn btn--teal" type="button" data-lead="Стаття: {esc(n['title'])}">Отримати консультацію</button>
      <a href="tel:{COMPANY['phones'][0][0]}" style="color:#fff;font-weight:600" data-track="phone">{COMPANY['phones'][0][1]}</a></div>
    <div class="aside-card"><h3>Інші новини</h3><div class="aside-list">{aside_list}</div></div>
  </aside>
</div></section>
{cta_band()}'''
        desc = clip(plain(html), 155) or n['title']
        page(path, f"{n['title']} | Meble Taranko", desc, body, active='news', og_image=n['imgs'][0] if n['imgs'] else None,
             schema=schema, priority='0.5')


# ---------------------------------------------------------------- GALLERY
def build_gallery():
    global CUR_PATH
    set_page(U['gallery']); CUR_PATH = U['gallery']
    cards = []
    for a in C.ALBUMS:
        cov = a['imgs'][0] if a['imgs'] else a.get('cover')
        n = len(a['imgs'])
        cards.append(f'''<a class="album reveal" href="{r(C.album_path(a))}">{img(cov, a['title'], '(max-width:560px) 100vw, (max-width:960px) 50vw, 33vw', prefer='small')}
  <span class="album__body"><span class="album__title">{esc(a['title'])}</span><span class="album__meta"><span>{icon('image', 'icon')} {n} фото</span><span>{a['date']}</span></span></span></a>''')
    body = f'''<section class="phero"><div class="container phero__in">
  {crumbs([('Головна', U['home']), ('Галерея', None)])}
  <div class="phero__row"><div style="display:grid;gap:16px"><h1 class="h1">Фотогалерея</h1>
    <p class="lead">Меблі Taranko в інтер’єрі та фото з міжнародних меблевих виставок у Познані та Оструді.</p></div></div>
</div></section>
<section class="section" style="padding-top:0"><div class="container"><div class="albums">{''.join(cards)}</div></div></section>
{cta_band()}'''
    page(U['gallery'], 'Фотогалерея меблів Taranko в інтер’єрі | Meble Taranko',
         'Фото меблів Taranko в інтер’єрі: Wersal, Verona, Milano, Lagos, Belavio, а також фото з міжнародних меблевих виставок у Познані.',
         body, active='gallery')
    for a in C.ALBUMS:
        path = C.album_path(a)
        set_page(path)
        CUR_PATH = path
        photos = ''.join(f'<a href="{r(img_url(u, 1280))}" data-lb="album">{img(u, f"{a["title"]} — фото {i + 1}", "(max-width:760px) 100vw, 33vw", prefer="small")}</a>' for i, u in enumerate(a['imgs']))
        txt = C.clean_html(a.get('text_html', ''), link_map=lambda h: (lambda m: r(m) if m and not m.startswith(('http', 'tel:', 'mailto:')) else m)(C.map_link(h)))
        body = f'''<section class="phero"><div class="container phero__in">
  {crumbs([('Головна', U['home']), ('Галерея', U['gallery']), (a['title'], None)])}
  <div class="phero__row"><div style="display:grid;gap:16px"><h1 class="h1">{esc(a['title'])}</h1><p class="muted">{a['date']} · {len(a['imgs'])} фото</p></div>
  <div class="flex-gap" style="justify-content:flex-end"><button class="btn" type="button" data-lead="Галерея: {esc(a['title'])}">Дізнатися ціну {icon('arrow')}</button></div></div>
</div></section>
<section class="section" style="padding-top:0"><div class="container">
  {f'<div class="prose" style="max-width:820px;margin-bottom:40px">{txt}</div>' if plain(txt) else ''}
  <div class="masonry">{photos}</div>
  <p style="margin-top:40px"><a class="link-arrow" href="{r(U['gallery'])}">{icon('arrow-left')} Усі альбоми</a></p>
</div></section>
{cta_band()}'''
        page(path, f"{a['title']} — фото | Meble Taranko", clip(f"Фотоальбом «{a['title']}»: {len(a['imgs'])} фото. Меблі Taranko від офіційного представника в Україні.", 155),
             body, active='gallery', og_image=a['imgs'][0] if a['imgs'] else None, priority='0.4')


# ---------------------------------------------------------------- ABOUT
def build_about():
    global CUR_PATH
    set_page(U['about']); CUR_PATH = U['about']
    best = ''.join(ccard(COLLECTIONS[s]) for s in ('verona', 'wersal', 'zefir'))
    body = f'''<section class="phero"><div class="container phero__in">
  {crumbs([('Головна', U['home']), ('Про нас', None)])}
</div></section>
<section class="section" style="padding-top:0"><div class="container about-intro">
  <div class="reveal" style="display:grid;gap:24px">
    <p class="eyebrow">Про нас</p>
    <h1 class="h1"><span class="script" style="display:block;font-size:.62em;margin-bottom:10px">Марка поколінь…</span>Саме такий девіз обрала фабрика <em>Taranko</em></h1>
    <p class="lead">Місія компанії — побудова іміджу виробника меблів і комерційного партнера, який піклується про найвищу якість меблів, безпеку і гігієну праці та охорону навколишнього середовища.</p>
    <p class="muted">Ми — офіційний представник фабрики «Meble Taranko» в Україні з фірмовим салоном у Луцьку.</p>
    <div class="flex-gap"><a class="btn" href="{r(U['catalog'])}">Переглянути колекції {icon('arrow')}</a><button class="btn btn--ghost" type="button" data-lead="Консультація (сторінка Про нас)">Отримати консультацію</button></div>
  </div>
  <div class="arch reveal" style="--d:.1s">{img('https://mebletaranko.ua/wp-content/uploads/2015/08/DSC_3568-a-do-druku.jpg', 'Меблі Meble Taranko', '(max-width:900px) 100vw, 50vw', eager=True)}</div>
</div></section>

<section class="section section--white"><div class="container">
  <div class="sec-head reveal"><p class="eyebrow">Фабрика в цифрах і фактах</p><h2 class="h2">Один з найвідоміших виробників <em>меблів у Польщі</em></h2></div>
  <div class="facts reveal">
    <div class="fact"><b>30+</b><p>країн світу, куди успішно експортується продукція фабрики</p></div>
    <div class="fact"><b class="sm">Золоті медалі</b><p>і дипломи щорічних міжнародних меблевих виставок — не один раз</p></div>
    <div class="fact"><b class="sm">Verona, Wersal, Zefir</b><p>колекції, що стали справжніми бестселерами фабрики</p></div>
    <div class="fact"><b>18+</b><p>років працює наш фірмовий салон «Meble Taranko» у Луцьку</p></div>
  </div>
</div></section>

<section class="section"><div class="container">
  <div class="sec-head reveal"><p class="eyebrow">Історія</p><h2 class="h2">Від сімейного підприємства — <em>до бренду світового рівня</em></h2></div>
  <div class="pillars">
    <div class="pillar reveal"><h3>Початок</h3><p>Свою діяльність компанія почала кілька десятків років тому, коли відкрилося невелике підприємство під керівництвом родини Таранко. Навіть тоді першочерговим завданням фабрики було не просто розширення асортименту, а модернізація виробництва і поліпшення якості меблів.</p></div>
    <div class="pillar reveal" style="--d:.08s"><h3>Сьогодні</h3><p>«Meble Taranko» — один з найбільш конкурентоспроможних і відомих виробників меблів у Польщі, який заслужив довіру в усьому світі. Висока функціональність, відмінна якість виконання і неповторний дизайн — основні переваги меблів Таранко.</p></div>
    <div class="pillar reveal" style="--d:.16s"><h3>Асортимент</h3><p>Торгова пропозиція фабрики відповідає вимогам різних інтер’єрів: для спальні, вітальні, їдальні, готелю і офісу. У колекціях Таранко є як класичні, так і сучасні моделі меблів.</p></div>
  </div>
</div></section>

<section class="section section--navy on-dark"><div class="container">
  <div class="quote reveal"><span class="script" style="color:var(--teal-300)">Якість</span>
    <p style="color:#fff">«Для виробництва меблів використовується сировина найвищої якості: натуральне дерево і шпон, а також лаки і фарби на водній основі провідних європейських виробників».</p></div>
  <div class="pillars" style="margin-top:72px">
    <div class="pillar reveal" style="border-color:var(--teal-300)"><h3 style="color:#fff">Професійна команда</h3><p style="color:#BAC6DA">Першокласно навчений колектив дизайнерів, проєктантів, працівників виробництва і логістики — ще одна складова успіху і визнання фабрики.</p></div>
    <div class="pillar reveal" style="--d:.08s;border-color:var(--teal-300)"><h3 style="color:#fff">Новітні технології</h3><p style="color:#BAC6DA">При виготовленні меблів фахівці фабрики застосовують тільки новітні технології та високоякісні матеріали.</p></div>
    <div class="pillar reveal" style="--d:.16s;border-color:var(--teal-300)"><h3 style="color:#fff">Екологічність</h3><p style="color:#BAC6DA">Засновники і персонал фабрики створюють елегантні, стильні, вишукані меблі, які відповідають міжнародним стандартам якості і є екологічно чистими.</p></div>
  </div>
</div></section>

<section class="section"><div class="container">
  <div class="sec-head sec-head--row reveal"><div style="display:grid;gap:18px"><p class="eyebrow">Бестселери</p><h2 class="h2">Колекції, які <em>прославили</em> фабрику</h2></div>
    <a class="link-arrow" href="{r(U['catalog'])}">Увесь каталог {icon('arrow')}</a></div>
  <div class="cards cards--3">{best}</div>
</div></section>
{salon_section()}
{cta_band('Запрошуємо ознайомитися з нашою пропозицією', 'Залиште заявку або завітайте до салону в Луцьку — допоможемо обрати меблі Taranko для вашого інтер’єру.', 'Консультація (Про нас)')}'''
    page(U['about'], 'Про нас — офіційний представник Meble Taranko в Україні',
         'Meble Taranko — «Марка поколінь». Історія фабрики, якість матеріалів, бестселери Verona, Wersal, Zefir. Офіційний представник в Україні, фірмовий салон у Луцьку.',
         body, active='about', og_image='https://mebletaranko.ua/wp-content/uploads/2015/08/DSC_3568-a-do-druku.jpg')


# ---------------------------------------------------------------- CONTACTS
def build_contacts():
    global CUR_PATH
    set_page(U['contacts']); CUR_PATH = U['contacts']
    from urllib.parse import quote
    s, o = COMPANY['salon'], COMPANY['office']
    body = f'''<section class="phero"><div class="container phero__in">
  {crumbs([('Головна', U['home']), ('Контакти', None)])}
  <div class="phero__row"><div style="display:grid;gap:16px"><h1 class="h1">Контакти</h1>
    <p class="lead">Телефонуйте, пишіть або приходьте до фірмового салону Meble Taranko в Луцьку. Консультуємо також онлайн.</p></div></div>
</div></section>
<section class="section" style="padding-top:0"><div class="container contacts">
  <div>
    <div class="cbox">
      <div class="cbox__row"><span class="cbox__ic">{icon('phone')}</span><div><h3>Телефони</h3>{phone_link(0, 'big')}{phone_link(1, 'big')}</div></div>
      <div class="cbox__row"><span class="cbox__ic">{icon('mail')}</span><div><h3>Електронна пошта</h3><a class="big" href="mailto:{COMPANY['email']}">{COMPANY['email']}</a></div></div>
      <div class="cbox__row"><span class="cbox__ic">{icon('store')}</span><div><h3>Салон меблів</h3><p>м. Луцьк, {s['street']}, {s['place']}</p>
        <a class="link-arrow" href="https://www.google.com/maps/search/?api=1&query={quote(s['map_q'])}" target="_blank" rel="noopener">Прокласти маршрут {icon('arrow-up-right')}</a></div></div>
      <div class="cbox__row"><span class="cbox__ic">{icon('pin')}</span><div><h3>Офіс</h3><p>м. Луцьк, {o['street']}, {o['place']}</p><p class="small">Поштовий індекс: {o['postal']}</p>
        <a class="link-arrow" href="https://www.google.com/maps/search/?api=1&query={quote(o['map_q'])}" target="_blank" rel="noopener">Прокласти маршрут {icon('arrow-up-right')}</a></div></div>
      <div class="cbox__row"><span class="cbox__ic">{icon('chat')}</span><div><h3>Соцмережі</h3><div class="socials" style="margin-top:4px">
        {''.join(f'<a href="{u}" target="_blank" rel="noopener" aria-label="{lbl}" style="border-color:var(--line);color:var(--ink)">{icon(k)}</a>' for k, u, lbl in COMPANY['socials'])}</div></div></div>
    </div>
  </div>
  <div>{lead_form('Сторінка контактів', title='Напишіть нам', sub='Залиште контакти — ми зв’яжемося з вами та відповімо на всі запитання.', idp='cf')}</div>
</div></section>
<section class="section section--sand"><div class="container">
  <div class="sec-head sec-head--row"><div style="display:grid;gap:12px"><p class="eyebrow">Як нас знайти</p><h2 class="h2">Салон на <em>карті</em></h2></div>
    <div class="map-tabs" role="tablist">
      <button class="chip is-active" type="button" role="tab" aria-selected="true" data-map-tab="https://www.google.com/maps?q={quote(s['map_q'])}&amp;z=16&amp;output=embed">Салон · ТЦ «Глобус»</button>
      <button class="chip" type="button" role="tab" aria-selected="false" data-map-tab="https://www.google.com/maps?q={quote(o['map_q'])}&amp;z=16&amp;output=embed">Офіс</button></div></div>
  <div class="map" style="aspect-ratio:21/9" data-map data-src="https://www.google.com/maps?q={quote(s['map_q'])}&amp;z=16&amp;output=embed">
    <button class="btn btn--light" type="button" data-map-load style="position:absolute;left:50%;top:50%;transform:translate(-50%,-50%)">{icon('pin')} Показати карту</button></div>
</div></section>'''
    page(U['contacts'], 'Контакти — салон Meble Taranko у Луцьку, телефони',
         'Контакти офіційного представника Meble Taranko: (050) 053-98-88, (096) 004-98-88, mebletaranko.ua@gmail.com. Салон: Луцьк, вул. Єршова, 11, ТЦ «Глобус», 3 поверх.',
         body, active='contacts', priority='0.8')


# ---------------------------------------------------------------- SERVICE PAGES
def build_service():
    global CUR_PATH
    set_page(U['thanks']); CUR_PATH = U['thanks']
    # thanks page (no-JS form fallback)
    body = f'''<section class="nf"><div class="container container--narrow" style="display:grid;gap:22px;justify-items:center">
  <div class="form-success__ic" style="display:grid">{icon('check')}</div>
  <h1 class="h1">Дякуємо, заявку отримано!</h1>
  <p class="lead">Ми зв’яжемося з вами найближчим часом. Якщо питання термінове — телефонуйте {phone_link(0)} або {phone_link(1)}.</p>
  <div class="flex-gap" style="justify-content:center"><a class="btn" href="{r(U['catalog'])}">Повернутися до каталогу</a><a class="btn btn--ghost" href="{r(U['home'])}">На головну</a></div>
</div></section>'''
    page(U['thanks'], 'Дякуємо за заявку | Meble Taranko', 'Заявку отримано.', body, sitemap=False,
         extra_head='<meta name="robots" content="noindex">')

    # 404 (served at any depth by static hosts: links are made absolute through <base>)
    set_page('404.html')
    # styles and artwork are plain strings (no f-string brace escaping)
    css404 = """<style>
.mt404{position:relative;isolation:isolate;overflow:hidden;text-align:center;padding-block:clamp(40px,6vw,88px) clamp(64px,8vw,120px);background:radial-gradient(55% 50% at 50% 28%,var(--white) 0%,transparent 72%)}
.mt404__in{display:grid;justify-items:center;gap:20px}
.mt404__stage{width:min(600px,100%)}
.mt404__stage svg{display:block;width:100%;height:auto;overflow:visible}
.mt404__num{font-family:var(--f-display);font-weight:600;font-size:230px;font-variant-numeric:lining-nums;font-feature-settings:"lnum" 1;fill:var(--navy)}
.mt404__glare{animation:mt404Glare 6s var(--ease) infinite}
.mt404__drawer{animation:mt404Drawer 5.5s var(--ease) infinite}
.mt404__h{max-width:24ch;margin-top:4px}
.mt404__h .script{display:block;font-size:.82em;line-height:1.15;margin-top:6px}
.mt404__txt{max-width:620px}
.mt404__cta{justify-content:center;margin-top:6px}
.mt404__label{margin-top:22px}
.mt404__rooms{display:flex;flex-wrap:wrap;justify-content:center;gap:10px;max-width:760px}
.mt404__contact{display:flex;flex-wrap:wrap;align-items:center;justify-content:center;gap:10px 22px;margin-top:22px;padding-top:22px;border-top:1px solid var(--line);color:var(--muted);font-size:15px}
.mt404__contact a{display:inline-flex;align-items:center;gap:8px;font-weight:600;color:var(--ink);transition:color .2s}
.mt404__contact a:hover{color:var(--blue)}
.mt404__tel{display:inline-flex;align-items:center;gap:8px}
.mt404__contact svg{width:18px;height:18px;color:var(--teal)}
@keyframes mt404Glare{0%,55%{transform:translateX(-150px)}85%,100%{transform:translateX(150px)}}
@keyframes mt404Drawer{0%,12%{transform:translateY(0)}28%,70%{transform:translateY(9px)}86%,100%{transform:translateY(0)}}
@media (max-width:560px){.mt404__cta .btn{flex:1 1 100%}.mt404__contact{flex-direction:column;gap:8px}}
@media (prefers-reduced-motion:reduce){.mt404 *{animation:none!important;transition:none!important}.mt404__drawer{transform:translateY(9px)}.mt404__glare{transform:translateX(-20px)}}
</style>
"""
    art404 = """<svg viewBox="0 0 560 340" aria-hidden="true" focusable="false">
    <defs>
      <linearGradient id="mt404Wood" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#A8774C"/><stop offset="1" stop-color="#7C5131"/></linearGradient>
      <linearGradient id="mt404Front" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#8E5F3A"/><stop offset=".5" stop-color="#A97A4F"/><stop offset="1" stop-color="#8A5B37"/></linearGradient>
      <linearGradient id="mt404Glass" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#E1F0F1"/><stop offset=".55" stop-color="#B9D6DB"/><stop offset="1" stop-color="#8DB7C0"/></linearGradient>
      <clipPath id="mt404Oval"><ellipse cx="280" cy="128" rx="50" ry="78"/></clipPath>
    </defs>
    <ellipse cx="280" cy="330" rx="210" ry="8" fill="#0B2350" opacity=".08"/>
    <text class="mt404__num" x="146" y="226" text-anchor="middle">4</text>
    <text class="mt404__num" x="414" y="226" text-anchor="middle">4</text>
    <path d="M262 214h36l6 12h-48z" fill="#7C5131"/>
    <ellipse cx="280" cy="128" rx="62" ry="90" fill="url(#mt404Wood)"/>
    <ellipse cx="280" cy="128" rx="56" ry="84" fill="none" stroke="#C9A45C" stroke-width="2"/>
    <path d="M262 40c6-10 12-14 18-14s12 4 18 14c-6-3-12-4-18-4s-12 1-18 4z" fill="#C9A45C"/>
    <circle cx="280" cy="30" r="4" fill="#C9A45C"/>
    <ellipse cx="280" cy="128" rx="50" ry="78" fill="url(#mt404Glass)"/>
    <g clip-path="url(#mt404Oval)"><g class="mt404__glare"><path d="M250 30l26 0-60 200h-26z" fill="#fff" opacity=".55"/><path d="M286 30h10l-60 200h-10z" fill="#fff" opacity=".4"/></g></g>
    <ellipse cx="280" cy="128" rx="50" ry="78" fill="none" stroke="#5C3A21" stroke-opacity=".35" stroke-width="1.5"/>
    <rect x="128" y="226" width="304" height="12" rx="3" fill="#6E4529"/>
    <rect x="138" y="238" width="284" height="80" fill="url(#mt404Wood)"/>
    <rect x="148" y="282" width="264" height="30" rx="2" fill="url(#mt404Front)" stroke="#6E4529"/>
    <rect x="156" y="288" width="248" height="18" rx="1.5" fill="none" stroke="#C9A45C" stroke-opacity=".55"/>
    <path d="M268 297h24" stroke="#C9A45C" stroke-width="4" stroke-linecap="round"/>
    <rect x="148" y="246" width="264" height="30" rx="2" fill="#3E2615"/>
    <g class="mt404__drawer"><rect x="148" y="246" width="264" height="30" rx="2" fill="url(#mt404Front)" stroke="#6E4529"/><rect x="156" y="252" width="248" height="18" rx="1.5" fill="none" stroke="#C9A45C" stroke-opacity=".55"/><path d="M268 261h24" stroke="#C9A45C" stroke-width="4" stroke-linecap="round"/><g transform="translate(291 262) rotate(-10)"><path d="M0 0l4 10" stroke="#C9A45C" stroke-width="1.4"/><rect x="-10" y="10" width="34" height="18" rx="3" fill="#fff" stroke="#DCD3C6"/><circle cx="4" cy="13.5" r="1.4" fill="#DCD3C6"/><text x="7" y="24.5" text-anchor="middle" style="font:600 10px var(--f-body);fill:#034493">404</text></g></g>
    <path d="M146 318h22l-4 12h-14zM392 318h22l-4 12h-14z" fill="#5C3A21"/>
    <g fill="#49ABB3" opacity=".6"><circle cx="96" cy="70" r="2"/><circle cx="470" cy="54" r="1.6"/><circle cx="500" cy="118" r="1.2"/><circle cx="64" cy="138" r="1.2"/></g>
  </svg>"""
    rooms404 = ''.join(f'<a class="chip" href="{r(C.u_facet(s))}">{esc(lbl)}</a>' for s, lbl, _, _ in ROOMS)
    body404 = css404 + f'''<section class="mt404" aria-labelledby="nf-title"><div class="container mt404__in">
  <div class="mt404__stage">{art404}</div>
  <p class="eyebrow">Помилка 404</p>
  <h1 class="h1 mt404__h" id="nf-title">Перевірили всі шухляди <span class="script">— а сторінки немає</span></h1>
  <p class="lead mt404__txt">Можливо, сторінку перенесено під час оновлення сайту або посилання застаріло. Скористайтеся пошуком по колекціях чи оберіть приміщення — меблі Taranko на своїх місцях.</p>
  <div class="flex-gap mt404__cta"><button class="btn btn--lg" type="button" data-search>{icon('search')} Пошук по колекціях</button><a class="btn btn--lg btn--ghost" href="{r(U['catalog'])}">Каталог колекцій</a><a class="btn btn--lg btn--ghost" href="{r(U['home'])}">На головну</a></div>
  <p class="eyebrow mt404__label">Меблі для приміщень</p>
  <nav class="mt404__rooms" aria-label="Меблі для приміщень">{rooms404}</nav>
  <p class="mt404__contact"><span>Підкажемо по телефону:</span><span class="mt404__tel">{icon('phone')}{phone_link(0)}</span><span class="mt404__tel">{icon('phone')}{phone_link(1)}</span><a href="{r(U['contacts'])}">{icon('store')} Салон у Луцьку</a></p>
</div></section>'''
    base = '''<script>(function(){var p=location.pathname,b='/';if(/\\.github\\.io$/.test(location.hostname)){b='/'+p.split('/')[1]+'/';}document.write('<base href="'+b+'">');})();</script>'''
    page('404.html', 'Сторінку не знайдено | Meble Taranko', 'Сторінку не знайдено.', body404, sitemap=False,
         extra_head='<meta name="robots" content="noindex">')
    # patch 404: put <base> first in head
    p404 = os.path.join(ROOT, '404.html')
    h = open(p404, encoding='utf-8').read()
    h = h.replace('<meta charset="utf-8">', '<meta charset="utf-8">\n' + base, 1)
    open(p404, 'w', encoding='utf-8').write(h)


def redirect_stub(path, target_rel, title='Переадресація'):
    set_page(path)
    t = r(target_rel)
    html = f'''<!DOCTYPE html><html lang="uk"><head><meta charset="utf-8"><title>{esc(title)}</title>
<link rel="canonical" href="{SITE_URL}{target_rel}"><meta name="robots" content="noindex">
<meta http-equiv="refresh" content="0; url={t}"><script>location.replace("{t}"+location.hash)</script></head>
<body><p><a href="{t}">Перейти</a></p></body></html>'''
    write(path, html, sitemap=False)


def build_redirects():
    # site root -> /ua/ (keeps old ?collection_cat= links working)
    set_page('')
    html = '''<!DOCTYPE html><html lang="uk"><head><meta charset="utf-8"><title>Meble Taranko — офіційний представник в Україні</title>
<link rel="canonical" href="''' + SITE_URL + '''ua/"><meta http-equiv="refresh" content="0; url=ua/">
<script>location.replace("ua/"+location.search+location.hash)</script></head><body><p><a href="ua/">Meble Taranko</a></p></body></html>'''
    write('', html, sitemap=False)
    redirect_stub('catalogs/', U['catalogs'])
    redirect_stub('ua/kollektsii/page/2/', U['catalog'])
    # old module URLs -> collection page (modules section)
    for mslug, cslug in C.module_to_collection.items():
        redirect_stub(f'ua/module/{mslug}/', C.u_collection(cslug) + '#moduli')


def build_search_index():
    items = []
    for c in sorted(COLLECTIONS.values(), key=lambda x: x.order):
        items.append({'t': c.title, 'u': C.u_collection(c.slug), 'k': 'c',
                      's': ' · '.join([C.BRAND_LABEL[c.brand]] + [C.ROOM_LABEL[x] for x in (c.all_rooms or c.rooms)[:3]]),
                      'i': img_url(cover(c), 640) if cover(c) else ''})
    seen = set()
    for c in sorted(COLLECTIONS.values(), key=lambda x: (bool(x.family), x.order)):
        for m in c.modules:
            key = m['title'].strip().lower()
            if key in seen:
                continue
            seen.add(key)
            items.append({'t': m['title'], 'u': C.u_collection(c.slug) + '#moduli', 'k': 'm', 's': f'Модуль · {c.title}',
                          'i': img_url(m.get('img'), 520) if m.get('img') else ''})
    for n in C.NEWS:
        items.append({'t': n['title'], 'u': 'ua/' + n['slug'] + '/', 'k': 'n', 's': f'Новина · {n["date"]}',
                      'i': img_url(n['imgs'][0], 640) if n['imgs'] else ''})
    for key, label, url in NAV:
        items.append({'t': label, 'u': url, 'k': 'p', 's': 'Сторінка', 'i': ''})
    with open(os.path.join(ROOT, 'assets', 'search.json'), 'w', encoding='utf-8') as f:
        json.dump(items, f, ensure_ascii=False, separators=(',', ':'))


def build_seo_files():
    today = datetime.date.today().isoformat()
    urls = ''.join(f'<url><loc>{SITE_URL}{p}</loc><lastmod>{today}</lastmod><priority>{pr}</priority></url>' for p, pr in SITEMAP)
    open(os.path.join(ROOT, 'sitemap.xml'), 'w').write(
        f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>')
    open(os.path.join(ROOT, 'robots.txt'), 'w').write(f'User-agent: *\nAllow: /\nDisallow: /_build/\n\nSitemap: {SITE_URL}sitemap.xml\n')


def clean_output():
    for d in ('ua', 'catalogs'):
        p = os.path.join(ROOT, d)
        if os.path.isdir(p):
            shutil.rmtree(p)


def main():
    clean_output()
    build_home()
    build_catalog()
    for c in COLLECTIONS.values():
        build_collection(c)
    build_catalogs()
    build_news()
    build_gallery()
    build_about()
    build_contacts()
    build_service()
    build_redirects()
    build_search_index()
    build_seo_files()
    print('pages in sitemap:', len(SITEMAP))


if __name__ == '__main__':
    main()
