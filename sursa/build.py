"""Generează paginile site-ului transalpin.ro în folderul ../site.
Paginile au antet, subsol și banner comune; conținutul fiecărei pagini e mai jos."""
import os, html, hashlib, re, json
import sys
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from limbi import buton as buton_limba, alternative

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'site')
DOMENIU = 'https://transalpin.ro'
FB_ASOC = 'https://www.facebook.com/TransAlpinBikeMarathon'
FB_SALINE = 'https://www.facebook.com/Calatorie'
YOUTUBE = 'https://www.youtube.com/@TransAlpinBike'
EMAIL = 'contact@transalpin.ro'

def _ver(nume):
    with open(os.path.join(OUT, 'assets', nume), 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()[:10]
V_CSS, V_JS = _ver('site.css'), _ver('site.js')

MENIU = [
    ('/despre/', 'Despre noi'),
    ('/maraton-ranca/', 'Rânca'),
    ('/salina-slanic/', 'Slănic'),
    ('/targu-ocna/', 'Târgu Ocna'),
    ('/rezultate/', 'Rezultate'),
    ('/galerie/', 'Galerie'),
    ('/parteneri/', 'Parteneri'),
    ('/contact/', 'Contact'),
]

SIGLA = ('<svg width="36" height="36" viewBox="0 0 36 36" aria-hidden="true" focusable="false">'
         '<path d="M3 27 L13 11 L19 20 L23 14 L33 27 Z" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linejoin="round"/>'
         '<path d="M3 31 H33" stroke="#C23B14" stroke-width="2.5"/></svg>')

def e(s):
    return html.escape(s, quote=True)

_DIM = {}

def dimensiuni(cale):
    """Lățimea și înălțimea unei poze de pe site, ca browserul să-i păstreze locul până se încarcă."""
    if cale not in _DIM:
        with Image.open(os.path.join(OUT, cale.lstrip('/'))) as im:
            _DIM[cale] = im.size
    return _DIM[cale]

def exista(cale):
    return os.path.exists(os.path.join(OUT, cale.lstrip('/')))

# o imagine transparentă de 1 pixel, pusă în locul pozelor care se încarcă mai târziu
GOL = 'data:image/gif;base64,R0lGODlhAQABAAAAACH5BAEKAAEALAAAAAABAAEAAAICTAEAOw=='

def img(nume, alt, cls='', mic=False, lazy=True, extra='', amanat=False, sizes='(max-width: 960px) 100vw, 50vw'):
    """amanat=True: poza se încarcă din script abia când e nevoie de ea (slideshow-ul din prima pagină)."""
    f = f'/assets/img/{nume}{"-640" if mic else ""}.jpg'
    w, h = dimensiuni(f)
    srcset = ''
    if not mic:
        # variantele mai mici, pentru telefoane
        variante = [(f'/assets/img/{nume}-{x}.jpg') for x in (640, 800)]
        variante = [v for v in variante if exista(v) and dimensiuni(v)[0] < w]
        if variante:
            srcset = ', '.join(f'{v} {dimensiuni(v)[0]}w' for v in variante) + f', {f} {w}w'
    c = f' class="{cls}"' if cls else ''
    l = ' loading="lazy" decoding="async"' if lazy and not amanat else ''
    if amanat:
        s = f' src="{GOL}" data-src="{f}"' + (f' data-srcset="{srcset}" sizes="{sizes}"' if srcset else '')
    else:
        s = f' src="{f}"' + (f' srcset="{srcset}" sizes="{sizes}"' if srcset else '')
    return f'<img{s} alt="{e(alt)}" width="{w}" height="{h}"{c}{l}{extra}>'

def figura(nume, alt, credit, cls='', mic=True, extra_fig='', lazy=True, prioritar=False):
    """prioritar=True: poza mare din capul paginii, cerută prima."""
    if 'mare' in extra_fig: mic = False
    extra = ' fetchpriority="high"' if prioritar else ''
    return (f'<figure{extra_fig}>{img(nume, alt, "rotunjit " + cls, mic=mic, lazy=lazy and not prioritar, extra=extra)}'
            f'<figcaption>{credit}</figcaption></figure>')


def eticheteaza_tabele(h):
    """Pe telefon, rândurile tabelelor devin fișe: fiecare celulă primește numele coloanei,
    ca să se vadă tot fără derulare laterală (stilul e în site.css, la table.stivuit)."""
    def tabel(m):
        t = m.group(0)
        if '<thead>' not in t:
            return t
        cap, rest = t.split('</thead>', 1)
        coloane = [re.sub(r'<[^>]+>', '', x).strip() for x in re.findall(r'<th[^>]*>(.*?)</th>', cap, re.S)]
        def rand(mr):
            i = [-1]
            def celula(_):
                i[0] += 1
                return f'<td data-eticheta="{e(coloane[i[0]])}">' if i[0] < len(coloane) else '<td>'
            return re.sub(r'<td>', celula, mr.group(0))
        rest = re.sub(r'<tr>.*?</tr>', rand, rest, flags=re.S)
        cap = cap.replace('<table>', '<table class="stivuit">', 1)
        return cap + '</thead>' + rest
    return re.sub(r'<table[^>]*>.*?</table>', tabel, h, flags=re.S)

def clip(yt, titlu, poster, poster_alt, legenda):
    return f'''<div>
<div class="clip" data-youtube="{yt}" data-titlu="{e(titlu)}">
{img(poster, poster_alt, mic=True)}
<button type="button" class="clip-pornire" data-actiune="porneste" aria-label="Pornește clipul: {e(titlu)}"><span class="clip-play" aria-hidden="true"></span><span class="clip-eticheta">{e(titlu)}</span></button>
<div class="clip-acord" role="dialog" aria-label="Acord pentru YouTube">
<p>Clipul e găzduit pe YouTube (Google). Când îl pornești, YouTube primește adresa ta IP și poate salva cookie-uri în browser.</p>
<div class="butoane"><button type="button" class="buton buton-plin" data-actiune="accepta-clip">Sunt de acord, pornește clipul</button><button type="button" class="buton buton-contur" data-actiune="renunta-clip">Nu acum</button></div>
<p class="mic"><a href="/confidentialitate/">Detalii despre clipuri și cookie-uri</a></p>
</div>
</div>
<p class="clip-legenda">{legenda}</p>
</div>'''


def clipuri(lista, titlu, intro):
    inner = '\n'.join(clip(*c) for c in lista)
    return f'''<section class="cutie sectiune" style="padding-top:0">
<h2>{titlu}</h2>
<p class="text-gri">{intro}</p>
<div class="clipuri">
{inner}
</div>
</section>
'''


def trasee_harta(titlu, intro, lista):
    """Carduri cu traseele de pe Bikemap. Harta se deschide doar la clic, pe site-ul lor."""
    carduri = ''.join(f'''<article class="traseu">
<h3>{nume}</h3>
<p class="traseu-cifre">{cifre}</p>
<p class="text-gri">{text}</p>
<p class="traseu-link"><a class="buton buton-contur" href="https://www.bikemap.net/en/r/{rid}/" rel="noopener" aria-label="{e(eticheta)}">Vezi traseul pe Bikemap ↗</a></p>
</article>
''' for nume, cifre, text, rid, eticheta in lista)
    return f'''<section class="cutie sectiune" style="padding-top:16px">
<h2>{titlu}</h2>
<p class="text-gri">{intro}</p>
<div class="trasee-harta">
{carduri}</div>
<p class="text-gri mic" style="margin-top:16px">Hărțile se deschid pe Bikemap.net, un site separat, cu regulile lui de confidențialitate.</p>
</section>
'''

def pagina(cale, titlu, descriere, continut, activ=None, og='og'):
    url = DOMENIU + cale
    meniu = ''.join(
        '<li><a href="' + h + '"' + (' aria-current="page"' if h == activ else '') + '>' + t + '</a></li>' for h, t in MENIU)
    titlu_complet = titlu if titlu.startswith('TransAlpin Bike') else f'{titlu} · TransAlpin Bike'
    continut = eticheteaza_tabele(continut)
    e404 = cale == '/404.html'
    extra_cap = '<meta name="robots" content="noindex">\n' if e404 else ''
    if cale == '/':
        extra_cap += '<script type="application/ld+json">' + json.dumps(DATE_ASOCIATIE, ensure_ascii=False) + '</script>\n'
    doc = f'''<!doctype html>
<html lang="ro">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(titlu_complet)}</title>
<meta name="description" content="{e(descriere)}">
<link rel="canonical" href="{url}">
{alternative(cale, DOMENIU)}<meta property="og:type" content="website">
<meta property="og:locale" content="ro_RO">
<meta property="og:site_name" content="TransAlpin Bike">
<meta property="og:title" content="{e(titlu_complet)}">
<meta property="og:description" content="{e(descriere)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{DOMENIU}/assets/img/{og}.jpg">
<meta name="theme-color" content="#121417">
{extra_cap}<link rel="icon" href="/favicon.ico" sizes="32x32">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="preload" href="/assets/fonts/space-grotesk-latin-700-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="/assets/fonts/inter-latin-400-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/assets/site.css?v={V_CSS}">
<script src="/assets/site.js?v={V_JS}" defer></script>
</head>
<body{' data-404' if e404 else ''}>
<a class="sari" href="#continut">Sari la conținut</a>
<header class="cutie antet">
<a class="sigla" href="/"><img src="/assets/img/transalpin-logo.png" alt="TransAlpin" width="142" height="64"></a>
<nav class="meniu meniu-desktop" aria-label="Meniu principal"><ul>{meniu}</ul></nav>
{buton_limba(cale)}
<details class="meniu meniu-mobil"><summary>Meniu</summary><nav aria-label="Meniu principal"><ul>{meniu}</ul></nav></details>
</header>
<main id="continut">
{continut}
</main>
<footer class="intunecat">
<div class="cutie subsol">
<div class="coloane">
<div>
<h2>Asociația Sportivă TransAlpin Bike</h2>
<p>Str. Tudor Vladimirescu nr. 89A, Târgu Jiu, jud. Gorj<br>CIF 28949944 · Registrul Asociațiilor și Fundațiilor Gorj, nr. 76/11.07.2011</p>
</div>
<div>
<h2>Scrie-ne</h2>
<ul>
<li><a href="mailto:{EMAIL}">{EMAIL}</a></li>
<li><a href="{FB_ASOC}" rel="noopener">Facebook · TransAlpin Bike</a></li>
<li><a href="{FB_SALINE}" rel="noopener">Facebook · concursurile din saline</a></li>
<li><a href="{YOUTUBE}" rel="noopener">YouTube · TransAlpinBike</a></li>
</ul>
</div>
<div>
<h2>Concursuri</h2>
<ul>
<li><a href="/maraton-ranca/">TransAlpin Bike Marathon</a></li>
<li><a href="/salina-slanic/">Călătorie spre Centrul Pământului</a></li>
<li><a href="/targu-ocna/">Călătorie între Cer și Pământ</a></li>
<li><a href="/rezultate/">Rezultate</a></li>
</ul>
</div>
</div>
<div class="jos">
<span>© Asociația Sportivă TransAlpin Bike, din 2011</span>
<span><a href="/confidentialitate/">Confidențialitate</a> · <button type="button" data-actiune="setari">Setări clipuri YouTube</button></span>
</div>
</div>
</footer>
<div class="banner-acord" id="banner-acord" role="region" aria-label="Acord pentru clipuri" hidden>
<p><strong>Site-ul nostru nu folosește cookie-uri proprii.</strong></p>
<p>Pe site sunt clipuri de pe YouTube. Le încărcăm doar dacă ești de acord, pentru că YouTube poate salva cookie-uri. <a href="/confidentialitate/">Detalii</a></p>
<div class="butoane"><button type="button" class="buton buton-plin" data-actiune="accepta">Accept clipurile YouTube</button><button type="button" class="buton buton-contur" data-actiune="refuza">Nu, mulțumesc</button></div>
</div>
</body>
</html>
'''
    dest = os.path.join(OUT, cale.strip('/'), 'index.html') if cale != '/404.html' else os.path.join(OUT, '404.html')
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    open(dest, 'w', encoding='utf-8').write(doc)
    return cale

PAGINI = []

# Datele asociației pentru Google (schema.org), doar pe prima pagină
DATE_ASOCIATIE = {
    '@context': 'https://schema.org',
    '@type': 'SportsOrganization',
    'name': 'Asociația Sportivă TransAlpin Bike',
    'alternateName': 'TransAlpin Bike',
    'url': DOMENIU + '/',
    'logo': DOMENIU + '/assets/img/transalpin-logo.png',
    'email': EMAIL,
    'foundingDate': '2011',
    'sport': ['Mountain biking', 'Trail running'],
    'address': {'@type': 'PostalAddress', 'streetAddress': 'Str. Tudor Vladimirescu nr. 89A',
                'addressLocality': 'Târgu Jiu', 'addressRegion': 'Gorj', 'addressCountry': 'RO'},
    'sameAs': [FB_ASOC, FB_SALINE, YOUTUBE],
}


# Pozele din capul primei pagini, în ordinea în care se schimbă: (fișier, descriere, credit)
EROU_POZE = [
    ('erou-parang-releu', 'Apus peste Munții Parâng, cu releul pe culme', 'Foto Bogdan Panait · Parâng'),
    ('erou-parang-apus', 'Cer portocaliu la apus deasupra crestelor Parângului', 'Foto Bogdan Panait · Parâng'),
    ('erou-parang-drum', 'Drumul de creastă din Parâng, cu un vârf în fundal', 'Foto Bogdan Panait · Parâng'),
    ('slanic-2015-tunel-frontale', 'Cicliști cu frontalele aprinse în tunelul Salinei Slănic', 'Foto Dragoș Constantin · Slănic 2015'),
    ('erou-targu-ocna-tunel-2013', 'Cicliști cu frontale în tunelul boltit al Minei Trotuș', 'Arhiva TransAlpin Bike · Târgu Ocna 2013'),
    ('piata-primariei-2014', 'Piața Primăriei din Târgu Ocna văzută de sus, în ziua concursului', 'Foto Cristian Vasile · zona de start, 2014'),
    ('start-mtb-2014', 'Startul cursei MTB din Piața Primăriei', 'Foto Cristian Vasile · startul, 2014'),
    ('targu-ocna-deal-2015', 'Concurenți pe poteca de pe deal, printre flori galbene', 'Foto Mihai Deneș · 2015'),
]

def erou_poze():
    slides = []
    for i, (nume, alt, credit) in enumerate(EROU_POZE):
        extra = ' fetchpriority="high"' if i == 0 else ''
        # doar prima poză se încarcă odată cu pagina; celelalte le cere scriptul, cu o poză înainte
        slides.append(f'<figure class="erou-slide{" activ" if i == 0 else ""}"{"" if i == 0 else " aria-hidden=\"true\""}>'
                      f'{img(nume, alt, lazy=False, amanat=(i != 0), extra=extra, sizes="(max-width: 720px) 100vw, 1180px")}'
                      f'<figcaption class="credit">{credit}</figcaption></figure>')
    if len(EROU_POZE) < 2:
        return '<div class="erou-poze">' + ''.join(slides) + '</div>'
    puncte = ''.join(f'<button type="button" class="erou-punct" aria-label="Poza {i+1} din {len(EROU_POZE)}"{" aria-current=\"true\"" if i == 0 else ""}></button>' for i in range(len(EROU_POZE)))
    return ('<div class="erou-poze" data-slideshow>' + ''.join(slides) + '</div>'
            '<div class="erou-control"><button type="button" class="erou-pauza" aria-label="Oprește schimbarea pozelor">❚❚</button>'
            '<button type="button" class="erou-sageata" data-pas="-1" aria-label="Poza anterioară">‹</button>'
            + puncte +
            '<button type="button" class="erou-sageata" data-pas="1" aria-label="Poza următoare">›</button></div>')

# ---------------------------------------------------------------- Acasă
acasa = f'''
<section class="cutie" aria-label="Prezentare">
<div class="erou">
{erou_poze()}
<div class="erou-text">
<p class="supratitlu">Asociația Sportivă TransAlpin Bike · din 2011</p>
<h1>De la 2.171 m altitudine la 240 m sub pământ</h1>
<p>Organizăm concursuri de mountain bike și alergare pe trasee care nu se repetă nicăieri: pe creasta Parângului și prin tunelurile salinelor.</p>
<div class="butoane"><a class="buton buton-plin" href="#concursuri">Vezi concursurile</a><a class="buton buton-contur" href="/despre/">Povestea noastră</a></div>
</div>
</div>
<p class="erou-credit" aria-hidden="true">{EROU_POZE[0][2]}</p>
</section>

<section class="cutie" aria-label="În cifre">
<ul class="cifre">
<li><strong>11</strong><span>ediții de concurs, 2011–2018</span></li>
<li><strong>3</strong><span>concursuri: Rânca, Slănic Prahova, Târgu Ocna</span></li>
<li><strong>2013</strong><span>primul concurs MTB într-o salină din România</span></li>
<li class="accent"><strong>13.000+</strong><span>fotografii din concursuri, în albumele noastre</span></li>
</ul>
</section>

<section class="cutie sectiune" id="concursuri" aria-labelledby="t-concursuri" style="padding-top:24px">
<h2 id="t-concursuri">Concursurile noastre</h2>
<p class="introducere text-gri">Trei concursuri, fiecare cu povestea lui. Pe pagina fiecăruia găsești traseul, edițiile și rezultatele.</p>
<div class="carduri" style="margin-top:32px">
<article class="card">
{img('ranca-marcaj-2013', 'Săgeată portocalie de marcaj pe stâncă, pe creasta Parângului', mic=True)}
<p class="card-credit">Foto Dragoș Constantin · 2013</p>
<div class="card-text">
<p class="supratitlu">Rânca, Munții Parâng · 2011–2013</p>
<h3>TransAlpin Bike Marathon</h3>
<p>Cel mai înalt maraton MTB din țară: 50 km și peste 2.000 m diferență de nivel, până la 2.171 m pe creastă. Trasee Marathon, Classic și Family.</p>
<a class="mai-mult" href="/maraton-ranca/">Istoricul concursului →</a>
</div>
</article>
<article class="card">
{img('slanic-2015-tunel-frontale', 'Cicliști cu frontalele aprinse în tunelul Salinei Slănic', mic=True)}
<p class="card-credit">Foto Dragoș Constantin · 2015</p>
<div class="card-text">
<p class="supratitlu">Salina Slănic Prahova · 2013, 2015</p>
<h3>Călătorie spre Centrul Pământului</h3>
<p>Cross-country în plină iarnă, la 208 m adâncime. Primul concurs de mountain bike ținut într-o salină din România.</p>
<a class="mai-mult" href="/salina-slanic/">Istoricul concursului →</a>
</div>
</article>
<article class="card intunecat">
{img('targu-ocna-deal-2018', 'Ciclist pe dealul de deasupra orașului Târgu Ocna', mic=True)}
<p class="card-credit">Foto Dan Mazilu · 2018</p>
<div class="card-text">
<p class="supratitlu">Târgu Ocna · 2013–2018</p>
<h3>Călătorie între Cer și Pământ</h3>
<p>MTB 120 de minute și trail run, pe o tură de 15 km: jumătate la suprafață, jumătate prin salină, iar din 2014 și prin clădirea Primăriei.</p>
<a class="mai-mult" href="/targu-ocna/">Pagina concursului →</a>
</div>
</article>
</div>
</section>

<section class="intunecat" aria-labelledby="t-poveste">
<div class="cutie sectiune doua">
<div>
<h2 id="t-poveste">Povestea noastră</h2>
<p class="text-gri">TransAlpin Bike a pornit în 2011 la Rânca, cu un maraton de mountain bike în Munții Parâng, organizat cu sprijinul Salvamont Gorj. Chiar la prima ediție, o furtună cu fulgere ne-a obligat să oprim cursa pe creastă.</p>
<p class="text-gri">În 2013 am coborât cu bicicletele în Salina Slănic Prahova, la primul concurs MTB ținut într-o salină din România. Au urmat șase ediții la Târgu Ocna, împreună cu SALROM și Primăria Târgu Ocna, iar din 2017 și concursuri de alergare.</p>
<p class="text-gri">La fiecare concurs ne dorim aceleași trei lucruri: un traseu frumos, o organizare bună și prietenie.</p>
<a class="buton buton-contur" href="/despre/">Citește toată povestea</a>
</div>
{clip('Go3didMkpVw', 'Teaser Călătorie între Cer și Pământ 2013', 'video-targu-ocna-2013', 'Cicliști în galeria salinei, imagine din clip', 'Teaser Călătorie între Cer și Pământ 2013 · peste 5.800 de vizionări')}
</div>
</section>

<section class="cutie sectiune" aria-labelledby="t-ani">
<h2 id="t-ani">Ediții, an de an</h2>
<div class="tabel-cutie">
<table>
<caption>Toate edițiile ținute. Fiecare concurs își numără edițiile separat.</caption>
<thead><tr><th scope="col">An</th><th scope="col">Concurs</th><th scope="col">Loc</th><th scope="col">Ediția</th></tr></thead>
<tbody>
<tr><td>2018</td><td><a href="/targu-ocna/">Călătorie între Cer și Pământ</a></td><td>Târgu Ocna</td><td>a 6-a</td></tr>
<tr><td>2017</td><td><a href="/targu-ocna/">Călătorie între Cer și Pământ</a></td><td>Târgu Ocna</td><td>a 5-a</td></tr>
<tr><td>2016</td><td><a href="/targu-ocna/">Călătorie între Cer și Pământ</a></td><td>Târgu Ocna</td><td>a 4-a</td></tr>
<tr><td>2015</td><td><a href="/targu-ocna/">Călătorie între Cer și Pământ</a></td><td>Târgu Ocna</td><td>a 3-a</td></tr>
<tr><td>2015</td><td><a href="/salina-slanic/">Călătorie spre Centrul Pământului</a></td><td>Slănic Prahova</td><td>a 2-a</td></tr>
<tr><td>2014</td><td><a href="/targu-ocna/">Călătorie între Cer și Pământ</a></td><td>Târgu Ocna</td><td>a 2-a</td></tr>
<tr><td>2013</td><td><a href="/maraton-ranca/">TransAlpin Bike Marathon</a></td><td>Rânca</td><td>a 3-a</td></tr>
<tr><td>2013</td><td><a href="/targu-ocna/">Călătorie între Cer și Pământ</a></td><td>Târgu Ocna</td><td>prima</td></tr>
<tr><td>2013</td><td><a href="/salina-slanic/">Călătorie spre Centrul Pământului</a></td><td>Slănic Prahova</td><td>prima</td></tr>
<tr><td>2012</td><td><a href="/maraton-ranca/">TransAlpin Bike Marathon</a></td><td>Rânca</td><td>a 2-a</td></tr>
<tr><td>2011</td><td><a href="/maraton-ranca/">TransAlpin Bike Marathon</a></td><td>Rânca</td><td>prima</td></tr>
</tbody>
</table>
</div>
<div class="butoane"><a class="buton buton-contur" href="/rezultate/">Rezultate și câștigători</a></div>
</section>

<section class="cutie sectiune" aria-labelledby="t-galerie" style="padding-top:0">
<h2 id="t-galerie">Galerie</h2>
<div class="galerie">
{figura('piata-primariei-2014', 'Piața Primăriei din Târgu Ocna văzută de sus, în ziua concursului', 'Foto Cristian Vasile · Târgu Ocna 2014')}
{figura('ranca-2011', 'Pluton de cicliști pe platoul de sub creasta Parângului', 'Rânca 2011 · Arhiva TransAlpin Bike')}
{figura('targu-ocna-deal-2015', 'Concurenți pe poteca de pe deal, printre flori galbene', 'Foto Mihai Deneș · Târgu Ocna 2015')}
{figura('start-mtb-2014', 'Startul cursei MTB din Piața Primăriei', 'Foto Cristian Vasile · Târgu Ocna 2014')}
{figura('ranca-pluton-2013', 'Pluton de concurenți la urcare, Rânca 2013', 'Foto Petruț Floroiu · Rânca 2013')}
{figura('slanic-sala-2015', 'Cicliști în sala mare a Salinei Slănic', 'Foto Cristian Vasile · Slănic 2015')}
</div>
<div class="butoane"><a class="buton buton-contur" href="/galerie/">Toate fotografiile și clipurile</a></div>
</section>
'''
PAGINI.append(pagina('/', 'TransAlpin Bike — concursuri de mountain bike și alergare',
    'Asociația Sportivă TransAlpin Bike organizează din 2011 concursuri de MTB și alergare: maratonul de la Rânca și concursurile din salinele Slănic și Târgu Ocna.',
    acasa))

# ---------------------------------------------------------------- Despre
despre = f'''
<section class="cutie antet-pagina">
<p class="supratitlu">Despre noi</p>
<h1>Trasee care nu se repetă nicăieri</h1>
<p class="introducere text-gri">Asociația Sportivă TransAlpin Bike e din Târgu Jiu și organizează din 2011 concursuri de mountain bike și alergare. Am dus cursele de la cel mai înalt maraton MTB din țară până la 240 m sub pământ.</p>
</section>

<section class="cutie doua" style="padding-bottom:64px">
<div>
<h2>Povestea</h2>
<p>Primul concurs a fost TransAlpin Bike Marathon, pe 14 august 2011, la Rânca, în Munții Parâng, cu sprijinul Salvamont Gorj. Pregătirile au durat șapte luni și a muncit la ele toată familia. La start au fost aproape 250 de înscriși, iar pe creastă i-a prins o furtună cu fulgere. Am oprit cursa la Vârful Păpușa, iar oamenii Salvamont au verificat că nu mai rămăsese nimeni pe munte.</p>
<p>Maratonul a mai avut două ediții, în 2012 și 2013, cu traseul refăcut și cu tot mai mulți participanți. Fiecare se încheia cu tocană la ceaun, premiere și diplome pentru toți cei care terminau cursa.</p>
<p>Ideea concursurilor din saline a venit în 2012, la o vizită în Salina Slănic Prahova. Împreună cu SALROM, pe 24 februarie 2013, am organizat acolo primul concurs de mountain bike ținut într-o salină din România. În același an a pornit și Călătorie între Cer și Pământ, la Târgu Ocna, unde traseul iese din salină, urcă pe dealuri și trece chiar prin clădirea Primăriei. Concursul a avut șase ediții până în 2018, iar din 2017 a avut și probe de alergare.</p>
<p>Între 2019 și 2021 activitatea s-a oprit din cauza pandemiei.</p>
</div>
<figure>
{img('ranca-2011', 'Pluton de cicliști pe platoul de sub creasta Parângului, la prima ediție', 'rotunjit', mic=False, lazy=False)}
<figcaption>Prima ediție, Rânca 2011 · Arhiva TransAlpin Bike</figcaption>
</figure>
</section>

<section class="alb">
<div class="cutie sectiune">
<h2>Ce ne deosebește</h2>
<div class="povesti" style="margin-top:24px">
<div class="poveste"><h3>Cel mai înalt</h3><p>TransAlpin Bike Marathon urca până la 2.171 m, pe creasta Parângului: maratonul MTB cu cea mai mare altitudine din țară.</p></div>
<div class="poveste"><h3>Primul în salină</h3><p>Pe 24 februarie 2013, în Salina Slănic Prahova, la 208 m adâncime, a avut loc primul concurs de mountain bike ținut într-o salină din România.</p></div>
<div class="poveste"><h3>Sus și jos în aceeași tură</h3><p>La Târgu Ocna, aceeași tură trece la suprafață și în subteran, până la 240 m adâncime, și prin clădirea Primăriei.</p></div>
<div class="poveste"><h3>Oameni, nu doar cronometre</h3><p>Salvamont pe traseu, elevii din Slănic invitați la concurs și o diplomă specială pentru cel mai vârstnic participant.</p></div>
</div>
</div>
</section>

<section class="cutie sectiune doua">
<div>
<h2>Cine suntem</h2>
<p>Asociația a fost înființată de Paul, care organizează de atunci toate concursurile noastre. Alături de noi au fost, an de an, voluntari, Salvamont Gorj, cronometrorii, fotografii și partenerii care ne-au deschis porțile salinelor.</p>
<p>Am avut și o echipă de triatlon în ștafetă: în 2012 a urcat pe podium, pe locul 3, la competiția „Fără Asfalt” de la 2 Mai.</p>
<p><a href="/parteneri/">Partenerii noștri de-a lungul anilor →</a></p>
</div>
<div>
<h2>Date de identificare</h2>
<div class="tabel-cutie">
<table style="min-width:0">
<tbody>
<tr><th scope="row">Denumire</th><td>Asociația Sportivă TransAlpin Bike</td></tr>
<tr><th scope="row">Sediu</th><td>Str. Tudor Vladimirescu nr. 89A, Târgu Jiu, jud. Gorj</td></tr>
<tr><th scope="row">CIF</th><td>28949944</td></tr>
<tr><th scope="row">Registru</th><td>Registrul Asociațiilor și Fundațiilor Gorj, nr. 76 din 11.07.2011</td></tr>
<tr><th scope="row">E-mail</th><td><a href="mailto:{EMAIL}">{EMAIL}</a></td></tr>
</tbody>
</table>
</div>
</div>
</section>
'''
PAGINI.append(pagina('/despre/', 'Despre noi',
    'Povestea Asociației Sportive TransAlpin Bike: de la maratonul MTB de la Rânca, din 2011, la primele concursuri de mountain bike din salinele României.',
    despre, '/despre/'))

# ---------------------------------------------------------------- Rânca
ranca = f'''
<section class="intunecat">
<div class="cutie antet-pagina antet-concurs">
<div>
<p class="supratitlu">Rânca, Munții Parâng · 3 ediții, 2011–2013</p>
<h1>TransAlpin Bike Marathon</h1>
<p class="introducere text-gri">Maraton de mountain bike cu start și sosire în stațiunea Rânca, la 1.600 m. Traseul cobora prin păduri spre Baia de Fier, urma valea Galbenului, apoi urca pe creasta Parângului, peste 2.100 m.</p>
</div>
{figura('ranca-marcaj-2013', 'Săgeată portocalie de marcaj pe stâncă, pe creasta Parângului', 'Foto Dragoș Constantin · 2013', mic=False, prioritar=True)}
</div>
</section>

<section class="cutie" aria-label="Traseul în cifre">
<ul class="cifre">
<li><strong>2.171 m</strong><span>cel mai înalt punct al traseului</span></li>
<li><strong>50 km</strong><span>traseul Marathon, în 2013</span></li>
<li><strong>+2.000 m</strong><span>diferență de nivel la Marathon, în 2013</span></li>
<li class="accent"><strong>3 trasee</strong><span>Marathon, Classic și Family</span></li>
</ul>
</section>

<section class="cutie sectiune doua" style="padding-top:16px">
<div>
<h2>Traseele</h2>
<p><strong>Marathon</strong> — 50 km în 2013, cu peste 2.000 m urcare și trecere pe creastă până la 2.171 m.</p>
<p><strong>Classic</strong> — 36 km în 2013, cu urcare doar până la 1.600 m, în Rânca: o zi grea, dar nu atât de lungă.</p>
<p class="text-gri">Traseul avea profil în V: spre deosebire de alte maratoane, întâi cobori, apoi urci. Coborârea ținea vreo 16 km prin păduri și poteci, până aproape de Peștera Muierilor, unde se încheia cu o porțiune de trepte. Apoi drumul urca, la Classic înapoi spre Rânca, iar la Marathon până pe platoul Parângului.</p>
<p><strong>Family</strong> — 10–11 km, pentru un părinte și un copil sub 14 ani, care pedalează împreună.</p>
<p class="text-gri">Clasamentele se făceau pe categorii de vârstă, după regulamentul Federației Române de Ciclism. Cronometrajul a fost electronic, cu cip, iar în 2013 am avut și urmărire în direct.</p>
</div>
{clip('RaiQMmwF7DA', 'Recunoaștere traseu TransAlpin Bike Marathon 2013', 'ranca-pluton-2013', 'Pluton de concurenți la urcare', 'Recunoașterea traseului, 2013')}
</section>

{trasee_harta('Traseele pe hartă', 'Traseele desenate de noi pe Bikemap pentru prima ediție, din 2011. Distanțele s-au schimbat puțin de la an la an, pe măsură ce am refăcut traseul.', [
    ('Marathon', '49,8 km · 1.797 m urcare', 'Coborârea spre Valea Galbenului, apoi urcarea lungă pe creasta Parângului.', '1184433', 'Traseul Marathon pe Bikemap, site extern'),
    ('Classic', '31,3 km · 1.202 m urcare', 'Coborârea prin pădure, apoi urcarea înapoi spre Rânca.', '1184431', 'Traseul Classic pe Bikemap, site extern'),
    ('Family', '11,1 km · 244 m urcare', 'Tura scurtă din jurul Rânca, pentru un părinte și un copil.', '1181687', 'Traseul Family pe Bikemap, site extern'),
])}

<section class="alb">
<div class="cutie sectiune">
<h2>Edițiile</h2>
<div class="tabel-cutie">
<table>
<thead><tr><th scope="col">Ediția</th><th scope="col">Data</th><th scope="col">Participanți</th><th scope="col">Câștigător Marathon</th><th scope="col">Câștigător Classic</th></tr></thead>
<tbody>
<tr><td>a 3-a</td><td>duminică, 11 august 2013</td><td>246 de înscriși, 234 la start, 202 la sosire</td><td>Daniel Roșioru</td><td>Alexandru Pufan, 2:06:44</td></tr>
<tr><td>a 2-a</td><td>duminică, 12 august 2012</td><td>175 de înscriși</td><td>Marius Petrache, 3:08:57</td><td>Norbert Szentes, 2:04:45</td></tr>
<tr><td>prima</td><td>duminică, 14 august 2011</td><td>248 de înscriși</td><td>Marian Frunzeanu, 3:09:00</td><td>Bogdan Vlad, 2:00:52</td></tr>
</tbody>
</table>
</div>
<p class="mic text-gri" style="margin-top:12px">În 2011, cursa Marathon a fost oprită pe creastă din cauza furtunii. Câștigătorii tuturor edițiilor sunt pe pagina <a href="/rezultate/">Rezultate</a>.</p>
</div>
</section>

<section class="cutie sectiune">
<h2>Trei ediții, trei povești</h2>
<div class="povesti" style="margin-top:24px">
<div class="poveste"><h3>2011 · Furtuna de pe creastă</h3><p>La scurt timp după start, un fulger a lovit chiar zona traseului din golul alpin. Am oprit cursa la Vârful Păpușa și l-am anunțat acolo pe primul sosit, Marian Frunzeanu, că a câștigat. Salvamont Gorj i-a ajutat pe concurenții prinși pe munte. <a href="#t-stana">Povestea de la stână →</a></p></div>
<div class="poveste"><h3>2012 · Traseul refăcut</h3><p>Am scos coborârea spre Peștera Muierilor, pe care în 2011 aproape nimeni n-o putuse face pe bicicletă, și urcarea cu bicicleta împinsă de la finalul traseului Classic. Am pregătit și o variantă pentru vreme rea.</p></div>
<div class="poveste"><h3>2013 · De la 30°C la 8°C</h3><p>La start au fost 234 de cicliști, iar 202 au ajuns la sosire. Jos, lângă Peștera Muierilor, erau în jur de 30°C, iar pe platoul Parângului doar 8°C, cu ploaie pe urcare. Cei de elită au terminat în 2–3 ore. Ultimul concurent a trecut linia după 7 ore și 41 de minute, dar a terminat.</p></div>
</div>
</section>

<section class="cutie sectiune" aria-labelledby="t-stana" style="padding-top:0">
<p class="supratitlu">14 august 2011 · prima ediție</p>
<h2 id="t-stana">Furtuna și focul de la stână</h2>
<div class="doua" style="margin-top:24px">
<div>
<p>Prima ediție a pornit de pe pârtia de schi din Rânca. Cicliștii au urcat spre releu, au coborât pe o potecă tehnică spre Peștera Muierilor, au trecut pe la primul punct de alimentare și au început urcarea lungă înapoi spre creastă, de la vreo 500 de metri până pe la 2.200 de metri.</p>
<p>Aproape de al doilea punct de alimentare a venit furtuna: tunete, o ploaie zdravănă, apoi grindină măruntă, cu fulgere de jur împrejur. Concurenții s-au strâns lângă ATV-urile Salvamont, înveliți în folii izotermice aurii.</p>
<p>Carlos, salvamontistul de acolo, i-a trimis câteva sute de metri mai jos, la o stână. Ciobanii aveau deja focul aprins și i-au primit înăuntru. Acolo, uzi și înfrigurați, cicliștii au stat cam două ore la căldură, cu povești și glume, până s-a potolit vremea.</p>
<p>Noi am oprit cursa și am mutat sosirea la al doilea punct de alimentare. Cei care trecuseră de el înainte de furtună și-au păstrat timpii. Cei adăpostiți au fost clasați după ei, în ordinea în care ajunseseră, la 30 de secunde unul de altul. După ploaie, vreo 14 cicliști au urcat totuși împreună până pe creastă, de plăcere. Ziua s-a încheiat jos, cu pastramă de oaie și mămăligă cu brânză.</p>
<p class="mic text-gri">Povestea completă, spusă de un concurent: <a href="https://hcampian.blogspot.com/2011/08/oraj-foc-de-tabara-si-prietenie-la.html" rel="noopener">„Oraj, foc de tabără și prietenie”, pe blogul lui Horațiu Câmpian →</a></p>
</div>
{figura('stana-2011-focul', 'Cicliști în jurul focului, în stâna de pe munte', 'Focul din stână · Arhiva TransAlpin Bike, 2011', mic=False)}
</div>
<div class="galerie" style="margin-top:32px">
{figura('stana-2011-folii-atv', 'Concurenți înveliți în folii izotermice, lângă un ATV Salvamont', 'Adăpost lângă ATV-ul Salvamont · Arhiva TransAlpin Bike')}
{figura('stana-2011-folii-grup', 'Grup de cicliști înveliți într-o folie aurie, sub brazi, în ploaie', 'La al doilea punct de alimentare · Arhiva TransAlpin Bike')}
{figura('stana-2011-folie-aurie', 'Ciclist în folie aurie, lângă stână, cu bicicletele sprijinite de perete', 'Sosirea la stână · Arhiva TransAlpin Bike')}
{figura('stana-2011-in-stana', 'Cicliști zâmbind, la căldură, în stâna ciobanilor', 'La căldură, în stână · Arhiva TransAlpin Bike')}
{figura('stana-2011-plecarea', 'Cicliștii se pregătesc de plecare după ploaie, pe drumul forestier', 'După ploaie · Arhiva TransAlpin Bike')}
</div>
<p class="mic text-gri" style="margin-top:12px">Fotografii din arhiva asociației, 2011.</p>
</section>

<section class="cutie sectiune doua" style="padding-top:0">
{clip('aqrYHRznuwE', 'TransAlpin Bike Marathon 2011', 'ranca-2011', 'Pluton de cicliști pe platoul Parângului', 'Imagini de la prima ediție, 2011')}
{clip('vS0vwGPm-rY', 'Spot Kiss FM — TransAlpin Bike Marathon 2012', 'ranca-marcaj-2013', 'Marcaj de traseu pe creasta Parângului', 'Spotul radio pentru ediția 2012')}
</section>

{clipuri([('ch_T8Ne3IK4', 'Transalpin Bike Marathon 2011', 'r-hcampian-2011-start-ranca', 'Plutonul la start, pe pârtia din Rânca', '2011 · Revista Mbike'), ('s61-0QIQ6a4', 'TransAlpin Bike Marathon 2012, Rânca', 'ranca-2011', 'Pluton pe platoul de sub creastă', '2012 · Bike Reaction'), ('IzScjjUU-64', 'TransAlpin Bike Marathon Rânca 2013', 'ranca-pluton-2013', 'Pluton la urcare', '2013 · TriXBike Team'), ('SIpgeonGV9o', 'TransAlpin Bike Marathon 2013, Rânca', 'ranca-marcaj-2013', 'Marcaj pe creasta Parângului', '2013 · Ionuț Bornoiu')], 'Clipuri de la concurenți', 'Clipuri filmate de concurenți și de presă, publicate pe canalele lor de YouTube.')}
<section class="cutie sectiune" style="padding-top:0">
<h2>Fotografii</h2>
<h3 style="margin-top:24px">2011 · prima ediție</h3>
<div class="galerie">
{figura('r-hcampian-2011-start-ranca', 'Plutonul la start, pe pârtia din Rânca', 'Din blogul lui Horațiu Câmpian')}
{figura('r-blog-ranca-2011-pluton-platou', 'Pluton de cicliști pe platoul de sub creastă', 'Arhiva TransAlpin Bike')}
{figura('r-hcampian-2011-grup-spre-creasta', 'Grup de concurenți care pornesc spre creastă după ploaie', 'Din blogul lui Horațiu Câmpian')}
{figura('r-hcampian-2011-coborare-stanca', 'Ciclist care coboară peste o lespede de piatră în pădure', 'Din blogul lui Horațiu Câmpian')}
{figura('r-freerider-2011-aproape-de-releu', 'Șir de cicliști pe drumul de lângă releu', 'Foto FreeRider.ro')}
</div>
<h3 style="margin-top:32px">2012</h3>
<div class="galerie">
{figura('r-freerider-2012-start-ranca', 'Startul plutonului din Rânca', 'Foto FreeRider.ro')}
{figura('r-sorinsimu-2012-pluton-creasta', 'Concurenți pe drumul de creastă, cu Transalpina în spate', 'Din blogul lui Sorin Simu')}
{figura('r-florinsimion-2012-ciclist-sub-creasta', 'Ciclist pe pajiștea de sub creastă', 'Foto Florin Simion')}
{figura('r-florinsimion-2012-ciclist-alb-negru', 'Concurent zâmbind la coborâre, fotografie alb-negru', 'Foto Florin Simion')}
{figura('r-florinsimion-2012-urcare-giant', 'Ciclist la urcare pe drumul pietros, sub nori albi', 'Foto Florin Simion')}
{figura('r-florinsimion-2012-coborare-drum-pietros', 'Ciclist la coborâre pe drumul de pietriș', 'Foto Florin Simion')}
{figura('r-florinsimion-2012-impins-pe-pietre', 'Concurent care împinge bicicleta peste pietre', 'Foto Florin Simion')}
{figura('r-florinsimion-2012-urcare-creasta', 'Concurentă la urcare spre creastă', 'Foto Florin Simion')}
{figura('r-anyana212-2012-transalpina-ceata', 'Cicliști pe Transalpina, deasupra norilor', 'Din blogul anyana212')}
{figura('r-anyana212-2012-podiumuri-ranca', 'Podiumurile ediției 2012', 'Din blogul anyana212')}
</div>
<h3 style="margin-top:32px">2013</h3>
<div class="galerie">
{figura('r-freerider-2013-doi-ciclisti-parang', 'Doi concurenți pe drumul de creastă, sub cer înnorat', 'Foto FreeRider.ro')}
{figura('ranca-pluton-2013', 'Pluton de concurenți la urcare', 'Foto Petruț Floroiu · 2013')}
{figura('ranca-marcaj-2013', 'Marcaj de traseu pe stâncă', 'Foto Dragoș Constantin · 2013')}
</div>
<p style="margin-top:16px"><a href="{FB_ASOC}" rel="noopener">Albumele complete, pe pagina noastră de Facebook →</a></p>
</section>
'''
PAGINI.append(pagina('/maraton-ranca/', 'TransAlpin Bike Marathon — Rânca',
    'TransAlpin Bike Marathon, Rânca, Munții Parâng: maratonul MTB cu cea mai mare altitudine din țară, 2.171 m. Trasee, ediții 2011–2013, câștigători.',
    ranca, '/maraton-ranca/', og='ranca-marcaj-2013'))

# ---------------------------------------------------------------- Slănic
slanic = f'''
<section class="intunecat">
<div class="cutie antet-pagina antet-concurs">
<div>
<p class="supratitlu">Salina Slănic Prahova · 2 ediții, 2013 și 2015</p>
<h1>Călătorie spre Centrul Pământului</h1>
<p class="introducere text-gri">Cross-country în sala Unirea a Salinei Slănic, la 208 m adâncime. Pe 24 februarie 2013, aici s-a ținut primul concurs de mountain bike dintr-o salină din România.</p>
</div>
{figura('slanic-2015-tunel-frontale', 'Cicliști cu frontalele aprinse în tunelul de sare al salinei', 'Foto Dragoș Constantin · 2015', mic=False, prioritar=True)}
</div>
</section>

<section class="cutie" aria-label="Concursul în cifre">
<ul class="cifre">
<li><strong>−208 m</strong><span>adâncimea sălii Unirea</span></li>
<li><strong>12°C</strong><span>în salină, iarnă și vară</span></li>
<li><strong>3,1 km</strong><span>coborâre pe bicicletă, pe spirala de acces</span></li>
<li class="accent"><strong>2013</strong><span>primul concurs MTB într-o salină din România</span></li>
</ul>
</section>

<section class="cutie sectiune doua" style="padding-top:16px">
<div>
<h2>Cum se desfășura</h2>
<p>Concurenții coborau organizat, pe bicicletă, pe tunelul de acces în spirală, lung de circa 3 km și închis în mod normal publicului. Jos, tura avea 3 km: 2 km prin sala Unirea, printre lumini, reflectoare și muzică, și încă 1 km pe tunelul de exploatare spre mina industrială, deschis special pentru concurs. Fiecare tură aducea 25 m diferență de nivel.</p>
<p>Pentru că sala e închisă, concurenții erau împărțiți în două manșe, iar cei mai buni se calificau în finală. Câștiga cine făcea cele mai multe ture în timpul dat. La final, cine nu urca cu liftul putea ieși din mină tot pe bicicletă: 3 km la deal.</p>
<p>Pentru că în salină sunt mereu 12°C și nu e noroi, concursul se ținea în plină iarnă, în februarie. În 2013, afară erau 5°C și ploaie măruntă, iar jos se pedala ca vara. Fiecare concurent putea lua gratuit un însoțitor în mină, iar elevii școlii din Slănic au fost invitați să privească, cu trompete și fluiere pentru încurajat.</p>
<h3 style="margin-top:32px">De unde a pornit ideea</h3>
<p>În 2012, la o vizită în salină, Paul l-a întrebat pe un angajat dacă se poate coborî și altfel decât cu liftul. Așa a început colaborarea cu SALROM, din care au ieșit concursurile din saline.</p>
</div>
{clip('soFg25fsMcI', 'Călătorie spre Centrul Pământului — Salina Slănic Prahova', 'slanic-sala-2015', 'Cicliști în sala mare a salinei', 'Clipul concursului din Salina Slănic Prahova')}
</section>

<section class="cutie sectiune doua" style="padding-top:0">
<div>
<h2>Ediția 2015, filmată</h2>
<p class="text-gri">Echipa RECcreativ a filmat a doua ediție: coborârea pe tunel, startul cu frontalele aprinse și turele prin sala Unirea.</p>
</div>
{clip('pZN0HcV1xXY', 'Călătorie spre Centrul Pământului 2015 — Slănic Prahova, film RECcreativ', 'slanic-start-2015', 'Plutonul la start, cu frontalele aprinse', 'Ediția 2015 · film RECcreativ')}
</section>

<section class="cutie sectiune" aria-labelledby="t-raport-2015" style="padding-top:0">
<p class="supratitlu">22 februarie 2015 · raport de cursă</p>
<h2 id="t-raport-2015">Pe sare, cu frânele la limită</h2>
<div class="doua" style="margin-top:24px">
<div>
<p>Pentru a doua ediție am refăcut traseul. Tura avea cam 3,5 km și trecea prin sala Unirea și prin tunelurile industriale, închise turiștilor tot restul anului. Diferența de nivel era mică, vreo 40 de metri, dar fiecare manșă dura o oră, iar cei mai mulți concurenți au făcut 7 ture.</p>
<p>Traseul părea plat și ușor. Sarea de pe jos, lucioasă ca gheața, l-a făcut însă tehnic: în viraje stăteai cuminte în spatele celui din față, iar pe linia dreaptă trăgeai cât te țineau picioarele. Cine tăia virajul aluneca pe loc. Am adăugat și urcarea „La Cruce”, cu 12 metri în plus, un sens giratoriu strâmt și o revenire în ac de păr, luată din viteză, la coborâre.</p>
<p>În sala Unirea erau muzică, reflectoare, scena, corturile echipelor și spectatori. Pe tunel, în semiîntuneric și aer sărat, rămâneai singur cu adversarii, până sus, după două etaje de spirală. Am anunțat de nenumărate ori că se alunecă, așa că au fost puține căzături.</p>
<p>Au fost 300 de concurenți, împărțiți în două manșe de câte 150. Cei mai buni 75 de băieți și 5 fete au mers în finală. Au câștigat Răzvan Jugănaru și Doina Țiței.</p>
<p class="mic text-gri">Raportul complet, scris de Dan Mazilu: <a href="https://freerider.ro/noutati/stiri-evenimente/raport-de-cursa-calatorie-spre-centrul-pamantului-84014" rel="noopener">„Raport de cursă – Călătorie spre Centrul Pământului”, pe FreeRider.ro →</a></p>
</div>
{figura('slanic-2015-start-mov', 'Startul manșei, cu frontalele aprinse, în lumină mov', 'Foto Cristian Vasile · 2015', mic=False)}
</div>
<div class="galerie" style="margin-top:32px">
{figura('slanic-2015-tunel-frontale', 'Cicliști cu frontalele aprinse în tunelul de sare', 'Foto Dragoș Constantin')}
{figura('slanic-2015-tunel-conuri', 'Concurenți pe tunel, printre conuri', 'Foto Dragoș Constantin')}
{figura('slanic-2015-doi-ciclisti', 'Doi concurenți pe traseul din salină', 'Foto Dragoș Constantin')}
{figura('slanic-2015-sala-unirea', 'Concurenți în sala Unirea, luminată în albastru și verde', 'Foto Cristian Vasile')}
{figura('slanic-2015-tunel-intuneric', 'Șir de cicliști cu lumini roșii, în tunelul întunecat', 'Foto Dragoș Constantin')}
{figura('slanic-2015-galerii', 'Cicliști care ies dintr-un șir de galerii de sare', 'Foto Cristian Vasile')}
{figura('slanic-2015-dare-lumina', 'Concurent în viraj, cu dâre de lumină în urmă', 'Foto Cristian Vasile')}
{figura('slanic-2015-pluton-sus', 'Plutonul cu frontale, văzut de sus', 'Foto Cristian Vasile')}
{figura('slanic-2015-viraj-galerie', 'Concurenți în virajul dintr-o galerie largă', 'Foto Cristian Vasile')}
{figura('slanic-2015-start-public', 'Startul finalei, cu publicul pe margine', 'Foto Dragoș Constantin')}
{figura('slanic-2015-podium', 'Podiumul masculin al ediției 2015', 'Foto Dragoș Constantin')}
{figura('targu-ocna-2014-primarie', 'Concurentă pe bicicletă prin holul Primăriei din Târgu Ocna', 'Târgu Ocna 2014 · Foto George David')}
</div>
<p class="mic text-gri" style="margin-top:12px">Fotografiile din raportul FreeRider, ediția 2015. Ultima e de la concursul din Târgu Ocna, unde traseul trece chiar prin Primărie.</p>
</section>

{clipuri([('AXQsWFnJjQE', 'Călătorie spre Centrul Pământului, februarie 2013 — FreeRider', 'slanic-start-2013', 'Startul primei ediții', '2013 · FreeRider'), ('PJjWnYQKsV8', 'Călătorie spre Centrul Pământului, Slănic, 2013', 'slanic-sala-2015', 'Cicliști în sala mare a salinei', '2013 · Bike Reaction'), ('p9SrQj38tQs', 'Călătorie spre Centrul Pământului 2013', 'slanic-start-2015', 'Plutonul la start', '2013 · Xbikers')], 'Prima ediție, filmată de concurenți', 'Clipuri filmate de concurenți și de presă, publicate pe canalele lor de YouTube.')}
<section class="alb">
<div class="cutie sectiune">
<h2>Edițiile</h2>
<div class="tabel-cutie">
<table>
<thead><tr><th scope="col">Ediția</th><th scope="col">Data</th><th scope="col">Participanți</th><th scope="col">Ce s-a întâmplat</th></tr></thead>
<tbody>
<tr><td>a 2-a</td><td>duminică, 22 februarie 2015</td><td>300</td><td>Două manșe și o finală foarte disputată. Câștigători: Răzvan Jugănaru și Doina Țiței</td></tr>
<tr><td>prima</td><td>duminică, 24 februarie 2013</td><td>249 la start, din peste 400 de doritori</td><td>Primul concurs MTB într-o salină din România. Cei mai buni au făcut 7 ture. Câștigători: Arpad Kelemen și Deborah Faoro</td></tr>
</tbody>
</table>
</div>
<p class="mic text-gri" style="margin-top:12px">Organizat împreună cu SALROM — Societatea Națională a Sării.</p>
</div>
</section>

<section class="cutie sectiune">
<h2>Fotografii</h2>
<div class="galerie">
{figura('slanic-start-2013', 'Startul primei ediții, sub arcada de start, în lumină mov', 'Foto Dragoș Constantin · 2013')}
{figura('slanic-sala-2015', 'Cicliști în sala mare a salinei', 'Foto Cristian Vasile · 2015')}
{figura('slanic-start-2015', 'Plutonul la start, cu frontalele aprinse', 'Foto Cristian Vasile · 2015')}
</div>
<p style="margin-top:16px"><a href="{FB_SALINE}" rel="noopener">Albumele complete, pe pagina Facebook a concursurilor din saline →</a></p>
</section>
'''
PAGINI.append(pagina('/salina-slanic/', 'Călătorie spre Centrul Pământului — Salina Slănic',
    'Călătorie spre Centrul Pământului: primul concurs de mountain bike ținut într-o salină din România, la 208 m adâncime, în Salina Slănic Prahova. Edițiile 2013 și 2015.',
    slanic, '/salina-slanic/', og='slanic-2015-tunel-frontale'))

# ---------------------------------------------------------------- Târgu Ocna
ocna = f'''
<section class="intunecat">
<div class="cutie antet-pagina antet-concurs">
<div>
<p class="supratitlu">Târgu Ocna, Bacău · Mina Trotuș · 6 ediții, 2013–2018</p>
<h1>Călătorie între Cer și Pământ</h1>
<p class="introducere text-gri">Singurul cross-country din țară care trece și la suprafață, și în subteran. Pleci din Piața Primăriei, cobori 240 m prin tunelul minei, urci pe dealuri până la 533 m și revii în oraș. Tura are 15 km.</p>
</div>
{figura('tunel-trotus-2014', 'Ciclist în tunelul Minei Trotuș, pe traseul marcat cu bandă', 'Foto Cristian Vasile · 2014', mic=False, prioritar=True)}
</div>
</section>

<section class="cutie" aria-label="Traseul în cifre">
<ul class="cifre">
<li><strong>15 km</strong><span>o tură, jumătate în subteran</span></li>
<li><strong>120 min</strong><span>la MTB: câștigă cine face cele mai multe ture</span></li>
<li><strong>−240 m</strong><span>adâncimea în Mina Trotuș, 12°C</span></li>
<li><strong>+527 m</strong><span>diferență de nivel pe tură</span></li>
<li class="accent"><strong>10 · 21 · 42</strong><span>km la trail run, în 2018</span></li>
</ul>
</section>

<section class="cutie sectiune doua" style="padding-top:16px">
<div>
<h2>Traseul, pas cu pas</h2>
<ol class="pasi">
<li><div><strong>Start în Piața Primăriei</strong><p class="text-gri">Din 2014, traseul trece chiar prin clădirea Primăriei, o premieră în România.</p></div></li>
<li><div><strong>Coborârea în salină</strong><p class="text-gri">Prin depozitele de sare, apoi 3,1 km pe tunelul de acces, până în Mina Trotuș, la 240 m adâncime și 12°C.</p></div></li>
<li><div><strong>Înapoi la lumină</strong><p class="text-gri">Urcarea pe același tunel, până la ieșirea din mină.</p></div></li>
<li><div><strong>Dealurile orașului</strong><p class="text-gri">Urcare până la 533 m altitudine, cu priveliște peste Târgu Ocna, apoi coborâre spre Piața Primăriei și o nouă tură.</p></div></li>
</ol>
<p class="text-gri" style="margin-top:24px">Lanternele față și spate sunt obligatorii în subteran.</p>
</div>
<div style="display:flex;flex-direction:column;gap:24px">
{clip('Go3didMkpVw', 'Teaser Călătorie între Cer și Pământ 2013', 'video-targu-ocna-2013', 'Cicliști în galeria salinei, imagine din clip', 'Teaser 2013 · peste 5.800 de vizionări')}
<figure>
{img('harta-targu-ocna', 'Harta turei de 15 km: start în Piața Primăriei, salina, apoi dealurile de la nord de oraș', 'rotunjit', mic=False)}
<figcaption>Harta turei, cu punctele de control</figcaption>
</figure>
</div>
</section>

{trasee_harta('Traseul pe hartă', 'Tura MTB din 2013, desenată de noi pe Bikemap înainte de prima ediție.', [
    ('Tura de la suprafață, 2013', '7,3 km · 206 m urcare', 'Harta arată doar partea de la suprafață. Porțiunea din salină, de 7 km, nu apare: 3 km de coborâre în spirală, 1 km prin zona turistică și 3 km de urcare înapoi, cu 240 m diferență de nivel.', '2071197', 'Traseul de la Târgu Ocna pe Bikemap, site extern'),
])}

<section class="alb" id="editii">
<div class="cutie sectiune">
<h2>Edițiile</h2>
<div class="tabel-cutie">
<table>
<thead><tr><th scope="col">Ediția</th><th scope="col">Data</th><th scope="col">Probe</th><th scope="col">Participanți</th></tr></thead>
<tbody>
<tr><td>a 6-a</td><td>29–30 septembrie 2018</td><td>Trail 42, 21, 10 km · MTB 120 min</td><td>peste 250</td></tr>
<tr><td>a 5-a</td><td>10–11 iunie 2017</td><td>Trail 5 și 21 km · MTB 120 min</td><td>303: 191 la MTB, 80 la semimaraton, 32 la cros</td></tr>
<tr><td>a 4-a</td><td>2 octombrie 2016</td><td>MTB 120 min</td><td>226 de înscriși, 212 la start</td></tr>
<tr><td>a 3-a</td><td>16 mai 2015</td><td>MTB 120 min</td><td>peste 200 la start</td></tr>
<tr><td>a 2-a</td><td>22 iunie 2014</td><td>MTB 120 min</td><td>peste 100 la start</td></tr>
<tr><td>prima</td><td>26 mai 2013</td><td>MTB 120 min</td><td>181 de înscriși, 160 la start</td></tr>
</tbody>
</table>
</div>
<p class="mic text-gri" style="margin-top:12px">Organizator oficial: SALROM — Societatea Națională a Sării, cu sprijinul Primăriei Târgu Ocna și al Asociației Sportive TransAlpin Bike.</p>
</div>
</section>

<section class="cutie sectiune">
<h2>Ediție cu ediție</h2>
<div class="povesti" style="margin-top:24px">
<div class="poveste"><h3>2013 · Ploaie și „extratereștri”</h3><p>La start au fost 160 de concurenți, în 6 categorii, iar Primăria a oferit premii de 7.100 lei. O ploaie torențială a transformat traseul de pe dealuri în noroi. Angajații salinei, văzându-i pe cei de elită urcând tunelul, au spus că merg mai repede decât microbuzele minei.</p></div>
<div class="poveste"><h3>2014 · Prin Primărie</h3><p>Organizatorii au ținut secret până în ziua concursului că traseul trece chiar prin clădirea Primăriei, apoi peste scena evenimentului. Premiile au însumat 5.000 de lei, iar printre toți concurenții s-au tras la sorți două biciclete de munte.</p></div>
<div class="poveste"><h3>2016 · A patra ediție</h3><p>Duminică, 2 octombrie, 212 cicliști au luat startul. Tura de 14–15 km avea 527 m diferență de nivel: 240 m în subteran, pe tunel, și restul pe dealurile de deasupra salinei. La finalul fiecărei ture, traseul trecea pe culoarele Primăriei.</p></div>
<div class="poveste"><h3>2017 · Apare alergarea</h3><p>Pentru prima dată, sâmbăta a fost a alergătorilor: cros de 5 km și semimaraton de 21 km, ambele prin tunelurile minei. Primăria a oferit premii de aproape 14.400 lei, plus câte 1.000 de lei pentru cei mai buni la ambele probe, alergare și MTB. În loc de medalii, finișerii au primit suveniruri din sare.</p></div>
<div class="poveste"><h3>2015 · Peste 200 la start</h3><p>Cei mai buni au făcut 4 ture în cele 120 de minute. Pe coborârea de pe dealuri se trecea de 60 km/h, iar pe tunel lumina era obligatorie. O parte din taxa de înscriere a mers către o cauză caritabilă, prin Asociația Salvează o Inimă.</p></div>
</div>
</section>

<section class="cutie sectiune">
<h2>Din arhivă</h2>
<div class="galerie">
{figura('piata-primariei-2014', 'Piața Primăriei din Târgu Ocna văzută de sus, în ziua concursului', 'Foto Cristian Vasile · zona de start, 2014')}
{figura('start-mtb-2014', 'Startul cursei MTB din Piața Primăriei', 'Foto Cristian Vasile · startul, 2014')}
{figura('targu-ocna-deal-2015', 'Concurenți pe poteca de pe deal, printre flori galbene', 'Foto Mihai Deneș · 2015')}
{figura('iesire-tunel-2014', 'Ciclist care iese din tunelul Minei Trotuș', 'Foto George David · 2014')}
{figura('targu-ocna-deal-2018', 'Ciclist pe dealul de deasupra orașului', 'Foto Dan Mazilu · 2018')}
{figura('start-primarie-2014', 'Startul din Piața Primăriei, cu turnul cu ceas', 'Foto George David · 2014')}
{figura('targu-ocna-2014-primarie', 'Concurentă pe bicicletă prin holul Primăriei', 'Foto George David · prin Primărie, 2014')}
</div>
</section>

{clipuri([('QN4N40nD_jc', 'Călătorie între Cer și Pământ 2013 — Stațiunea turistică Târgu Ocna', 'piata-primariei-2014', 'Piața Primăriei din Târgu Ocna', '2013 · Stațiunea turistică Târgu Ocna'), ('McHnEhs5miE', 'Călătorie între Cer și Pământ, Târgu Ocna, 26 mai 2013', 'tunel-trotus-2014', 'Ciclist în tunelul minei', '2013 · filmare Nemesies'), ('ihZHHKIjMDA', 'MTB cross country — Între Cer și Pământ, Târgu Ocna, 16 mai 2015', 'start-mtb-2014', 'Startul cursei MTB', '2015 · reportaj Ziarul de Bacău'), ('H4XdS9riYnI', 'Călătorie între Cer și Pământ 2015 — Stațiunea turistică Târgu Ocna', 'targu-ocna-deal-2015', 'Concurenți pe poteca de pe deal', '2015 · Stațiunea turistică Târgu Ocna'), ('E0SJMSoaOXg', 'MTB Călătorie între Cer și Pământ, Târgu Ocna 2016', 'iesire-tunel-2014', 'Ieșirea din tunelul minei', '2016 · Run, Ride &amp; Listen'), ('l4TQP7UrEtE', 'Călătorie între Cer și Pământ 2016 — traseul în concurs', 'targu-ocna-deal-2018', 'Ciclist pe dealul de deasupra orașului', '2016 · tura filmată de pe bicicletă, Alex P.'), ('lj5W2il25tA', 'MTB Călătorie între Cer și Pământ 2017, Târgu Ocna', 'tunel-trotus-2018', 'Concurent cu frontala aprinsă în tunel', '2017 · Run, Ride &amp; Listen'), ('Y4BuxT-Ckas', 'Călătorie între Cer și Pământ, Târgu Ocna 2017', 'start-primarie-2014', 'Startul din Piața Primăriei', '2017 · filmare Cătălin Maxim')], 'Clipuri de la concurenți și presă', 'Clipuri filmate de concurenți și de presă, publicate pe canalele lor de YouTube.')}
<section class="cutie sectiune doua" style="padding-top:0">
{clip('qz2qcEdkzvE', 'Călătorie între Cer și Pământ 2015 — prezentare RECcreativ', 'start-primarie-2014', 'Startul din Piața Primăriei', 'Prezentarea concursului, 2015 · RECcreativ')}
{clip('a33J-0-nEX4', 'Călătorie între Cer și Pământ 2017 — prezentare RECcreativ', 'tunel-trotus-2018', 'Concurent cu frontala aprinsă în tunel', 'Prezentarea concursului, 2017 · RECcreativ')}
</section>
'''
PAGINI.append(pagina('/targu-ocna/', 'Călătorie între Cer și Pământ — Târgu Ocna',
    'Călătorie între Cer și Pământ, Târgu Ocna: tura de 15 km trece la suprafață și prin Mina Trotuș, la 240 m adâncime. MTB 120 de minute și trail run. Edițiile 2013–2018.',
    ocna, '/targu-ocna/', og='tunel-trotus-2014'))

# ---------------------------------------------------------------- Rezultate
rezultate = f'''
<section class="cutie antet-pagina">
<p class="supratitlu">Rezultate</p>
<h1>Câștigători și participanți</h1>
<p class="introducere text-gri">Pe scurt, pentru fiecare ediție: data, câți au fost la start și cine a câștigat.</p>
<p class="text-gri">Clasamentele complete din 2017 sunt la Cronometraj.ro: <a href="https://cronometraj.racetecresults.com/results.aspx?CId=16648&amp;RId=124" rel="noopener">MTB</a> și <a href="https://cronometraj.racetecresults.com/results.aspx?CId=16648&amp;RId=123" rel="noopener">alergare</a>.</p>
</section>

<section class="cutie" style="padding-bottom:48px">
<h2>TransAlpin Bike Marathon · Rânca</h2>
<div class="tabel-cutie">
<table>
<thead><tr><th scope="col">An</th><th scope="col">Participanți</th><th scope="col">Marathon</th><th scope="col">Classic</th></tr></thead>
<tbody>
<tr><td>2013</td><td>246 de înscriși, 234 la start, 202 la sosire · 45 clasați la Marathon, 118 la Classic, 16 echipe Family</td><td>Daniel Roșioru</td><td>Alexandru Pufan, 2:06:44</td></tr>
<tr><td>2012</td><td>175 de înscriși · 32 clasați la Marathon, 86 la Classic, plus Family</td><td>Marius Petrache, 3:08:57</td><td>Norbert Szentes, 2:04:45</td></tr>
<tr><td>2011</td><td>248 de înscriși · 36 clasați la Marathon, 106 la Classic, plus Family</td><td>Marian Frunzeanu, 3:09:00</td><td>Bogdan Vlad, 2:00:52</td></tr>
</tbody>
</table>
</div>
</section>

<section class="alb">
<div class="cutie sectiune">
<h2>Călătorie între Cer și Pământ · Târgu Ocna</h2>
<div class="tabel-cutie">
<table>
<thead><tr><th scope="col">Ediția</th><th scope="col">Data</th><th scope="col">Participanți</th><th scope="col">Câștigători</th></tr></thead>
<tbody>
<tr><td>a 6-a</td><td>septembrie 2018</td><td>peste 250</td><td>Elite masculin: Bogdan Duca</td></tr>
<tr><td>a 5-a</td><td>iunie 2017</td><td>303: 191 la MTB, 80 la semimaraton, 32 la cros</td><td>MTB: Bogdan Duca, 4 ture în 2:36:16 · Emese Fodor, 2:42:29<br>Semimaraton 21 km: Octavian Ciorescu, 1:32:17 · Andreea Călugăru, 2:10:06<br>Cros 5 km: Tiberiu Maxim, 22:10 · Maria Cristina Schiparieff, 28:42</td></tr>
<tr><td>a 4-a</td><td>octombrie 2016</td><td>226 de înscriși, 212 la start</td><td>General: Mihai Frunză, 2:14:43</td></tr>
<tr><td>a 3-a</td><td>mai 2015</td><td>peste 200 la start</td><td>Elite masculin: Marius Petrache · Elite feminin: Emese Fodor</td></tr>
<tr><td>a 2-a</td><td>iunie 2014</td><td>peste 100 la start</td><td>General masculin: Ferenc Ilyes · Feminin: Beata Adrienn Piringer</td></tr>
<tr><td>prima</td><td>mai 2013</td><td>181 de înscriși, 160 la start</td><td>Elite masculin: Arpad Kelemen · Elite feminin: Beata Adrienn Piringer · Open masculin: Dorin Dîrnescu · Open feminin: Ana Săftiuc</td></tr>
</tbody>
</table>
</div>
</div>
</section>

<section class="cutie sectiune">
<h2>Călătorie spre Centrul Pământului · Slănic Prahova</h2>
<div class="tabel-cutie">
<table>
<thead><tr><th scope="col">Ediția</th><th scope="col">Data</th><th scope="col">Participanți</th><th scope="col">Câștigători</th></tr></thead>
<tbody>
<tr><td>a 2-a</td><td>februarie 2015</td><td>300</td><td>General masculin: Răzvan Jugănaru · Feminin: Doina Țiței</td></tr>
<tr><td>prima</td><td>februarie 2013</td><td>249 la start</td><td>General masculin: Arpad Kelemen · Feminin: Deborah Faoro</td></tr>
</tbody>
</table>
</div>
<p class="text-gri" style="margin-top:32px">La categoriile de juniori și copii publicăm doar prenumele și inițiala numelui. Ai fost la start și ai clasamentul unei ediții care lipsește aici? <a href="mailto:{EMAIL}">Scrie-ne</a>.</p>
</section>
'''
PAGINI.append(pagina('/rezultate/', 'Rezultate',
    'Rezultatele concursurilor TransAlpin Bike: câștigători și participanți la Rânca (2011–2013), Slănic Prahova (2013, 2015) și Târgu Ocna (2013–2018).',
    rezultate, '/rezultate/'))

# ---------------------------------------------------------------- Galerie
galerie = f'''
<section class="cutie antet-pagina">
<p class="supratitlu">Galerie</p>
<h1>Fotografii și clipuri</h1>
<p class="introducere text-gri">O selecție din cele peste 13.000 de fotografii făcute la concursurile noastre. Mulțumim fotografilor care ne-au însoțit pe trasee. Albumele complete sunt pe paginile noastre de Facebook.</p>
<div class="butoane" style="margin-top:8px"><a class="buton buton-contur" href="{FB_SALINE}" rel="noopener">Albume Slănic și Târgu Ocna</a><a class="buton buton-contur" href="{FB_ASOC}" rel="noopener">Albume Rânca</a></div>
</section>

<section class="cutie" style="padding-bottom:56px">
<h2>Călătorie între Cer și Pământ · Târgu Ocna</h2>
<div class="galerie">
{figura('tunel-trotus-2018', 'Concurent cu frontala aprinsă în tunelul Minei Trotuș', 'Foto Daniel Colceru · 2018', lazy=False)}
{figura('targu-ocna-deal-2018', 'Ciclist pe dealul de deasupra orașului', 'Foto Dan Mazilu · 2018', lazy=False)}
{figura('targu-ocna-deal-2015', 'Concurenți pe poteca de pe deal', 'Foto Mihai Deneș · 2015', lazy=False)}
{figura('tunel-trotus-2014', 'Ciclist în tunel, pe traseul marcat', 'Foto Cristian Vasile · 2014')}
{figura('piata-primariei-2014', 'Piața Primăriei văzută de sus', 'Foto Cristian Vasile · 2014')}
{figura('start-mtb-2014', 'Startul cursei MTB', 'Foto Cristian Vasile · 2014')}
{figura('iesire-tunel-2014', 'Ieșirea din tunelul Minei Trotuș', 'Foto George David · 2014')}
{figura('start-primarie-2014', 'Startul din Piața Primăriei, cu turnul cu ceas', 'Foto George David · 2014')}
{figura('targu-ocna-2014-primarie', 'Concurentă pe bicicletă prin holul Primăriei', 'Foto George David · prin Primărie, 2014')}
</div>
</section>

<section class="cutie" style="padding-bottom:56px">
<h2>Călătorie spre Centrul Pământului · Slănic Prahova</h2>
<div class="galerie">
{figura('slanic-start-2015', 'Plutonul la start, în lumină mov', 'Foto Cristian Vasile · 2015')}
{figura('slanic-sala-2015', 'Cicliști în sala mare a salinei', 'Foto Cristian Vasile · 2015')}
{figura('slanic-start-2013', 'Startul primei ediții', 'Foto Dragoș Constantin · 2013')}
</div>
</section>

<section class="cutie" style="padding-bottom:56px">
<h2>TransAlpin Bike Marathon · Rânca</h2>
<div class="galerie">
{figura('stana-2011-focul', 'Cicliști în jurul focului, în stâna de pe munte', 'Focul din stână · 2011 · Arhiva TransAlpin Bike')}
{figura('stana-2011-folii-grup', 'Cicliști înveliți în folie aurie, în ploaie', 'Furtuna de pe creastă · 2011 · Arhiva TransAlpin Bike')}
{figura('stana-2011-folie-aurie', 'Ciclist în folie aurie, lângă stână', 'Sosirea la stână · 2011 · Arhiva TransAlpin Bike')}
{figura('ranca-pluton-2013', 'Pluton de concurenți la urcare', 'Foto Petruț Floroiu · 2013')}
{figura('ranca-marcaj-2013', 'Marcaj pe creasta Parângului', 'Foto Dragoș Constantin · 2013')}
{figura('ranca-2011', 'Pluton pe platoul de sub creastă', 'Prima ediție, 2011 · Arhiva TransAlpin Bike')}
</div>
</section>

<section class="intunecat">
<div class="cutie sectiune">
<h2>Clipuri</h2>
<div class="doua" style="margin-top:24px">
{clip('Go3didMkpVw', 'Teaser Călătorie între Cer și Pământ 2013', 'video-targu-ocna-2013', 'Cicliști în galeria salinei', 'Târgu Ocna 2013 · teaser')}
{clip('soFg25fsMcI', 'Călătorie spre Centrul Pământului — Salina Slănic Prahova', 'slanic-sala-2015', 'Cicliști în sala mare a salinei', 'Salina Slănic Prahova')}
{clip('RaiQMmwF7DA', 'Recunoaștere traseu TransAlpin Bike Marathon 2013', 'ranca-pluton-2013', 'Pluton la urcare', 'Rânca 2013 · recunoașterea traseului')}
{clip('ch_T8Ne3IK4', 'Transalpin Bike Marathon 2011', 'r-hcampian-2011-start-ranca', 'Plutonul la start, pe pârtia din Rânca', 'Rânca 2011 · Revista Mbike')}
{clip('a33J-0-nEX4', 'Călătorie între Cer și Pământ 2017 — prezentare RECcreativ', 'tunel-trotus-2018', 'Concurent în tunel', 'Târgu Ocna 2017 · RECcreativ')}
{clip('qz2qcEdkzvE', 'Călătorie între Cer și Pământ 2015 — prezentare RECcreativ', 'start-primarie-2014', 'Startul din Piața Primăriei', 'Târgu Ocna 2015 · RECcreativ')}
{clip('pZN0HcV1xXY', 'Călătorie spre Centrul Pământului 2015 — Slănic Prahova, film RECcreativ', 'slanic-start-2015', 'Plutonul la start, cu frontalele aprinse', 'Slănic 2015 · RECcreativ')}
</div>
<p style="margin-top:24px">Mai multe clipuri, filmate de concurenți și de presă, sunt pe paginile fiecărui concurs: <a href="/targu-ocna/">Târgu Ocna</a>, <a href="/salina-slanic/">Slănic</a>, <a href="/maraton-ranca/">Rânca</a>. <a href="{YOUTUBE}" rel="noopener">Canalul nostru de YouTube →</a></p>
</div>
</section>
'''
PAGINI.append(pagina('/galerie/', 'Galerie',
    'Fotografii și clipuri de la concursurile TransAlpin Bike: Rânca, Salina Slănic Prahova și Târgu Ocna.',
    galerie, '/galerie/'))

# ---------------------------------------------------------------- Parteneri
def etichete(lista):
    return '<ul class="etichete">' + ''.join(f'<li>{x}</li>' for x in lista) + '</ul>'

parteneri = f'''
<section class="cutie antet-pagina">
<p class="supratitlu">Parteneri și presă</p>
<h1>Alături de noi, de-a lungul anilor</h1>
<p class="introducere text-gri">Concursurile noastre n-ar fi existat fără instituțiile și redacțiile de mai jos. Le mulțumim tuturor.</p>
</section>

<section class="cutie" style="padding-bottom:48px">
<h2>Parteneri instituționali</h2>
{etichete(['SALROM — Societatea Națională a Sării', 'Primăria Târgu Ocna', 'Consiliul Județean Gorj', 'Salvamont Gorj', 'Primăria Baia de Fier', 'Inspectoratul de Poliție Județean Gorj', 'Poliția Târgu Ocna', 'IGSU', 'Jandarmeria Montană', 'Federația Română de Ciclism', 'Federația Română de Atletism'])}
</section>

<section class="cutie sectiune">
<h2>Parteneri media</h2>
{etichete(['Digi Sport', 'Digi24', 'Radio România Iași', 'Radio România Actualități', 'Kiss FM', 'Bike FM', 'Kit Radio/TV', 'Gazeta de Sud', 'Ziarul de Bacău', 'Sport Băcăul', 'Informatorul Moldovei', 'Arena Vâlceană', 'Informația Harghitei', 'TopGear', 'InSport', 'Sport în Gorj', 'dirtbike.ro', 'freerider.ro', 'ciclism.ro', 'adrenallina.ro', 'RunningMag', 'alerg.ro', 'Diva în bocanci', 'Dor de ducă', 'Profit', 'i-Reporter'])}
<p class="text-gri" style="margin-top:32px">Vrei să fii alături de noi la edițiile viitoare? <a href="/contact/">Scrie-ne</a>.</p>
</section>
'''
PAGINI.append(pagina('/parteneri/', 'Parteneri și presă',
    'Partenerii instituționali și partenerii media ai concursurilor TransAlpin Bike, din 2011 până în 2018.',
    parteneri, '/parteneri/'))

# ---------------------------------------------------------------- Contact
contact = f'''
<section class="cutie antet-pagina">
<p class="supratitlu">Contact</p>
<h1>Scrie-ne</h1>
<p class="introducere text-gri">Pentru întrebări despre concursuri, parteneriate sau fotografii din arhivă, scrie-ne pe e-mail sau pe Facebook.</p>
</section>

<section class="cutie doua" style="padding-bottom:80px">
<div>
<h2>E-mail și rețele</h2>
<p style="font-size:21px;font-weight:600"><a href="mailto:{EMAIL}">{EMAIL}</a></p>
<ul style="padding-left:20px">
<li><a href="{FB_ASOC}" rel="noopener">Facebook · Asociația Sportivă TransAlpin Bike</a></li>
<li><a href="{FB_SALINE}" rel="noopener">Facebook · Călătorie spre Centrul Pământului (concursurile din saline)</a></li>
<li><a href="{YOUTUBE}" rel="noopener">YouTube · TransAlpinBike</a></li>
</ul>
</div>
<div>
<h2>Datele asociației</h2>
<p>Asociația Sportivă TransAlpin Bike<br>
Str. Tudor Vladimirescu nr. 89A<br>
Târgu Jiu, jud. Gorj</p>
<p class="text-gri">CIF 28949944<br>Registrul Asociațiilor și Fundațiilor Gorj, nr. 76 din 11.07.2011</p>
</div>
</section>
'''
PAGINI.append(pagina('/contact/', 'Contact',
    'Contact Asociația Sportivă TransAlpin Bike: e-mail, Facebook, YouTube și datele de identificare ale asociației.',
    contact, '/contact/'))

# ---------------------------------------------------------------- Confidențialitate
conf = f'''
<section class="cutie antet-pagina" style="max-width:860px">
<p class="supratitlu">Confidențialitate</p>
<h1>Ce date folosește acest site</h1>
<p class="introducere text-gri">Pe scurt: site-ul nu are formulare, conturi, reclame sau statistici de trafic și nu pune cookie-uri proprii. Singura excepție sunt clipurile YouTube, pe care le încărcăm doar dacă ești de acord.</p>
</section>

<section class="cutie" style="max-width:860px;padding-bottom:80px">
<h2>Cine răspunde de date</h2>
<p>Asociația Sportivă TransAlpin Bike, Str. Tudor Vladimirescu nr. 89A, Târgu Jiu, jud. Gorj, CIF 28949944. Ne poți scrie la <a href="mailto:{EMAIL}">{EMAIL}</a>.</p>

<h2 style="margin-top:40px">Clipurile YouTube</h2>
<p>Clipurile de pe site sunt găzduite de YouTube (Google Ireland Limited). Până nu le pornești, în locul lor vezi doar o fotografie găzduită pe site-ul nostru și nimic nu se încarcă de la YouTube.</p>
<p>Dacă accepți, clipul se încarcă de pe youtube-nocookie.com. Din acel moment, YouTube primește adresa ta IP și poate salva cookie-uri în browserul tău, după <a href="https://policies.google.com/privacy?hl=ro" rel="noopener">politica de confidențialitate Google</a>.</p>
<p>Alegerea ta (de acord sau nu) o ținem doar în browserul tău, ca să nu te întrebăm la fiecare pagină. Nu ajunge la noi. O poți schimba oricând: <button type="button" class="buton buton-contur" data-actiune="setari" style="min-height:44px;padding:0 14px">Schimbă alegerea pentru clipuri</button></p>

<h2 style="margin-top:40px">Fonturi, fotografii și găzduire</h2>
<p>Fonturile și fotografiile sunt găzduite pe site-ul nostru, nu la terți. Serverul care găzduiește site-ul poate păstra pentru scurt timp, din motive tehnice și de securitate, jurnale cu adresa IP și pagina cerută.</p>

<h2 style="margin-top:40px">Când ne scrii</h2>
<p>Dacă ne trimiți un e-mail, folosim adresa și mesajul tău doar ca să-ți răspundem.</p>

<h2 style="margin-top:40px">Drepturile tale</h2>
<p>Ai dreptul să ceri acces la datele tale, corectarea sau ștergerea lor și să te opui folosirii lor. Ne poți scrie la adresa de mai sus. Poți depune o plângere și la Autoritatea Națională de Supraveghere a Prelucrării Datelor cu Caracter Personal (<a href="https://www.dataprotection.ro" rel="noopener">dataprotection.ro</a>).</p>

<h2 style="margin-top:40px">Fotografiile de la concursuri</h2>
<p>Dacă apari într-o fotografie de pe site și vrei s-o scoatem, scrie-ne și o retragem.</p>
</section>
'''
PAGINI.append(pagina('/confidentialitate/', 'Confidențialitate',
    'Ce date folosește site-ul TransAlpin Bike: fără cookie-uri proprii; clipurile YouTube se încarcă doar cu acordul tău.',
    conf))

# ---------------------------------------------------------------- 404
nf = '''
<section class="cutie antet-pagina" style="padding-bottom:120px">
<p class="supratitlu">Pagina nu există</p>
<h1>Ai ieșit de pe traseu</h1>
<p class="introducere text-gri">Pagina pe care o cauți nu mai există sau adresa e greșită. Mulți ne caută după adresele site-urilor vechi; tot ce era acolo e acum aici.</p>
<div class="butoane"><a class="buton buton-plin" href="/">Înapoi la prima pagină</a><a class="buton buton-contur" href="/targu-ocna/">Călătorie între Cer și Pământ</a></div>
</section>
'''
pagina('/404.html', 'Pagina nu există', 'Pagina căutată nu există pe site-ul TransAlpin Bike.', nf)

# ---------------------------------------------------------------- fișiere de serviciu
open(os.path.join(OUT, 'favicon.svg'), 'w').write(
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 36 36"><rect width="36" height="36" rx="6" fill="#121417"/>'
    '<path d="M5 25 L13 12 L18 19.5 L22 15 L31 25 Z" fill="none" stroke="#F2F3EF" stroke-width="2.6" stroke-linejoin="round"/>'
    '<path d="M5 29 H31" stroke="#E0532B" stroke-width="2.6"/></svg>')
open(os.path.join(OUT, 'robots.txt'), 'w').write(f'User-agent: *\nAllow: /\n\nSitemap: {DOMENIU}/sitemap.xml\n')
open(os.path.join(OUT, 'sitemap.xml'), 'w').write(
    '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
    ''.join(f'  <url><loc>{DOMENIU}{p}</loc></url>\n' for p in PAGINI) + '</urlset>\n')
print('pagini:', len(PAGINI) + 1)

import traduce
traduce.main(OUT, DOMENIU, PAGINI)
