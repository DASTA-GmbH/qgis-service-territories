# DASTA Service Territories 0.1.1

[Anleitung mit Karte](https://www.dasta-gmbh.de/wissen/qgis-service-territories/)

[English](README.md) · Experimentelle GitHub-Vorabversion für QGIS Desktop ab 3.40. Keine Freigabe im QGIS-Katalog.

Zwei Wartungsteams haben je 60 Stunden frei. Die sechs Standorte im Beispiel brauchen zusammen 120 Stunden. Reicht das für beide Gebiete? Die Karte zeigt, wo Zeit fehlt und wie viel Arbeit sich verlagern müsste.

## In zwei Minuten ausprobieren

1. In QGIS unter **Erweiterungen → Erweiterungen verwalten und installieren → Aus ZIP installieren** die Datei `dasta_service_territories-0.1.1.zip` wählen. Bei Bedarf die Erweiterung aktivieren.
2. **Vektor → DASTA Service Territories → Servicegebiete planen…** öffnen. Als Punktlayer **Beispiel mit 6 Standorten** wählen. Die erfundenen Koordinaten und Einsatzwerte stammen aus [sample.geojson](sample.geojson). Es sind keine Kundendaten.
3. **2 Teams**, **60 Jahresstunden je Team** einstellen und **Gebiete planen** drücken. Falls die Punkte außerhalb des Kartenausschnitts liegen, auf den neuen Layer zoomen und die Legende aufklappen.
4. Links markieren Dreiecke das überlastete Team. Rechts markieren Kreise ein Team mit Reserve. Die Tabelle zeigt das Ergebnis für beide Gebiete.

| Team | Stunden je Standort im Jahr | Summe | Reserve |
|---|---|---:|---:|
| 1 · West | 24 + 24 + 18 | 66 h | −6 h |
| 2 · Ost | 12 + 24 + 18 | 54 h | +6 h |

Am westlichsten Punkt ergeben 12 Einsätze zu je 120 Minuten genau 24 Stunden. Insgesamt ist genug Zeit vorhanden. Im Westen fehlen trotzdem sechs Stunden. Prüfen Sie beispielsweise, ob das zweite Team drei zweistündige Einsätze übernehmen kann. Die Erweiterung selbst belässt jeden Standort bei einem Team. Mit 66 Jahresstunden je Team wechselt auch das westliche Gebiet auf Kreise.

## Eigene Daten

- Öffnen Sie einen lokalen 2D-Punktlayer aus einer GeoJSON-, GeoPackage- oder Shapefile-Datei oder einen Speicherlayer in QGIS. Beenden Sie den Bearbeitungsmodus. Die Berechnung nutzt alle Objekte des Layers einschließlich nicht ausgewählter Punkte. Ein bestehender Quellenfilter gilt weiter.
- Verwenden Sie zwei verschiedene numerische Quellfelder. Das erste enthält **Einsätze pro Jahr** von 1 bis 100000, das zweite **Minuten pro Einsatz** von 1 bis 1440. Beide müssen ganzzahlig sein. Stunden vorher in Minuten umrechnen. Das Programm kann die Einheit eines Zahlenwerts nicht erkennen. Verknüpfte und berechnete Felder vorher als echte Spalten exportieren.
- Wählen Sie 1 bis 12 Teams. Pro Team muss mindestens ein eigener Standort vorliegen. Geben Sie je Team die gleichen verfügbaren **ganzen Stunden pro Jahr** von 1 bis 100000 an. Fahrten, Pausen und sonstige Arbeit vorab abziehen.
- Verwenden Sie bevorzugt ein für die Region geeignetes projiziertes Koordinatenbezugssystem in Metern. Alternativ ist EPSG:4326 bis ±80° Breite und maximal 6° Ausdehnung je Achse möglich. Bei größeren Gebieten die Daten fachgerecht umprojizieren. Bloßes Ändern der KBS-Zuordnung verschiebt die Koordinaten falsch.
- Bis 10000 Objekte je Lauf. Leere oder mehrteilige Geometrien, Z/M-Werte, ungültige Zahlen und fehlende Werte führen zum Abbruch. Wenn ein einzelnes Objekt betroffen ist, hilft die angezeigte FID bei der Suche in der Quelle.

## Ergebnis prüfen und sichern

Jeder Lauf erzeugt einen eigenen **temporären Punktlayer**. Vor dem Schließen über **Exportieren → Objekte speichern als…** in einer neuen Datei sichern. Die Quelldaten bleiben unverändert. Die Erweiterung benötigt weder ein Konto noch Zusatzpakete oder Webdienste. Für einen vollständig lokalen Ablauf auch lokale Speicherorte und Kartenquellen nutzen.

| Feld | Bedeutung |
|---|---|
| `source_fid` | Objekt-ID der Quelle zum Zeitpunkt des Laufs. Kann sich beim Export oder späteren Bearbeiten ändern. |
| `team` | Nummer des zugeteilten Teams |
| `visits_yr`, `minutes` | Einsätze pro Jahr und Minuten je Einsatz |
| `job_min` | Produkt der beiden Eingaben in Minuten pro Jahr. Dieses Feld für die Gesamtsumme addieren. |
| `team_min`, `budget_h` | Jahresaufwand des Teams in Minuten und verfügbare Jahresstunden |
| `spare_min`, `over` | Verfügbare Minuten abzüglich Teamaufwand. Bei einem negativen Wert steht `over` auf 1, sonst auf 0. |

Teamwerte stehen an jedem zugehörigen Punkt. Für Auswertungen je Team nur einmal zählen. Bei exakt gleicher Lage bleibt jede Zeile erhalten. Die Punkte liegen dann auf der Karte übereinander.

## Wie entstehen die Gruppen?

Die Berechnung fasst identische Koordinaten zusammen und sortiert die Standorte entlang der längeren Achse ihres umschließenden Rechtecks. Bei WGS 84 gewichtet der Kosinus der mittleren Breite des Rechtecks aller Punkte die Ost-West-Ausdehnung. Das ist eine regionale Näherung. Bei Gleichstand gewinnt die X-Achse, bei gleicher Achsenkoordinate entscheidet die andere Koordinate.

Für drei Teams erhält der erste Teil ein Team und der zweite zwei. Der Schnitt liegt möglichst nahe bei einem Drittel der Arbeitsminuten. Allgemein bekommt der erste Teil die abgerundete Hälfte der Teams mit entsprechendem Anteil der Minuten. Bei gleichem Abstand gewinnt der frühere Schnitt. Jeder Teil behält genug Standorte für seine Teams. Die Teilung geht weiter, bis jedes Gebiet genau einem Team zugeordnet ist.

Die Kapazität dient anschließend dem Vergleich. Mehr Stunden ändern die Warnungen, die räumliche Aufteilung hängt von der Teamzahl und den Einsatzdaten ab. Die Methode liefert einen Vorschlag ohne Anspruch auf ein Optimum. Sie berechnet weder Fahrzeiten noch Touren, Straßensperren oder Gebietsgrenzen. Vor dem Einsatz Zufahrt, Personal und Termine prüfen.

DASTA GmbH · Lizenz [GPL-3.0-or-later](LICENSE)
