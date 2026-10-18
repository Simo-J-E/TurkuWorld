# Projektin kehittäminen

[Etusivu](../README.md) · [Projektin rakenne](../Documentation/STRUCTURE.md)

## Aloita

Käytä Unity-versiota **6000.3.10f1** ja projektin mukana olevia pakettiversioita.
Tee muutoksille oma Git-haara. Sceneä muokatessa aloita valinnalla
**Turku → Save editable copy**.

- Oma pelilogiikka ja sisältö: `Assets/Game`.
- Kaupunki ja sen scene: `Assets/Turku`.
- Säilytä assettien `.meta`-tiedostot. Siirrä assetteja Unityn Project-näkymässä.
- Lue [EDITING.md](../Documentation/EDITING.md) ennen generointia.

## Ennen commitia

Tarkistustyökalut käyttävät Python 3.12:ta:

~~~sh
git add .
python -m pip install -r Tools/requirements-ci.txt
python Tools/check.py
git diff --cached --stat
~~~

Repository-tarkistus lukee Gitin indeksiä. Lisää siis mukaan tarkoitetut tiedostot
staging-alueelle ennen tarkistamista. Tarkista muutoslista ennen commitia.

Testaa pelitoimintaan, sceneen tai shadereihin vaikuttavat muutokset myös Unityssä.
Python-tarkistukset eivät käännä Unity-assemblyja eivätkä suorita fysiikkaa.
Säilytä pakettien lukitustiedosto ja tarkista sen muutokset Unity-tuonnin jälkeen.

Kerro pull requestissa mitä muuttui, miksi ja miten testasit muutoksen.
Lisää kuvat näkyvistä muutoksista. Mukana on valmis PR-pohja.

## Jaettava paketti

~~~sh
python Tools/package.py
~~~

Komento kokoaa yhden kokonaisen projektin ZIP-paketiksi projektikansion viereen.
Jaa paketti GitHub Releasen liitteenä. [GitHub-ohje](../Documentation/GITHUB.md).

Julkaisunumero on `VERSION`-tiedostossa ja sen pitää vastata Unityn
`bundleVersion`-asetusta. Säilytä lähdeaineistojen lisenssit ja
[tekijätiedot](../Documentation/CREDITS.md).
