"""Normalised content model built from the scraped original site (data/site.json).

Nothing here invents facts: every text comes from mebletaranko.ua. This module
only restructures, cleans typography (the original wraps whole paragraphs in
bold+italic 14pt spans) and maps old URLs to the new structure.
"""
import json
import os
import re
from bs4 import BeautifulSoup, NavigableString

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = json.load(open(os.path.join(HERE, 'data', 'site.json'), encoding='utf-8'))
ORIGIN = 'https://mebletaranko.ua'

# ---------------------------------------------------------------- company facts
COMPANY = {
    'name': 'Meble Taranko',
    'legal_claim': 'Офіційний представник фабрики «Meble Taranko» в Україні',
    'slogan': 'Марка поколінь',
    'phones': [('+380500539888', '(050) 053-98-88'), ('+380960049888', '(096) 004-98-88')],
    'email': 'mebletaranko.ua@gmail.com',
    'salon': {'city': 'Луцьк', 'street': 'вул. Єршова, 11', 'place': 'ТЦ «Глобус», 3 поверх',
              'postal': '43021',
              'map_q': 'Луцьк, вулиця Єршова 11, ТЦ Глобус'},
    'office': {'city': 'Луцьк', 'street': 'вул. Євгена Сверстюка, 1', 'place': 'офіс 316',
               'postal': '43021',
               'map_q': 'Луцьк, вулиця Євгена Сверстюка 1'},
    'socials': [('facebook', 'https://www.facebook.com/tarankolutsk', 'Facebook'),
                ('instagram', 'https://instagram.com/meble_taranko/', 'Instagram'),
                ('x', 'https://twitter.com/mebletaranko', 'X (Twitter)')],
    'rating': {'value': '4.9', 'count': 40},
    'cities': 'Луцьк, Київ, Львів, Тернопіль, Одеса, Чернівці, Ужгород, Хмельницький',
}

# ---------------------------------------------------------------- facets
# (new slug, label, original collection_cat, long title, short room word for variants)
ROOMS = [
    ('vitalnya', 'Вітальня', 'gostinaya', 'Меблі для вітальні'),
    ('spalnya', 'Спальня', 'spalnya', 'Меблі для спальні'),
    ('idalnya', 'Їдальня', 'stolovaya', 'Меблі для їдальні'),
    ('kabinet', 'Кабінет', 'kabinet', 'Меблі в кабінет'),
    ('myaki-mebli', 'М’які меблі', 'kresla-divany', 'М’які меблі: дивани та крісла'),
    ('stoly-i-stiltsi', 'Столи і стільці', 'stoly', 'Столи і стільці'),
    ('garderob', 'Гардероб', 'garderob', 'Меблі для гардеробу'),
    ('hoteli', 'Для готелів', 'dlya-gostinits', 'Меблі для готелів (HoReCa)'),
]
ROOM_BY_OLD = {r[2]: r[0] for r in ROOMS}
ROOM_LABEL = {r[0]: r[1] for r in ROOMS}

BRANDS = [
    ('taranko', 'Taranko', 'Meble Taranko — корпусні меблі з натурального дерева та шпону: класичні та сучасні колекції.'),
    ('mebin', 'Mebin', 'Польські корпусні меблі Mebin: натуральне дерево, МДФ високої щільності та металеві деталі.'),
    ('befame', 'Befame', 'М’які меблі Befame: дивани та крісла.'),
]
STYLES = [('klasyka', 'Класичні', 'Класичний'), ('suchasni', 'Сучасні', 'Сучасний')]

VARIANT_SUFFIX = {
    'gostinaya': 'vitalnya', 'spalnya': 'spalnya', 'stolovaya': 'idalnya',
    'dlya-gostinits': 'hoteli', 'garderob': 'garderob',
}
VARIANT_WORD = {'vitalnya': 'вітальня', 'spalnya': 'спальня', 'idalnya': 'їдальня',
                'hoteli': 'для готелів', 'garderob': 'гардероб'}

