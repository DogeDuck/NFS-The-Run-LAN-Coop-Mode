# v0.7.26-TEST – Rennstart nach dem Ladebildschirm

**Work in Progress.** Sichert euren Spielstand und schließt Spiel und Server. Aktualisiert die Mod auf jedem PC über **Nach Updates suchen** im Launcher oder entpackt `TheRun-Coop-v0.7.26-TEST-Setup.zip` und startet das Installationsprogramm. **Startet danach eine neue Sitzung.**

## Was sich ändert

Bei einem Start zu dritt in 0.7.25 blieb die Sitzung nach dem Ladebildschirm hängen. Alle drei Plätze auf dem Server waren belegt. Bei **3/3** blockierte der Server die Aufträge zum Bereitstellen der Fahrzeuge.

Bei drei oder vier Spielern starten Server und Spielclients jetzt wie zu zweit mit dem Standardlimit. Der Launcher setzt auf beiden Seiten kein zusätzliches Spielerlimit mehr. Der Host gibt der Lobby weiterhin die tatsächliche Spielerzahl vor. Zähle dich als Host mit und wähle **3** für drei Personen oder **4** für vier Personen.

## Teststand

Die Blockade bei 3/3 ist bestätigt. Ein Rennen zu dritt mit diesem Update und ein Test mit vier Spielern stehen noch aus.

# v0.7.25-TEST – Spielstart zu dritt oder zu viert

**Work in Progress.** Sichert euren Spielstand und schließt Spiel und Server. Alle müssen die Mod aktualisieren. Wählt im Launcher **Nach Updates suchen** oder entpackt auf jedem PC die Datei `TheRun-Coop-v0.7.25-TEST-Setup.zip` und startet das Installationsprogramm.

Zähle dich als Host bei der Spielerzahl mit. Wähle **3** für dich und zwei Gäste oder **4** für dich und drei Gäste. Warte mit dem Start, bis alle in der Lobby sind.

## Was sich ändert

In 0.7.24 erhielt beim Start nur der Server die Spielerzahl. Bei drei oder vier Spielern übergibt der Launcher die vom Host gewählte Zahl jetzt auch an jeden Spielclient, einschließlich des eigenen. Dafür setzt er automatisch `-Game.MaxPlayerCount 3` oder `-Game.MaxPlayerCount 4`. Der Start allein oder zu zweit bleibt unverändert.

## Was wir getestet haben

Wir haben mit 0.7.24 auf einem PC drei Spielclients und einen Server ohne Launcher gestartet. Mit den üblichen Einstellungen kam es bei beiden Versuchen zum Absturz. Mit `-Game.MaxPlayerCount 3` auf jedem Client waren bei beiden Versuchen alle drei Menüs zu sehen.

Der Test endete im Menü. Ob der Bildschirm über VPN weiterhin schwarz bleibt und ob vier Spieler gemeinsam starten und ein Rennen fahren können, ist noch offen.

# v0.7.24-TEST – Italian Pack und Rückkehr nach Zwischensequenzen

**Work in Progress.** Sichert euren Spielstand und aktualisiert die Mod auf allen PCs. Ihr könnt weiterhin gemeinsam ohne Italian Pack fahren.

## Optionales Italian Pack

