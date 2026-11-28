# Contao für Home Assistant: Anleitung

[Übersicht](../README.md) · [English manual](MANUAL.md)

## Voraussetzungen

- Home Assistant 2026.3 oder neuer
- Eine Contao-Website mit dem [Contao Home Assistant Bundle](https://github.com/do-while/contao-home-assistant-bundle) und einem konfigurierten `HOME_ASSISTANT_TOKEN`
- Home Assistant muss die Website erreichen können. Die Website braucht keinen Zugriff auf Home Assistant.

## Installation

### Marketplace (HACS)

Ab Home Assistant 2026.11 (die Menüpunkte sind hier englisch benannt, in deiner Oberfläche können sie übersetzt sein):

1. Öffne **Einstellungen → Marketplace**.
2. Wähle oben rechts **Add from link**.
3. Trage unter **GitHub link** die Adresse `https://github.com/do-while/ha-contao` ein und wähle **Add**. Wirst du nach dem Typ gefragt, wähle *Integration*. Falls noch nicht geschehen, bittet dich der Marketplace, GitHub zu verbinden.
4. Lade die Integration herunter und starte Home Assistant neu.

Ältere Versionen verwenden HACS: Öffne dort das Menü (drei Punkte), wähle **Benutzerdefinierte Repositories**, füge die Adresse oben mit der Kategorie *Integration* hinzu, lade die Integration herunter und starte Home Assistant neu.

### Von Hand

1. Kopiere den Ordner `custom_components/contao` in den Ordner `custom_components` deines Home-Assistant-Konfigurationsverzeichnisses.
2. Starte Home Assistant neu.

## Einrichtung

1. Öffne *Einstellungen → Geräte & Dienste* und füge die Integration **Contao** hinzu.
2. Gib die Adresse der Website und das Token ein. Optional kannst du einen Anzeigenamen eingeben, sonst wird die Domain verwendet.

Weitere Websites fügst du auf dieselbe Weise als zusätzliche Einträge hinzu.

Ohne Angabe eines Protokolls wird HTTPS verwendet. Weiterleitungen werden nicht verfolgt, gib also die endgültige Adresse der Website ein, zum Beispiel mit oder ohne `www`. Für eine lokale Testinstallation kannst du eine Adresse mit `http://` am Anfang eingeben, dann wird das Token aber im Klartext übertragen.

## Einstellungen

Wähle beim Eintrag einer Website **Konfigurieren** (Zahnrad), um das Abfrageintervall zu ändern, von 1 bis 1440 Minuten. Voreinstellung sind 5 Minuten.

## Werte an die Website senden

Home Assistant kann ausgewählte Werte an die Website senden. Trage im selben Dialog das Schreib-Token ein, also den Wert von `HOME_ASSISTANT_WRITE_TOKEN` in Contao, und wähle unter **An die Website senden** die Entitäten aus. Ohne Token wird nichts gesendet.

- Auswählbar sind nur Entitäten der Arten `sensor` und `binary_sensor`. **Das schützt keine sensiblen Daten**, siehe die Warnung unten.
- Übertragen werden Entitäts-ID, Name, Zustand, Einheit, Geräteklasse und Zeitpunkt der letzten Änderung. Weitere Attribute bleiben in Home Assistant.
- Änderungen werden gesammelt und höchstens einmal pro Minute gesendet. In jedem Abfrageintervall werden außerdem alle ausgewählten Entitäten erneut gesendet.
- Auf der Website gilt ein Wert nach drei Abfrageintervallen als veraltet, frühestens nach 5 Minuten.
- Schlägt das Senden fehl, wird das einmal ins Protokoll geschrieben, und die nächste Übertragung versucht es erneut.

> **Warnung:** Ausgewählte Werte können auf deiner Website veröffentlicht werden, und die Integration kann nicht erkennen, welche davon sensibel sind. Viele Sensoren beschreiben Personen, zum Beispiel der Standort-Sensor oder der nächste Wecker der Handy-App, kalenderbezogene Sensoren oder die Anwesenheit in Räumen. Andere verraten es indirekt, etwa Stromverbrauch, Bewegung oder Türkontakte. Prüfe jede Entität, die du auswählst.

Auf der Website liegen genau die ausgewählten Entitäten: Mit allen Werten sendet Home Assistant seine Auswahl, und die Website löscht alles andere. Das geschieht auch, wenn du alle Entitäten abwählst, das Schreib-Token entfernst oder den Eintrag löschst. Ist die Website nicht erreichbar, während du das Token oder den Eintrag entfernst, lösche die Werte im Contao-Backend.

## Entitäten

Jede Website erscheint als Gerät. Welche Entitäten es hat, hängt davon ab, was in Contao freigegeben ist. Jede freigegebene Mitgliedergruppe hat einen Sensor mit dem Namen *Mitgliedergruppe* und dem Namen der Gruppe; sein Zustand ist die Anzahl der aktiven Mitglieder.

| Änderung in Contao | Wirkung in Home Assistant |
|---|---|
| Eine Gruppe wird freigegeben oder aktiviert | Mit der nächsten Abfrage erscheint ein neuer Sensor |
| Eine Gruppe wird deaktiviert oder nicht mehr freigegeben | Ihr Sensor wird "nicht verfügbar" |
| Eine Gruppe wird umbenannt | Der neue Name gilt nach dem Neuladen der Integration |

### Newsletter-Verteiler

Jeder freigegebene Verteiler erscheint als Sensor mit dem Namen *Newsletter* und dem Namen des Verteilers. Wie die Gruppensensoren erscheint er automatisch und wird "nicht verfügbar", wenn der Verteiler nicht mehr geliefert wird.

### Formulare

Jedes freigegebene Formular hat einen Sensor mit der Anzahl der Einsendungen. Ein zweiter Sensor mit dem Zeitpunkt der letzten Einsendung erscheint, sobald etwas eingegangen ist. Eine neue Einsendung wird mit der nächsten Abfrage bemerkt.

Beispiel für eine Automation, die eine Benachrichtigung sendet. Ersetze die Entität durch deine eigene:

```yaml
alias: Kontaktformular benutzt
triggers:
  - trigger: state
    entity_id: sensor.example_org_formular_kontakt_einsendungen
conditions:
  - condition: template
    value_template: >
      {{ trigger.from_state is not none
         and trigger.from_state.state | int(-1) >= 0
         and trigger.to_state.state | int(-1) > trigger.from_state.state | int(-1) }}
actions:
  - action: notify.notify
    data:
      message: Das Kontaktformular der Website wurde benutzt.
```

### Eigene Zähler

Jeder Zähler, der in der `config.yaml` der Website festgelegt ist, erscheint als Sensor mit seiner Bezeichnung (`label`) als Namen. Die Konfiguration beschreibt die Anleitung des Bundles. Eine neue Bezeichnung gilt nach dem Neuladen der Integration. Wird der Schlüssel eines Zählers geändert, entsteht ein neuer Sensor.

### Systemstatus

Welche Werte verfügbar sind, hängt von den in den Contao-Einstellungen ausgewählten Bereichen ab und davon, was der Hoster auszulesen erlaubt.

| Bereich | Entitäten |
|---|---|
| Versionen | PHP-Version, Datenbankversion, Contao-Version |
| Contao | Letzter Cron-Lauf, nicht freigegebene Kommentare |
| Datenbank | Datenbankgröße, Verbindungen, maximale Verbindungen, laufende Abfragen |
| Server | Serverlast über 1, 5 und 15 Minuten |

- Eine Entität wird erst angelegt, wenn ihr Wert einmal geliefert wurde.
- Fällt ein Wert später weg, wird seine Entität "nicht verfügbar", bis er wiederkommt.

### Wartungsmodus

Dieser Sensor existiert immer. Er ist an, solange der Wartungsmodus der gesamten Installation (Contao Manager) aktiv ist, erkannt an der Contao-Wartungsseite mit dem Status `503`. Alle anderen Entitäten sind dann nicht verfügbar. Er ist auch an, solange der Wartungsmodus eines Startpunkts der Website aktiv ist, sofern der Contao-Status freigegeben ist.

Eine angepasste Wartungsseite, die `Contao Open Source CMS` nicht enthält, gilt als nicht erreichbar.

## Grenzen

Zum Schutz von Home Assistant vor einer fehlerhaften oder gekaperten Website darf eine Antwort höchstens 1 MB groß sein, es werden jeweils bis zu 200 Gruppen, Verteiler, Formulare und Zähler gelesen, und eine Website erhält höchstens 500 neue Sensoren auf einmal.

## Token oder Adresse ändern

Lehnt die Website das Token ab, fragt Home Assistant nach dem neuen. Um die Adresse zu ändern, entferne den Eintrag und füge die Website neu hinzu.

## Fehlersuche

| Meldung | Abhilfe |
|---|---|
| Keine Verbindung | Prüfe Adresse und Zertifikat und stelle sicher, dass die Adresse nicht weiterleitet |
| Das Token wurde abgelehnt | Vergleiche das Token mit `HOME_ASSISTANT_TOKEN` in Contao |
| Unter dieser Adresse gibt es keine Schnittstelle | Installiere das Bundle auf der Website |
| In Contao ist kein Token konfiguriert | Setze `HOME_ASSISTANT_TOKEN` mit mindestens 32 Zeichen |
| Diese Website ist bereits eingerichtet, es ist aber eine andere | Die Installation ist eine Kopie. Setze `HOME_ASSISTANT_INSTANCE_ID` in Contao, siehe die Anleitung des Bundles |
| Bundle und Integration passen nicht zusammen | Aktualisiere beide |
