# Butonul de limbă (steag + cod) din capul fiecărei pagini
LIMBI = [
    ('ro', 'RO', 'Română', 'ro_RO'),
    ('en', 'EN', 'English', 'en_GB'),
    ('nl', 'NL', 'Nederlands', 'nl_NL'),
]

STEAG = {
    'ro': '<svg class="steag" viewBox="0 0 30 20" aria-hidden="true" focusable="false">'
          '<rect width="10" height="20" fill="#002B7F"/><rect x="10" width="10" height="20" fill="#FCD116"/>'
          '<rect x="20" width="10" height="20" fill="#CE1126"/></svg>',
    'en': '<svg class="steag" viewBox="0 0 60 40" aria-hidden="true" focusable="false">'
          '<clipPath id="uk-{n}"><rect width="60" height="40"/></clipPath><g clip-path="url(#uk-{n})">'
          '<rect width="60" height="40" fill="#012169"/>'
          '<path d="M0 0L60 40M60 0L0 40" stroke="#fff" stroke-width="8"/>'
          '<path d="M0 0L60 40M60 0L0 40" stroke="#C8102E" stroke-width="3"/>'
          '<path d="M30 0V40M0 20H60" stroke="#fff" stroke-width="12"/>'
          '<path d="M30 0V40M0 20H60" stroke="#C8102E" stroke-width="7"/></g></svg>',
    'nl': '<svg class="steag" viewBox="0 0 30 20" aria-hidden="true" focusable="false">'
          '<rect width="30" height="20" fill="#21468B"/><rect width="30" height="13.34" fill="#fff"/>'
          '<rect width="30" height="6.67" fill="#AE1C28"/></svg>',
}

ETICHETA = {'ro': 'Limba', 'en': 'Language', 'nl': 'Taal'}


def cale_in(limba, cale):
    """Adresa aceleiași pagini în altă limbă. Pagina 404 trimite la prima pagină."""
    if cale == '/404.html':
        cale = '/'
    return cale if limba == 'ro' else '/' + limba + cale


def buton(cale, limba='ro'):
    cod, nume = next((c, n) for l, c, n, _ in LIMBI if l == limba)
    n = [0]

    def steag(l):
        n[0] += 1
        return STEAG[l].replace('{n}', str(n[0]))

    elemente = ''.join(
        f'<li><a class="limba-link" href="{cale_in(l, cale)}" hreflang="{l}" lang="{l}"'
        + (' aria-current="true"' if l == limba else '')
        + f'>{steag(l)}<span>{nume_l}</span></a></li>'
        for l, _, nume_l, _ in LIMBI)
    return (f'<details class="limbi"><summary aria-label="{ETICHETA[limba]}: {nume}">'
            f'{steag(limba)}<span>{cod}</span></summary><ul>{elemente}</ul></details>')


def alternative(cale, domeniu):
    if cale == '/404.html':
        return ''
    r = ''.join(f'<link rel="alternate" hreflang="{l}" href="{domeniu}{cale_in(l, cale)}">\n' for l, *_ in LIMBI)
    return r + f'<link rel="alternate" hreflang="x-default" href="{domeniu}{cale}">\n'
