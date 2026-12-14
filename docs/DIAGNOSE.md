# Optionale Diagnose (Diagnose-Werkzeuge im Launcher)

Diese Werkzeuge lesen nur Prozesszustände. Sie ändern weder Fahrzeuge noch
Spielstände und laden nichts hoch. Python 3.10 oder neuer muss lokal vorhanden
sein; es wird nicht mitgeliefert. Ohne Python funktioniert die normale Mod weiter.

Seit v0.7.21 gibt es dafür keine .cmd-Dateien mehr. Alles startet im Launcher auf der Seite **Hilfe und Reparatur**
(englisch **Help and repair**) über den Knopf **Diagnose-Werkzeuge** (**Diagnostics tools**). Sein Menü hat fünf
Einträge, jeder öffnet ein sichtbares Konsolenfenster:

| Eintrag | English | Zweck |
|---|---|---|
| **Diagnose aufnehmen** | Record diagnostics | startet die Aufnahme (braucht Python) |
| **Markierung setzen** | Add marker | notiert den Zeitpunkt eines Fehlers in der Aufnahme (braucht Python) |
| **Diagnose exportieren** | Export diagnostics | Aufnahme-ZIP (mit Python) und Testpaket (auch ohne Python) |
| **Absturz aufnehmen** | Capture crash | gezielte Absturzaufnahme, siehe unten (braucht Python in 64 Bit) |
| **Absturzaufnahme exportieren** | Export crash capture | ZIP der Absturzaufnahme (braucht Python in 64 Bit) |

Verknüpfungen auf die früheren Diagnose-Dateien funktionieren nicht mehr.

1. Koop wie gewohnt starten und verbinden. Radmin genügt; kein zweites lokales
   Spielfenster nötig.
2. Auf dem Host im Launcher **Diagnose-Werkzeuge** → **Diagnose aufnehmen** wählen. Der Gast kann denselben Schritt
   für seinen eigenen lokalen Client machen. Das Konsolenfenster offen lassen.
3. Direkt nach einem Fehler optional **Diagnose-Werkzeuge** → **Markierung setzen** wählen und kurz
   beschreiben, was passiert ist. Keine IP/Passwörter eintragen.
4. Die Aufnahme endet nach höchstens 30 Minuten oder wenn der lokale Client endet.
   Für gezieltes früheres Beenden im Diagnosefenster Strg+C drücken.
5. Danach erstellt **Diagnose-Werkzeuge** → **Diagnose exportieren** ein lokales ZIP. Beide Pakete können
   zum Vergleich bereitgestellt werden. Es erfolgt kein automatischer Upload.

Aufbewahrt werden etwa die letzten zwei Minuten detaillierter Messwerte und bis
zu 500 Zustandswechsel. Gewöhnliche Positionsänderungen füllen die Zustandsliste
nicht. Ein Fehler, der länger zurückliegt, kann aus dem begrenzten Puffer fallen.

Speicherort: `%LOCALAPPDATA%\TheRunStoryCoop\Diagnostics`.
Der Export enthält nur ausgewählte Logs und Berichte, keine Saves. Absturz-Dumps kommen nur nach
ausdrücklicher Zustimmung in das Testpaket (siehe unten), sonst kann ein Crashdump separat erforderlich sein.

Wird Python nicht gefunden, kann der Entwickler `app\Start-Diagnostics.ps1` mit
`-PythonPath "C:\Pfad\zu\python.exe"` starten. Die Windows-Store-Verknüpfung wird
nicht automatisch aufgerufen.

Der Hostbericht enthält den lokalen Client und serverseitig registrierte
Teilnehmer. Gastkamera/Streaming lassen sich daraus nicht vollständig rekonstruieren.
Besondere Polizeifahrzeuge und Verkehr können außerhalb der Racerliste liegen.
Es gibt keine Bildschirm-/Videoaufzeichnung und keinen vollständigen Paketmitschnitt.

Entwicklerwerkzeuge für kurze native Aufruf-Traces bleiben separat. Sie sind
begrenzt, verwenden temporäre Hooks und müssen unmittelbar vor dem Fehler gestartet
werden. Sie liegen nicht im Spielerpaket.

## Zwei Exporte auf der Seite „Hilfe und Reparatur“

- Der Knopf **Diagnose für den Test exportieren …** (gab es schon vor v0.7.21) erstellt das Testpaket für 2-PC-Tests
  (siehe unten) direkt im Launcher. Python ist nicht nötig. Gefundene Absturz-Dumps kommen nur nach einer Rückfrage
  in einem Dialog dazu.
- Der Menüeintrag **Diagnose-Werkzeuge** → **Diagnose exportieren** (neu in v0.7.21) läuft in einem Konsolenfenster.
  Mit Python und einer beendeten Aufnahme entsteht zuerst das Aufnahme-ZIP, danach dasselbe Testpaket; die Rückfrage
  zu den Dumps steht in der Konsole.

Wer keine Aufnahme gemacht hat, nimmt den Knopf. Wer vorher **Diagnose aufnehmen** benutzt hat, nimmt den Menüeintrag.
Das frühere Auswertungswerkzeug für Aufnahmeordner liegt nicht im Spielerpaket.

