# Osteo: 3D anatomie verkennen en overhoren

Een interactief 3D-model van het hele lichaam (skelet, organen, hart en bloedvaten, zenuwstelsel en zintuigen,
lymfestelsel, spieren), met een quiz op hetzelfde model.

## Openen
Dubbelklik `index.html` (de eerste keer is internet nodig om de 3D-bibliotheek te laden).
Lukt dat niet, start dan een lokale server in deze map en open http://localhost:8737:

```
node tools/serve.mjs 8737
```

## Functies
- **Lagen** (linksboven in beeld): zet stelsels aan of uit en stel per laag de doorzichtigheid in.
  Een laag wordt pas geladen als je hem aanzet.
- **Detailniveau**: *Basis* is de kernstof (alle 206 botten, hele spieren, de belangrijkste organen, vaten en zenuwen,
  de 12 hersenzenuwen). *Alles* toont elk los onderdeel uit het model (bv. alle segmentale bronchiën en kleine vaattakken).
- **Namen**: Engels of Latijn.
- **Verkennen**: beweeg over het model voor namen, klik voor details, dubbelklik om in te zoomen.
  Zoek in alle stelsels, isoleer of verberg structuren, gebruik röntgen voor diepe structuren.
- **Quiz, Aanwijzen**: je krijgt een naam en klikt de structuur aan. **Benoemen**: een structuur licht op, jij kiest de naam (toetsen 1–4, Enter = volgende).
  Kies stelsels en onderdelen, of links en rechts apart tellen, en oefen daarna je fouten opnieuw.
  Bij diep gelegen structuren worden de omliggende delen automatisch doorzichtig.

## Bestanden
- `index.html`: de app.
- `data/catalog.js`: alle namen (Engels en Latijn), groepen en de Basis-selectie.
- `data/geo-<stelsel>.js`: het 3D-model per laag.
- `tools/build_data.py`: bouwt de data-bestanden opnieuw uit de brondata (hier staan ook de Basis-lijsten).
- `tools/serve.mjs`: kleine lokale webserver.

## Bronnen en licentie
3D-model: **Z-Anatomy**, *The libre 3D atlas of anatomy* (Gauthier Kervyn, Marcin Zielinski), afgeleid van
**BodyParts3D**, © The Database Center for Life Science (Kousaku Okubo).
Licentie [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). GLB-bestanden en Engelse/Latijnse namen uit de
[Svitylo 3D Anatomy Atlas data release 1.2.0](https://github.com/authorOd/3d-anatomy-atlas) (CC BY-SA 4.0).
Wijzigingen: selectie van structuren (fasciae, peesscheden, bursae, leversegmenten, pleura en omentum majus zijn weggelaten),
samenvoegen van delen tot hele botten en spieren, kleuren, en Nederlandse groepsnamen.
De data in `data/` valt onder CC BY-SA 4.0. Het model is mannelijk; vrouwelijke geslachtsorganen zitten niet in de bron.
