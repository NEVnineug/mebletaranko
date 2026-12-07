"""Download every image used by the site from the original and convert it to
responsive WebP variants in assets/media/. Writes data/media.json:
{url: {"w": native_w, "h": native_h, "v": {width: "assets/media/file.webp"}}}
Run: python3 _build/media.py   (idempotent; cached downloads live in _build/.cache)
"""
import hashlib
import json
import os
import re
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor, as_completed

from PIL import Image, ImageOps

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from content import all_image_requests  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CACHE = os.path.join(HERE, '.cache', 'img')
OUT = os.path.join(ROOT, 'assets', 'media')
MAP = os.path.join(HERE, 'data', 'media.json')
os.makedirs(CACHE, exist_ok=True)
os.makedirs(OUT, exist_ok=True)

PROFILES = {
    'hero': ([960, 1600, 2000], 70),
    'photo': ([640, 1280], 68),
    'module': ([520], 76),
    'cover': ([420], 74),
}


def key(url):
    return hashlib.sha1(url.encode()).hexdigest()[:8]


def cache_path(url):
    ext = os.path.splitext(url.split('?')[0])[1].lower() or '.img'
    return os.path.join(CACHE, key(url) + ext)


def download(url):
    path = cache_path(url)
    if os.path.exists(path) and os.path.getsize(path) > 0:
        return url, path
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) Chrome/120'})
            with urllib.request.urlopen(req, timeout=90) as r:
                data = r.read()
            with open(path, 'wb') as f:
                f.write(data)
            return url, path
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return url, None
        except Exception:
            pass
    return url, None


def base_name(url):
    n = os.path.splitext(os.path.basename(url.split('?')[0]))[0]
    n = re.sub(r'-\d+x\d+$', '', n)
    n = re.sub(r'[^a-zA-Z0-9]+', '-', n).strip('-').lower()[:40] or 'img'
    return n


def convert(url, path, profile):
    widths, q = PROFILES[profile]
    try:
        im = Image.open(path)
        im = ImageOps.exif_transpose(im)
    except Exception as e:
        return url, profile, None
    if im.mode in ('P', 'LA', 'RGBA'):
        bg = Image.new('RGB', im.size, (255, 255, 255))
        im = im.convert('RGBA')
        bg.paste(im, mask=im.split()[-1])
        im = bg
    else:
        im = im.convert('RGB')
    W, H = im.size
    targets = sorted({min(w, W) for w in widths})
    out = {}
    name = f'{base_name(url)}-{key(url)}'
    for w in targets:
        fn = f'{name}-{w}.webp'
        dst = os.path.join(OUT, fn)
        if not os.path.exists(dst):
            h = round(H * w / W)
            img = im if w == W else im.resize((w, h), Image.LANCZOS)
            img.save(dst, 'WEBP', quality=q, method=5)
        out[w] = 'assets/media/' + fn
    return url, profile, {'w': W, 'h': H, 'v': out}


def main():
    reqs = all_image_requests()
    urls = sorted({u for u, _ in reqs})
    print('images:', len(urls), 'requests:', len(reqs), flush=True)
    paths = {}
    with ThreadPoolExecutor(8) as ex:
        futs = [ex.submit(download, u) for u in urls]
        for i, f in enumerate(as_completed(futs)):
            u, p = f.result()
            paths[u] = p
            if i % 200 == 0:
                print('downloaded', i, flush=True)
    missing = [u for u, p in paths.items() if not p]
    print('missing:', len(missing), missing[:10], flush=True)
    result = {}
    if os.path.exists(MAP):
        result = json.load(open(MAP))
    with ProcessPoolExecutor(os.cpu_count() or 4) as ex:
        futs = [ex.submit(convert, u, paths[u], p) for u, p in reqs if paths.get(u)]
        for i, f in enumerate(as_completed(futs)):
            u, p, info = f.result()
            if info:
                ent = result.setdefault(u, {'w': info['w'], 'h': info['h'], 'v': {}})
                ent['v'].update({str(k): v for k, v in info['v'].items()})
            if i % 300 == 0:
                print('converted', i, flush=True)
    json.dump(result, open(MAP, 'w'), indent=0, sort_keys=True)
    used = {f for e in result.values() for f in e['v'].values()}
    for fn in os.listdir(OUT):
        if 'assets/media/' + fn not in used:
            os.remove(os.path.join(OUT, fn))
    print('done; entries:', len(result))


if __name__ == '__main__':
    main()
