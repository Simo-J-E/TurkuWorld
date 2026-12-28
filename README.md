# TurkuWorld
Unity 6000.3.10f1 · URP 17.3.0

Turun keskustan muokattava 3D-kartta. Appro-Pelin uusittu kaupunkigeometria on tuotu ilman pelihahmoja, pelaajaa, käyttöliittymää, tehtäviä tai äänisisältöä.

## Avaa Unityssä
1. Lisää tämä kansio Unity Hubiin ja avaa Unity 6000.3.10f1:llä.
2. Avaa Assets/Turku/Scenes/TurkuWorld.unity Scene-näkymässä.
3. Tutki ja muokkaa ympäristöä Scene-näkymässä. Pelitilaa ei tarvita.

## Sisätilat
- Assets/Turku/Interiors/Classroom/Classroom.prefab — luentosali ilman opiskelijoita tai opettajaa.
- Assets/Turku/Interiors/Bar/MirageInterior.prefab — Appro-Pelin Mirage-yökerhon rakennettu sisätila ilman vieraita.

Sisätilat ovat erillisiä uudelleenkäytettäviä prefabeja; ne eivät ole vielä maantieteellisesti sijoitettu kartalle. Kaupungin baarijulkisivut ovat kartassa.

## Tarkistukset
Python 3.12: asenna Tools/requirements-ci.txt ja aja python Tools/check.py.
Kartta on OpenStreetMap-pohjainen; ks. [lähteet ja lisenssit](Documentation/CREDITS.md).
