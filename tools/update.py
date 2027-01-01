#!/usr/bin/env python3
"""Keeps The Late Movie's lists fresh. Run from the top of this repository:

  python3 tools/update.py find    look for new songs; writes tools/new.json to read through and trim
  python3 tools/update.py dead    find videos that were taken down or can't be embedded; writes tools/dead.json
  python3 tools/update.py save    put new.json in, take dead.json out, check everything and raise the version

Nothing changes on the TV until the result is committed and pushed.
"""
import datetime, html, io, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor as Pool
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, 'tools')
from rules import BAD, LIVE, MARK, REUP, LAB, MLAB, METAL, MET2

TODAY = datetime.date.today(); YEAR = TODAY.year
UA = {'User-Agent': 'Mozilla/5.0 (compatible; list-reader/1.0)'}
YT = {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/126 Safari/537.36', 'Accept-Language': 'en-CA,en', 'Cookie': 'CONSENT=YES+1'}
FILES = {'music': 'songs', 'movies': 'films', 'crafts': 'shows', 'archive': 'shows', 'xtreme': 'shows', 'fire': 'shows'}
norm = lambda s: re.sub(r'[\W_]', '', s.lower().replace('$', 's'))
lead = lambda a: re.split(r' (?:featuring|feat\.?|ft\.?|and|with|&|x|\+) |, | / ', a, flags=re.I)[0].strip()
load = lambda k: json.load(open(k + '.json', encoding='utf8'))

def get(url, headers=UA, tries=3):
    for k in range(tries):
        try: return urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=25).read().decode('utf8', 'replace')
        except Exception as e: err = e; time.sleep(4 * (k + 1))
    print('  could not read', url.split('?')[0], err); return ''

def text(h):
    b = re.sub(r'<(script|style|svg)[\s\S]*?</\1>', '', h)
    b = re.sub(r'<br ?/?>|</p>|</h\d>|</div>|</li>|</span>', '\n', b)
    return re.sub(r'\s*\n\s*', '\n', html.unescape(re.sub(r'<[^>]+>', '', b)))

# ---------- Where songs come from. Each gives [kind, year, artist, song]. ----------
def stereogum(weeks=8):
    """The 5 Best Songs of the Week, for the last couple of months, as some videos turn up late."""
    h = get('https://stereogum.com/category/lists/the-5-best-songs-of-the-week')
    posts = sorted(set(re.findall(r'href="(/(\d+)/[^"#]*5-best-songs[^"#]*)"', h)), key=lambda x: -int(x[1]))[:weeks]
    for u, _ in posts:
        p = get('https://stereogum.com' + u); d = re.search(r'published_time"[^>]*content="(20\d\d)', p)
        for m in re.finditer(r'^([^\n"“”]{1,70}?) ?[-–—] ?["“]([^\n"“”]{1,80})["”]', text(p), re.M):
            yield ['critic', YEAR if not d or int(d[1]) < YEAR - 1 else int(d[1]), re.sub(r'^[1-5]\.? ?(?=[^\W\d_])(?!hollis|batz)', '', m[1]).strip(), m[2]]
        time.sleep(.5)

def gorilla():
    """Gorilla vs. Bear's songs of the year. The new list comes out in December."""
    for y in (YEAR - 1, YEAR):
        for m in re.finditer(r'^\s*(?:\d{1,2}[.):]?\s*)?([^|\n]{2,60}?) \| ([^\n|]{1,80})$', text(get(f'https://www.gorillavsbear.net/gorilla-vs-bears-songs-of-{y}/', tries=1)), re.M):
            if not re.search('remix|gorilla', m[0], re.I): yield ['critic', y, m[1].title() if m[1].isupper() else m[1], m[2]]

def wiki(title):
    for k in range(4):
        w = get('https://en.wikipedia.org/w/index.php?action=raw&title=' + urllib.parse.quote(title.replace(' ', '_')), tries=1)
        m = re.match(r'#redirect\s*\[\[(.+?)\]\]', w, re.I)
        if m: title = m[1]
        elif w: return re.sub(r'<ref[^>]*/>|<ref[\s\S]*?</ref>', '', w)
        time.sleep(8)
    return ''

def link(s):
    s = re.sub(r'\[\[(?:[^\]|]*\|)?([^\]]*)\]\]', r'\1', s); s = re.sub(r'\{\{sortname\|([^|}]*)\|([^|}]*)[^}]*\}\}', r'\1 \2', s)
    return re.sub(r"'''?|\{\{[^}]*\}\}|<[^>]*>|[†‡*]", '', s).strip(' "|')

