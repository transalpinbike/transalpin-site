"""Verifică site-ul local: pagini, imagini, linkuri, cereri spre terți, acordul pentru YouTube."""
import subprocess, time, sys, os, re
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright

SITE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'site')
SHOTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'capturi')
os.makedirs(SHOTS, exist_ok=True)
PORT = 8765
_yaml = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'render.yaml'), encoding='utf-8').read()
CSP = re.search(r"name: Content-Security-Policy\s+value: \"(.+?)\"", _yaml).group(1)

def cu_csp(route):
    r = route.fetch()
    h = dict(r.headers); h['content-security-policy'] = CSP
    route.fulfill(response=r, headers=h)
BASE = f'http://127.0.0.1:{PORT}'
PAGINI = ['/', '/despre/', '/maraton-ranca/', '/salina-slanic/', '/targu-ocna/', '/rezultate/',
          '/galerie/', '/parteneri/', '/contact/', '/confidentialitate/', '/404.html']
# aceleași pagini în engleză și olandeză
PAGINI += ['/' + l + c for l in ('en', 'nl') for c in PAGINI if c != '/404.html']

srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT), '-d', SITE],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
probleme = []
try:
    with sync_playwright() as p:
        br = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
        for nume, vp, mobil in [('desktop', {'width': 1366, 'height': 900}, False), ('telefon', {'width': 390, 'height': 844}, True)]:
            ctx = br.new_context(viewport=vp, is_mobile=mobil, has_touch=mobil, device_scale_factor=1)
            ctx.route(BASE + '/**', cu_csp)
            pg = ctx.new_page()
            terti, erori = [], []
            pg.on('request', lambda r: terti.append(r.url) if urlparse(r.url).hostname not in ('127.0.0.1',) and not r.url.startswith('data:') else None)
            pg.on('console', lambda m: erori.append(m.text) if m.type == 'error' else None)
            pg.on('pageerror', lambda ex: erori.append(str(ex)))
            linkuri = set()
            for cale in PAGINI:
                terti.clear(); erori.clear()
                r = pg.goto(BASE + cale, wait_until='networkidle')
                if r.status != 200 and cale != '/404.html':
                    probleme.append(f'{nume} {cale}: status {r.status}')
                # forțează încărcarea imaginilor leneșe
                pg.evaluate('''async()=>{document.querySelectorAll("img[loading=lazy]").forEach(i=>i.loading="eager"); await Promise.all([...document.images].map(i=>i.complete&&i.naturalWidth?0:new Promise(r=>{i.onload=i.onerror=r; setTimeout(r,8000)})))}''')
                rupte = pg.evaluate('[...document.images].filter(i=>!i.complete||i.naturalWidth===0).map(i=>i.src)')
                if rupte: probleme.append(f'{nume} {cale}: imagini rupte {rupte}')
                alt_lipsa = pg.evaluate('[...document.images].filter(i=>!i.hasAttribute("alt")).length')
                if alt_lipsa: probleme.append(f'{nume} {cale}: {alt_lipsa} imagini fără alt')
                lat = pg.evaluate('document.documentElement.scrollWidth')
                if lat > vp['width'] + 1: probleme.append(f'{nume} {cale}: pagina e mai lată decât ecranul ({lat}px)')
                mici = pg.evaluate('''[...document.querySelectorAll("a,button,summary")].filter(e=>{const r=e.getBoundingClientRect(); if(!r.width||getComputedStyle(e).visibility=="hidden") return false; const inText=e.closest("p,li,td,figcaption")&&e.tagName=="A"&&!e.classList.contains("buton"); return !inText && r.height<40}).map(e=>e.textContent.trim().slice(0,30))''')
                if mici: probleme.append(f'{nume} {cale}: ținte mici {mici[:5]}')
                if terti: probleme.append(f'{nume} {cale}: cereri spre terți înainte de acord {terti[:3]}')
                if erori: probleme.append(f'{nume} {cale}: erori în consolă {erori[:3]}')
                h1 = pg.evaluate('document.querySelectorAll("h1").length')
                if h1 != 1: probleme.append(f'{nume} {cale}: {h1} titluri h1')
                for h in pg.evaluate('[...document.querySelectorAll("a[href]")].map(a=>a.getAttribute("href"))'):
                    if h.startswith('/') : linkuri.add(h.split('#')[0])
                slug = cale.strip('/').replace('.html', '').replace('/', '-') or 'acasa'
                pg.evaluate('''async()=>{for(let y=0;y<document.body.scrollHeight;y+=600){scrollTo(0,y);await new Promise(r=>setTimeout(r,60))} scrollTo(0,0)}''')
                pg.wait_for_timeout(800)
                pg.screenshot(path=f'{SHOTS}/{nume}-{slug}.png', full_page=True)
            # banner și clip, o singură dată pe telefon și desktop
            pg.goto(BASE + '/targu-ocna/', wait_until='networkidle')
            if not pg.is_visible('#banner-acord'): probleme.append(f'{nume}: bannerul de acord nu apare pe o pagină cu clipuri')
            pg.goto(BASE + '/contact/', wait_until='networkidle')
            if pg.is_visible('#banner-acord'): probleme.append(f'{nume}: bannerul apare pe o pagină fără clipuri')
            pg.goto(BASE + '/targu-ocna/', wait_until='networkidle')
            clip = pg.locator('.clip').first
            clip.locator('.clip-pornire').click()
            if not clip.locator('.clip-acord').is_visible(): probleme.append(f'{nume}: clic pe clip fără acord nu cere acordul')
            if nume == 'telefon': pg.screenshot(path=f'{SHOTS}/telefon-acord-clip.png')
            pg.route('**/*youtube-nocookie.com/**', lambda r: r.fulfill(status=200, body='<html><body style="background:#000;color:#fff">player</body></html>', content_type='text/html'))
            clip.locator('[data-actiune=accepta-clip]').click()
            src = pg.locator('.clip iframe').first.get_attribute('src')
            if not src or 'youtube-nocookie.com/embed/Go3didMkpVw' not in src: probleme.append(f'{nume}: clipul nu pornește după acord ({src})')
            if pg.is_visible('#banner-acord'): probleme.append(f'{nume}: bannerul rămâne după acord')
            pg.reload(wait_until='networkidle')
            if pg.is_visible('#banner-acord'): probleme.append(f'{nume}: acordul nu se ține minte')
            # retragerea acordului oprește playerul pornit, și în pagina curentă, și în altă filă
            alta = ctx.new_page()
            alta.route('**/*youtube-nocookie.com/**', lambda r: r.fulfill(status=200, body='<html><body>player</body></html>', content_type='text/html'))
            alta.goto(BASE + '/galerie/', wait_until='networkidle')
            alta.locator('.clip .clip-pornire').first.click()
            if alta.locator('.clip iframe').count() != 1: probleme.append(f'{nume}: clipul nu pornește în a doua filă')
            pg.goto(BASE + '/targu-ocna/', wait_until='networkidle')
            pg.locator('.clip .clip-pornire').first.click()
            pg.click('footer [data-actiune=setari]')
            if pg.locator('.clip iframe').count(): probleme.append(f'{nume}: playerul rămâne după retragerea acordului')
            pg.click('#banner-acord [data-actiune=refuza]')
            alta.wait_for_timeout(300)
            if alta.locator('.clip iframe').count(): probleme.append(f'{nume}: playerul din cealaltă filă rămâne după refuz')
            alta.close()
            # bannerul nu acoperă elementul cu focus
            pg.evaluate("localStorage.removeItem('transalpin-acord-youtube')")
            pg.goto(BASE + '/', wait_until='networkidle')
            acoperite = []
            for _ in range(25):
                pg.keyboard.press('Tab')
                r = pg.evaluate('''()=>{const b=document.getElementById("banner-acord"),e=document.activeElement;
                    if(b.hidden||b.contains(e))return null;const a=e.getBoundingClientRect(),c=b.getBoundingClientRect();
                    return a.bottom>c.top&&a.top<c.bottom?(e.textContent||e.getAttribute("aria-label")||"").trim().slice(0,25):null}''')
                if r: acoperite.append(r)
            if acoperite: probleme.append(f'{nume}: bannerul acoperă focusul pe {acoperite[:4]}')
            pg.evaluate("localStorage.setItem('transalpin-acord-youtube','da')")
            # versiunile în engleză și olandeză
            for cale in PAGINI:
                limba = cale.split('/')[1] if cale.startswith(('/en/', '/nl/')) else 'ro'
                if limba == 'ro': continue
                pg.goto(BASE + cale, wait_until='domcontentloaded')
                if pg.evaluate('document.documentElement.lang') != limba: probleme.append(f'{nume} {cale}: lang greșit')
                gresite = pg.evaluate('''l=>[...document.querySelectorAll("a[href^='/']:not(.limba-link)")].map(a=>a.getAttribute("href")).filter(h=>!h.startsWith("/"+l+"/")&&!h.startsWith("/assets/"))''', limba)
                if gresite: probleme.append(f'{nume} {cale}: linkuri care duc în română {gresite[:3]}')
                ramase = pg.evaluate('''()=>{const c=document.body.cloneNode(true); c.querySelectorAll(".clip-eticheta").forEach(e=>e.remove()); const t=c.textContent.replace(/Cer și Pământ/g,""); return (t.match(/\\b(pentru|sunt|care|concursul|traseul|ediția|participanți|Rezultate|Despre noi)\\b/g)||[]).slice(0,5)}''')
                if ramase: probleme.append(f'{nume} {cale}: cuvinte rămase în română {ramase}')
            # butonul de limbă: din română în engleză și din engleză în olandeză
            pg.goto(BASE + '/despre/', wait_until='domcontentloaded')
            pg.click('details.limbi summary')
            pg.click('details.limbi a[hreflang=en]')
            pg.wait_for_load_state('domcontentloaded')
            if not pg.url.endswith('/en/despre/'): probleme.append(f'{nume}: butonul de limbă nu duce la engleză ({pg.url})')
            pg.click('details.limbi summary')
            if nume == 'telefon': pg.screenshot(path=f'{SHOTS}/telefon-buton-limba.png')
            else: pg.screenshot(path=f'{SHOTS}/desktop-buton-limba.png')
            pg.click('details.limbi a[hreflang=nl]')
            pg.wait_for_load_state('domcontentloaded')
            if not pg.url.endswith('/nl/despre/'): probleme.append(f'{nume}: butonul de limbă nu duce la olandeză ({pg.url})')
            # pe telefon, tabelele nu au voie să ascundă coloane în dreapta
            if mobil:
                for cale in ['/', '/rezultate/', '/maraton-ranca/', '/salina-slanic/', '/targu-ocna/', '/en/rezultate/', '/nl/rezultate/']:
                    pg.goto(BASE + cale, wait_until='domcontentloaded')
                    ascunse = pg.evaluate('[...document.querySelectorAll(".tabel-cutie")].filter(t=>t.scrollWidth>t.clientWidth+1).length')
                    if ascunse: probleme.append(f'{nume} {cale}: {ascunse} tabele mai late decât ecranul')
            # slideshow: la început se încarcă doar prima poză, a doua după încărcarea paginii
            pg.goto(BASE + '/', wait_until='load')
            pg.wait_for_timeout(300)
            cerute = pg.evaluate('[...document.querySelectorAll(".erou-slide img")].filter(i=>!i.hasAttribute("data-src")).length')
            if cerute != 2: probleme.append(f'{nume}: slideshow-ul a cerut {cerute} poze la început, nu 2')
            pg.click('.erou-sageata[data-pas="1"]') if mobil else pg.click('.erou-punct >> nth=4')
            pg.wait_for_timeout(1500)
            if not pg.evaluate('(()=>{const i=document.querySelector(".erou-slide.activ img");return i.complete&&i.naturalWidth>1})()'):
                probleme.append(f'{nume}: poza din slideshow nu apare după clic')
            # pagina 404 în limba adresei
            for l, titlu in (('ro', 'Ai ieșit de pe traseu'), ('en', "You've gone off course"), ('nl', 'Je bent van de route geraakt')):
                adresa = BASE + ('/' if l == 'ro' else f'/{l}/') + 'nu-exista/'
                pg.route(adresa, lambda r: r.fulfill(status=404, path=os.path.join(SITE, '404.html'), content_type='text/html; charset=utf-8', headers={'content-security-policy': CSP}))
                pg.goto(adresa, wait_until='networkidle')
                pg.wait_for_timeout(300)
                if pg.text_content('h1').strip() != titlu or pg.evaluate('document.documentElement.lang') != l:
                    probleme.append(f'{nume}: pagina 404 nu e în {l} ({pg.text_content("h1")})')
            # linkuri interne
            for h in sorted(linkuri):
                r = pg.request.get(BASE + h)
                if r.status != 200: probleme.append(f'link rupt {h} -> {r.status}')
            # cererile încă în zbor nu mai contează când închidem
            ctx.unroute_all(behavior='ignoreErrors')
            ctx.close()
        br.close()
finally:
    srv.terminate()

print('PROBLEME:' if probleme else 'Totul e în regulă.')
for x in probleme: print(' -', x)
