/* Textele scriptului, în limba paginii */
var TEXTE = {
  ro: {porneste: 'Pornește schimbarea pozelor', opreste: 'Oprește schimbarea pozelor',
       sters: 'Am șters alegerea ta. Data viitoare când pornești un clip te întrebăm din nou.'},
  en: {porneste: 'Start the slideshow', opreste: 'Stop the slideshow',
       sters: 'Your choice has been cleared. Next time you play a video, we will ask you again.'},
  nl: {porneste: 'Diavoorstelling starten', opreste: 'Diavoorstelling stoppen',
       sters: 'Je keuze is gewist. De volgende keer dat je een video start, vragen we het je opnieuw.'}
};
var T = TEXTE[(document.documentElement.lang || 'ro').slice(0, 2)] || TEXTE.ro;

/* Meniul de pe telefon și butonul de limbă se închid la un clic în afara lor sau cu Esc. */
document.addEventListener('click', function (ev) {
  var deschise = document.querySelectorAll('details.limbi[open], details.meniu-mobil[open]');
  for (var i = 0; i < deschise.length; i++) if (!deschise[i].contains(ev.target)) deschise[i].removeAttribute('open');
});
document.addEventListener('keydown', function (ev) {
  if (ev.key !== 'Escape') return;
  var deschise = document.querySelectorAll('details.limbi[open], details.meniu-mobil[open]');
  for (var i = 0; i < deschise.length; i++) { deschise[i].removeAttribute('open'); deschise[i].querySelector('summary').focus(); }
});

/* TransAlpin Bike — clipurile YouTube se încarcă doar după acordul vizitatorului. */
(function () {
  var CHEIE = 'transalpin-acord-youtube';

  function citeste() {
    try { return localStorage.getItem(CHEIE); } catch (e) { return null; }
  }
  function scrie(valoare) {
    try {
      if (valoare === null) localStorage.removeItem(CHEIE);
      else localStorage.setItem(CHEIE, valoare);
    } catch (e) { /* fără stocare: întrebăm din nou data viitoare */ }
  }

  var acordSesiune = citeste();
  var originale = [];   // ce era în fiecare clip înainte de pornire: [clip, html]

  // La retragerea acordului, playerele deja pornite dispar și revin pozele de previzualizare.
  function opresteClipuri() {
    for (var i = 0; i < originale.length; i++) {
      var clip = originale[i][0];
      if (clip.querySelector('iframe')) { clip.innerHTML = originale[i][1]; clip.classList.remove('intreaba'); }
    }
    originale = [];
  }

  // Bannerul stă fix jos: îi facem loc la finalul paginii și nu-l lăsăm să acopere elementul cu focus.
  function banner() { return document.getElementById('banner-acord'); }
  function rezervaLoc() {
    var b = banner(), h = (b && !b.hidden) ? b.offsetHeight + 24 : 0;
    document.body.style.paddingBottom = h ? h + 'px' : '';
    document.documentElement.style.scrollPaddingBottom = h ? h + 'px' : '';
  }
  function arataBanner() {
    var b = banner();
    if (!b) return false;
    b.hidden = false;
    rezervaLoc();
    return true;
  }
  document.addEventListener('focusin', function (ev) {
    var b = banner();
    if (!b || b.hidden || b.contains(ev.target)) return;
    var jos = ev.target.getBoundingClientRect().bottom, sus = b.getBoundingClientRect().top;
    if (jos > sus - 8) window.scrollBy(0, jos - sus + 16);
  });
  window.addEventListener('resize', rezervaLoc);

  function pornesteClip(clip) {
    var id = clip.getAttribute('data-youtube');
    var titlu = clip.getAttribute('data-titlu') || 'Clip YouTube';
    var iframe = document.createElement('iframe');
    iframe.src = 'https://www.youtube-nocookie.com/embed/' + encodeURIComponent(id) + '?autoplay=1&rel=0';
    iframe.title = titlu;
    iframe.allow = 'accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; fullscreen';
    iframe.allowFullscreen = true;
    iframe.referrerPolicy = 'strict-origin-when-cross-origin';
    originale.push([clip, clip.innerHTML]);
    clip.innerHTML = '';
    clip.appendChild(iframe);
    iframe.focus();
  }

  function ascundeBanner() {
    var b = banner();
    if (b) b.hidden = true;
    rezervaLoc();
  }

  function accepta() {
    acordSesiune = 'da';
    scrie('da');
    ascundeBanner();
  }
  function refuza() {
    acordSesiune = 'nu';
    scrie('nu');
    opresteClipuri();
    ascundeBanner();
  }

  document.addEventListener('click', function (ev) {
    var t = ev.target.closest ? ev.target.closest('[data-actiune]') : null;
    if (!t) return;
    var actiune = t.getAttribute('data-actiune');
    var clip = t.closest('.clip');

    if (actiune === 'porneste' && clip) {
      if (acordSesiune === 'da') pornesteClip(clip);
      else {
        clip.classList.add('intreaba');
        var b = clip.querySelector('.clip-acord .buton-plin');
        if (b) b.focus();
      }
    } else if (actiune === 'accepta-clip' && clip) {
      accepta();
      pornesteClip(clip);
    } else if (actiune === 'renunta-clip' && clip) {
      clip.classList.remove('intreaba');
      var p = clip.querySelector('.clip-pornire');
      if (p) p.focus();
    } else if (actiune === 'accepta') {
      accepta();
    } else if (actiune === 'refuza') {
      refuza();
    } else if (actiune === 'setari') {
      scrie(null);
      acordSesiune = null;
      opresteClipuri();
      if (arataBanner()) { var x = banner().querySelector('button'); if (x) x.focus(); }
      else alert(T.sters);
    }
  });

  // Bannerul apare doar pe paginile cu clipuri și doar dacă vizitatorul nu a ales încă.
  if (document.querySelector('.clip') && acordSesiune === null) arataBanner();

  // Alegerea făcută în altă filă se aplică și aici: la refuz sau ștergere, playerele se opresc.
  window.addEventListener('storage', function (ev) {
    if (ev.key !== CHEIE && ev.key !== null) return;
    acordSesiune = citeste();
    if (acordSesiune !== 'da') opresteClipuri();
    if (acordSesiune === null && document.querySelector('.clip')) arataBanner();
    else if (acordSesiune !== null) ascundeBanner();
  });
})();

