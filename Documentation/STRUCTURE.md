# Projektin rakenne

[Etusivu](../README.md) · [Kaikki ohjeet](README.md)

Yksi projekti, yksi pelattava maailma ja yksi v1-julkaisu. Kaikki aiemmat
korjaukset sisältyvät samaan sceneen.

## Juurikansio

| Tiedosto tai kansio | Tarkoitus |
| --- | --- |
| `README.md` | Projektin GitHub-etusivu |
| `VERSION` | Julkaisunumero; vastaa Unityn bundleVersion-asetusta |
| `OPEN_TURKU.cmd`, `OPEN_TURKU.command` | Projektin avaaminen Windowsissa ja macOS:ssä |
| `Assets` | Unityn pelisisältö |
| `Packages` | Riippuvuudet ja niiden lukitut versiot |
| `ProjectSettings` | Unity-projektin yhteiset asetukset |
| `Documentation` | Ohjeet, esikatselut, raportit ja lähteet |
| `Tools` | Python-työkalut kehittämiseen ja tarkistamiseen |
| `.github` | GitHub Actions, kehittäjän ohje sekä issue- ja PR-pohjat |
| `.gitignore`, `.gitattributes`, `.editorconfig` | Gitin ja tekstieditorin yhteiset säännöt |
| `LICENSE-CODE.txt` | Oman koodin ja proseduraalisten assettien lisenssi |

## Missä muokkaan mitäkin?

| Tehtävä | Paikka |
| --- | --- |
| Avaa kaupunki | `Assets/Turku/Scenes/TurkuWorld.unity` |
| Lisää pelilogiikkaa | `Assets/Game/` |
| Muokkaa opiskelijaa | `Assets/Game/Characters/Student/` |
| Muokkaa liikkumista ja kameraa | `Assets/Turku/Scripts/ExplorerController.cs` |
| Muokkaa vuorokaudenaikaa ja valaistusta | `Assets/Turku/Scripts/TurkuLighting.cs` |
| Muokkaa Turun kellon käsittelyä | `Assets/Turku/Scripts/TurkuClock.cs` |
| Muokkaa Marilynin iltatoimintaa | `Assets/Turku/Scripts/MarilynNightlife.cs` |
| Tarkastele kartan lähdeaineistoa | `Assets/Turku/Data/` |
| Muokkaa materiaaleja ja pintakuvia | `Assets/Turku/Materials/`, `Assets/Turku/Textures/` |

Ota ennen scenen muokkausta **Turku → Save editable copy**. Sijoita omat lisäykset
`ManualEdits`-ryhmään tai `Assets/Game`-kansioon. Katso [EDITING.md](EDITING.md).

`Detail042`-tyyppiset mesh-nimet ovat pysyviä sisäisiä tunnisteita.
Ne eivät ole erillisiä projektiversioita. Pysyvät tunnisteet yhdistävät
assettien viittaukset generoinnin ja tarkistusten tietoihin.

## Työkalut

| Paikka | Tehtävä |
| --- | --- |
| `Tools/check.py` | Kaikki tallennetun projektin tarkistukset |
| `Tools/package.py` | Yksi kokonainen jaettava ZIP |
| `Tools/optimize.py` | Meshien häviötön tallennusoptimointi |
| `Tools/Generation/` | Rakennusten, katujen, hahmojen ja muun maailman generointi |
| `Tools/Checks/` | Yksittäiset tarkistukset |
| `Tools/Previews/` | Unitystä erilliset esikatselurenderöijät |
| `Tools/Resources/` | Generoinnin tietueet, puiden sijainnit ja lisensoitu fontti |

Generointiskriptit rakentavat eri osia samasta maailmasta. Pelaaminen ei vaadi
niiden suorittamista. Generointijärjestys ja muokkausten säilyttäminen:
[EDITING.md](EDITING.md). Riippuvuudet ja komennot: [Tools/README.md](../Tools/README.md).

## Ohjeiden alikansiot

- [Previews](Previews/README.md): pienet kuvat geometrian tarkasteluun.
- [Reports](Reports/README.md): paketin mukana tallennetut tarkistustulokset.
- [Sources](Sources/README.md): lähteet ja aineistojen alkuperätiedot.

## Tiedostojen siirtäminen

Siirrä Unity-assetteja editorin Project-näkymässä ja säilytä niiden `.meta`-tiedostot.
Näin Unityn GUID-viittaukset säilyvät. Generointityökalut voivat lisäksi käyttää
kiinteitä polkuja ja hash-tietueita; päivitä nekin, jos siirrät niiden tuottamia tiedostoja.

`Library`, `Temp`, `UserSettings` ja `.artifacts` ovat paikallisia työskentelykansioita,
jotka Git jättää huomiotta. Mukana toimitetut raportit ovat kansiossa
`Documentation/Reports`; GitHub Actionsin uusimmat tulokset löytyvät kyseisen ajon kohdalta.
