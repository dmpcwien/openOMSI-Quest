# Wien Süd · 0.1.0

Experimenteller Tablet-Zweig für 68A, 68B und 15A. Die APK ist eine eigenständige Offline-Streckenprobe mit automatischer Lenkung. Die native Karte ist ein separater Entwurf für openOMSI. Keine OMSI-Spieldateien enthalten.

## Kartentest
Die Ordner maps, Splines und Sceneryobjects in eine separate Testkopie des OMSI-2-Verzeichnisses übernehmen. Im openOMSI-Launcher Wien Süd wählen. Die Karte setzt vorhandene Standardressourcen und einen eigenen Bus voraus. Kein Test in der laufenden Engine. Flaches Gelände, vereinfachte Straßenbreiten, Gebäudekörper und Haltestellen. Keine vollständigen Kreuzungen, KI-Pfade, HOF-Dateien, Ampeln, Ansagen oder Umlaufverkettungen. Jede Fahrt ist als eigener Kurs verfügbar. Der ausgewählte Betriebstag wiederholt sich im Kartenentwurf täglich.

## Daten
Stadt Wien – Wiener Linien, GTFS, https://www.wienerlinien.at/ogd_realtime/doku/ogd/gtfs/gtfs.zip
Stadt Wien – Stadtvermessung, Flächen-Mehrzweckkarte Gebäude FMZKGEBOGD, https://data.wien.gv.at/daten/geo
Beide bearbeitet unter CC BY 4.0 https://creativecommons.org/licenses/by/4.0/
Auswahl, Umprojektion, Vereinfachung und geschätzte Höhen. Fahrplantag 21.12.2026. Abfahrtszeiten nach Mitternacht können als 24:xx erscheinen.

## Neubau aus dem Zweig
In einem frischen Arbeitsordner mit Python 3.11+, Shapely 2.1+ und GEOS 3.10+ erst feed.py mit GTFS-ZIP-Pfad und Datum YYYYMMDD ausführen, dann city.py und export.py. Fehlende Quelldateien werden geladen. Bei neueren Feeds ein enthaltenes Datum wählen. Für die Android-Assets city.js, index.html, drive.js und three.min.js samt LICENSE aus three@0.160.0 verwenden. Den Android-Wrapper mit Android SDK 35 kompilieren. Die App fordert keine Netzwerkberechtigung an.
