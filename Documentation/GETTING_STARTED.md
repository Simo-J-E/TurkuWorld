# Aloitusohje

[Etusivu](../README.md) · [Kaikki ohjeet](README.md)

## Tarvitset

- Unity Hubin ja **Unity 6000.3.10f1** -editorin.
- Tämän kokonaisen projektin. Aikaisempia ZIP-paketteja ei tarvita.
- Verkkoyhteyden Unity-pakettien ensimmäistä latausta varten.

Pythonia tarvitaan vain lähdeaineiston generointiin ja erillisiin tarkistuksiin.
Kaupunki ja hahmo ovat jo tallennetussa scenessä.

## Avaa ja pelaa

1. Pura ZIP kokonaan. GitHubista kloonattu projekti toimii samalla tavalla.
2. Lisää projekti Unity Hubin projektilistalle.
3. Valitse **TurkuWorld-kansio**, jonka sisällä ovat `Assets`, `Packages` ja
   `ProjectSettings`. Älä valitse ZIP-tiedostoa tai `Assets`-alikansiota.
4. Avaa projekti editorilla **6000.3.10f1**. Odota pakettien latausta ja assettien tuontia.
5. Jos Unity pyytää uudelleenkäynnistystä Input Systemiä varten, hyväksy se.
6. Avaa `Assets/Turku/Scenes/TurkuWorld.unity`.
7. Paina **Play** ja klikkaa **Game**-näkymää.

Voit avata projektin myös juurikansion `OPEN_TURKU.cmd`-tiedostolla Windowsissa
tai `OPEN_TURKU.command`-tiedostolla macOS:ssä. Unityn **Turku → Open playable world**
avaa pelattavan scenen.

## Ohjaimet

| Näppäin tai toiminto | Vaikutus |
| --- | --- |
| WASD + hiiri | Liiku ja katso |
| Shift | Lisänopeus: kävellen 35 m/s, lentäen 105 m/s |
| Space pohjassa | Hyppää uudelleen laskeuduttuasi |
| V | Kolmannen / ensimmäisen persoonan kamera |
| Alt + hiiri | Kierrä kameraa hahmon ympärillä |
| Hiiren rulla | Kameran etäisyys; yläkuvassa zoomaus |
| F | Lento / paluu viimeiseen kävelypaikkaan |
| Q / E | Lennä alas / ylös |
| M | Yläkuva |
| R | Palaa aloituspisteeseen |
| Esc / klikkaus | Vapauta / kaappaa hiiri |
| F1 | Ohjeet, Turun kello ja tekijätiedot näkyviin / piiloon |
| N | Tarkastele päivää ja yötä |
| F2 | Palauta reaaliaikainen kello |
| [ / ] | Hidasta / nopeuta simuloitua aikaa |

Opiskelija näkyy oletuksena kolmannen persoonan kuvassa. Hahmolla on violetit
haalarit ja musta T-paita.

## Marilyn illalla

Sisäänkäynnin valot ja vieraat aktivoituvat **klo 21.00–05.00 Turun aikaa**.
Esikatselu löytyy valikosta **Turku → Inspect → Marilyn at 22.00**.
Palauta oikea aika Play Modessa painamalla **F2**.

## Jos jokin ei toimi

| Ongelma | Tarkista |
| --- | --- |
| Näen tyhjän scenen | Avaa `Assets/Turku/Scenes/TurkuWorld.unity`. |
| Hub ei tunnista projektia | Valitse kansio, jonka sisällä ovat kaikki kolme pääkansiota: Assets, Packages ja ProjectSettings. |
| Hahmo ei liiku | Odota tuonnin valmistumista, paina Play ja klikkaa Game-näkymää. |
| Hahmo ei näy | Vaihda V:llä kolmannen persoonan kameraan ja poistu tarvittaessa lentotilasta F:llä. |
| Turku-valikko puuttuu tai import epäonnistuu | Katso Consolen ensimmäinen punainen virhe. |
| Materiaalit näyttävät vääriltä | Tarkista editoriversio ja anna mukana olevien URP-pakettien asentua. |

## Muokkaaminen ja oma sovellus

Ota ensin oma scene **Turku → Save editable copy** -toiminnolla.
Oma pelisisältö kuuluu kansioon `Assets/Game`; lue [muokkausohje](EDITING.md).

Windows-sovellusta varten asenna editoriin Windows Build Support ja käytä
**File → Build Profiles** -toimintoa. Maailma on mukana buildin scenelistassa.
ZIP sisältää Unity-lähdeprojektin, ei valmista `.exe`-tiedostoa.