def charts():
    """Billboard's yearly hits and country number ones, through Wikipedia."""
    for kind, page in (('hit', 'List of Billboard Hot 100 top-ten singles in {}'), ('hit', 'Billboard Year-End Hot 100 singles of {}'), ('country', 'List of Billboard number-one country songs of {}')):
        for y in (YEAR - 1, YEAR):
            w = wiki(page.format(y)); time.sleep(2)
            for row in re.split(r'\n\|-+', w)[1:]:
                m = re.search(r'"((?:\[\[[^\]]+\]\]|[^"\n|])+)"[^\n|]*(?:\|\||\n[|!])\s*(?:(?:rowspan|style|align|data)[^|\n]*\|(?!\|))?\s*([^\n]+)', row)
                if m:
                    a = link(re.split(r'\|\|', m[2])[0])
                    if a and not re.match(r'^[\d\W]+$', a): yield [kind, y, a, link(m[1])]

def fantano():
    """Anthony Fantano's Loved List: albums he gave 8 or more. No song named, so any new video by that act will do."""
    for y in ((YEAR - 1, YEAR) if TODAY.month < 3 else (YEAR,)):
        t = text(get(f'https://theneedledrop.com/loved-list/{y}/', tries=1)); t = t[t.find(f'Loved List {y}'):]
        for m in re.finditer(r'^(.{2,60}?) [-–—] (.{1,80})$', t, re.M): yield ['critic', y, m[1].strip(), '']

# ---------- Finding the official video ----------
def walk(o, out):
    if isinstance(o, dict):
        v = o.get('videoRenderer')
        if v:
            try: out.append((v['videoId'], v['title']['runs'][0]['text'], v.get('lengthText', {}).get('simpleText', '?'), v['ownerText']['runs'][0]['text'], ' '.join(b['metadataBadgeRenderer'].get('style', '') for b in v.get('ownerBadges', [])), v.get('viewCountText', {}).get('simpleText', ''), v.get('publishedTimeText', {}).get('simpleText', '')))
            except Exception: pass
        for x in o.values(): walk(x, out)
    elif isinstance(o, list):
        for x in o: walk(x, out)

def search(q):
    h = get('https://www.youtube.com/results?search_query=' + urllib.parse.quote(q), YT); out = []
    m = re.search(r'ytInitialData = (\{.*?\});</script>', h, re.S)
    if m: walk(json.loads(m[1]), out)
    return out[:14]

def months(p):
    m = re.search(r'(\d+) ?(year|yr|y|month|mo|week|wk|w|day|d|hour|hr|h|min)', p)
    return 999 if not m else int(m[1]) * (12 if m[2][0] == 'y' else 1 if m[2][:2] == 'mo' else 0)

def secs(l):
    return sum(int(x) * 60 ** k for k, x in enumerate(reversed(l.split(':')))) if re.match(r'^[\d:]+$', l) else 0

def official(c, used):
    kind, year, artist, song = c; a = lead(artist); ba = norm(a)
    if len(ba) < 2 or METAL.search(a) or MET2.search(a): return None
    for i, t, l, ch, badge, views, age in search(f'{a} {song} official video'):
        w = int(re.sub(r'\D', '', views) or 0); n = months(age); nt = norm(html.unescape(t))
        if i in used or not 100 <= secs(l) <= 540 or n > (YEAR - year) * 12 + TODAY.month + 3 or any(r.search(t) for r in (BAD, LIVE, REUP)) or 'Topic' in ch or MLAB.search(ch + t) or not MARK.search(t): continue
        nc = re.sub('(vevo|official|music|band|tv|channel)+$', '', norm(ch)); same = nc in (ba, re.sub('^the', '', ba)) or len(ba) > 6 and ba in nc
        first = norm(re.split(r'\s[-–—|:]+\s|["“]| (?:feat|ft)\.? ', t)[0]); trusted = 'ARTIST' in badge or 'VERIF' in badge or 'VEVO' in ch
        if not (same and (trusted or w > 20000) or LAB.search(ch) and (trusted or w > 20000) and first.startswith(ba) and (len(ba) > 4 or first == ba)): continue
        if song and norm(song)[:12] not in nt: continue
        if not song and (n >= (YEAR - year) * 12 + TODAY.month or not first.startswith(ba)): continue
        return [kind, artist if song else a, song or title(t, a), secs(l), i, year], t, ch
    return None