# rooms for Taranko "elements" (original menu group «Елементи») — category mapping only
ELEMENT_ROOMS = {
    'stulya': ['stoly-i-stiltsi', 'idalnya'], 'stoly': ['stoly-i-stiltsi', 'idalnya'],
    'kresla': ['myaki-mebli'], 'divany': ['myaki-mebli'], 'krovati': ['spalnya'],
}

# ---------------------------------------------------------------- helpers
def esc(s):
    return (str(s or '').replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
            .replace('"', '&quot;'))


def plain(html):
    return re.sub(r'\s+', ' ', BeautifulSoup(html or '', 'lxml').get_text(' ', strip=True)).strip()


def clip(text, n):
    text = re.sub(r'\s+', ' ', text or '').strip()
    if len(text) <= n:
        return text
    cut = text[:n].rsplit(' ', 1)[0].rstrip(',.;:—–- ')
    return cut + '…'


def fix_typos(t):
    t = t.replace('Польська мебліва', 'Польська меблева')
    return t


# ---------------------------------------------------------------- collections
cols_raw = DATA['collections']
order = [c['slug'] for c in DATA['collection_index']]
for s in cols_raw:
    if s not in order:
        order.append(s)

menu = DATA['menu']
style_of = {}
for slug_style, _, menu_label in STYLES:
    for it in menu.get(menu_label, []):
        style_of[it['slug']] = slug_style
elements = {it['slug'] for it in menu.get('Елементи', [])}

brand_of = {}
for it in menu.get('Mebin', []):
    brand_of[it['slug']] = 'mebin'
for s in DATA['categories'].get('mebin', []):
    brand_of[s] = 'mebin'
for it in menu.get('Befame', []):
    brand_of[it['slug']] = 'befame'
for s in DATA['categories'].get('befame', []):
    brand_of[s] = 'befame'

rooms_of = {s: [] for s in cols_raw}
for rc in DATA['room_cats']:
    room = ROOM_BY_OLD.get(rc['slug'])
    if not room:
        continue
    members = [i['slug'] for i in rc['items']] + DATA['categories'].get(rc['slug'], [])
    for s in members:
        if s in rooms_of and room not in rooms_of[s]:
            rooms_of[s].append(room)
for s, rr in ELEMENT_ROOMS.items():
    for r in rr:
        if s in rooms_of and r not in rooms_of[s]:
            rooms_of[s].append(r)


def family_of(slug):
    for suf, room in VARIANT_SUFFIX.items():
        if slug.endswith('-' + suf):
            base = slug[: -len(suf) - 1]
            if base in cols_raw:
                return base, room
    return None, None


BUY_RE = re.compile(r'(Для того,?\s*щоб?|Для того що б|Щоб)\s+(купити|придбати)|зв[’\']яжіться з нами за номером|Також пропонуємо перейти', re.I)