## Gezielte Absturzaufnahme an der Brücke (DEV)

**Diagnose-Werkzeuge** → **Absturz aufnehmen** beobachtet den verbundenen lokalen Client für drei Minuten
(höchstens fünf über den Entwicklerparameter). Sie startet kein Spiel und
verändert weder Spielcode noch Spielstände. Python 3.10+ in **64 Bit** ist nötig.
Am Host wird der lokale Host, auf dem PC des Gasts dessen eigener Client beobachtet.

Diese Variante benutzt Windows-Debugereignisse. Beim Anschluss und beim Erfassen
halten die Spielthreads kurz an; das kann das zeitliche Verhalten beeinflussen.
Die Ausnahme wird an die ursprünglichen Spielhandler weitergegeben. Ein zuerst
beobachteter Speicherfehler ist deshalb noch kein Beweis eines fatalen Absturzes.
Die Windows-Anbindung ist an einem eigenen x86-Testprogramm geprüft, noch nicht
an einem erneuten NFS-Fahrtest. Keine automatische Aktivierung im Koop-Starter.

Nach dem Ende erzeugt **Diagnose-Werkzeuge** → **Absturzaufnahme exportieren** ein lokales ZIP mit
Manifest und bis zu vier kleinen relevanten Speicheraufnahmen. Keine vollständigen
Prozessdumps, Saves, Videos oder automatischen Uploads. Ablage:
`%LOCALAPPDATA%\TheRunStoryCoop\CrashDiagnostics`.

Die Entwickler können ein `exception-1.json` später mit
`python diagnostics\record_bridge_exception.py --replay "C:\Pfad\exception-1.json"` (im Paketordner)
ohne laufendes Spiel erneut auswerten. Der native Fehler wird durch dieses
Diagnosewerkzeug nicht repariert oder als Erfolg umgedeutet.

## Testpaket für 2-PC-Tests (0.7.15-EXPERIMENT)

Der Menüeintrag **Diagnose exportieren** und der Launcher-Knopf **Diagnose für den Test exportieren …** erstellen ein
lokales Testpaket unter `%LOCALAPPDATA%\TheRunStoryCoop\Diagnostics\Testpakete`. Python ist dafür nicht nötig.

Inhalt: Paketversion, Client- und Server-Hash (Paket und installierte EXE), die Schalter `THERUN_FIX_OFF`
(gespeicherte Auswahl, Werte für Host und Gast, zuletzt gestartete Sitzung), `launcher.json`, die Launcher-Protokolle
der letzten drei Sitzungen (`session.json`, `session-status.json`, `launcher.log`, `garage-unlock.log`, `events*.jsonl`)
und eine beendete Diagnoseaufnahme mit derselben Dateiliste wie oben.

- Keine Spielstände: `SaveBeforeStart`, `save-manifest.json` und `Dokumente\NFSTR` werden nie gelesen.
- In allen Textdateien und im Bericht werden IPv4-, IPv6- und MAC-Adressen, Spielernamen, der Rechnername und
  Benutzerpfade ersetzt, auch in UTF-16-Dateien. Der ZIP-Name enthält nur die Rolle.
- Absturz-Dumps (`%LOCALAPPDATA%\CrashDumps`, nur Spiel und Server, höchstens vier aus 14 Tagen) und das letzte
  Absturzdiagnose-ZIP kommen **nur nach Zustimmung** dazu. Dumps enthalten Speicherinhalte (z. B. Namen, IP-Adressen).
  Ohne Rückfrage (für Entwickler, in PowerShell): `app\Start-Diagnostics.ps1 -Action Export -CrashDumps Include`
  bzw. `-CrashDumps Skip`.
- Kein Upload. Ihr entscheidet, wem ihr das ZIP gebt.

## Experimentelle Fixes im Launcher

In Paketen mit Fix-Schaltern (wie dieser Testversion) hat der Launcher die Seite **Fixes (Test)** mit dem Knopf
**Experimentelle Fixes …**. Haken = Fix aktiv. Die Auswahl
wird pro Windows-Benutzer in `launcher.json` gespeichert und beim Start als `THERUN_FIX_OFF` an das Spiel und beim
Host an den Server übergeben. Server-Fixes legt nur der Host fest. Eine von Hand gesetzte Variable gilt weiter für
direkte Starts von `app\Start-Coop.ps1`; beim Start aus dem Launcher gilt für die angezeigten Buchstaben die Auswahl dort.
Von Hand nur Buchstaben eintragen, `-` heißt „alles an“. Wörter wie `none` oder `keine` werden mit Warnung ignoriert
(sie würden sonst N, O, E bzw. K, E, I, N abschalten).

**W gehört zu I:** W (KI-Übernahme nur am Auslöser) wirkt nur zusammen mit dem Server-Fix I des Hosts. Ist I beim
Host aus, schaltet der Start W bei allen Spielern ab. Der Gast erfährt die Server-Auswahl bei der Versionsprüfung.
