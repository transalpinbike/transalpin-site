# Găsește bucățile de text de tradus din paginile românești generate
import glob, re, json
from bs4 import BeautifulSoup, NavigableString, Comment
INLINE = {'a','strong','em','b','i','span','abbr','small','br','time','code','sup','sub','u','mark','s'}
LIT = re.compile('[A-Za-zĂÂÎȘȚăâîșț]')
ATTR = ('alt','aria-label','title','data-titlu','placeholder','data-eticheta')

def unitati(soup):
    units = []
    body = soup.body
    seen = set()
    for t in body.find_all(string=True):
        if isinstance(t, Comment) or not LIT.search(t): continue
        if t.find_parent(['script','style','svg']): continue
        el = t.parent
        while el.name in INLINE and el.parent is not None and el.parent.name != 'body':
            el = el.parent
        if id(el) in seen: continue
        seen.add(id(el)); units.append(el)
    # o unitate nu are voie să conțină altă unitate
    ids = {id(u) for u in units}
    out = []
    for u in units:
        if any(id(p) in ids for p in u.parents):
            continue
        out.append(u)
    return out

def inner(el):
    return ''.join(str(c) for c in el.contents).strip()

def atribute(soup):
    v = []
    for el in soup.find_all(True):
        for a in ATTR:
            if el.has_attr(a) and LIT.search(el[a]): v.append(el[a])
    for m in soup.find_all('meta'):
        if m.get('name') == 'description' or m.get('property') in ('og:title','og:description'):
            v.append(m['content'])
    v.append(soup.title.string)
    return v

if __name__ == '__main__':
    U, A = {}, {}
    for f in sorted(glob.glob('site/**/*.html', recursive=True)):
        if f.startswith(('site/en/','site/nl/')): continue
        s = BeautifulSoup(open(f, encoding='utf-8').read(), 'html.parser')
        for u in unitati(s):
            k = inner(u); U.setdefault(k, f)
        for a in atribute(s): A.setdefault(a, f)
    json.dump({'blocuri': U, 'atribute': A}, open('/tmp/de-tradus.json','w',encoding='utf-8'), ensure_ascii=False, indent=0)
    print(len(U), sum(len(k) for k in U), len(A), sum(len(k) for k in A))
