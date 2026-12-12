# transalpin.ro

Site-ul de prezentare al Asociației Sportive TransAlpin Bike: concursurile de la Rânca, din Salina Slănic Prahova și de la Târgu Ocna.

## Ce e în depozit

- `site/` — site-ul gata de publicat: paginile, fonturile, fotografiile, stilul și scriptul pentru clipuri.
- `sursa/build.py` — de aici se generează paginile din `site/`. Textele se schimbă aici, apoi se rulează `python3 sursa/build.py`.
- `sursa/test_site.py` — verificarea automată: deschide fiecare pagină pe calculator și pe telefon și verifică pozele, linkurile, cererile spre alte site-uri și acordul pentru YouTube.
- `render.yaml` — setările pentru Render: site static, publicat din `site/`, cu domeniul transalpin.ro.

## Reguli

- Fără fonturi, scripturi sau statistici de la terți. Clipurile YouTube se încarcă doar după acordul vizitatorului.
- Fără date bancare pe site.
- Minorii din clasamente apar doar cu prenumele și inițiala numelui.
- Fotografiile se publică doar cu acordul fotografilor, cu numele lor sub poză.