def clean_html(html, link_map=None, drop_buy=True, drop_h1=False, img_cb=None):
    """Normalise WordPress HTML: unwrap decorative spans/strong/em around whole
    paragraphs, remove inline styles, map links, drop 'call us' boilerplate
    (replaced by structured CTAs)."""
    b = BeautifulSoup(html or '', 'lxml')
    body = b.body or b
    for t in body.find_all(['script', 'style', 'iframe', 'form', 'noscript']):
        if t.name == 'iframe' and re.search(r'youtube|vimeo', t.get('src') or ''):
            continue
        t.decompose()
    for t in body.select('.page-thumb, .big-title, .wpcf7, .sharedaddy, .post-nav, .the_date'):
        t.decompose()
    # media: force https, drop WP cache-busters and fallback text, lazy preload
    for v in body.find_all(['video', 'audio']):
        for t in [v] + v.find_all('source'):
            if t.get('src'):
                t['src'] = re.sub(r'^http://', 'https://', t['src']).split('?_=')[0]
        for c in list(v.find_all(string=True)):
            c.extract()
        v['preload'] = 'none'
        v['controls'] = ''
        v['playsinline'] = ''
    # legacy share buttons (Facebook/Twitter/Google+ sharer links) -> remove
    for a in body.find_all('a', href=re.compile(r'sharer|twitter\.com/intent|plus\.google')):
        holder = a.find_parent('ul') or a.find_parent('li') or a
        holder.decompose()
    for t in body.find_all(True):
        for attr in [k for k in t.attrs if k.lower().startswith('on')]:
            del t[attr]
    if drop_h1:
        for h in body.find_all('h1'):
            h.decompose()
    # unwrap spans and font tags everywhere
    for t in body.find_all(['span', 'font']):
        t.unwrap()
    # lightbox links around images -> keep image only
    for a in body.find_all('a'):
        if a.find('img') and re.search(r'\.(jpe?g|png|webp)$', a.get('href') or '', re.I):
            a.unwrap()
    # paragraphs entirely wrapped in strong/em -> plain text
    for p in body.find_all(['p', 'li']):
        for _ in range(3):
            kids = [k for k in p.contents if not (isinstance(k, NavigableString) and not k.strip())]
            if len(kids) == 1 and getattr(kids[0], 'name', None) in ('strong', 'em', 'b', 'i'):
                kids[0].unwrap()
            else:
                break
        # paragraphs made of several bold/italic runs only
        inline = [k for k in p.contents if getattr(k, 'name', None) in ('strong', 'em', 'b', 'i')]
        texts = [k for k in p.contents if isinstance(k, NavigableString) and k.strip()]
        if inline and not texts and len(inline) == len([k for k in p.contents if getattr(k, 'name', None)]):
            for k in inline:
                k.unwrap()
        for k in p.find_all(['em', 'i']):
            k.unwrap()
    for t in body.find_all(True):
        for attr in ('style', 'class', 'id', 'width', 'height', 'srcset', 'sizes', 'data-rel', 'title', 'rel', 'target', 'align'):
            if attr in t.attrs and not (t.name == 'img' and attr in ('width', 'height')):
                del t.attrs[attr]
    # boilerplate purchase paragraphs
    if drop_buy:
        for p in body.find_all('p'):
            if BUY_RE.search(p.get_text(' ', strip=True)):
                p.decompose()
    # promote short standalone lines into headings / bold labels
    for p in body.find_all('p'):
        txt = p.get_text(' ', strip=True)
        if not txt:
            if not p.find('img') and not p.find('iframe'):
                p.decompose()
            continue
        strongs = p.find_all(['strong', 'b'])
        if len(txt) < 70 and not txt.endswith('.') and not p.find('img') and \
                (txt.endswith(':') or (strongs and ''.join(s.get_text() for s in strongs).strip() == txt)):
            p.name = 'h3'
            for s in p.find_all(['strong', 'b']):
                s.unwrap()
            if p.string:
                p.string = p.get_text().rstrip(':').strip()
            continue
        if not strongs:
            m = re.match(r'^([^:.!?]{3,48}):\s+(.+)$', txt)
            if m and p.find('a') is None and len(p.contents) == 1:
                p.clear()
                st = b.new_tag('strong')
                st.string = m.group(1) + ':'
                p.append(st)
                p.append(' ' + m.group(2))
    # headings in content: h1/h2 inside descriptions become h2/h3
    for h in body.find_all('h1'):
        h.name = 'h2'
    # links
    for a in body.find_all('a'):
        href = a.get('href') or ''
        new = link_map(href) if link_map else href
        if new is None:
            a.unwrap()
        else:
            a['href'] = new
            if new.startswith('http') and 'mebletaranko.ua' not in new:
                a['rel'] = 'noopener'
                a['target'] = '_blank'
    # images
    for img in body.find_all('img'):
        src = img.get('src') or ''
        if img_cb:
            res = img_cb(src, img)
            if res is None:
                img.decompose()
                continue
        img['loading'] = 'lazy'
        img['decoding'] = 'async'
        if not img.get('alt'):
            img['alt'] = ''
    for p in body.find_all('p'):
        if p.find('img') and not p.get_text(strip=True):
            p.name = 'figure'
    for t in body.find_all('div'):
        t.unwrap()
    out = body.decode_contents()
    out = fix_typos(out)
    out = re.sub(r'(<br/?>\s*){2,}', '<br/>', out)
    out = re.sub(r'\n{2,}', '\n', out)
    out = out.replace('&nbsp;', ' ')
    return out.strip()


