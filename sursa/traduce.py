"""Face versiunile în engleză (/en/) și olandeză (/nl/) din paginile românești deja generate.
Textele vin din traduceri/en.json și traduceri/nl.json, cu textul românesc drept cheie.
Ce nu are traducere rămâne în română și e afișat la final, ca să-l completăm."""
import os, re, json
from bs4 import BeautifulSoup
from unitati import unitati, inner, ATTR, LIT
from limbi import LIMBI, buton, cale_in

AICI = os.path.dirname(os.path.abspath(__file__))

TIPARE = {
    'en': [(re.compile(r'^Pornește clipul: (.*)$', re.S), r'Play video: \1'),
           (re.compile(r'^Poza (\d+) din (\d+)$'), r'Photo \1 of \2'),
           (re.compile(r'^(<a [^>]*>)Vezi traseul pe Bikemap ↗</a>$'), r'\1View the route on Bikemap ↗</a>'),
           (re.compile(r'^([\d,]+) km · ([\d.]+) m urcare$'),
            lambda m: m.group(1).replace(',', '.') + ' km · ' + m.group(2).replace('.', ',') + ' m of climbing')],
    'nl': [(re.compile(r'^Pornește clipul: (.*)$', re.S), r'Video afspelen: \1'),
           (re.compile(r'^Poza (\d+) din (\d+)$'), r'Foto \1 van \2'),
           (re.compile(r'^(<a [^>]*>)Vezi traseul pe Bikemap ↗</a>$'), r'\1Route bekijken op Bikemap ↗</a>'),
           (re.compile(r'^([\d,]+) km · ([\d.]+) m urcare$'), r'\1 km · \2 hoogtemeters')],
}


def traduce_text(t, limba, dictionar, lipsa, raporteaza=True):
    if t in dictionar:
        return dictionar[t]
    for tipar, inlocuire in TIPARE[limba]:
        if tipar.match(t):
            return tipar.sub(inlocuire, t)
    if raporteaza and re.search('[ăâîșțĂÂÎȘȚ]', t):
        lipsa.add(t)
    return t


def in_limbi(el):
    return any(p.get('class') and 'limbi' in p.get('class') for p in el.parents if p.name)


def pagina(sursa, cale, limba, dictionar, domeniu, lipsa):
    s = BeautifulSoup(open(sursa, encoding='utf-8').read(), 'html.parser')
    s.html['lang'] = limba
    locale = next(loc for l, *_, loc in LIMBI if l == limba)
    s.find('meta', property='og:locale')['content'] = locale
    url = domeniu + cale_in(limba, cale)
    if cale != '/404.html':
        s.find('link', rel='canonical')['href'] = url
        s.find('meta', property='og:url')['content'] = url

    # blocurile de text
    for u in unitati(s):
        if in_limbi(u):
            continue
        cheie = inner(u)
        # titlurile clipurilor rămân cele de pe YouTube
        eticheta = u.find(class_='clip-eticheta') is not None or 'clip-eticheta' in (u.get('class') or [])
        nou = traduce_text(cheie, limba, dictionar, lipsa, raporteaza=not eticheta)
        if nou != cheie:
            u.clear()
            for c in list(BeautifulSoup(nou, 'html.parser').contents):
                u.append(c)

    # atributele (descrieri de poze, etichete pentru cititoarele de ecran)
    for el in s.find_all(True):
        if in_limbi(el):
            continue
        for a in ATTR:
            if el.has_attr(a) and LIT.search(el[a]):
                el[a] = traduce_text(el[a], limba, dictionar, lipsa, raporteaza=(a != 'data-titlu'))
    for m in s.find_all('meta'):
        if m.get('name') == 'description' or m.get('property') in ('og:title', 'og:description'):
            m['content'] = traduce_text(m['content'], limba, dictionar, lipsa)
    s.title.string = traduce_text(s.title.string, limba, dictionar, lipsa)

    # legăturile interne duc la aceeași limbă
    for a in s.find_all('a', href=True):
        h = a['href']
        if 'limba-link' in (a.get('class') or []):
            continue
        if h.startswith('/') and not h.startswith(('//', '/assets/')) and not h.endswith(('.svg', '.xml', '.txt')):
            a['href'] = '/' + limba + h

    # butonul de limbă, cu limba curentă
    vechi = s.find('details', class_='limbi')
    vechi.replace_with(BeautifulSoup(buton(cale, limba), 'html.parser'))

    if cale == '/404.html':
        dest = os.path.join(OUT_GLOBAL, limba, '404.html')
    else:
        dest = os.path.join(OUT_GLOBAL, limba, cale.strip('/'), 'index.html')
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    open(dest, 'w', encoding='utf-8').write(str(s))


OUT_GLOBAL = ''


def main(out, domeniu, pagini):
    global OUT_GLOBAL
    OUT_GLOBAL = out
    import shutil
    for l in ('en', 'nl'):
        shutil.rmtree(os.path.join(out, l), ignore_errors=True)
    for limba in ('en', 'nl'):
        dictionar = json.load(open(os.path.join(AICI, 'traduceri', limba + '.json'), encoding='utf-8'))
        lipsa = set()
        for cale in pagini:
            sursa = os.path.normpath(os.path.join(out, cale.strip('/'), 'index.html'))
            pagina(sursa, cale, limba, dictionar, domeniu, lipsa)
        # pagina 404 în limba respectivă; site.js o arată pe adresele greșite din /en/ și /nl/
        pagina(os.path.join(out, '404.html'), '/404.html', limba, dictionar, domeniu, lipsa)
        print(f'{limba}: {len(pagini)} pagini', '' if not lipsa else f'— {len(lipsa)} texte fără traducere:')
        json.dump(sorted(lipsa), open(f'/tmp/lipsa-{limba}.json', 'w'), ensure_ascii=False)  # LIPSA_JSON
        for t in sorted(lipsa):
            print('   ', t[:120])
    # harta site-ului cu toate limbile
    with open(os.path.join(out, 'sitemap.xml'), 'w') as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
                'xmlns:xhtml="http://www.w3.org/1999/xhtml">\n')
        for p in pagini:
            alt = ''.join(f'    <xhtml:link rel="alternate" hreflang="{l}" href="{domeniu}{cale_in(l, p)}"/>\n' for l, *_ in LIMBI)
            for l, *_ in LIMBI:
                f.write(f'  <url><loc>{domeniu}{cale_in(l, p)}</loc>\n{alt}  </url>\n')
        f.write('</urlset>\n')
