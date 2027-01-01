# Sitzung, Garage und Diagnose

Starte den Host zuerst über **Host**, danach die anderen PCs über **Beitreten**.
Alle benötigen dieselbe Paketversion sowie dieselben Client-/Server-Patches.
Der Launcher prüft dies vor dem Gast-Spielstart über TCP25212. Der Spielverkehr
verwendet weiterhin UDP25200; die Garage verwendet TCP25211. Bei Bedarf den
Firewall-Helfer für die einzelne VPN-Adresse jedes Mitspielers verwenden.

Die **Sitzungsübersicht** zeigt die Kontakte der Launcher, ihre Namen/Versionen
und den Diagnosezustand. Sie ist keine Anzeige der tatsächlichen Rennplatzierung.
Das native Spielerlimit für drei/vier PCs ist noch nicht vollständig im Spiel
bestätigt. Bitte keine vier lokalen Spielinstanzen zum Testen starten.

Wähle als Host die tatsächliche Spielerzahl inklusive dir selbst, also **2** für zwei Personen. Starte die Sitzung in der Lobby erst, wenn die vollständige Besetzung **12 Sekunden** lang gleich geblieben ist. Nur der Host wählt **THE RUN → Fortsetzen**.

## Mitspieler und Abstand

Wähle in der Lobby einen Mitspieler und **Lokal merken**, um Name und IP auf diesem PC zu speichern. Die Liste fasst zehn Kontakte. **RTT** misst die Antwortzeit des Host-Launchers einschließlich Wartezeit. Daran erkennt ihr weder den Ping im Rennen noch den Ladefortschritt.

Unter **Nachholen bei Rückstand** wählst du 60 m (Standard), 90 m, 120 m oder Aus. Die Einstellung betrifft dein fahrbereites Auto nach einer Szene. Bleibt es während der Szene stehen, kann die Mod es auch bei ausgeschaltetem Nachholen wieder zur Gruppe bringen.

## Garage

Host und Gast wählen jeweils ihr Auto und klicken beide auf **Fürs nächste Rennen übernehmen**. Lasst beide Garage-Fenster offen. Wenn ihr die Auswahl mehrfach geändert habt, startet der Host eine normale Etappe oder wählt **Restart Event**.

**Favorit** merkt ein Auto. **Nur Favoriten** filtert die Liste. Ein benanntes
**Fahrzeugset** merkt Auto, Style-Pack und Lackvariante. **Set laden** wählt diese
Kombination aus; erst **Übernehmen** sendet sie an das Spiel. Favoriten/Sets liegen
persönlich in `%LOCALAPPDATA%\TheRunStoryCoop\garage-profiles.json` und bleiben bei
Updates erhalten. Ein Set ersetzt keinen Spielstand und schaltet keine Story frei.

## Freiwillige Diagnose

Der Haken **Diagnose speichern (dieser PC)** ist standardmäßig aus. Jeder Spieler
entscheidet selbst. Bei eingeschalteter Diagnose schreibt sein Starter begrenzte
JSONL-Dateien nach:

`SPIELORDNER\TheRun-Coop-Logs\SITZUNG-ROLLE-SPIELERNAME\`

Erfasst werden ungefähr alle fünf Sekunden Version, Rolle, CPU-Zeit, RAM und der
Launcher-Verbindungsstatus, beim Beenden möglichst auch der Prozess-Endcode.
Die Dateien rotieren: höchstens drei Dateien zu ungefähr 2 MB. Es werden keine
Speicher-Hooks, Frida-Sonden, Eingaben, Videos oder automatischen Uploads gestartet.
Die tatsächlich entstehende Laufzeitlast ist noch nicht im Spiel gemessen.

Ohne den Haken entstehen keine Diagnose-Zeitreihen. Kleine Verwaltungsdateien
für die Sitzung, Versionsprüfung und vorhandene Spielstandsicherungen bleiben
Teil des Starters. Die Garage verwendet ihre vorhandene Laufzeit-Anbindung für
die Autoauswahl; das ist unabhängig von der Diagnoseoption.

Die Dateien sind lesbarer Text. Ein Auswertungsskript liegt dem Spielerpaket nicht bei. Zum Weitergeben erstellt
der Launcher ein Testpaket, siehe [DIAGNOSE.md](DIAGNOSE.md).

Keine Datei oder ein fehlender Endcode beweist keinen erfolgreichen Lauf oder
Absturz. Die Diagnose allein bewertet weder QTEs noch Kamera, FPS oder Rennen.

## Reparatur und Updates

**Moddateien prüfen / reparieren** rekonstruiert bekannte native Moddateien aus
den geprüften Paket-Deltas und eigenen Installationssicherungen. Fehlt eine
passende Quelle, wird der Vorgang abgebrochen. Persönliche INIs und Spielstände
sind keine Reparaturziele. Diese Funktion ist keine Vollreparatur sämtlicher
Spieldaten oder beschädigter Audio-/HUD-Archive.

Updates werden vor dem Wechsel vollständig geprüft. Vorhandene persönliche
INIs, Grafik-/Musik-/HUD-Auswahl, Garage-Profile und unbekannte Einstellungsfelder
bleiben erhalten. Alte Paketordner werden erst nach bestätigter Installation
bereinigt; eigene oder veränderte Dateien verhindern ihre automatische Löschung.
Fehlendes PowerShell 7 wird aus der offiziellen Microsoft-Veröffentlichung mit
Prüfsumme und Signaturprüfung pro Benutzer bereitgestellt.

**Work in Progress.** Sichert eure Spielstände vor dem Test. In 2.2 kann der Gast nach dem Intro weit voraus sein. Beim lokalen Test brachte **Restart Event** beide wieder zusammen. Nutzt die Garage und meidet Tankstellen. QTEs, Kameras und die Steuerung nach der Pause können weiterhin Probleme machen. Das Zusammenspiel auf mehreren PCs bleibt zu prüfen.
