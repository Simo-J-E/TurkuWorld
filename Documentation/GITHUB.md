# Projekti GitHubiin

[Etusivu](../README.md) · [Kaikki ohjeet](README.md) ·
[Kehittäjän ohje](../.github/CONTRIBUTING.md)

Pura ZIP ja vie **TurkuWorld-kansion sisältö repon juureen**. Juuressa pitää näkyä
heti `README.md`, `Assets`, `Packages` ja `ProjectSettings`. Ota mukaan myös
`.github`, `.gitignore`, `.gitattributes` ja `.editorconfig`.

## Uusi repo GitHub Desktopilla

1. Avaa GitHub Desktop ja valitse **File → Add local repository**.
2. Valitse purettu `TurkuWorld`-kansio.
3. Jos kansio ei ole vielä Git-repo, luo repositorio samaan kansioon.
4. Säilytä mukana olevat README-, ignore- ja lisenssitiedostot.
5. Tarkista muutoslista ja tee ensimmäinen commit, esimerkiksi
   **Add Turku World version 1**.
6. Valitse **Publish repository**, nimeä repo ja valitse sen näkyvyys.

Sopiva repon nimi on `TurkuWorld`. About-kuvaukseksi sopii:
“Turun keskustan tutkittava Unity-maailma: tori, maamerkit ja opiskelijahahmo.”

## Jos sinulla on jo repo

1. Avaa olemassa olevan repon paikallinen kopio. Tallenna omat keskeneräiset muutokset
   ja nouda uusimmat muutokset.
2. Kopioi tämän paketin sisältö projektin juureen.
3. Tarkista muutokset ennen hyväksymistä. Säilytä omat lisäykset ja ratkaise
   mahdolliset ristiriidat tiedosto kerrallaan.
4. Vanhaa juuren `START_HERE.txt`-tiedostoa ei enää tarvita: aloitusohje on
   `Documentation/GETTING_STARTED.md`. Kehittäjän ohje on nyt
   `.github/CONTRIBUTING.md`; siirrä vanhan juuren `CONTRIBUTING.md`-tiedoston
   mahdolliset omat lisäykset sinne ja poista vanha kaksoiskappale.
5. Tee commit ja push nykyisen repon normaalilla työnkululla.

Älä tee ylimääräistä `TurkuWorld/TurkuWorld`-sisäkkäisyyttä. Jos peli on osa
suurempaa Unity-projektia, lue [muokkausohje](EDITING.md) ennen sisältöjen yhdistämistä.

## Vaihtoehto: komentorivi uudelle tyhjälle repolle

Luo ensin GitHubissa tyhjä repo. Suorita nämä komennot projektin juurikansiossa.
Vaihda `OMA-TUNNUS` omaksi GitHub-tunnukseksesi ja repon nimi tarvittaessa.
Tarkistukset tarvitsevat Python 3.12:n.

~~~sh
git init -b main
git add .
python -m pip install -r Tools/requirements-ci.txt
python Tools/check.py
git diff --cached --stat
git commit -m "Add Turku World version 1"
git remote add origin https://github.com/OMA-TUNNUS/TurkuWorld.git
git push -u origin main
~~~

Jos tarkistukset epäonnistuvat, korjaa virhe ennen commitia.
Olemassa olevassa repossa käytä sen nykyistä remotea ja tavallista commit/push-työnkulkua.

## Automaattiset tarkistukset

Mukana oleva **Project checks** -työnkulku suoritetaan pusheissa ja pull requesteissa.
Sen voi käynnistää myös GitHubin **Actions**-välilehdeltä.

- Ajon yhteenvedossa näkyy tarkistusten PASS/FAIL-taulukko.
- Tarkemmat raportit ovat ladattavissa nimellä **project-check-reports**.
- Sama tarkistus ajetaan paikallisesti komennolla `python Tools/check.py`.
- Tarkistus ei tarvitse Unity-lisenssiä tai salaisuuksia. Se ei käännä eikä
  käynnistä Unity-peliä.

Kun käytät Gitiä, lisää tarkoitetut tiedostot ensin staging-alueelle (`git add .`),
jotta repository-tarkistus näkee ne. Pelitoiminta on testattava lisäksi Unityssä.

## Mitä kuuluu mihinkin?

| Sisältö | Paikka |
| --- | --- |
| Lähdeprojekti, assetit ja niiden `.meta`-tiedostot | Git-repo |
| Yksi jaettava projektipaketti | GitHub Release -liite |
| Unityn välimuistit, paikalliset asetukset ja buildit | Oma kone; `.gitignore` ohittaa ne |
| Automaattisen tarkistusajon raportit | GitHub Actionsin ajo ja sen liite |

Käytä GitHub Desktopia tai Gitiä: projekti sisältää tuhansia tiedostoja, kun
selainlatauksessa voi lisätä enintään 100 tiedostoa kerrallaan.
Yksittäiset projektitiedostot alittavat GitHubin normaalin Gitin 100 MiB:n rajan.
Nykyinen projekti ei tarvitse Git LFS:ää. Kokonainen ZIP ylittää 100 MiB,
joten jaa se Release-liitteenä.

GitHubin diff-näkymässä generoidut meshit ja raportit on merkitty generoiduiksi.
Ne pysyvät mukana repossa, mutta koodin ja käsin tehtyjen muutosten tarkastelu helpottuu.
Paketti tehdään komennolla `python Tools/package.py`; julkaisunumero on `VERSION`.

## GitHubin omat ohjeet

- [Olemassa olevan projektin julkaiseminen GitHub Desktopilla](https://docs.github.com/en/desktop/adding-and-cloning-repositories/adding-an-existing-project-to-github-using-github-desktop)
- [Tiedostojen lisääminen repositorioon](https://docs.github.com/en/repositories/working-with-files/managing-files/adding-a-file-to-a-repository)
- [Julkaisut ja jaettavat liitteet](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases)
- [Generoitu sisältö muutosnäkymässä](https://docs.github.com/en/repositories/working-with-files/managing-files/customizing-how-changed-files-appear-on-github)
