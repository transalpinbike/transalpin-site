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

  function pornesteClip(clip) {
    var id = clip.getAttribute('data-youtube');
    var titlu = clip.getAttribute('data-titlu') || 'Clip YouTube';
    var iframe = document.createElement('iframe');
    iframe.src = 'https://www.youtube-nocookie.com/embed/' + encodeURIComponent(id) + '?autoplay=1&rel=0';
    iframe.title = titlu;
    iframe.allow = 'accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; fullscreen';
    iframe.allowFullscreen = true;
    iframe.referrerPolicy = 'strict-origin-when-cross-origin';
    clip.innerHTML = '';
    clip.appendChild(iframe);
    iframe.focus();
  }

  function ascundeBanner() {
    var b = document.getElementById('banner-acord');
    if (b) b.hidden = true;
  }

  function accepta() {
    acordSesiune = 'da';
    scrie('da');
    ascundeBanner();
  }
  function refuza() {
    acordSesiune = 'nu';
    scrie('nu');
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
      var banner = document.getElementById('banner-acord');
      if (banner) { banner.hidden = false; var x = banner.querySelector('button'); if (x) x.focus(); }
      else alert('Am șters alegerea ta. Data viitoare când pornești un clip te întrebăm din nou.');
    }
  });

  // Bannerul apare doar pe paginile cu clipuri și doar dacă vizitatorul nu a ales încă.
  if (document.querySelector('.clip') && acordSesiune === null) {
    var banner = document.getElementById('banner-acord');
    if (banner) banner.hidden = false;
  }
})();