/* Pozele din capul primei pagini se schimbă singure; se pot opri cu butonul de pauză. */
(function () {
  var cutie = document.querySelector('[data-slideshow]');
  if (!cutie) return;
  var slides = cutie.querySelectorAll('.erou-slide');
  var erou = cutie.parentNode;
  var puncte = erou.querySelectorAll('.erou-punct');
  var pauza = erou.querySelector('.erou-pauza');
  var credit = erou.parentNode.querySelector('.erou-credit');   // numele fotografului, sub poză
  var curent = 0, timer = null, opritDeVizitator = false;
  var faraMiscare = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  // Pozele 2–8 au adresa în data-src și se încarcă doar când urmează să apară, ca prima să vină repede.
  function incarca(i) {
    var im = slides[(i + slides.length) % slides.length].querySelector('img[data-src]');
    if (!im) return;
    if (im.getAttribute('data-srcset')) { im.srcset = im.getAttribute('data-srcset'); im.removeAttribute('data-srcset'); }
    im.src = im.getAttribute('data-src');
    im.removeAttribute('data-src');
  }
  function arata(i) {
    incarca(i); incarca(i + 1);
    slides[curent].classList.remove('activ');
    slides[curent].setAttribute('aria-hidden', 'true');
    puncte[curent].removeAttribute('aria-current');
    curent = (i + slides.length) % slides.length;
    slides[curent].classList.add('activ');
    slides[curent].removeAttribute('aria-hidden');
    var leg = slides[curent].querySelector('figcaption');
    if (credit && leg) credit.textContent = leg.textContent;
    puncte[curent].setAttribute('aria-current', 'true');
  }
  function porneste() {
    if (timer || opritDeVizitator) return;
    timer = setInterval(function () { arata(curent + 1); }, 3000);
  }
  function opreste() { clearInterval(timer); timer = null; }
  function seteazaPauza(oprit) {
    opritDeVizitator = oprit;
    pauza.textContent = oprit ? '▶' : '❚❚';
    pauza.setAttribute('aria-label', oprit ? T.porneste : T.opreste);
    if (oprit) opreste(); else porneste();
  }
  pauza.addEventListener('click', function () { seteazaPauza(!opritDeVizitator); });
  for (var i = 0; i < puncte.length; i++) {
    (function (k) {
      puncte[k].addEventListener('click', function () { arata(k); seteazaPauza(true); });
    })(i);
  }
  var sageti = erou.querySelectorAll('.erou-sageata');
  for (var s = 0; s < sageti.length; s++) {
    sageti[s].addEventListener('click', function () {
      arata(curent + parseInt(this.getAttribute('data-pas'), 10)); seteazaPauza(true);
    });
  }
  erou.addEventListener('mouseenter', opreste);
  erou.addEventListener('mouseleave', porneste);
  erou.addEventListener('focusin', opreste);
  erou.addEventListener('focusout', porneste);
  if (faraMiscare) seteazaPauza(true); else porneste();
  // după ce s-a încărcat pagina, pregătim a doua poză
  if (document.readyState === 'complete') incarca(1);
  else window.addEventListener('load', function () { incarca(1); });
})();

/* Pagina 404: pe adresele din /en/ și /nl/ arată varianta în limba respectivă. */
(function () {
  if (!document.body || !document.body.hasAttribute('data-404') || !window.fetch || !window.DOMParser) return;
  var m = location.pathname.match(/^\/(en|nl)\//);
  if (!m || document.documentElement.lang === m[1]) return;
  var corp = document.body;
  corp.style.visibility = 'hidden';
  var arata = function () { corp.style.visibility = ''; };
  setTimeout(arata, 2000);
  fetch('/' + m[1] + '/404.html').then(function (r) { return r.ok ? r.text() : null; }).then(function (t) {
    if (!t) return arata();
    var d = new DOMParser().parseFromString(t, 'text/html');
    document.documentElement.lang = m[1];
    document.title = d.title;
    corp.replaceWith(document.adoptNode(d.body));
  }).catch(arata);
})();