- Öffnet **Hilfe und Reparatur → Italian Pack**. **Zum Download** führt zum [Community Patch v1.2.0 von D3M1EN und ShifterSc](https://github.com/D3M1EN/DLC-ITALIAN-PACK/releases/tag/v1.2.0). Die Koop-Mod enthält keine Inhalte des Packs. Wählt eure eigene ZIP oder den entpackten Ordner und bestätigt **Paket installieren**. Der Launcher sichert die betroffenen Spieldateien. **Paket entfernen** erfordert eine passende Sicherung.
- Spielt entweder alle ohne Pack oder installiert auf jedem PC die vollständige Version 1.2.0. Bei gemischter oder unvollständiger Installation sperrt die Lobby den Koop-Start.
- Die Garage zeigt sieben Serienwagen an. Sie bleiben grau, bis eine reguläre Launcher-Lobby die vollständige Gruppe bestätigt und die Namen im Spiel übereinstimmen. Wer zwei Clients direkt startet, überspringt diesen Abgleich und kann die Zusatzautos nicht auswählen.
- Bei aktivem Pack setzen Launcher und Installer Änderungen am Film-Experience-Audiomix aus. Frühere Anpassungen können noch hörbar sein.

## Fahrverhalten und Story

- **2.2, Altamont Pass.** Die zusätzliche Fahr-KI bleibt während des Intros aus. Beim Nachholen sucht die Mod entlang der zuletzt gefahrenen Spur des vorderen Autos nach Platz. Springt dieses Auto plötzlich, kann ein zweites automatisches Versetzen entfallen.
- **1.51, San Francisco.** Steht der pausierte Gast nahe dem Start zwei Sekunden still und hat das Spiel die KI-Steuerung noch nicht bestätigt, kann die Pausen-KI übernehmen.
- **2.2 und 10.4.** Sobald der Fahrersitz oder die Dachszene bereit ist, kann das Spiel erneut versuchen, Jack einzublenden. Auf dem Dach gilt das jetzt auch für Gäste. Im Polizei-R35 kann Jack weiterhin an der falschen Stelle erscheinen.
- **10.5 → 10.6.** Vor der Zug-QTE kann die Mod eine kurzzeitig fehlende Ladebestätigung wiedererkennen. Im ungünstigen Fall bleibt der Bildschirm weiterhin rund zehn Sekunden schwarz.
- **11.4.** Bei bestimmten Kameraeinstellungen der Helikopterszene greift kurzzeitig ein Schadensschutz, solange das Spiel die Steuerung übernimmt. Unfälle und vorgegebene Fehlschläge bleiben möglich.
- **F6** (Standardtaste für „Zum Partner“) verwirft unsichere Ziele, etwa wenn der andere Wagen gerade versetzt wurde. Lasst die Taste los und drückt sie erneut, wenn der andere Wagen wieder normal fährt.

## Licht und Launcher

- Laden die Lampen am eigenen Auto verspätet, können Scheinwerfer und Polizeilichter jetzt auch außerhalb der Helikoptermission wieder angehen. Fehlt das Signal über das Netzwerk, kann das Licht weiterhin ausbleiben. Die neuen roten und blauen Lichtblitze verwenden eigene Shader. Die Anregung stammt von [battlerudolfs NFSTR Beacon Fix](https://github.com/battlerudolf/NFSTR-Beacon-Fix).
- Unter **Fixes (Test)** öffnet der **Entwicklermodus** die experimentellen Einstellungen. Eure gespeicherten Werte bleiben erhalten.

## Teststand

Der Launcher hat lokal alle 126 Dateien des Italian Packs erkannt. Die kombinierten Spieländerungen haben wir offline geprüft. Gemeinsame Fahrtests mit den sieben Autos stehen aus. QTE-Timing, Kamerasprünge, unterschiedliche Beleuchtung und versetzte Fahrzeugpositionen nach der Pause bleiben offen. Startet ihr weit auseinander, probiert **Restart Event**. Nutzt die Garage und meidet Tankstellen.

# v0.7.23-TEST – Gemeinsam aus der Zwischensequenz

**Work in Progress.** Sichert eure Spielstände und installiert dieselbe Version auf allen PCs. Der Host zählt bei der Spielerzahl mit. Zu zweit wählt ihr **2**.

## Start und Steuerung

- In **6.3, Independence Pass**, bleibt die zusätzliche Fahr-KI der Mod während des Lawinen-Intros aus. Zuvor konnte sie den Gast schon während des Films über einen Kilometer vorausfahren lassen.
- In **10.5, Chicago**, behält der erkannte Host den ursprünglichen Startplatz. Die Mod ordnet Gäste jeweils acht Meter dahinter an. Beim automatischen Nachholen prüft sie auf belegte Plätze und aktiviert vor dem Versetzen mindestens fünf Sekunden Schutz vor Fahrzeugkontakten. Wände und Hindernisse bleiben gefährlich.
- Unter **Nachholen bei Rückstand** wählt jeder für sein Auto 60 m (Standard), 90 m, 120 m oder Aus. Die Hilfe für ein während der Szene stehen gebliebenes Auto bleibt aktiv.
- In **3.3 und 10.5** laufen die Fristen zur Rückgabe der Steuerung auch bei geöffnetem Pausenmenü weiter. Die zusätzliche Lenkhilfe ist an die bestätigte Pausen-KI gebunden.

## QTEs, Licht und Gegner

- Die Mod hält kurze Tastendrücke des Hosts für die Übertragung fest, auch wenn er den Stick bewegt hält. Beim erkannten QTE-Neustart verwirft der Gast die letzte gespeicherte Eingabe. Die Synchronisierung ist weiterhin unvollständig.
- Im Dach-Intro versucht die Mod erneut, Jack einzublenden, falls sein Modell noch fehlt. Beim Übergang zur Zug-QTE prüft sie frühe Ladebestätigungen erneut.
- Scheinwerfer und Polizeilichter können verspätet geladene Lampen berücksichtigen. In sieben Duellen soll über dem erkannten Boss derselbe Name stehen wie in der Rangliste.

## Launcher und Garage

- Die Lobby zeigt den letzten Kontakt zum Launcher und dessen Antwortzeit. Über **Lokal merken** speichert ihr bis zu zehn Mitspieler auf diesem PC. Gäste prüfen die Version vor Änderungen an ihren lokalen Einstellungen.
- Die Garage unterscheidet die gewünschte Auswahl vom bestätigten Fahrzeugstart. Ist keine Bestätigung verfügbar, bleibt das tatsächlich gestartete Auto unbekannt. Wählt euer Auto in der Garage, bestätigt die Wahl und lasst die Garagen offen. Meidet Tankstellen.
- Die Sitzungsübersicht zeigt verfügbare Rennzeiten und einen Verlauf. Die freiwillige Diagnose ermöglicht einen lokalen Fehlerbericht. Reparatur und Update sperren gleichzeitige Änderungen im Spielordner und prüfen Sicherungen genauer.

## Bekannte Probleme

- In **2.2, Altamont Pass**, kann Jack bei einem Spieler fehlen und der Gast nach dem Intro weit voraus sein. Beim lokalen Test brachte **Restart Event** beide wieder zusammen.
- In **1.51** kann ein pausierter Gast vor der ersten Kuppe stehen bleiben. In **10.5** können die Ansichten nach einer Pause voneinander abweichen. Vor der Zug-QTE kann das Bild rund zehn Sekunden schwarz bleiben.
- In **11.4** kann ein Unfall während der Helikopterszene weiter zu „Wasted“ führen. Kameras und Lichter können auf beiden PCs unterschiedlich aussehen.

Wir haben einzelne Missionen mit zwei Spielfenstern auf einem PC getestet. Beim langen Intro in 6.3 blieb die zusätzliche KI in beiden Fenstern aus. Den Abstand bei der Freigabe haben wir dort nicht gemessen. Separate PCs, drei oder vier echte Spieler und die vollständige Kampagne stehen noch aus.

# v0.7.22-TEST – Garage, Lobby und Zwischensequenzen

**Installiert auf allen PCs dieselbe Version.** Die Spielerzahl zählt den Host mit. Zu zweit wählt ihr **2**.

## Gemeinsam starten

- Die Lobby wartet mindestens 12 Sekunden auf dieselbe vollständige Gruppe und prüft erneut, ob alle noch verbunden sind. So haben die Spiele Zeit zum Starten. Bleibt ein Fenster schwarz, beendet die Sitzung und prüft vor dem erneuten Verbinden die Spielerzahl.
- Wählt in jeder Garage ein Auto und klickt auf **Fürs nächste Rennen übernehmen**. Lasst die Garagen offen. Nur der Host startet die Etappe oder wählt **Restart Event**. Die Garage kann eine Auswahl nach kurzen Ladepausen erneut bestätigen. Nach längerem Kontaktverlust bitte erneut übernehmen.
- In 3.3 und 10.5 schützt die Mod neuere Fahrbefehle der Polizei- und Pausen-KI. In 2.2, 3.1 und 3.41 verlängert sie nach bestimmten direkt aufeinanderfolgenden Szenen den Kollisionsschutz. Beim Neustart verwirft sie alte Startpositionen. In 9.1 und 9.3 prüft sie das Tempo bei der Rückgabe der Steuerung.

## Installation und Launcher

- Das Setup sucht die LAN-Dateien zuerst lokal. Beide MIT-Komponenten liegen bei. Wählt bei fehlenden Dateien euer eigenes LAN-v1-Archiv oder den entpackten Ordner. Das Setup nutzt MEGA nur mit eurer ausdrücklichen Zustimmung. Ihr braucht weiterhin das unterstützte Originalspiel.
- Bei deutscher Windows-Anzeigesprache startet der Launcher auf Deutsch, sonst auf Englisch. Zusätzlich könnt ihr Russisch, Spanisch und brasilianisches Portugiesisch wählen. Die gespeicherte Sprache hat Vorrang.
- Ihr könnt die Platzierungsliste im HUD ausblenden. Die Lobby zeigt Versionsunterschiede an. Die optionale Sitzungsdiagnose zeigt Verbindungsabbrüche. Der Film-Experience-Mix nutzt den Regler im Spiel.

## Getestet und noch offen

In 3.3 fuhren auf einem PC der Host im McLaren MP4-12C und der Gast im Lamborghini Sesto Elemento. Der Test nutzte dieselben Spielprogramme und dieselbe Garagenlogik. Den neuen Lobby-Countdown haben wir offline geprüft. Der Test auf getrennten PCs und mit drei oder vier echten Spielern steht aus.
Gastkamera, fehlende Figuren, die Steuerung nach einzelnen Szenen und QTEs können noch Probleme machen. Beim Zug-QTE bewegt jeder den Stick selbst. Fahrt an Tankstellen vorbei und nutzt zum Wechseln die Garage.

## Verkehr für eine Koop-Sitzung

Alle Spieler benötigen dieselbe Mod-Version. Der Host wählt unter **Spielen → Verkehr (Test)** vor dem Start eine Stufe.

- **Unverändert** behält die bisherigen Einstellungen. Das ist bei jedem Launcher-Start die Vorgabe.
- **Aus** setzt die normale Verkehrsdichte auf null. Missionsfahrzeuge können weiterhin auftauchen.
- **Wenig**, **Viel** und **Rushhour** setzen drei ansteigende Dichtewerte. Das Fahrzeuglimit bleibt bei diesen Teststufen auf 20. Die Strecke beeinflusst die tatsächliche Anzahl.

Der Launcher setzt die Auswahl nur für die Host-Sitzung. Gäste und Solo erhalten keine neue Vorgabe.
Die Berechnung wurde offline geprüft. Der Vergleich auf zwei PCs und die Auswirkungen auf einzelne Missionen stehen aus.
Bei Problemen wieder **Unverändert** wählen.

# v0.7.21-TEST: aufgeräumtes Paket, keine .cmd-Dateien mehr

**Beide Spieler brauchen genau diese Version.** Sonst meldet der Launcher „inkompatibel“.

**Getestet am 14.12.2026 auf einem PC:** das Update von v0.7.20-TEST mit dessen Updater und danach ein Start als Host
bis ins Fahren. Eine Sitzung mit zwei Spielern ist mit dieser Version noch nicht gelaufen. Am Spiel ändert sich nichts:
Spiel- und Server-Patch sind dieselben wie in v0.7.18-TEST. Neu ist nur, wie das Paket aufgebaut ist. Alle Funktionen
bleiben: Launcher (Host, Beitreten, Solo), Garage, Einstellungen, Fixes, Statistik, Firewall-Freigabe, Reparatur,
„Letzte Installation rückgängig“, Diagnose und Partner-Fenster.

## Downloads
- **TheRun-Coop-v0.7.21-TEST-Setup.exe** (empfohlen): installiert die Mod oder aktualisiert sie.
- **TheRun-Coop-v0.7.21-TEST-Setup.zip:** dieselbe Setup.exe zusammen mit README-DE.md und README-EN.md, gedacht für
  nfsmods und Nexus. Entpacken und die Setup.exe starten.
- `TheRun-Coop-v0.7.21-TEST.zip`: nur für „Nach Updates suchen“ im Launcher. Diese Datei enthält keine EXE; wer von
  Hand installiert, nimmt die Setup.exe.

## Neu gegenüber v0.7.20-TEST

### Aufgeräumtes Paket
- Das Paket enthält nur noch, was zum Spielen gebraucht wird: 176 Dateien statt 451. Bau- und Testdateien und interne
  Notizen sind nicht mehr dabei.
- Die Programmteile liegen in Ordnern: `app` (Programmteile), `docs` (Anleitungen), `licenses` (Lizenztexte) und
  `diagnostics` (Diagnose), dazu wie bisher `addons`, `patches` und `config`.
- Sichtbar bleiben wie bisher **„The Run Co-op“**, **README-DE.md** und **README-EN.md**. Die übrigen Anleitungen
  liegen im Ordner `docs`.

### Keine .cmd-Dateien mehr
- Im Paket liegt keine einzige .cmd-Datei mehr. Das soll auch Fehlalarme von Virenscannern seltener machen.
- **Koop beenden**, **Letzte Installation rückgängig** und **Diagnose-Werkzeuge** sind Knöpfe im Launcher auf der Seite
  „Hilfe und Reparatur“. Die ersten beiden gibt es dort seit v0.7.20-TEST, sie arbeiten jetzt ohne .cmd.
- **Diagnose-Werkzeuge** ist neu und öffnet ein Menü mit fünf Einträgen: Diagnose aufnehmen, Markierung setzen,
  Diagnose exportieren, Absturz aufnehmen und Absturzaufnahme exportieren. Die Aufnahmen brauchen wie bisher ein
  installiertes Python; das Testpaket lässt sich auch ohne Python exportieren.
- Garage, Partner-Fenster und Autowahl öffnet der Launcher bzw. der Starter direkt.
- Wer bisher das ZIP entpackt und von Hand installiert hat, startet jetzt die Setup.exe aus der Setup.zip.

### Update von v0.7.20-TEST und älter
- Im Launcher auf „Nach Updates suchen“ klicken oder die Setup.exe starten.
- Die Verknüpfung „The Run Co-op“ (Desktop, Startmenü, Paketordner, Spielordner) zeigt danach auf den neuen Starter.
  Eigene Verknüpfungen auf dem Desktop oder im Startmenü, die auf alte Startdateien für Launcher, Garage,
  Partner-Fenster oder Autowahl zeigen, stellt das Update ebenfalls auf den Starter um.
- **Verknüpfungen auf die früheren Dateien für „Koop beenden“, „Letzte Installation rückgängig“ und die Diagnose
  funktionieren nicht mehr.** Dafür gibt es die Knöpfe im Launcher.
- Spielstände werden gesichert und nie zurückgespielt.

### Lustige KI-Namen
- Lustige KI-Namen sind jetzt am Anfang aus; der Host schaltet sie im Launcher ein. Wer den Haken schon gesetzt oder
  entfernt hat, behält seine Einstellung.

### Unverändert aus v0.7.20-TEST
Alle Einstellungen, Fixes und bekannten Probleme aus v0.7.20-TEST und v0.7.18-TEST gelten weiter; die Liste steht in
PATCH-NOTES-DE.md (im Paket im Ordner `docs`) direkt unter diesem Eintrag.

## Geprüft
- Das gebaute Paket automatisch: Inhalt und Prüfsummen, alle PowerShell-Skripte ohne Syntaxfehler, der Installer im
  Prüfmodus gegen eine vorhandene Installation (ohne etwas zu ändern), die Setup.exe entpackt das Paket vollständig.
- Die Updater von v0.7.15-TEST, v0.7.16-TEST, v0.7.17-TEST, v0.7.18-TEST und v0.7.20-TEST nehmen das neue Paket an.
- Die Offline-Tests des Projekts.
- **Am 14.12.2026 auf einem PC getestet:** Der Updater von v0.7.20-TEST hat diese Version aus einem lokalen Paket
  installiert. Spielstände und Spieldateien blieben unverändert, die vier Verknüpfungen zeigen auf den neuen Starter,
  der alte Paketordner ist entfernt, und der Installer meldet im Prüfmodus keine Abweichung. Launcher, Garage-Fenster
  und das Diagnose-Menü öffnen sich. Start als Host: Lobby, Server und Fahren funktionieren (ein PC, Host allein).
- **Nicht getestet:** eine Sitzung mit zwei Spielern mit dieser Version, eine Neuinstallation über die neue Setup.exe
  bzw. Setup.zip und „Letzte Installation rückgängig“.

## Bekannte Grenzen
- **Alte Verknüpfungen für Host oder Gast:** Wer bisher über eine eigene Verknüpfung direkt als Host oder Gast
  gestartet hat, landet jetzt im Launcher und wählt dort.
- **Virenscanner:** `TheRunCoop-Starter.exe` ist nicht signiert. Ein Virenscanner kann sie melden oder in Quarantäne
  verschieben; die Setup.exe stellt den Starter wieder her.
- **Taskleiste:** Ein an die Taskleiste angehefteter Starter einer älteren Version funktioniert nach dem Update nicht
  mehr. „The Run Co-op“ über die Desktop-Verknüpfung starten und neu anheften.
- **Ausgeblendete Elemente:** Wer im Explorer ausgeblendete Elemente anzeigt, sieht die übrigen Dateien und Ordner blass.

# v0.7.20-TEST: neue Einstellungen im Launcher, aufgeräumter Paketordner, Start ohne Konsolenfenster

**Beide Spieler brauchen genau diese Version.** Sonst meldet der Launcher „inkompatibel“.

**Noch nicht live getestet.** Am Spiel ändert sich nichts: Spiel- und Server-Patch sind dieselben wie in v0.7.18-TEST.
Neu sind Paketordner, Starter und Launcher. Geprüft ist das offline (Paketprüfung, ganze Testsuite, Annahme durch den
Updater von v0.7.18-TEST). Eine öffentliche v0.7.19-TEST gibt es nicht; alle ihre Änderungen stecken in dieser Version.

## Neu gegenüber v0.7.18-TEST

### Neue Einstellungen (Seite „Einstellungen“, alle standardmäßig aus)
- **Fahrhilfen aus (nur eigenes Auto):** schaltet die Lenk- und Spurhilfen des Spiels für dein eigenes Auto ab. Die KI
  fährt wie immer. Das kommt aus der mitgelieferten Definitive Edition.
- **Fotomodus immer verfügbar:** Der Fotomodus steht im Pausenmenü immer bereit. Fotos im Spiel zu speichern braucht
  laut Definitive Edition weiterhin eine Autolog-Anmeldung.
- **Randloses Fenster:** nimmt dem Spielfenster Rahmen und Titelleiste und zieht es auf Bildschirmgröße. Dafür im Spiel
  den Fenstermodus wählen. Das könnte auch gegen die kurzen Hänger im exklusiven Vollbild helfen (noch nicht live
  geprüft).

### Beitreten (Seite „Spielen“)
- **Host-Favoriten:** die eingetragene IP unter einem Namen merken, später aus der Liste wählen oder löschen. „Host
  finden“ schlägt den Namen des gefundenen Hosts vor.
- **Verbindung prüfen:** fragt beim Launcher des Hosts nach und zeigt „Erreichbar (1/2)“, „Andere Version …“ oder
  „Nicht erreichbar“ mit einer kurzen Erklärung. Der Host muss sein Spiel dafür schon gestartet haben. Den Spiel-Port
  selbst kann man erst nach dem Start prüfen.

### Hilfe-Seite
- **Statistik:** wie oft und wie lange du mit wem gespielt hast, aus den Sitzungsordnern dieses PCs. Wird nie
  hochgeladen.
- **Neue Knöpfe** statt der ausgeblendeten Dateien:
  - **Firewall für Partner freigeben** (für den Host): fragt die VPN-IP des Partners ab und öffnet die Firewall nach
    der Windows-Abfrage für Adminrechte.
  - **Koop beenden:** Notfall-Knopf, beendet nach einer Rückfrage Spiel und Server der laufenden Koop-Sitzung.
  - **Letzte Installation rückgängig:** holt die Dateien zurück, die vor der letzten Installation oder dem letzten
    Update im Spielordner lagen. Nach einem Update ist das die vorige Mod-Version, **nicht** das Originalspiel.
    Spielstände bleiben, das Spiel muss geschlossen sein. Deine persönlichen Einstellungen der Definitive Edition
    bleiben dabei, wie sie sind.

### Paketordner und Start
- Der Paketordner zeigt nur noch **„The Run Co-op“**, **README-DE.md** und **README-EN.md**. Alle anderen Dateien sind
  ausgeblendet. Installiert und aktualisiert wird über die Setup.exe oder im Launcher („Nach Updates suchen“).
- Der Launcher startet über die kleine `TheRunCoop-Starter.exe`, ohne PowerShell- oder Terminal-Fenster. „The Run
  Co-op“ gibt es auf dem Desktop (Häkchen im Setup), im Startmenü, im Paketordner und im Spielordner.
- Der Launcher zeigt das Logo aus der eigenen Spiel-EXE (Kopfleiste, Seite „Spielen“, Fenster und Taskleiste). Es wird
  nur beim Start gelesen und nie als Datei gespeichert.

### Robuster
- Fehlen in einer älteren Definitive-Edition-INI einzelne Einträge, ergänzt der Launcher sie, statt die
  Grafik-Einstellungen gar nicht zu schreiben.

### Update von v0.7.18-TEST
- Im Launcher auf „Nach Updates suchen“ klicken oder die Setup.exe starten.
- Die vorhandene Desktop-Verknüpfung wird auf den neuen Starter umgestellt.

### Unverändert aus v0.7.18-TEST
Alle Fixes und bekannten Probleme aus v0.7.18-TEST gelten weiter; die Liste steht in PATCH-NOTES-DE.md direkt unter
diesem Eintrag.

## Bekannte Grenzen
- **Virenscanner:** `TheRunCoop-Starter.exe` ist neu und nicht signiert. Ein Virenscanner kann sie anfangs melden oder in
  Quarantäne verschieben. Dann startet der Launcher nicht über „The Run Co-op“; die Setup.exe stellt den Starter wieder
  her.
- **Randloses Fenster** wirkt nur, wenn das Spiel im Fenstermodus läuft. Im exklusiven Vollbild bleibt alles, wie es ist.
- **Statistik** zählt Launcher-Sitzungen, keine einzelnen Rennen. Rennergebnisse kommen später.
- **Ausgeblendete Elemente:** Wer im Explorer ausgeblendete Elemente anzeigt, sieht die übrigen Dateien blass.
- **Ältere Launcher:** Läuft nach dem Update noch ein Launcher von v0.7.18-TEST, kann er v0.7.20-TEST nicht ein zweites
  Mal installieren. Er bricht vor jeder Änderung ab; einfach über „The Run Co-op“ neu starten.

# v0.7.18-TEST: Szenen im Rennen für alle, 2.5-Intro, TRY AGAIN in Checkpoint-Rennen, 1.51-Schlusssprung

**Beide Spieler brauchen genau diese Version.** Sonst meldet der Launcher „inkompatibel“.

**Noch nicht live getestet.** Grundlage ist die Live-Sitzung vom 07.12. mit v0.7.17-TEST auf zwei PCs. Die Änderungen
dieser Version sind nur offline geprüft (Paketprüfung, Emulation auf den echten Programmdateien). Jeder neue Fix lässt
sich im Launcher auf der Seite „Fixes (Test)“ einzeln abschalten.

## Neu gegenüber v0.7.17-TEST

### Launcher-Vorauswahl
- **W und I sind jetzt aus.** Neue Vorauswahl `QEWHIO680F`.
  - Bei einer Szene im Rennen sehen wieder alle die Szene, und die KI fährt alle Autos, wie im Original.
  - Bisher liefen KI-Übernahme und Szene nur beim Spieler, der sie auslöst. Die anderen behielten die Kontrolle und
    konnten in das Szenen-Auto fahren.
- **X bleibt an und lässt jetzt los** (Code `X`):
  - Im Intro von 2.5 lenkte X die Fahrspur auf das Host-Auto und gab sie nie frei. Danach sprang das Host-Auto etwa
    20 Sekunden lang hin und her und überschlug sich.
  - Jetzt lässt X das Auto mit der Freigabe des Intros los. Der Host startet in 2.5 fliegend aus dem Intro, der Gast vom
    Startplatz.
- **Gespeicherte Auswahl:** Beim ersten Start übernimmt der Launcher einmal die neue Vorauswahl (W und I aus).
  Eigene Abweichungen bleiben: Wer X abgewählt hatte, behält X aus. Wer W oder I danach wieder anhakt, behält das.

### Neue Fixes (Experiment, abschaltbar)
- **TRY AGAIN in Checkpoint-Rennen** (Code `2`):
  - Am Ende zählt die eigene Zielzeit, auch wenn sie bis zu 0,7 s nach der Meldung „Rennen beendet“ ankommt.
  - Niemand soll mehr trotz Restzeit „Try Again“ bekommen. Betroffen waren Host und Gast.
- **Szenen mitten im Rennen** (Code `A`, z. B. 3.1, 11.4, 13.41):
  - Läuft eine Szene, die im Original keine KI-Übergabe hat, fährt die KI die Autos der anderen Spieler, bis die Szene
    endet.
  - Die alte 6-Sekunden-KI-Rückgabe wartet so lange. Die KI fasst nur Autos an, die noch im Spiel sind.
- **13.41-Tunnel** (Teil von Code `7`): Wer kurz nach dem Start das Pausenmenü öffnet, wird an der Tunneleinfahrt nicht
  mehr hinter den falschen Wagen gesetzt.
- **1.51-Schlusssprung** (Code `T`, neu gebaut):
  - Wer zuerst am Ziel ist, fährt den Schlusssprung mit dem eigenen Auto.
  - Bisher wurde das Auto für einen Moment an einen falschen Ort gesetzt, und danach sprang der KI-Camaro.
  - Die Sprung-Spur hält jetzt bis zum Ende der Szene. Sie gibt nach spätestens 30 Sekunden frei, falls die Szene hängt.
- **B und U bleiben an** (1.51 Bergkuppe und Sprung): Ohne sie verliert der weiter entfernte Spieler die Steuerung, und
  das Rennen startet für beide neu.

### Hintergrund
- **Garage** (Code `6`): Das Freischalten der Autos braucht viel weniger Systemaufrufe.
- **Hilfsprogramme neben dem Spiel:**
  - Sie prüfen nach der Garagen-Freischaltung seltener.
  - Sie brechen nicht mehr ab, wenn das Schreiben ihrer Statusdatei einmal scheitert.
  - Der QTE-Spiegel behält seine Zielliste und übersteht einen Schreibfehler.

### Unverändert aus v0.7.17-TEST
Alles aus v0.7.17-TEST bleibt; die Liste steht in PATCH-NOTES-DE.md direkt unter diesem Eintrag.

## Bekannte Probleme
- **Scheinwerfer:** Der Gast sieht das Auto des Hosts weiter ohne Licht.
- **Kurze Standbilder im Vollbild:** Am 07.12. gab es kurze Hänger, nur im exklusiven Vollbild, nicht im Fenstermodus.
  Empfehlung: im Spiel den Fenstermodus wählen.
- **1.51, Intro-Anfang:** In den ersten Sekunden sieht nur der Host Jack, danach beide.
- **1.51, Ende des Intros:** Der Gast landet nach dem Herausfahren kurz in der Seitenstraße und wird dann auf seine Spur
  gesetzt.
- **1.51, Crash:** Statt zum Checkpoint geht es zurück an den Start des Events, für beide.
- **1.51, Bergkuppe:** Die Zwischensequenz kommt nur für den Spieler, der als Erster durchfährt.
- **1.51, Endszene:** Für den zweiten Spieler zeigt sie nicht unbedingt sein eigenes Auto.
- **Pausenmenü:** Im Koop pausiert das Spiel nicht, die KI fährt weiter.
- **Züge** werden auf jedem Client einzeln berechnet und stehen deshalb nicht überall gleich. Das ist so im Original.

## Korrekturen an älteren Notes
- **„Steht ein Spieler im Pausenmenü, kann TRY AGAIN kommen“** (v0.7.15 bis v0.7.17): falsch. Am 07.12. fuhr der Gast,
  als er „Try Again“ bekam. Ursache war die Reihenfolge der Meldungen, siehe Code `2`.
- **„Zwei getrennte PCs: nicht neu geprüft“** (v0.7.15 bis v0.7.17): Am 07.12. lief eine ganze Sitzung auf zwei PCs über
  Radmin, ohne Schwarzbild.

# v0.7.17-TEST: 1.51 ohne Schwarzbild und Absturz, Jack sichtbar, Quit/Select, Checkpoint-Musik, Setup mit LAN-Basis

**Beide Spieler brauchen genau diese Version.** Sonst meldet der Launcher „inkompatibel“.

**Teilweise live getestet.** Am 05. und 06.12. mit zwei lokalen Clients auf einem PC. Die Fixes für 1.51 liefen live, zum
Teil über Live-Schalter in der vorigen Testversion. Die fertigen Programmdateien dieser Version sind nur offline geprüft
(Paketprüfung, Emulation auf den echten Programmdateien). Zwei getrennte PCs sind nicht neu geprüft.

## Neu gegenüber v0.7.16-TEST

### 1.51 (erste Mission)
- **Kein Schwarzbild mehr nach einem Crash** (Server, ohne Buchstabe, live geprüft):
  - In 1.51 setzt das Spiel ein verunfalltes Auto selbst zum Checkpoint zurück. Der Server ließ das bisher nicht zu, der
    Betroffene blieb schwarz.
  - Jetzt startet ein Crash das Event für beide neu, wie ein Unfall in jedem anderen Rennen.
- **Kein Schwarzbild direkt nach dem Rennstart** (Client, ohne Buchstabe, live nachgestellt):
  - Am Ende des Intros setzten zwei Fixes dasselbe Auto nacheinander um, danach setzte das Spiel es zurück.
  - Der ältere Intro-Aufholer hält sich in 1.51 jetzt heraus. Andere Rennen bleiben unverändert.
- **Der Gast stürzt am Ende des Intros nicht mehr ab, der Host sieht keine Kamera über der Bucht mehr** (Client, ohne
  Buchstabe, live geprüft):
  - Die Szenenkameras folgen beim Host nicht mehr dem eigenen Auto (das ließ sie wegfliegen, mit Dauer-LOADING).
  - Beim Gast folgen sie wie im Original dem Host-Auto, damit er seine Szene richtig sieht. Eine schon abgebaute Kamera
    wird übersprungen, statt abzustürzen.
- **Das Host-Auto ist der Held** (Teil von Code `5`, Szenentausch unter `A`, live geprüft):
  - Der Host startet auf Platz #2, der Gast auf #1. Die Zwischensequenzen tauschen den Helden-Platz auf das Host-Auto.
  - Anders als in v0.7.16-TEST bekommt der Host dabei keine KI-Heldenfahrt mehr, 1.51 bleibt für beide steuerbar.
- **Rennstart wie im Solo** (Teil von `G`, live geprüft): Wer am Ende des Intros nicht an der Ausfahrt ist, wird auf seine
  Spur in Fahrtrichtung gesetzt, mit Tempo statt im Stand und nicht mehr schief.

### Alle Rennen
- **Jack ist in den Zwischensequenzen sichtbar** (Code `Y`, live geprüft in zwei Rennen-Intros):
  - Bisher war die eigene Figur im LAN ab dem Einsteigen in jeder Szene unsichtbar, weil das Spiel sie nur im Solo
    einblendet.
  - Während einer Szene sind auch die Fahrer der anderen Spieler sichtbar.
- **„Quit to Menu“ und Select** (ohne Buchstabe; Select live geprüft, Quit noch nicht):
  - „Quit to Menu“ im Pausenmenü bringt im LAN alle ins Hauptmenü, statt im Softlock zu hängen.
  - Select setzt nur das eigene Auto zurück auf die Straße, statt die Mission für alle neu zu laden. Die gemeinsame
    Rettung bleibt Pause → Retry.
- **Zeitrennen: Die Checkpoint-Musik springt nicht mehr zurück** (Client, ohne Buchstabe, noch nicht live getestet):
  - Bisher wechselte die Musik beim ersten Spieler am Checkpoint in den nächsten Abschnitt. Fuhr der zweite Spieler durch
    denselben Checkpoint, begann der Abschnitt bei allen von vorn.
  - Jetzt löst nur der Erste den Wechsel aus, die anderen verwerfen ihn. Am letzten Checkpoint entfällt die doppelte
    Wiederholung, die es im Solo gibt. Solo bleibt unverändert.

### 13.41 (Tunnel, noch nicht live getestet)
- **Gemeinsamer Sieg** (Code `L`): Kommt der erste Mensch vor dem Gegner an, gewinnen alle gemeinsam.
- **Kein Nachholen am Ende von „One Last Shot“** (Teil von Code `7`): Die Zug-Szene teleportiert niemanden mehr.

### Setup und Launcher
- **Das Setup bringt die LAN-Basis selbst mit:**
  - ASI-Loader (ThirteenAG) und LANOnlineHelper (Hypercycle) liegen mit ihren MIT-Lizenztexten im Paket.
  - Der Server wird aus dem LAN-Client abgeleitet, der Client aus einer vorhandenen Koop- oder LAN-Installation.
  - Das bisherige LAN-Archiv wird nur noch als Rückfall geladen, für Neulinge ohne LAN-EXE.
  - Mit einer frischen Installation ist das noch nicht getestet.
- **Launcher, Seite „Fixes (Test)“:** Jeder Schalter erklärt per Tooltip, was er im Spiel ändert (DE/EN).
- **Garage:** Lackvarianten erscheinen als Farbfelder aus den Spieldaten.
- Die Vorauswahl bleibt `QEHO680F`.

### Unverändert aus v0.7.16-TEST
Alles aus v0.7.16-TEST bleibt; die Liste steht in PATCH-NOTES-DE.md direkt unter diesem Eintrag.

## Bekannte Probleme
- **1.51, Ende des Intros:** Der Gast landet nach dem Herausfahren kurz in der Seitenstraße und wird dann auf seine Spur
  gesetzt. Beim Host ist der Übergang flüssig.
- **1.51, Intro-Anfang:** In den ersten Sekunden sieht nur der Host Jack, danach beide.
- **1.51, Crash:** Statt zum Checkpoint geht es zurück an den Start des Events, für beide.
- **1.51, Bergkuppe:** Die Zwischensequenz kommt nur für den Spieler, der als Erster durchfährt. Beim anderen läuft die
  Musik von davor weiter.
- **1.51, End-Sprung:** Wer ohne Lenken in den Sprung fährt, sieht oft nur den Boden. Stark links lenken hilft. Die
  Endszene zeigt nicht immer das Auto des Menschen.
- **13.41:** Steht ein Spieler im Pausenmenü, kann das Nachholen ausbleiben.
- **Pausenmenü:** Im Koop pausiert das Spiel nicht, die KI fährt weiter.
- **Zwei getrennte PCs:** Das Schwarzbild aus v0.7.10 ist nicht neu geprüft.
- **Züge** werden auf jedem Client einzeln berechnet und stehen deshalb nicht überall gleich. Das ist so im Original.

# v0.7.16-TEST: Absturz-Schutz für den Server, Held 1.51, Nachholen 13.41, neuer Launcher

**Beide Spieler brauchen genau diese Version.** Sonst meldet der Launcher „inkompatibel“.

**Noch nicht live getestet.** Diese Version ist v0.7.15-TEST plus drei Fixes und ein neues Aussehen für Launcher und Garage. Die Fixes sind offline geprüft (Paketprüfung,
Emulation auf den echten Programmdateien), aber noch in keinem Spiel gelaufen. Zwei getrennte PCs sind nicht neu geprüft.

## Neu gegenüber v0.7.15-TEST

### Server
- **Absturz-Schutz nach einem Level-Wechsel** (Code `D`, in der Vorauswahl an, noch nicht live getestet):
  - Nach jedem Level-Wechsel wartet der Server, bis jeder Spieler „bereit“ meldet. Das betrifft die Rückkehr ins Menü,
    „Continue The Run“ und den Abspann.
  - Kam diese Meldung 60 s lang nicht, wollte der Server die Nachzügler über den EA-Onlinedienst entfernen und stürzte im
    LAN ab. Jetzt wartet er einfach weiter.
  - Meldet ein Spieler nie „bereit“, bleibt das Spiel an dieser Stelle stehen, statt dass der Server abstürzt. Dann die
    Sitzung beenden und neu starten.
- **1.51: Das Host-Auto ist der Held der Zwischensequenzen** (Teil von Code `5`, in der Vorauswahl an, noch nicht live
  getestet):
  - Der Host startet wie im Solo auf dem Platz des Helden (#7), der Gast auf #1.
  - Intro, Bergkuppe und End-Sprung zeigen dadurch auf beiden Bildschirmen das Host-Auto statt eines KI-Autos.
  - Der Host wird an seinem Spitznamen erkannt. Passt der nicht, wird der erste Spieler der Liste zum Helden.
  - Gehört zu `G` (1.51-Rennstart). Schaltet der Host `G` aus, schaltet sein Start `5` automatisch mit ab; der Gast bekommt nur eine Warnung.
  - Mit `5` aus startet 1.51 genau wie in v0.7.15-TEST.

### Client
- **13.41 Tunnel: genaueres Nachholen** (Code `7`, wie bisher in der Vorauswahl an, noch nicht live getestet):
  - Die Landung des eigenen Nachhol-Teleports kommt über den Server einige Frames später an. Bisher hielt `7` sie für
    einen unerklärten Sprung, und die Prüfung danach kam erst nach 10 s statt nach 1,5 s. Jetzt gilt die Landung als
    erwartet.
  - Neu ist eine Wache: Landet das eigene Auto nach dem Nachholen wieder an der alten Stelle, wird es einmal nachgesetzt.
    Es geht dabei nur vorwärts, und es gibt höchstens zwei Teleports pro Durchlauf.

### Launcher
- **Neues Aussehen:**
  - Seitenleiste mit „Spielen“, „Garage“, „Einstellungen“, „Fixes (Test)“ und „Hilfe und Reparatur“.
  - Oben stehen die Version und ob der Spielordner gefunden wurde.
  - Unten stehen der Update-Stand, die abgeschalteten Test-Fixes und der Startknopf, immer an derselben Stelle.
  - Titelleiste und Auswahlfelder sind dunkel. Esc schließt, Enter startet.
- Das eigene Hintergrundbild („Bild…“) ist jetzt das Kopfbild der Seite „Spielen“.
- Die Seite „Garage“ hat einen Knopf „Garage öffnen“. Die Seite „Fixes (Test)“ erklärt ihre beiden Statuszeilen.
- Die Vorauswahl bleibt `QEHO680F`. Neu ist `D`, es ist an.
- Eine früher im Launcher gespeicherte Auswahl bekommt `D` eingeschaltet dazu.

### Garage
- **Autoliste:** nach Tier 1–6 und „Spaß (experimentell)“ gruppiert, Favoriten mit Stern.
- **Auto-Ansicht:** Tier-Chip neben dem Namen, Pakete als Umschalter.
- **Fahrzeugsets:** eigene Zeile mit Symbolknöpfen. Titelleiste und Auswahlfelder sind dunkel.
- Name korrigiert: „Hennessey Venom GT“ (vorher „Heynessey“). Favoriten und gespeicherte Sets bleiben erhalten.

### Unverändert aus v0.7.15-TEST
Alles aus v0.7.15-TEST bleibt; die Liste steht in PATCH-NOTES-DE.md direkt unter diesem Eintrag. Experimentell und in
der Vorauswahl aus bleiben `6`, `8`, `0` und `F` (noch nicht live getestet) sowie Q, E, H und O (ältere Versuche).

## Bekannte Probleme
- **1.51 mit dem neuen Startplatz:** Fährt der Gast als Erster in die Übernahme vor dem Sprung, kann seine KI dort
  langsam werden, bis sie umgeleitet wird. Das ist eine Vermutung aus der Code-Prüfung, gesehen wurde es noch nicht. Falls
  es passiert, `5` ausschalten.
- **13.41:**
  - Die Szene „One Last Shot“ kurz vor dem Tunnel nimmt nur das Auto des Auslösers mit an die Tunneleinfahrt. Der andere
    bleibt, wo er war, bis ihn das Nachholen in den Tunnel holt.
  - Steht ein Spieler im Pausenmenü, kann das Nachholen ausbleiben.
- **Zwischensequenz nach dem letzten Rennen:** Jack ist unsichtbar, die Tiefenschärfe liegt falsch.
- **Pausenmenü:** Im Koop pausiert das Spiel nicht, die KI fährt weiter. Steht ein Spieler im Pausenmenü, kann ein
  Checkpoint-Rennen mit „Try Again“ enden.
- **Zwei getrennte PCs:** Das Schwarzbild aus v0.7.10 ist nicht neu geprüft.
- **Züge** werden auf jedem Client einzeln berechnet und stehen deshalb nicht überall gleich. Das ist so im Original.

# v0.7.15-TEST: Story-Koop 1.51 bis zum Ende, Team-Ziel, Autowahl, Tunnel 13.41

**Beide Spieler brauchen genau diese Version.** Sonst meldet der Launcher „inkompatibel“.

Getestet am 02.12.2026 mit zwei lokalen Clients auf einem PC: 1.51 komplett, 1.2, Checkpoint-Rennen, Vegas-QTE mit
Autowahl, 13.41 bis zum Ende. Zwei getrennte PCs sind mit dieser Version nicht neu geprüft.

## Neu gegenüber v0.7.10-TEST

### Story
- **1.51:**
  - Der Rennstart läuft wie im Solo: Ausfahrt aus der Garage, dann die Bergkuppe.
  - Bergkuppen-Szene, KI-Übernahme und Sprung-Kamera gelten nur für den Spieler, der sie auslöst. Der andere fährt
    normal weiter.
  - Die Brücke stürzt nicht mehr ab.
  - Ein Unfall startet das Rennen für beide neu.
- **Checkpoint-Rennen** (2.1, 2.3B, 4.1, 6.22, 9.22, 12.32): Der Erste im Ziel beendet das Rennen für alle. Jeder sieht im
  HUD seine eigene Zeit. Live getestet in 2.1.
- **Team-Ziel 1.2 und 11.4:** Der Erste im Ziel beendet das Rennen für alle; der Zweite bleibt nicht hängen. Live gesehen:
  1.2 mit beiden im Ziel; das erzwungene Ende ist noch nicht live geprüft.
- **Nach dem Ziel** halten alle an, statt weiterzurollen. Der Ghost blinkt nicht mehr.
- **13.41 (U-Bahn-Tunnel):**
  - Keine KI-Übernahme mehr im Tunnel.
  - Wer zurückliegt, wird zum Führenden nachgeholt, auch nach einem Retry. Höchstens einmal pro Durchlauf, nie rückwärts.
- **13.4x:** Im Intro fahren beide mit.
- **QTEs:**
  - 10.4 → 10.5 geht ohne Select weiter.
  - Das Vegas-QTE kommt beim Partner richtig an.

### Autos
- **Autowahl** (1.3, 3.53, 11.C, 12.C):
  - Jeder wählt und fährt sein eigenes Auto.
  - Es geht erst weiter, wenn alle bestätigt haben, spätestens 90 s nach der ersten Bestätigung. Die Frist selbst ist
    noch nicht live abgelaufen.
  - Die Garagenautos verschwinden erst nach der letzten Bestätigung.
- **Garage-Fenster:** Das gewählte Auto bleibt nach Retry und Checkpoint erhalten.

### Launcher und Installation
- **„Experimentelle Fixes …“** (links oben im Launcher): Jeder neue Fix hat einen Haken und lässt sich einzeln abschalten,
  falls er stört. Die Vorauswahl ist die getestete Einstellung.
- **Virenschutz:**
  - Keine verdeckt gestarteten PowerShell-Fenster und keine `.vbs`-Starter mehr.
  - „ExecutionPolicy Bypass“ gibt es nur noch an einer zentralen Stelle; die Setup.exe kommt ohne aus.
  - Die Hilfsskripte öffnen das Spiel nur noch mit den Rechten, die sie brauchen.
  - Das soll Fehlalarme seltener machen. Gemessen ist es nicht.

### Experimentell, in der Vorauswahl aus
Zum Ausprobieren über den Haken im Launcher:
- `6`: Garagenautos im Spiel freischalten statt über ein Skript.
- `8`: QTE-Übertragung über eine eigene Speicherseite.
- `0`: In 3.52 wartet das Verkehrs-Ende auf alle.
- `F`: Garagenautos über den Server statt per Prozesszugriff.

Diese vier sind noch nicht live getestet. Ebenfalls aus sind in der Vorauswahl Q, E, H und O (ältere Versuche).

## Bekannte Probleme
- **1.51-Zwischensequenzen:** In Intro und Ende ist der Held ein KI-Auto statt eines Spielerautos. Fix ist in Arbeit.
- **13.41:**
  - Die Szene „One Last Shot“ kurz vor dem Tunnel nimmt nur das Auto des Auslösers mit an die Tunneleinfahrt. Der andere
    bleibt, wo er war, bis ihn das Nachholen einige Sekunden später in den Tunnel holt.
  - Steht ein Spieler im Pausenmenü, kann das Nachholen ausbleiben. Ein falscher Teleport kam im Test nicht vor.
- **Zwischensequenz nach dem letzten Rennen:** Jack ist unsichtbar, die Tiefenschärfe liegt falsch.
- **Server-Absturz nach 60 s Warten:** Melden nach einem Level-Wechsel nicht alle Spieler binnen 60 s „bereit“, stürzt der
  Server ab. Gesehen nach der Rückkehr ins Menü mit Start eines Events über das Debug-Menü und während der Credits am
  Spielende. Zwischen normalen Events trat es nicht auf. Fix ist in Arbeit.
- **Pausenmenü:** Im Koop pausiert das Spiel nicht, die KI fährt weiter. Steht ein Spieler im Pausenmenü, kann ein
  Checkpoint-Rennen mit „Try Again“ enden.
- **Zwei getrennte PCs:** Das Schwarzbild aus v0.7.10 ist nicht neu geprüft.
- **Züge** werden auf jedem Client einzeln berechnet und stehen deshalb nicht überall gleich. Das ist so im Original.

# Release-Kandidat 0.7.14

Live mit zwei lokalen Clients getestet (16.–18.11.): 10.4-QTE → 10.5 ohne Select, Intro-Mitfahrt in 13.4x und 13.41,
kein KI-Fahrverhalten nach KI-Phasen, 1.51-Brücke ohne Absturz, Halt nach dem Ziel, Ghost ohne Blinken.
Noch nicht mit zwei echten PCs.

## Neu in 0.7.14
- **Nach dem Ziel anhalten (live bestätigt):** Wer zuerst durchs Ziel fährt, bremst und bleibt stehen, bis das Rennen
  endet. Bisher fuhr die KI mit Renntempo weiter bis ans Kartenende und konnte verunfallen. Gilt für Sprint-, Checkpoint-
  und Battle-Rennen im Koop; Solo bleibt unverändert.
- **Kollisionsschutz ohne Blinken, 7 s (live bestätigt):** Nach einem Straßen-Reset, Teleport oder der Intro-Mitfahrt
  fährst du 7 s lang durch den anderen Spieler hindurch, ohne den nervigen Flash-Effekt und ohne Gas-Drosselung
  (bisher 3 s mit Blinken).

## Aus 0.7.13
- **Gemeinsam weiter nach Renn-Intros (live bestätigt):** Wer im Intro stehen bleibt, statt mit dem Szenen-Auto
  mitzufahren, wird am Ende hinter das Szenen-Auto gesetzt, mit dessen Tempo und 7 s Kollisionsschutz. Das gilt
  nur, wenn er mindestens 60 m dahinter steht. Wer vorne liegt, wird nie versetzt. Springt der Teleport zurück,
  folgt genau ein zweiter Versuch.
- **13.41 Zug-Tunnel wieder fahrbar (live bestätigt):** Eine ältere Koop-Regel („Steuerung kurz weg → KI fährt“) hat im
  U-Bahn-Tunnel die Steuerung an die KI gegeben, die dann in den Zug fuhr. Diese Regel ist entfernt.
- **Pause-KI in 1.51 (Ursache live gefunden, Fix noch nicht live geprüft):** Die 1.51-Startkorrektur hat die KI aus dem Pausemenü nach jeder
  Zwischen-Cutscene sofort wieder abgeschaltet. Sie lässt die KI jetzt in Ruhe, solange Pausemenü oder Cutscene sie steuern.
- **1.51 kein versehentlicher Team-Neustart mehr (Code-Review, noch nicht live geprüft):** Ein automatischer Straßen-Reset, zum Beispiel nach
  dem Abkommen von der Strecke, hat das ganze Rennen für alle neu gestartet. Jetzt setzt er nur dich zurück auf die Straße.
  Select startet in 1.51 weiterhin den gemeinsamen Neustart.
- **13.41 ohne Rivalen-Leine (noch nicht live geprüft):** Im letzten Rennen kommen „Rival is getting away“ und das Aus wegen zu großem Abstand
  zum Rivalen nicht mehr. Alle anderen Rivalenrennen bleiben unverändert.
- **Auto zurückgeben nach Cutscenes:** Schaltet eine Szene die KI für alle Spieler ein, schaltet sie aber nur beim
  Story-Spieler wieder aus (z. B. 10.5), bekam der Gast bisher sein Auto nicht zurück. Er stand still oder fuhr
  selbst weiter, bis Pause/Select. Jetzt gibt das Spiel dem eigenen Auto die Steuerung 6 Sekunden nach dem Ende
  aller Szenen auf genau dem Weg zurück, den das Spiel selbst benutzt.
- **Festgehaltene Bremse gelöst:** Ein Szenen-Stopp („Bremse fest, kein Gas“), der nie aufgehoben wird, wird nach
  1,5 Sekunden ohne Szene, ohne KI und mit Steuerung freigegeben.
- **QTE-Übertragung (Codex):** zwei Fehler behoben (falscher Adressvergleich, gelöschte manuelle Mitspieler-IP).
- Start-Lobby, erwartete Spielerzahl, Versionsprüfung, Host-Name an Gäste, lustige KI-Namen als Host-Option (aus 0.7.12/MEME2).
- 1.2-Zugszene: zwei Host-Fortschrittspunkte (Codex).
- **Host im LAN/VPN suchen (noch nicht live geprüft):** Neuer Knopf „Host suchen“ neben der Host-IP. Er findet einen laufenden Host im selben
  Netz und trägt dessen Adresse ein, aber nur bei gleichem Modpaket. Die Versionsprüfung läuft wie bisher. Der Host
  braucht dafür UDP 25215, Enable-HostFirewall.ps1 legt die Regel an.
- **Taste „Zum Partner“ (F6, noch nicht live geprüft):** Setzt dich 12 m hinter deinen Mitspieler, mit dessen Tempo
  und 7 s Kollisionsschutz. Geht nur, wenn du Steuerung hast und kein Pausemenü offen ist, höchstens alle 3 s. Andere
  Taste: links im Launcher wählbar (F1–F12 oder Aus), gilt ab dem nächsten Spielstart.
- **Partner-Anzeige (noch nicht live geprüft):** Der Knopf „Partner-Anzeige“ im Launcher (oder Partner-Fenster.cmd) öffnet ein kleines Fenster, das immer oben bleibt
  und dem Spiel nie den Fokus nimmt. Es zeigt Abstand und Richtung zu jedem Mitspieler (Pfeil, z. B. „85 m · vorne rechts“).
  Es liest nur und ändert nichts am Spiel. Sichtbar nur im Fenster- oder Rahmenlos-Modus.
- **1.2 Zug: Weiter nach der Zugszene (noch nicht live geprüft):** Wer den Bahnübergang zuerst schafft, startet nach
  der Zugszene für alle die nächste Cutscene. Bisher wartete das Spiel auf jeden Spieler und blieb hängen.
- **1.51 Brücke: kein Absturz mehr an der Polizeisperre (live mit Testhelfer bestätigt, als Paket noch nicht):** Die vom Server
  geschickten Sperren-Objekte bekommen den Brückenabschnitt als Besitzer.
- **1.51: Rennende mit Sprung zur Nachbarbrücke (noch nicht live geprüft):** Der Server wartete mit dem Rennende, bis
  jeder Spieler im Ziel ist. Das Ziel löst aber nur einmal aus, der zweite Spieler kam nie an und alle hingen fest.
  Jetzt beendet in 1.51 der erste Spieler im Ziel das Rennen für alle, danach kommen Outro und Sprung.
- **1.51: Unfall startet neu wie überall (noch nicht live geprüft):** Wer in 1.51 verunfallt, startet das Rennen jetzt
  für alle neu, wie in den anderen Story-Rennen. Bisher blieb der Verunfallte mit schwarzem Bild stehen, bis alle verunfallt waren.
- **Vorbereitung für 3–4 Spieler (Code-Review):** KI-Gegner gibt es jetzt auch bei 3–4 Menschen im Story-Rennen. Der
  automatische Neustart, wenn in 1.51 alle Spieler ausgeschieden sind, gilt für 2–4 Spieler. Mit 3–4 PCs noch nicht getestet.
- **Kleinigkeiten (Code-Review):** Die QTE-Übertragung läuft nach einem Neustart des Hosts wieder an. Ein Gast mit
  dem Namen des Hosts bekommt jetzt die richtige Meldung „Name bereits belegt“.
- **Lustige KI-Namen:** neu sind Insolvenz-Audi-Ibo, Yeetus-SmellyFeetus-Yasin und Burgy-Bergen.

## Bekannt offen
- Jack fehlt am Steuer in Renn-Intros. Die Ursache ist eingegrenzt: Die Szene blendet den Fahrer eines nicht lokalen Spielers aus. Der Fix wird getestet.
- Im Intro zeigt die Kamera beim nicht beteiligten Spieler dessen eigenes Auto.
- Zug-QTE braucht beim ersten Versuch teils ein Retry (Kamera unter der Strecke).
- 13.41: Im Zug-Tunnel 30-fps-Begrenzung im Koop.
- 1.51: Ob der zweite Spieler nach dem Rennende als „nicht angekommen“ zählt, ist noch nicht geprüft.
- Nur mit 2 Spielern getestet. Alle Spieler brauchen dasselbe Paket. Spielstände vorher sichern, nie zurückspielen.