class Collection:
    pass


COLLECTIONS = {}
for idx, slug in enumerate(order):
    r = cols_raw[slug]
    c = Collection()
    c.slug = slug
    c.order = idx
    c.raw = r
    base, vroom = family_of(slug)
    c.family = base
    c.variant_room = vroom
    title = r['title'].strip()
    if base and vroom:
        t_base = cols_raw[base]['title'].strip()
        if title == t_base:
            title = f"{t_base} {VARIANT_WORD[vroom]}"
    title = re.sub(r'\bЇдальня\b', 'їдальня', title)
    c.title = title
    c.brand = brand_of.get(slug) or (brand_of.get(base) if base else None) or 'taranko'
    c.style = style_of.get(slug) or (style_of.get(base) if base else None)
    c.is_element = slug in elements
    c.rooms = list(rooms_of.get(slug, []))
    if vroom and vroom not in c.rooms:
        c.rooms.append(vroom)
    imgs = []
    for u in ([r['main']] if r.get('main') else []) + r['gallery']:
        if u and u not in imgs:
            imgs.append(u)
    c.images = imgs
    c.modules = [m for m in r['modules'] if m.get('title')]
    c.colors = list(dict.fromkeys(r['colors']))
    c.details = list(dict.fromkeys(r['details']))
    COLLECTIONS[slug] = c

# families: parents collect their variants' rooms for display
for c in COLLECTIONS.values():
    c.variants = [v.slug for v in COLLECTIONS.values() if v.family == c.slug]
for c in COLLECTIONS.values():
    c.all_rooms = list(c.rooms)
    for v in c.variants:
        for rm in COLLECTIONS[v].rooms:
            if rm not in c.all_rooms:
                c.all_rooms.append(rm)
    if c.family and not c.style:
        c.style = COLLECTIONS[c.family].style
    # Mebin/Befame rooms from base
    if not c.all_rooms and c.brand == 'befame':
        c.all_rooms = ['myaki-mebli']
        c.rooms = ['myaki-mebli']

ROOM_ORDER = {r[0]: i for i, r in enumerate(ROOMS)}
for c in COLLECTIONS.values():
    c.rooms.sort(key=lambda x: ROOM_ORDER[x])
    c.all_rooms.sort(key=lambda x: ROOM_ORDER[x])

BRAND_LABEL = {b[0]: b[1] for b in BRANDS}
STYLE_LABEL = {s[0]: s[1] for s in STYLES}

# ---------------------------------------------------------------- URLs
def u_collection(slug):
    return f'ua/collection/{slug}/'


def u_facet(slug):
    return f'ua/kollektsii/{slug}/'


U = {
    'home': 'ua/', 'catalog': 'ua/kollektsii/', 'about': 'ua/about/', 'contacts': 'ua/contacts/',
    'gallery': 'ua/gallery/', 'news': 'ua/news/', 'catalogs': 'ua/catalogs/', 'thanks': 'ua/dyakuyemo/',
}

module_to_collection = {}
for c in COLLECTIONS.values():
    for m in c.modules:
        mu = (m.get('url') or '').rstrip('/').split('/')[-1]
        if mu and mu not in module_to_collection:
            module_to_collection[mu] = c.slug

NEWS = []
for n in DATA['news']:
    NEWS.append(n)
news_slugs = {n['slug'] for n in NEWS}
ALBUMS = DATA['albums']
album_by_url = {a['url'].rstrip('/'): a for a in ALBUMS}


def album_path(a):
    p = a['url'].split('mebletaranko.ua/')[-1].strip('/')
    return p + '/'


