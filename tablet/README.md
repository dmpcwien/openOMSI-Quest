# Wien Süd · Kartenentwurf 0.16.0

Diese Erweiterung benötigt eine funktionsfähige openOMSI-Installation mit eigenen OMSI-2-Grunddaten. Die eigenständige Android-Vorschau 0.1.0 kann diese Karte nicht laden. Die Kompatibilität mit dem Originalprogramm OMSI 2 ist ungeprüft.

## Einrichten

1. In openOMSI für Android unter Setup den vollständigen eigenen OMSI-2-Ordner einrichten. Eine ältere Wien-Süd-Ausgabe deaktivieren. Unter Mods die ZIP-Datei als Archiv auswählen. Alternativ die ZIP unverändert in den Inhaltsordner unter Archives legen und openOMSI neu starten. Der übliche Pfad ist openOMSI/Archives im internen Speicher.
2. In openOMSI die Karte Wien Süd und einen eigenen Bus mit der Hofdatei Wien_Sued wählen. Im Fahrplan stehen 15A, 68A und 68B. Die Datei Linien.tsv nennt Start, Ziel und IBIS-Codes. Als erste Testfahrt eignet sich der 68A ab Reumannplatz um 05:11 Uhr.
3. Für Verkehr und Fahrgäste werden installierte Figuren und Fahrzeuge benötigt. Die Datei maps/Wien_Sued/ailists.cfg verweist auf Golf II, T3 und MAN D92 als Ersatzfahrzeuge. Diese Modelle sind nicht enthalten. Bei anderen Fahrzeugen die Pfade in der Testkopie anpassen.

## Originalansagen

Es sind keine Tonaufnahmen enthalten. Die HOF-Datei enthält 38 Haltestellennamen für 71 Haltepunkte. Die Liste Vehicles/Announcements/Wien_Sued/Zuordnung.tsv zeigt die vorgesehenen WAV-Namen. Mit Python 3 kann im entpackten Verzeichnis vor der Installation der Befehl `python Ansagen.py "Pfad zum Aufnahmeordner"` passende eigene WAV-Aufnahmen kopieren. Der Import überspringt mehrdeutige Namen und überschreibt keine vorhandenen Aufnahmen. Das verwendete Fahrzeug muss die Ansagen unterstützen. Abweichende IBIS-Skripte, Endstellen- und Umsteigevarianten erfordern eine Anpassung. Bei Enkplatz/Grillgasse ist im Dateinamen ein Unterstrich vorgesehen.

## Straßenraum

Die Sportflächen folgen den Polygonen der Stadt Wien aus FMZKGRUEN2OGD. Farbe und Begrenzung sind modelliert. Die niedrigen Hecken orientieren sich an der 68A-Fahrt am Laaer Berg und folgen ausgewählten Grünflächen im gesamten Netz. Ihre Lage und Höhe sind geschätzt.

## Fahrpläne am Steig

Die Minuten stehen in getrennten Spalten je Linie. Die kleine Nummer am Namensschild stammt aus dem dritten Feld der GTFS-Haltepunktkennung. Die vollständige Kennung steht am unteren Rand des Fahrplans. Grundlage ist der Spieltag 21.12.2026. Die Daten enthalten keine Angabe zur Bauform der Haltestellenschilder.

## Haltestellen und Abfahrtsanzeigen

Die 71 Anzeigen beziehen ihre beiden nächsten Busse aus den GetArrBus-Funktionen der Simulation. Sie zeigen Linie, Ziel und aufgerundete Minuten. Ohne gemeldete Ankunft bleibt die jeweilige Zeile leer. Die Anzeige braucht die mitgelieferte Schrift WS13 unter Fonts und eine openOMSI-Version mit funktionierenden Szenerieskripten und Ankunftsdaten. Die Anzeigen nutzen keine externen Echtzeitdaten.

