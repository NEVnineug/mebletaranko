"""Scrape mebletaranko.ua (UA version) into structured JSON."""
import json, os, re, sys, time, urllib.request
from urllib.parse import urlparse, parse_qs
from bs4 import BeautifulSoup

BASE = 'https://mebletaranko.ua'
OUT = sys.argv[1]
CACHE = os.path.join(OUT, 'cache')
os.makedirs(CACHE, exist_ok=True)


def fetch(url):
    key = re.sub(r'[^a-zA-Z0-9]+', '_', url.replace(BASE, ''))[:180] or 'root'
    path = os.path.join(CACHE, key + '.html')
    if os.path.exists(path):
        return open(path, encoding='utf-8').read()
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) Chrome/120'})
            with urllib.request.urlopen(req, timeout=60) as r:
                html = r.read().decode('utf-8', 'replace')
            break
        except urllib.error.HTTPError as e:
            if e.code == 404:
                html = ''
                break
            time.sleep(2 * (attempt + 1))
        except Exception:
            time.sleep(2 * (attempt + 1))
    else:
        html = ''
    open(path, 'w', encoding='utf-8').write(html)
    time.sleep(0.15)
    return html


def soup(url):
    return BeautifulSoup(fetch(url), 'lxml')


def slug_of(url):
    m = re.search(r'/collection/([^/]+)/?', url or '')
    return m.group(1) if m else None


def best_src(img):
    """Largest image from srcset or src."""
    if img is None:
        return None
    best, bw = img.get('data-src') or img.get('src'), 0
    ss = img.get('srcset') or ''
    for part in ss.split(','):
        p = part.strip().split()
        if len(p) == 2 and p[1].endswith('w'):
            w = int(p[1][:-1])
            if w > bw:
                best, bw = p[0], w
    return best


def text(el):
    return re.sub(r'\s+', ' ', el.get_text(' ', strip=True)).strip() if el else ''


# ---------- menu: style groups + brand groups ----------
home = soup(BASE + '/ua/')
menu = {}
nav = home.select_one('header nav')
for li in nav.select('li.menu-item-has-children > a'):
    label = text(li)
    sub = li.find_next_sibling('ul')
    if not sub:
        continue
    items = []
    for a in sub.find_all('a', recursive=True):
        s = slug_of(a.get('href'))
        if s:
            items.append({'slug': s, 'title': text(a)})
    menu[label] = items

# home catalog menu (room categories)
room_cats = []
for li in home.select('.catalog-menu > ul > li'):
    a = li.find('a')
    q = parse_qs(urlparse(a['href']).query).get('collection_cat', [''])[0]
    room_cats.append({'slug': q, 'title': text(a),
                      'items': [{'slug': slug_of(x['href']), 'title': text(x)} for x in li.select('ul a')]})

slides = [i.get('data-src') for i in home.select('.ls-slide img.ls-bg')]
recommended = []
for gi in home.select('.grid-item'):
    a = gi.select_one('a.rec-info')
    recommended.append({'slug': slug_of(a['href']), 'title': text(a.find('h2')), 'img': best_src(gi.find('img'))})

# ---------- all collections from /kollektsii/ pagination ----------
coll_index = []
page = 1
while True:
    url = BASE + ('/ua/kollektsii/' if page == 1 else f'/ua/collection/page/{page}/')
    b = soup(url)
    found = 0
    for h in b.select('#site-content h2'):
        a = h.find('a')
        if not a or not slug_of(a.get('href')):
            continue
        li = h.find_parent('li')
        coll_index.append({'slug': slug_of(a['href']), 'title': text(a), 'thumb': best_src(li.find('img')) if li else None})
        found += 1
    if not found or page > 20:
        break
    page += 1
print('collections in index:', len(coll_index), file=sys.stderr)

# ---------- category pages ----------
cat_slugs = [c['slug'] for c in room_cats] + ['mebin', 'befame', 'galameble']
categories = {}
for cs in cat_slugs:
    members = []
    page = 1
    while True:
        url = BASE + (f'/ua/page/{page}/' if page > 1 else '/ua/') + f'?collection_cat={cs}'
        b = soup(url)
        found = 0
        for h in b.select('#site-content h2'):
            a = h.find('a')
            if a and slug_of(a.get('href')):
                members.append(slug_of(a['href']))
                found += 1
        if not found or page > 15:
            break
        page += 1
    categories[cs] = members
    print('cat', cs, len(members), file=sys.stderr)

# ---------- collection pages ----------
all_slugs = []
for s in [c['slug'] for c in coll_index] + [i['slug'] for v in menu.values() for i in v] + \
         [i['slug'] for c in room_cats for i in c['items']] + [m for v in categories.values() for m in v]:
    if s and s not in all_slugs:
        all_slugs.append(s)