def map_link(href):
    """Map an original link to a path relative to site root (without leading slash).
    Returns None to unwrap links pointing to removed pages."""
    if not href:
        return None
    if href.startswith(('tel:', 'mailto:')):
        return href
    if href.startswith('#'):
        return None
    h = href.replace('http://', 'https://')
    if 'mebletaranko.ua' not in h and not h.startswith('/'):
        return href  # external
    path = re.sub(r'^https://(www\.)?mebletaranko\.ua', '', h)
    path = re.sub(r'^/(ru|ua)(?=/)', '', path)
    if re.search(r'\.(pdf)$', path, re.I):
        return ORIGIN + path if path.startswith('/') else href
    m = re.search(r'collection_cat=([\w-]+)', path)
    if m:
        cat = m.group(1)
        if cat in ROOM_BY_OLD:
            return u_facet(ROOM_BY_OLD[cat])
        if cat in ('mebin', 'befame'):
            return u_facet(cat)
        return U['catalog']
    m = re.match(r'^/collection/([^/]+)/?', path)
    if m:
        return u_collection(m.group(1)) if m.group(1) in COLLECTIONS else U['catalog']
    m = re.match(r'^/module/([^/]+)/?', path)
    if m:
        cs = module_to_collection.get(m.group(1))
        return u_collection(cs) if cs else None
    m = re.match(r'^/(about|contacts|gallery|news|catalogs|kollektsii)/?$', path)
    if m:
        return {'about': U['about'], 'contacts': U['contacts'], 'gallery': U['gallery'],
                'news': U['news'], 'catalogs': U['catalogs'], 'kollektsii': U['catalog']}[m.group(1)]
    m = re.match(r'^/gallery/(.+?)/?$', path)
    if m:
        for a in ALBUMS:
            if a['url'].rstrip('/').endswith('/gallery/' + m.group(1)):
                return album_path(a)
        return U['gallery']
    m = re.match(r'^/([^/]+)/?$', path)
    if m and m.group(1) in news_slugs:
        return f'ua/{m.group(1)}/'
    if path in ('', '/'):
        return U['home']
    return None


def collection_intro(c):
    """First meaningful paragraph of the description (plain text)."""
    html = clean_html(c.raw['desc_html'])
    b = BeautifulSoup(html, 'lxml')
    for p in b.find_all('p'):
        t = p.get_text(' ', strip=True)
        if len(t) > 60:
            return t
    return ''


CATALOGS = []
seen_pdf = {}
for cat in DATA['catalogs']:
    if cat['pdf'] in seen_pdf:
        # the original lists the same PDF twice (2022 and "2024"); keep the newer label once
        prev = seen_pdf[cat['pdf']]
        if re.search(r'20\d\d', cat['title']) and re.search(r'20\d\d', prev['title']) and \
                re.search(r'20\d\d', cat['title']).group(0) > re.search(r'20\d\d', prev['title']).group(0):
            prev['title'] = cat['title']
        continue
    item = dict(cat)
    item['group'] = {'Каталоги коллекций Таранко': 'Каталоги колекцій', 'Загальні каталоги': 'Загальні каталоги',
                     'Ткани Таранко': 'Тканини'}.get(cat['group'], cat['group'])
    seen_pdf[cat['pdf']] = item
    CATALOGS.append(item)


def all_image_requests():
    """(url, profile) for every image used on the site."""
    req = []
    for u in DATA['slides']:
        req.append((u, 'hero'))
    for c in COLLECTIONS.values():
        for u in c.images:
            req.append((u, 'photo'))
        for m in c.modules:
            if m.get('img'):
                req.append((m['img'], 'module'))
        for u in c.colors + c.details:
            req.append((u, 'photo'))
    for n in NEWS:
        for u in n['imgs']:
            if u:
                req.append((u, 'photo'))
    for a in ALBUMS:
        for u in a['imgs']:
            req.append((u, 'photo'))
        if a.get('cover'):
            req.append((a['cover'], 'photo'))
    for cat in CATALOGS:
        if cat.get('cover'):
            req.append((cat['cover'], 'cover'))
    req.append(('http://mebletaranko.ua/wp-content/uploads/2015/08/DSC_3568-a-do-druku.jpg', 'photo'))
    req.append(('https://mebletaranko.ua/wp-content/themes/main/img/initial.jpg', 'photo'))
    out, seen = [], set()
    for u, p in req:
        u = u.replace('http://', 'https://')
        if (u, p) not in seen:
            seen.add((u, p))
            out.append((u, p))
    return out