def title(t, a):
    s = html.unescape(t)
    for _ in range(3): s = re.sub(r'\s*[\(\[][^()\[\]]*(official|video|\bHD\b|4k|\bMV\b)[^()\[\]]*[\)\]]', '', s, flags=re.I)
    s = re.sub(r'\s*[-–—|:]?\s*(the )?official (music )?(video|clip).*$', '', s, flags=re.I)
    s = re.sub('^' + re.escape(a) + r'\s*(?:[-–—:|]\s*|(?=["“‘\']))', '', s, flags=re.I)
    return re.sub('^["“‘\'](.+)["”’\']$', r'\1', s.strip()).strip(' -–—|')

def moving(i):
    """False for a still picture with a song behind it, going by three frames from the video."""
    try:
        from PIL import Image, ImageChops, ImageStat
        im = [Image.open(io.BytesIO(urllib.request.urlopen(f'https://i.ytimg.com/vi/{i}/{k}.jpg', timeout=10).read())).convert('RGB').resize((60, 45)) for k in (1, 2, 3)]
        return max(sum(ImageStat.Stat(ImageChops.difference(im[a], im[b])).mean) / 3 for a, b in ((0, 1), (1, 2), (0, 2))) >= 4.5
    except ImportError: sys.exit('Needs Pillow: pip install pillow')
    except Exception: return True

def plays(i):
    """200 plays, 401 no embedding, 403 private, 404 or 400 gone, 0 couldn't tell."""
    for k in range(2):
        try: urllib.request.urlopen(f'https://www.youtube.com/oembed?format=json&url=https://www.youtube.com/watch?v={i}', timeout=12); return 200
        except urllib.error.HTTPError as e:
            if e.code in (400, 401, 403, 404): return e.code
        except Exception: pass
        time.sleep(1 + k)
    return 0

def find():
    songs = load('music')['songs']; used = {s[4] for s in songs}; have = {(norm(lead(s[1])), norm(s[2])[:12]) for s in songs}; count = {}
    for s in songs: count[norm(lead(s[1]))] = count.get(norm(lead(s[1])), 0) + 1
    todo = {}
    for src in (stereogum, gorilla, charts, fantano):
        got = list(src()); print(f'{src.__name__}: {len(got)} listed'); 
        if not got and src is not gorilla: print('  WARNING: nothing found, the page may have changed')
        for k, y, a, s in got:
            s = re.sub(r'\s*[\(\[]?\b(feat|ft)\b.*$', '', s, flags=re.I).strip(' "“”‘’'); key = (norm(lead(a)), norm(s)[:12])
            if not key[0] or key in have or any(h[0] == key[0] and s and h[1] and (h[1].startswith(key[1]) or key[1].startswith(h[1])) for h in have if h[0] == key[0]) or count.get(key[0], 0) >= 14: continue
            todo.setdefault(key, [k, y, a, s])
    print(len(todo), 'to look up'); new = []
    with Pool(5) as p: hits = [h for h in p.map(lambda c: official(c, used), todo.values()) if h]
    seen = set()
    for (row, t, ch) in hits:
        key = (norm(lead(row[1])), norm(row[2])[:12])
        if row[4] in seen or key in have or not row[2]: continue
        seen.add(row[4]); have.add(key); new.append((row, t, ch))
    with Pool(12) as p: ok = list(p.map(lambda x: plays(x[0][4]) == 200 and moving(x[0][4]), new))
    new = [x for x, good in zip(new, ok) if good]
    json.dump([x[0] for x in new], open('tools/new.json', 'w', encoding='utf8'), ensure_ascii=False, indent=0)
    for row, t, ch in new: print(f'  {row[0]:8}{row[5]}  {row[1]} | {row[2]}   <- {t} [{ch}]')
    print(len(new), 'new songs in tools/new.json. Read through them and delete any that are wrong, live, metal or a different act with the same name.')

def every():
    m, f, c, a, x, b = (load(k) for k in FILES)
    return [s[4] for s in m['songs']] + [i for y in f['films'] for p in y['v'] for i in p[1:]] + [i for s in f['series'] + c['shows'] + a['shows'] + x['shows'] + b['shows'] for e in s['e'] for i in e[3:]]

def dead():
    l = sorted(set(every())); t = time.time()
    with Pool(40) as p: first = dict(zip(l, p.map(plays, l)))
    bad = [i for i in l if first[i] in (400, 401, 403, 404)]; unsure = sum(first[i] == 0 for i in l)
    print(len(l), 'videos checked in', round(time.time() - t), 's;', len(bad), 'look gone;', unsure, 'could not be checked')
    if len(bad) > len(l) * .04 or unsure > len(l) * .05: sys.exit('That is too many to believe. YouTube is probably turning us away. Nothing written; try again later.')
    time.sleep(10)
    with Pool(5) as p: bad = [i for i, r in zip(bad, p.map(plays, bad)) if r in (400, 401, 403, 404)]
    json.dump(bad, open('tools/dead.json', 'w'), indent=0); print(len(bad), 'gone for sure, in tools/dead.json')