collections = {}
for s in all_slugs:
    b = soup(f'{BASE}/ua/collection/{s}/')
    c = b.select_one('#collection-single')
    if not c:
        print('MISSING', s, file=sys.stderr)
        continue
    title = text(c.select_one('h1.collect-title'))
    info = c.select_one('.collect-info')
    gallery = []
    for img in c.select('#collect-imgs img'):
        u = best_src(img)
        if u and u not in gallery:
            gallery.append(u)
    main_img = best_src(c.select_one('#collect-thumb img'))
    modules = []
    for li in c.select('#tab-modules .module-item'):
        a = li.select_one('h2 a')
        specs, dims = [], []
        lists = li.select('ul.mib_list')
        for ul in lists:
            target = dims if 'first' not in (ul.get('class') or []) else specs
            for item in ul.find_all('li'):
                bb = item.find('b')
                k = text(bb).rstrip(':') if bb else ''
                if bb:
                    bb.extract()
                target.append([k, text(item)])
        img = li.select_one('.module-img img')
        modules.append({'title': text(a), 'url': a['href'] if a else None,
                        'img': best_src(img), 'thumb': img.get('src') if img else None,
                        'specs': specs, 'dims': dims})
    colors = [a.get('href') for a in c.select('#tab-color a')]
    colors += [best_src(i) for i in c.select('#tab-color img') if not i.find_parent('a')]
    details = [a.get('href') for a in c.select('#tab-furniture a')]
    details += [best_src(i) for i in c.select('#tab-furniture img') if not i.find_parent('a')]
    tabs = [text(a) for a in c.select('#tabs a')]
    meta_desc = b.find('meta', attrs={'name': 'description'})
    collections[s] = {
        'slug': s, 'title': title,
        'desc_html': info.decode_contents() if info else '',
        'main': main_img, 'gallery': gallery, 'modules': modules,
        'colors': [x for x in colors if x], 'details': [x for x in details if x],
        'tabs': tabs,
        'meta_title': text(b.find('title')),
        'meta_desc': meta_desc.get('content') if meta_desc else '',
    }
print('collections scraped:', len(collections), file=sys.stderr)

# ---------- news ----------
news = []
page = 1
seen = set()
while True:
    b = soup(BASE + '/ua/news/' + (f'page/{page}/' if page > 1 else ''))
    found = 0
    for h in b.select('#site-content h2'):
        a = h.find('a')
        if not a or a['href'] in seen:
            continue
        li = h.find_parent('li')
        date = text(li.select_one('.the_date')) if li else ''
        seen.add(a['href'])
        news.append({'url': a['href'], 'title': text(a), 'date': date})
        found += 1
    if not found or page > 20:
        break
    page += 1
for n in news:
    b = soup(n['url'])
    sc = b.select_one('#site-content')
    for t in sc(['script', 'style', 'form']):
        t.decompose()
    for t in sc.select('.wpcf7, .breadcrumbs, #breadcrumbs, .share, .post-nav'):
        t.decompose()
    h1 = sc.find('h1')
    body = None
    for sel in ['.entry-content', '.post-content', '.single-content', '.news-content', 'article']:
        body = sc.select_one(sel)
        if body:
            break
    if body is None and h1:
        body = h1.find_parent('div')
    n['h1'] = text(h1)
    n['html'] = body.decode_contents() if body else ''
    n['imgs'] = [best_src(i) for i in (body.find_all('img') if body else [])]
    md = b.find('meta', attrs={'name': 'description'})
    n['meta_desc'] = md.get('content') if md else ''
    n['slug'] = n['url'].rstrip('/').split('/')[-1]
print('news:', len(news), file=sys.stderr)

# ---------- gallery ----------
albums = []
b = soup(BASE + '/ua/gallery/')
for li in b.select('#site-content li'):
    a = li.find('a', href=re.compile(r'/gallery/[^/]+/'))
    if not a:
        continue
    h = li.find('h2')
    date = text(li.select_one('.album-date'))
    kind = 'video' if li.select_one('.album-video') else 'photo'
    albums.append({'url': a['href'], 'title': text(h) or text(a), 'date': date, 'kind': kind,
                   'cover': best_src(li.find('img'))})
for al in albums:
    b = soup(al['url'])
    sc = b.select_one('#site-content')
    imgs = []
    for a in sc.find_all('a', href=re.compile(r'\.(jpe?g|png|webp)$', re.I)):
        if a['href'] not in imgs:
            imgs.append(a['href'])
    if not imgs:
        for i in sc.find_all('img'):
            u = best_src(i)
            if u and u not in imgs:
                imgs.append(u)
    videos = [f.get('src') for f in sc.find_all('iframe') if 'youtube' in (f.get('src') or '') or 'vimeo' in (f.get('src') or '')]
    al['imgs'] = imgs
    gt = sc.select_one('#gallery-text')
    al['text_html'] = gt.decode_contents() if gt else ''
    al['videos'] = videos
    al['slug'] = al['url'].rstrip('/').split('/')[-1]
print('albums:', len(albums), file=sys.stderr)

# ---------- catalogs ----------
catalogs = []
b = soup(BASE + '/catalogs/')
group = ''
for el in b.select_one('#site-content').find_all(['h1', 'li']):
    if el.name == 'h1':
        group = text(el)
        continue
    a = el.find('a', href=re.compile(r'\.pdf', re.I))
    h3 = el.find('h3')
    if h3:
        catalogs.append({'group': group, 'title': text(h3), 'pdf': a['href'] if a else None,
                         'cover': best_src(el.find('img'))})

# ---------- static pages ----------
def page_html(url):
    b = soup(url)
    sc = b.select_one('#site-content')
    for t in sc(['script', 'style', 'form']):
        t.decompose()
    return sc.decode_contents()

data = {
    'menu': menu, 'room_cats': room_cats, 'categories': categories,
    'slides': slides, 'recommended': recommended,
    'collection_index': coll_index, 'collections': collections,
    'news': news, 'albums': albums, 'catalogs': catalogs,
    'about_html': page_html(BASE + '/ua/about/'),
    'contacts_html': page_html(BASE + '/ua/contacts/'),
}
json.dump(data, open(os.path.join(OUT, 'site.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('done', file=sys.stderr)
