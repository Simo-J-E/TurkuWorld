# Tarkistusraportit

[Kaikki ohjeet](../README.md) · [Tarkistusten sisältö ja rajat](../VALIDATION.md)

Nämä tiedostot sisältävät pakettiin tallennetun tarkistusajon tulokset.
Ne eivät päivity automaattisesti, kun projektia muokataan.

| Tiedosto | Sisältö |
| --- | --- |
| [checks.md](checks.md) | Luettava yhteenveto kaikista tarkistuksista |
| [checks.json](checks.json) | Sama yhteenveto koneellisesti luettavassa muodossa |
| `validation.json`, `*-validation.json` | Yksittäisten tarkistusten tulokset ja mittaukset |
| [repository-check.txt](repository-check.txt) | Tiedostot, Unity-metatiedot, versio ja kokorajat |
| [github-preparation.json](github-preparation.json) | GitHub-siistimisen tarkistus ja vertailu edelliseen pakettiin |
| [preservation.json](preservation.json) | Aiemman rakennusdetaljipäivityksen säilymisvertailu |
| [optimization.json](optimization.json) | Aiemman häviöttömän mesh-optimoinnin tulokset |
| [source-syntax.json](source-syntax.json) | Muuttumattomien C#-lähteiden aiempi syntaksitarkistus |

## Uusi tarkistusajo

Projektin juuresta:

~~~sh
python -m pip install -r Tools/requirements-ci.txt
python Tools/check.py
~~~

Uuden ajon tulokset ovat oletuksena paikallisessa `.artifacts`-kansiossa.
Päivitä tämän kansion mukaan toimitettavat raportit komennolla:

~~~sh
python Tools/check.py --output-dir Documentation/Reports
~~~

GitHub Actions näyttää `checks.md`-yhteenvedon ajon sivulla ja tarjoaa tarkemmat
raportit **project-check-reports**-liitteenä.

Nämä ovat tallennettujen tiedostojen ja geometrian tarkistuksia. Unityn import,
C#- ja shader-käännös, Play Mode, buildit ja suorituskykytestit ovat erillisiä.