def write(k, j):
    key = FILES[k]; rows = lambda l: '[\n' + ',\n'.join(json.dumps(x, ensure_ascii=False, separators=(',', ':')) for x in l) + '\n]'
    parts = [f'"{a}":{rows(b) if isinstance(b, list) else json.dumps(b, ensure_ascii=False)}' for a, b in j.items()]
    open(k + '.json', 'w', encoding='utf8').write('{' + ',\n'.join(parts) + '}\n')

def save():
    read = lambda f: json.load(open(f, encoding='utf8')) if os.path.exists(f) else []
    new, gone = read('tools/new.json'), set(read('tools/dead.json')); v = json.load(open('version.json')); note = []
    stamp = int(TODAY.strftime('%Y%m%d')) * 100 + 1
    m = load('music'); before = len(m['songs']); ids = {s[4] for s in m['songs']}
    m['songs'] = [s for s in m['songs'] if s[4] not in gone and (s[5] >= YEAR - 10 or (s + [''] * 8)[7] in ('ambient', 'jazz'))]; out = before - len(m['songs']) # quiet music can be any age
    kinds = json.load(open('tools/styles.json', encoding='utf8')) # act: rock, rap, rnb, country, dance, pop, folk, jazz or ambient, for the themed hours
    style = lambda s: 'country' if s[0] == 'country' else kinds.get(lead(s[1]), '')
    add = [s[:6] + [int(TODAY.strftime('%Y%m%d'))] + ([style(s)] if style(s) else []) for s in new if s[4] not in ids]
    plain = sorted({lead(s[1]) for s in add if len(s) < 8})
    if plain: print('No style yet (add to tools/styles.json and to the songs):', ', '.join(plain))
    m['songs'] += add
    f = load('movies'); old = json.dumps([f['films'], f['series']]); films = []
    for x in f['films']: # a film goes only when a whole part has no copies left
        x['v'] = [[p[0]] + [i for i in p[1:] if i not in gone] for p in x['v']]
        if all(len(p) > 1 for p in x['v']): films.append(x)
        else: note.append(f"{x['t']} ({x['y']}) is gone")
    f['films'] = films
    def eps(l):
        for s in l: s['e'] = [e[:3] + [i for i in e[3:] if i not in gone] for e in s['e']]; s['e'] = [e for e in s['e'] if len(e) > 3]
        return [s for s in l if s['e']]
    f['series'] = eps(f['series']); c = load('crafts'); oldc = json.dumps(c['shows']); c['shows'] = eps(c['shows']); a = load('archive'); olda = json.dumps(a['shows']); a['shows'] = eps(a['shows']); x = load('xtreme'); oldx = json.dumps(x['shows']); x['shows'] = eps(x['shows']); b = load('fire'); oldb = json.dumps(b['shows']); b['shows'] = eps(b['shows'])
    changed = {'music': bool(add or out), 'movies': json.dumps([f['films'], f['series']]) != old, 'crafts': json.dumps(c['shows']) != oldc, 'archive': json.dumps(a['shows']) != olda, 'xtreme': json.dumps(x['shows']) != oldx, 'fire': json.dumps(b['shows']) != oldb}
    say = {'music': f"{len(add)} new song{'s' * (len(add) != 1)} on Channel 5" if add else '', 'movies': '', 'crafts': '', 'archive': '', 'xtreme': '', 'fire': ''}
    for k, j in (('music', m), ('movies', f), ('crafts', c), ('archive', a), ('xtreme', x), ('fire', b)):
        if not changed[k]: continue
        j['v'] = v[k] = max(stamp, v[k] + 1); j['say'] = say[k]; write(k, j)
    json.dump(v, open('version.json', 'w')); check()
    for f_ in ('tools/new.json', 'tools/dead.json'):
        if os.path.exists(f_): os.remove(f_)
    print(f"Songs: {len(add)} in, {out} out, {len(m['songs'])} now. Films: {len(f['films'])}.", '; '.join(note)); print('Changed:', [k for k in changed if changed[k]] or 'nothing')

def check():
    """The same tests the app makes, using the app's own code: tools/lists.js is a copy of it."""
    import subprocess
    r = subprocess.run(['node', 'tools/check.js'], capture_output=True, text=True); print(r.stdout.strip(), r.stderr.strip())
    if r.returncode: sys.exit('The app would refuse these lists. Do not push them.')

if __name__ == '__main__':
    {'find': find, 'dead': dead, 'save': save, 'check': check}[sys.argv[1] if len(sys.argv) > 1 else 'check']()