Die Aushänge stammen aus dem Kartenfahrplan. Die klassische Ausführung hat einen hellen Halbkreis mit dunkelblauem Rand, H und runder Liniennummer. Die rote Stele ist an die zweite Bildvorlage angelehnt. Mehrlinienhalte und ausgewählte Knoten erhalten die rote Variante, die übrigen Steige das klassische Schild mit zusätzlicher Anzeige. Die Zuordnung ist eine Modellannahme. Die Haltestellennamen und Linien kommen aus der Karte. Die 70 Glaswände mit Linieninfotafel und die Sitze sind stilisierte Modelle. Am Steig 18 Waldgasse bleibt der Mast freistehend. Positionen und Ausstattung der einzelnen Wartebereiche sind nicht vollständig durch Ortsaufnahmen belegt. Die digitalen Anzeigen wurden als Spielhilfe an allen Steigen angebracht.

## Änderungen auf 15A, 68A und 68B

71 Tafeln zeigen je Linie das häufigste weiterführende Fahrziel am Steig laut enthaltenem Fahrplan. Kurzführungen können abweichen. „Endstation“ steht bei reinen Ankunftshalten. Diese grafische Orientierungshilfe ist keine Echtzeitanzeige. 70 Wartebereiche haben neue Sitzdetails, Dachrahmen und Bodenstreifen. Die Ausstattung ist modelliert und nicht einzeln vermessen. Ampeln, parkende Pkw, Asphalt, Fassaden, Hauseingänge und Vegetation wurden im gesamten Netz überarbeitet. Fahrwege und Fahrzeiten bleiben gleich.

## Laaer-Berg-Straße bei der Absbergbrücke

Der Vorplatz folgt den Flächengrenzen von FMZKVERKEHR1OGD und FMZKGRUEN2OGD. Stellplätze, parkende Autos, Querungsmarkierungen, Fahrradständer, Poller und Türdetails sind gestalterische Annäherungen. Die Zufahrt ist Kulisse ohne eigene KI-Fahrwege.

Nachbau der Lidl-Front anhand der Wiener Baukörper 4005404088 und 4007597611, der 68A-Fahrt um 11:30 und eines Sichtvergleichs mit Street View vom September 2026. Eingang, Schilder, Vorplatz und Materialfarben sind angenähert. Keine Google-Bilder enthalten. Die erfundenen Werbetafeln aus 0.9.0 entfallen auf der ganzen Karte. Andere Auslagen und Häuser sind weiterhin überwiegend generisch. Texturerstellung mit ImageMagick convert und DejaVu Sans Bold.

## Grünflächen, Inseln und Erdgeschoße

Die Flächen stammen aus FMZKGRUEN2OGD und FMZKVERKEHR1OGD der Stadt Wien. Für zusätzliche modellierte Bäume werden Grünflächen mit Abstand zu den modellierten Gebäuden, Haltestellen und Fuß- und Fahrwegen ausgewählt. Die Baumpositionen ergänzen den Baumkataster und sind keine Einzelvermessungen. Die Verkehrsinseln sind sichtbare Geometrie, die Fahrwege der KI wurden nicht geändert. Die Auslagen und Vordächer sind frei gestaltet.

## Straßenraum

Die Markierungen für 124 Schutzwegflächen stammen aus FMZKVERKEHR1OGD und sind auf die modellierte Fahrbahn zugeschnitten. Die simulierten Fußwege und Ampeln bleiben unverändert und können abweichen. Parkreihen nutzen mehr verfügbare Randflächen. Bitte besonders auf enge Kurven und Überschneidungen mit Gehwegen achten.

## Fassaden und Dächer

Baujahre aus GEBAEUDEINFOOGD sind über Punkte innerhalb der Gebäudeumrisse zugeordnet. Bei mehreren Treffern bestimmt das älteste Jahr die Fassadengruppe. Balkone und Gesimse an straßennahen Wänden sowie Dachfirste sind modellierte Ergänzungen. Die genaue Position und Form kann vom Vorbild abweichen.

## Wiener 3D-Stadtmodell

Datenquelle: Stadt Wien - data.wien.gv.at

