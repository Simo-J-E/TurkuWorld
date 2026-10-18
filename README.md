# Turku World

Tutkittava Turun keskusta Unityssä: tori, maamerkit, opiskelijahahmo ja vuorokaudenajan
mukaan muuttuva kaupunki. Turku-maailmamoduuli **Greater Good** -projektiin.

**Versio:** 1.0.0 · **Unity:** 6000.3.10f1 · **URP:** 17.3.0

[Aloitusohje](Documentation/GETTING_STARTED.md) ·
[GitHubiin vienti](Documentation/GITHUB.md) ·
[Kaikki ohjeet](Documentation/README.md) ·
[Kehittäminen](.github/CONTRIBUTING.md)

![Torin rakennusten julkisivuja](Documentation/Previews/tori-west-frontages.webp)

*Kuva on renderöity projektin tallennetusta geometriasta erillisellä työkalulla.
Se ei ole Unity-kuvakaappaus.*

## Käynnistä

1. Pura ZIP tai kloonaa repositorio.
2. Lisää projekti Unity Hubiin. Valitse kansio, jonka sisällä ovat
   **Assets**, **Packages** ja **ProjectSettings**.
3. Avaa Unity-versiolla **6000.3.10f1** ja odota tuonnin valmistumista.
4. Avaa **Assets/Turku/Scenes/TurkuWorld.unity**, paina **Play** ja klikkaa Game-näkymää.

Juurikansion Windows- ja macOS-käynnistimet ovat vaihtoehtoinen avaustapa.
Pythonia ei tarvita pelaamiseen. Tarkemmat ohjeet ja vianetsintä:
[GETTING_STARTED.md](Documentation/GETTING_STARTED.md).

**WASD + hiiri:** liiku ja katso · **Shift:** lisänopeus · **Space:** hyppää ·
**V:** vaihda kameraa · **F1:** kaikki ohjaimet, kello ja tekijätiedot

## Mitä mukana on?

- Tori, Wiklund, kirjasto, Kupittaan asema, kadut, sillat, puistot ja pysäkit.
- Torin julkisivut ja tärkeiden rakennusten yksityiskohdat, Wiklundin maakosketus,
  kirjaston sisäänkäyntiportaat ja 98 ajoradalle suunnattua bussipysäkkiä.
- Näkyvä opiskelijahahmo: violetit haalarit, musta T-paita ja liikeanimaatiot.
- Marilynin sisäänkäynnin valot ja kahdeksan opiskelijavierasta
  **klo 21–05 Turun aikaa**.
- Muokattava maailma, lähdeaineisto, generointityökalut ja tarkistukset.

Rakennukset ovat yksinkertaistettuja ulkomalleja. Sisätiloja ei ole toteutettu.
Koko pelattava maailma on valmiiksi tallennettu sceneen.

## Projektin rakenne

| Kansio | Sisältö |
| --- | --- |
| [Assets/Turku](Assets/Turku) | Kaupunki, scene, aineisto ja maailman skriptit |
| [Assets/Game](Assets/Game) | Hahmo ja oma pelilogiikka |
| [Packages](Packages), [ProjectSettings](ProjectSettings) | Unity-riippuvuudet ja asetukset |
| [Tools](Tools) | Tarkistus-, generointi- ja pakkaustyökalut |
| [Documentation](Documentation) | Ohjeet, esikatselut, raportit ja lähteet |
| [.github](.github) | Automaattiset tarkistukset sekä issue- ja PR-pohjat |

Projektissa on yksi v1-julkaisu. Julkaisunumero on [VERSION](VERSION)-tiedostossa.
[Tarkempi kansio- ja tiedosto-opas](Documentation/STRUCTURE.md).

## Tarkista ja paketoi

Tarkistustyökaluille käytetään Python-versiota 3.12:

~~~sh
python -m pip install -r Tools/requirements-ci.txt
python Tools/check.py
~~~

Tulokset tallentuvat kansioon `.artifacts`. GitHub Actions suorittaa samat
tarkistukset. Komento `python Tools/package.py` kokoaa yhden jaettavan ZIP-paketin.

Tarkistukset tutkivat tallennetut tiedostot ja geometrian. Unity-tuontia,
C#- tai shader-käännöstä, Play Modea ja sovelluksen buildia ei ole ajettu tässä.

## Lähteet ja lisenssit

Kartta © OpenStreetMap contributors, ODbL 1.0. Muokattu EU-DEM / Copernicus-korkeusaineisto.
Oman koodin ja itse tehtyjen proseduraalisten assettien MIT-lisenssi:
[LICENSE-CODE.txt](LICENSE-CODE.txt). Muilla aineistoilla on omat ehtonsa:
[tekijätiedot ja lisenssit](Documentation/CREDITS.md).