[Baukörpermodell LOD 1.4](https://www.wien.gv.at/stadtplanung/baukoerpermodell-produktinformation). Der Export nutzt die Gebäudeumrisse, Innenringe und Höhen der einzelnen Baukörper im Umkreis von 115 m um die Fahrwege. Gefiltert wurden Teile unter 8 m², Höhen unter 1,4 m und ungültige Daten. Die Tabelle Baukoerper.tsv enthält für jeden übernommenen Teil die Kennung und seine Höhe über dem lokalen Boden (O_KOTE abzüglich HOEHE_DGM). Die Karte ist weiterhin eben. Für die Darstellung wurden Konturen vereinfacht, Fenster, Fassaden und kleine geneigte Dächer modelliert. Es sind keine fototexturierten Fassaden oder Dachflächen aus dem separaten Modell LOD 2.1 enthalten.

Die Verkehrsflächen der Stadt ergänzen die modellierten Fahrbahnen. Abgestellte Autos erscheinen auf ausgewählten Parkflächen. Ihre Belegung und die Straßenleuchten sind modelliert. Abweichungen zwischen dem Fahrweg und den tatsächlichen Bordsteinen können sichtbar sein.

## Haltestellen und Gehwege

Die 71 Schilder stehen rechts der modellierten Fahrtrichtung. Ihre Positionen werden aus lokalen Projektionen auf den Linienverlauf ermittelt. Auf 70 freien Flächen stehen modellierte Wartehäuschen mit Sitzbank. Die Standorte und die Ausstattung sind Annäherungen. Die Fußwege haben Anschlüsse an den Haltepunkten und an beiden Enden der 132 modellierten Übergänge. Das garantiert noch keine störungsfreie Wegfindung im Spiel.

## Umfang und Grenzen

Der Betriebstag vom 21.12.2026 wiederholt sich täglich. Jede Fahrt ist als einzelner Kurs angelegt. Linienführungen, Baumstandorte, Gebäudeumrisse und Kreuzungsstandorte stammen aus Geodaten. Die 72-Sekunden-Programme, Verkehrsdichten, Einsteigerzahlen, Fahrstreifen, Haltestellenpositionen am Fahrbahnrand und Fassaden sind modelliert. Flaches Gelände, vereinfachte Kreuzungen, keine vollständigen Abbiegeverbote oder Einbahnregelungen. Die Straßen abseits der Linien enden nach einem schmalen Umgebungsausschnitt. Im Fahrbetrieb sind insbesondere Querstraßen, Anschluss der Gehwege, Haltestellenabstände, mögliche Kollisionen und Busanzeigen zu prüfen.

Die OpenOMSI-Parser haben Fahrpläne, HOF, Gelände, Objekte und Modelle gelesen. Geprüft wurden Verweise auf die Fahrwege, Warteplätze sowie zwei Zyklen der Ampelsteuerung. Eine Fahrt in der vollständigen Engine und ein Test auf einem Android-Gerät stehen aus.

## Daten und Bearbeitung

Stadt Wien – Wiener Linien, [GTFS-Fahrplan](https://www.wienerlinien.at/ogd_realtime/doku/ogd/gtfs/gtfs.zip). Stadt Wien – [Geodaten](https://data.wien.gv.at/daten/geo) aus FMZKBKMOGD, FMZKVERKEHR1OGD, FMZKVERKEHR2OGD, FMZKGEBOGD, STRASSENGRAPHOGD, AMPELOGD, AKUSTISCHEAMPELOGD und BAUMKATOGD. Auswahl, lokale Umprojektion, Vereinfachung und Umwandlung in 3D-Modelle und Fahrwege. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

## Neubau aus dem Zweig tablet-wien

Python ab 3.11, NumPy, Shapely ab 2.1 mit GEOS ab 3.10, ImageMagick mit convert und DejaVu Sans Bold. In einem leeren Arbeitsordner nacheinander feed.py mit GTFS-ZIP-Pfad und Datum YYYYMMDD, city.py, export.py und test_map.py aus dem Verzeichnis tablet ausführen. Die Skripte laden fehlende Daten nach. Für einen aktuellen Feed ein enthaltenes Datum wählen. Für die native Prüfung im Repository `cargo run --manifest-path tablet/Cargo.toml -- /Pfad/zu/Wien-Sued` verwenden. Die Android-Vorschau ist ein älterer, separater Versuch und wird für den Kartenbau nicht gebraucht.
