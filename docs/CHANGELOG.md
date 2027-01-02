# v0.7.26-TEST – Rennstart nach dem Ladebildschirm

**Work in Progress.** Sichert euren Spielstand und schließt Spiel und Server. Aktualisiert die Mod auf jedem PC über **Nach Updates suchen** im Launcher oder entpackt `TheRun-Coop-v0.7.26-TEST-Setup.zip` und startet das Installationsprogramm. **Startet danach eine neue Sitzung.**

## Was sich ändert

Bei einem Start zu dritt in 0.7.25 blieb die Sitzung nach dem Ladebildschirm hängen. Alle drei Plätze auf dem Server waren belegt. Bei **3/3** blockierte der Server die Aufträge zum Bereitstellen der Fahrzeuge.

Bei drei oder vier Spielern starten Server und Spielclients jetzt wie zu zweit mit dem Standardlimit. Der Launcher setzt auf beiden Seiten kein zusätzliches Spielerlimit mehr. Der Host gibt der Lobby weiterhin die tatsächliche Spielerzahl vor. Zähle dich als Host mit und wähle **3** für drei Personen oder **4** für vier Personen.

## Teststand

Die Blockade bei 3/3 ist bestätigt. Ein Rennen zu dritt mit diesem Update und ein Test mit vier Spielern stehen noch aus.


# v0.7.26-TEST – Starting a race after the loading screen

**Work in Progress.** Back up your save and close the game and server. Update every PC through **Check for updates** in the launcher or extract `TheRun-Coop-v0.7.26-TEST-Setup.zip` and run the installer. **Then start a new session.**

## What changed

In a three-player session on 0.7.25, the game stalled after the loading screen. All three server slots were full. At **3/3**, the server blocked requests to spawn the cars.

For three or four players, the server and game clients now start with the same default limit as in a two-player session. The launcher no longer sets an extra player limit on either side. The host still sets the actual group size in the lobby. As host, count yourself and choose **3** for three people or **4** for four people.

## What we verified

We confirmed that the server blocked vehicle requests at 3/3. We still need to test a three-player race with this update and a session with four players.

---

# v0.7.25-TEST – Spielstart zu dritt oder zu viert

**Work in Progress.** Sichert euren Spielstand und schließt Spiel und Server. Alle müssen die Mod aktualisieren. Wählt im Launcher **Nach Updates suchen** oder entpackt auf jedem PC die Datei `TheRun-Coop-v0.7.25-TEST-Setup.zip` und startet das Installationsprogramm.

Zähle dich als Host bei der Spielerzahl mit. Wähle **3** für dich und zwei Gäste oder **4** für dich und drei Gäste. Warte mit dem Start, bis alle in der Lobby sind.

## Was sich ändert

In 0.7.24 erhielt beim Start nur der Server die Spielerzahl. Bei drei oder vier Spielern übergibt der Launcher die vom Host gewählte Zahl jetzt auch an jeden Spielclient, einschließlich des eigenen. Dafür setzt er automatisch `-Game.MaxPlayerCount 3` oder `-Game.MaxPlayerCount 4`. Der Start allein oder zu zweit bleibt unverändert.

## Was wir getestet haben

Wir haben mit 0.7.24 auf einem PC drei Spielclients und einen Server ohne Launcher gestartet. Mit den üblichen Einstellungen kam es bei beiden Versuchen zum Absturz. Mit `-Game.MaxPlayerCount 3` auf jedem Client waren bei beiden Versuchen alle drei Menüs zu sehen.

Der Test endete im Menü. Ob der Bildschirm über VPN weiterhin schwarz bleibt und ob vier Spieler gemeinsam starten und ein Rennen fahren können, ist noch offen.


# v0.7.25-TEST – Starting a session with three or four players

**Work in Progress.** Back up your save and close the game and server. Everyone needs to update. Choose **Check for updates** in the launcher or extract `TheRun-Coop-v0.7.25-TEST-Setup.zip` and run the installer on each PC.

As host, count yourself when you set the group size. Choose **3** for yourself and two guests or **4** for yourself and three guests. Wait for everyone to join before starting.

## What changed

In 0.7.24, only the server received the player count at launch. For groups of three or four, the launcher now also passes the host’s count to every game client, including the host’s own. It adds `-Game.MaxPlayerCount 3` or `-Game.MaxPlayerCount 4` automatically. Solo and two-player starts are unchanged.

## What we tested

We started three game clients and a server on one PC with 0.7.24, bypassing the launcher. Both attempts with the standard settings crashed. With `-Game.MaxPlayerCount 3` on each client, all three menus appeared in both attempts.

This test stopped at the menus. We still need to check whether the black screen persists over VPN and whether four players can start and race together.

---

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


# v0.7.24-TEST – Italian Pack support and cutscene recovery

**Work in Progress.** Back up your save and update the mod on every PC. You can still play together without the Italian Pack.

## Optional Italian Pack

- Open **Help and repair → Italian Pack**. **Download** opens [Community Patch v1.2.0 by D3M1EN and ShifterSc](https://github.com/D3M1EN/DLC-ITALIAN-PACK/releases/tag/v1.2.0). The co-op download contains no pack assets. Select your own ZIP or extracted folder and confirm **Install pack**. The launcher backs up affected game files. **Remove pack** requires a matching backup.
- Everyone must use the same setup. Either leave the pack off on every PC or install the complete v1.2.0 on every PC. A mixed or incomplete installation blocks co-op.
- Seven stock cars appear in the garage. They stay grey until a regular launcher lobby confirms the full group and the game’s player names match. Starting two clients directly skips this check and leaves the cars locked.
- The launcher and installer pause changes to the Film Experience audio mix while the pack is active. Earlier adjustments may still be audible.

## Driving and story scenes

- **2.2, Altamont Pass.** The mod leaves the extra driving AI off during the intro. Catch-up looks for space along the lead car’s recent path. A sudden jump by the lead car can now cancel a second automatic move.
- **1.51, San Francisco.** If the paused guest stays still near the start for two seconds and the game has yet to confirm AI control, the pause AI can take over.
- **2.2 and 10.4.** The game gets another chance to show Jack when his seat or rooftop scene becomes ready. The rooftop retry now also works on the guest side. The police R35 can still place him incorrectly.
- **10.5 → 10.6.** The train intro can recognize a briefly missing loading confirmation. The fallback can still take about ten seconds.
- **11.4.** Brief damage protection applies during specific helicopter shots while the game controls the car. Crashes and scripted failures are still possible.
- **F6** (default partner key) rejects unsafe targets, including a partner who just teleported. Release the key and press again once the other car is moving normally.

## Lights and launcher

- Headlights and police lights can recover on the local car outside the helicopter event when the lamp models load late. A missing network signal can still leave lights off. The new red and blue police flashes use our own shaders, inspired by [battlerudolf’s NFSTR Beacon Fix](https://github.com/battlerudolf/NFSTR-Beacon-Fix).
- Turn on **Developer mode** on **Fixes (test)** to access experimental settings. Your saved choices carry over.

## What we checked

The launcher recognized all 126 Italian Pack files locally. We tested the combined gameplay changes offline. We still need multiplayer driving tests with the seven cars. QTE timing, camera jumps, lighting differences and positions after pausing remain open issues. If the cars start far apart, try **Restart Event**. Use the garage and avoid gas stations.

---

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


# v0.7.23-TEST – Getting back on the road after cutscenes

**Work in Progress.** Back up your saves and install the same version on every PC. Include the host in the player count. Choose **2** for two people.

## Starts and control

- In **6.3, Independence Pass**, the mod leaves its extra driving AI off during the avalanche intro. Previously it could drive the guest over a kilometre ahead while the host was still watching the scene.
- In **10.5, Chicago**, the mod keeps the identified host in the original starting slot and places guests eight metres apart behind the host. Automatic catch-up checks for occupied spots and activates at least five seconds of protection against vehicle contact before moving the car. Walls and obstacles can still cause crashes.
- Each player can set **Catch-up when trailing** to 60 m (default), 90 m, 120 m or Off. A separate recovery option stays active for a car that got stuck during the scene.
- In **3.3 and 10.5**, timers for returning control keep running while the pause menu is open. Extra steering assistance only applies when the pause AI has taken over.

## QTEs, lights and opponents

- The mod captures short button taps for transmission even when the host holds the stick in a direction. When it detects a QTE restart, the guest discards the last stored input. QTE sync remains incomplete.
- During the rooftop intro, the mod tries to show Jack again if his model is still missing. It also checks early loading confirmations again on the way to the train QTE.
- Headlights and police lights can pick up existing requests when the lights load late. In seven duels, the name above an identified boss should match the standings.

## Launcher and garage

- The lobby shows the last launcher contact and response time. Choose **Save locally** to remember up to ten players on this PC. Guests check versions before applying changes to local settings.
- The garage distinguishes a requested car from a confirmed spawn. When confirmation is unavailable, the actual car stays unknown. Pick your car in the garage, apply your choice and leave the garages open. Avoid gas stations.
- The session overview shows available race times and session history. Optional diagnostics let you save a local bug report. Repairs and updates block simultaneous changes to the game folder and check backups more closely.

## Known issues

- In **2.2, Altamont Pass**, Jack can disappear on one screen and the guest can start far ahead after the intro. In a local test, **Restart Event** brought the cars back together.
- In **1.51**, a paused guest can stop before the first hill. In **10.5**, players may see different car positions after pausing. The screen can stay black for about ten seconds before the train QTE.
- In **11.4**, a crash during the helicopter scene can still cause a “Wasted” result. Cameras and lights can look different on each PC.

We tested selected missions with two game windows on one PC. The extra AI stayed off on both sides during the full 6.3 intro. We did not measure the gap at handoff in that run. Separate PCs, three or four live players and the full campaign still need testing.

---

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


# v0.7.22-TEST – Garage, lobby and cutscenes

**Use the same version on every PC.** Pick the exact number of players, including the host. For two people, select **2**.

## Start together

- The lobby now waits for the full group to stay connected for at least 12 seconds and checks for fresh confirmations. This gives the games time to start. If a window stays black, close the session and check the player count before reconnecting.
- Each player picks a car in their garage and clicks **Apply for the next race**. Leave the garages open. Only the host starts a stage or selects **Restart Event**. The garage can reconfirm a choice after a short loading gap. If a connection drops for too long, apply the choice again.
- Cutscene changes protect newer police and pause controls in 3.3 and 10.5, extend collision protection after certain back-to-back scenes in 2.2, 3.1 and 3.41, clear stale starting positions on retry and check handoff speed in 9.1 and 9.3.

## Setup and launcher

- Setup checks local LAN files first. The two MIT components are included. For missing files, select your LAN v1 archive or folder. MEGA requires an explicit opt-in. You still need your own supported game.
- German Windows display language selects German on first start. Other systems default to English. You can also select Russian, Spanish or Brazilian Portuguese. Saved preferences take priority.
- Hide the standings in the HUD, check version mismatches in the lobby and see interruptions in the optional session diagnostics. The Film Experience mix uses the in-game slider.

## Test coverage and limits

We confirmed a McLaren MP4-12C on the host and a Lamborghini Sesto Elemento on the guest in 3.3 with two local clients using the same game builds and garage logic. The public lobby countdown was tested offline. Separate PCs and three or four live players still need testing.
Guest cameras, missing characters, control after some scenes and QTEs can still cause problems. Each player must move their own stick in the train QTE. Avoid gas stations and change cars in the garage.

## Traffic for a co-op session

Everyone needs the same mod version. Before starting, the host can choose **Play → Traffic (test)**.

- **Unchanged** keeps your existing settings. Each launcher start defaults to this option.
- **Off** sets the normal traffic density to zero. Scripted vehicles may still appear.
- **Light**, **Heavy** and **Rush hour** use increasing density values. These presets set the vehicle limit to 20. The actual number depends on the route.

The choice applies only to the host session. Joining players and Solo get no new override.
The calculation was checked offline. Two-PC synchronization and individual missions still need testing.
Select **Unchanged** if you encounter problems.

---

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


# v0.7.21-TEST: tidy package, no more .cmd files

**Both players need exactly this version.** Otherwise the launcher reports "incompatible".

**Tested on 2026-12-14 on one PC:** the update from v0.7.20-TEST with its updater, then a start as host up to driving.
A session with two players has not been run with this version yet. The game part is unchanged: game and server patch
are the same as in v0.7.18-TEST. Only the layout of the package is new. Every function stays: launcher (host, join,
solo), garage, settings, fixes, statistics, firewall rule, repair, "Undo last installation", diagnostics and the
partner window.

## Downloads
- **TheRun-Coop-v0.7.21-TEST-Setup.exe** (recommended): installs the mod or updates it.
- **TheRun-Coop-v0.7.21-TEST-Setup.zip:** the same Setup.exe together with README-DE.md and README-EN.md, meant for
  nfsmods and Nexus. Extract it and run the Setup.exe.
- `TheRun-Coop-v0.7.21-TEST.zip`: only for "Check for updates" in the launcher. This file holds no EXE; to install by
  hand, take the Setup.exe.

## New since v0.7.20-TEST

### Tidy package
- The package only contains what is needed to play: 176 files instead of 451. Build and test files and internal notes
  are no longer included.
- The program parts live in folders: `app` (program parts), `docs` (guides), `licenses` (license texts) and
  `diagnostics` (diagnostics), plus `addons`, `patches` and `config` as before.
- **"The Run Co-op"**, **README-DE.md** and **README-EN.md** stay visible as before. The other guides are in the
  folder `docs`.

### No more .cmd files
- The package no longer contains a single .cmd file. This should also make false alarms from virus scanners less likely.
- **Stop co-op**, **Undo last installation** and **Diagnostics tools** are buttons in the launcher on the page
  "Help and repair". The first two have been there since v0.7.20-TEST and now work without .cmd.
- **Diagnostics tools** is new and opens a menu with five entries: Record diagnostics, Add marker, Export diagnostics,
  Capture crash and Export crash capture. The recordings need an installed Python as before; the test bundle can be
  exported without Python too.
- The launcher or the starter opens the garage, the partner window and the car choice directly.
- If you used to extract the ZIP and install by hand, you now run the Setup.exe from the Setup.zip.

### Update from v0.7.20-TEST and older
- Click "Check for updates" in the launcher or run the Setup.exe.
- The shortcut "The Run Co-op" (desktop, Start menu, package folder, game folder) points to the new starter afterwards.
  Your own shortcuts on the desktop or in the Start menu that point to old start files for the launcher, garage,
  partner window or car choice are switched over to the starter by the update as well.
- **Shortcuts to the former files for "Stop co-op", "Undo last installation" and the diagnostics no longer work.**
  Use the buttons in the launcher instead.
- Saves are backed up and never restored.

### Funny AI names
- Funny AI names now start switched off; the host turns them on in the launcher. If you already ticked or cleared
  the box, your setting stays.

### Unchanged from v0.7.20-TEST
All settings, fixes and known issues of v0.7.20-TEST and v0.7.18-TEST still apply; the list is in PATCH-NOTES-EN.md
(in the package in the folder `docs`) right below this entry.

## Checked
- The built package, automatically: content and checksums, every PowerShell script without syntax errors, the
  installer in check mode against an existing installation (without changing anything), the Setup.exe unpacks the
  whole package.
- The updaters of v0.7.15-TEST, v0.7.16-TEST, v0.7.17-TEST, v0.7.18-TEST and v0.7.20-TEST accept the new package.
- The offline tests of the project.
- **Tested on 2026-12-14 on one PC:** the updater of v0.7.20-TEST installed this version from a local package. Saves
  and game files stayed unchanged, the four shortcuts point to the new starter, the old package folder is removed, and
  the installer reports no difference in check mode. The launcher, the garage window and the diagnostics menu open.
  Start as host: lobby, server and driving work (one PC, host alone).
- **Not tested:** a session with two players on this version, a fresh installation through the new Setup.exe or
  Setup.zip, and "Undo last installation".

## Known limits
- **Old shortcuts for host or guest:** if you used your own shortcut to start directly as host or guest, you now land
  in the launcher and choose there.
- **Virus scanners:** `TheRunCoop-Starter.exe` is not signed. A virus scanner may report it or move it to quarantine;
  the Setup.exe restores the starter.
- **Taskbar:** a starter of an older version that is pinned to the taskbar no longer works after the update. Start
  "The Run Co-op" from the desktop shortcut and pin it again.
- **Hidden items:** if Explorer shows hidden items, the other files and folders appear faded.

---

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


# v0.7.20-TEST: new launcher settings, tidy package folder, start without a console window

**Both players need exactly this version.** Otherwise the launcher reports "incompatible".

**Not live-tested yet.** The game part is unchanged: game and server patch are the same as in v0.7.18-TEST. New are the
package folder, the starter and the launcher. They are checked offline (package check, full test suite, accepted by the
v0.7.18-TEST updater). There is no public v0.7.19-TEST; all of its changes are part of this version.

## New since v0.7.18-TEST

### New settings ("Settings" page, all off by default)
- **Driving assists off (own car only):** turns off the game's steering and lane assists for your own car. The AI drives
  as always. This comes from the bundled Definitive Edition.
- **Photo mode always available:** photo mode is always there in the pause menu. Saving photos in the game still needs
  an Autolog sign-in, according to the Definitive Edition.
- **Borderless window:** removes the game window's frame and title bar and fits it to the screen. Choose windowed mode in
  the game for this. It may also help against the short freezes in exclusive fullscreen (not live-tested yet).

### Joining ("Play" page)
- **Host favorites:** save the entered IP under a name, pick it from the list later or remove it. "Find host" suggests
  the name of the host it found.
- **Test connection:** asks the host's launcher and shows "Reachable (1/2)", "Other version …" or "Not reachable" with a
  short explanation. The host must have started the game already. The game port itself can only be checked after the
  start.

### Help page
- **Statistics:** how often and how long you played with whom, from this PC's session folders. Never uploaded.
- **New buttons** instead of the hidden files:
  - **Allow partner through firewall** (for the host): asks for the partner's VPN IP and opens the firewall after the
    Windows administrator prompt.
  - **Stop co-op:** emergency button, ends game and server of the running co-op session after a confirmation.
  - **Undo last installation:** brings back the files that were in the game folder before the last installation or
    update. After an update that is the previous mod version, **not** the original game. Saves stay, the game must be
    closed. Your personal Definitive Edition settings stay as they are.

### Package folder and start
- The package folder only shows **"The Run Co-op"**, **README-DE.md** and **README-EN.md**. All other files are hidden.
  Install and update through the Setup.exe or in the launcher ("Check for updates").
- The launcher starts through the small `TheRunCoop-Starter.exe`, without a PowerShell or terminal window. "The Run
  Co-op" is on the desktop (checkbox in the setup), in the Start menu, in the package folder and in the game folder.
- The launcher shows the logo from your own game EXE (header bar, "Play" page, window and taskbar). It is only read at
  start and never saved as a file.

### Sturdier
- If an older Definitive Edition INI misses single entries, the launcher adds them instead of not writing the graphics
  settings at all.

### Update from v0.7.18-TEST
- Click "Check for updates" in the launcher or run the Setup.exe.
- The existing desktop shortcut is switched to the new starter.

### Unchanged from v0.7.18-TEST
All fixes and known issues of v0.7.18-TEST still apply; the list is in PATCH-NOTES-EN.md right below this entry.

## Known limits
- **Virus scanners:** `TheRunCoop-Starter.exe` is new and not signed. A virus scanner may report it or move it to
  quarantine at first. Then the launcher does not start through "The Run Co-op"; the Setup.exe restores the starter.
- **Borderless window** only works when the game runs in windowed mode. In exclusive fullscreen nothing changes.
- **Statistics** count launcher sessions, not single races. Race results come later.
- **Hidden items:** if Explorer shows hidden items, the other files appear faded.
- **Older launchers:** if a v0.7.18-TEST launcher is still running after the update, it cannot install v0.7.20-TEST a
  second time. It stops before any change; just start again through "The Run Co-op".

---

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


# v0.7.18-TEST: in-race scenes for everybody, 2.5 intro, TRY AGAIN in checkpoint races, 1.51 final jump

**Both players need exactly this version.** Otherwise the launcher reports "incompatible".

**Not live-tested yet.** It builds on the live session of 7 Dec with v0.7.17-TEST on two PCs. The changes in this
version are checked offline only (package check, emulation on the real program files). Every new fix can be switched
off on its own on the launcher page "Fixes (Test)".

## New since v0.7.17-TEST

### Launcher preset
- **W and I are now off.** New preset `QEWHIO680F`.
  - During an in-race scene everybody sees the scene again and the AI drives every car, as in the original game.
  - Before, the AI takeover and the scene only happened for the player who triggered it. The others kept control and
    could drive into the scene car.
- **X stays on and now lets go** (code `X`):
  - In the 2.5 intro X moved the scripted path onto the host car and never let go. Afterwards the host car jumped and
    flipped for about 20 seconds.
  - Now X lets go with the intro's own release. The host starts 2.5 rolling out of the intro, the guest from the grid.
- **Saved choice:** on the first start the launcher applies the new preset once (W and I off). Your own changes stay:
  whoever had unticked X keeps X off; whoever ticks W or I again afterwards keeps that.

### New fixes (experimental, can be switched off)
- **TRY AGAIN in checkpoint races** (code `2`):
  - The verdict now uses your own finish time, even if it arrives up to 0.7 s after the "race over" event.
  - Nobody should get "Try Again" with time left any more. It hit host and guest alike.
- **Scenes during a race** (code `A`, e.g. 3.1, 11.4, 13.41):
  - For scenes without an AI handover in the original, the AI drives the other players' cars until the scene ends.
  - The old 6-second AI handback waits that long. The AI only takes cars that are still in the game.
- **13.41 tunnel** (part of code `7`): whoever opens the pause menu right after the start is no longer placed behind the
  wrong car at the tunnel entry.
- **1.51 final jump** (code `T`, rebuilt):
  - Whoever reaches the finish first does the final jump in their own car.
  - Before, the car was put in a wrong place for a moment and then the AI Camaro jumped.
  - The jump path now holds until the scene ends. It lets go after 30 seconds at most if the scene hangs.
- **B and U stay on** (1.51 hilltop and jump): without them the player further away loses control and the race restarts
  for both.

### Background
- **Garage** (code `6`): unlocking the cars needs far fewer system calls.
- **Helper programs next to the game:**
  - They check less often after the garage unlock.
  - They no longer stop when writing their status file fails once.
  - The QTE mirror keeps its target list and survives a write error.

### Unchanged from v0.7.17-TEST
Everything from v0.7.17-TEST stays; the list is in PATCH-NOTES-EN.md right below this entry.

## Known issues
- **Headlights:** the guest still sees the host's car without lights.
- **Short freezes in fullscreen:** on 7 Dec there were short freezes, only in exclusive fullscreen, not in windowed mode.
  Use the game's windowed mode.
- **1.51, start of the intro:** for the first seconds only the host sees Jack, then both do.
- **1.51, end of the intro:** after driving out, the guest briefly lands in the side street and is then put on their lane.
- **1.51, crash:** instead of the checkpoint you go back to the start of the event, both players.
- **1.51, hilltop:** the cutscene only plays for the player who passes first.
- **1.51, final scene:** for the second player it does not always show their own car.
- **Pause menu:** in co-op the game does not pause, the AI keeps driving.
- **Trains** are simulated on each client separately and are not in the same place everywhere. That is how the original
  works.

## Corrections to older notes
- **"A player in the pause menu can cause TRY AGAIN"** (v0.7.15 to v0.7.17): wrong. On 7 Dec the guest was driving when
  they got "Try Again". The cause was the order of the messages, see code `2`.
- **"Two separate PCs: not re-checked"** (v0.7.15 to v0.7.17): on 7 Dec a whole session ran on two PCs over Radmin,
  without a black screen.

---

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


# v0.7.17-TEST: 1.51 without black screens or crashes, Jack visible, Quit/Select, checkpoint music, setup with the LAN base

**Both players need exactly this version.** Otherwise the launcher reports "incompatible".

**Partly live-tested.** On 5 and 6 Dec with two local clients on one PC. The 1.51 fixes ran live, partly through live
switches in the previous test build. The finished executables of this version are checked offline only (package check,
emulation on the real executables). Two separate PCs are not checked again.

## New since v0.7.16-TEST

### 1.51 (first mission)
- **No black screen after a crash any more** (server, no letter, live-tested):
  - In 1.51 the game rewinds a crashed car to the checkpoint by itself. The server used to refuse that and the player
    stayed black.
  - Now a crash restarts the event for both players, like a crash in every other race.
- **No black screen right after the race start** (client, no letter, reproduced live):
  - At the end of the intro two fixes moved the same car one after the other, then the game rewound it.
  - The older intro catch-up now stays out of 1.51. Other races are unchanged.
- **The guest no longer crashes at the end of the intro, the host no longer sees a camera over the bay** (client, no
  letter, live-tested):
  - On the host, the cutscene cameras no longer follow the own car (that made them fly away, with endless LOADING).
  - On the guest they follow the host's car as in the original, so the guest sees the scene correctly. A camera that is
    already gone is skipped instead of crashing.
- **The host's car is the hero** (part of code `5`, scene swap under `A`, live-tested):
  - The host starts on slot #2, the guest on #1. The cutscenes swap the hero slot to the host's car.
  - Unlike v0.7.16-TEST the host no longer gets an AI hero drive; 1.51 stays drivable for both.
- **Race start like in single player** (part of `G`, live-tested): whoever is not at the garage exit at the end of the
  intro is put on their lane, facing the road, with speed instead of standing still, and no longer skewed.

### All races
- **Jack is visible in cutscenes** (code `Y`, live-tested in two race intros):
  - Until now the own figure was invisible in LAN in every scene after getting into the car, because the game shows it
    only in single player.
  - During a scene the other players' drivers are visible too.
- **"Quit to Menu" and Select** (no letter; Select live-tested, Quit not yet):
  - "Quit to Menu" in the pause menu takes everybody in LAN to the main menu instead of a softlock.
  - Select puts only your own car back on the road instead of reloading the mission for everybody. The shared rescue
    stays Pause → Retry.
- **Timed races: the checkpoint music no longer jumps back** (client, no letter, not live-tested yet):
  - Until now the music moved to the next section when the first player passed a checkpoint. When the second player
    passed the same checkpoint, the section restarted for everybody.
  - Now only the first player triggers the change, the others drop it. At the last checkpoint the double repeat that
    exists in single player is left out. Single player is unchanged.

### 13.41 (tunnel, not live-tested yet)
- **Shared win** (code `L`): if the first human arrives before the rival, everybody wins together.
- **No catch-up at the end of "One Last Shot"** (part of code `7`): the train scene no longer teleports anybody.

### Setup and launcher
- **The setup brings the LAN base itself:**
  - ASI Loader (ThirteenAG) and LANOnlineHelper (Hypercycle) are included with their MIT licence texts.
  - The server is derived from the LAN client, the client from an existing co-op or LAN installation.
  - The old LAN archive is only fetched as a fallback, for newcomers without a LAN executable.
  - Not tested with a fresh installation yet.
- **Launcher, page "Fixes (test)":** every switch explains in a tooltip what it changes in the game (DE/EN).
- **Garage:** paint variants show as colour swatches from the game data.
- The preselection stays `QEHO680F`.

### Unchanged from v0.7.16-TEST
Everything from v0.7.16-TEST stays; the list is in PATCH-NOTES-EN.md right below this entry.

## Known issues
- **1.51, end of the intro:** after driving out, the guest briefly ends up in the side street and is then put on their
  lane. On the host the transition is smooth.
- **1.51, start of the intro:** in the first seconds only the host sees Jack, then both.
- **1.51, crash:** instead of the checkpoint you go back to the start of the event, both players.
- **1.51, hilltop:** the cutscene plays only for the player who passes first. The other keeps the previous music.
- **1.51, final jump:** without steering into the jump you often see only the ground. Steering hard left helps. The end
  scene does not always show the human's car.
- **13.41:** if a player is in the pause menu, the catch-up can fail to happen.
- **Pause menu:** in co-op the game does not pause, the AI keeps driving.
- **Two separate PCs:** the black screen from v0.7.10 is not checked again.
- **Trains** are simulated on each client separately and are therefore not in the same place everywhere. That is how
  the original works.

---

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


# v0.7.16-TEST: server crash guard, hero 1.51, catch-up 13.41, new launcher

**Both players need exactly this version.** Otherwise the launcher reports "incompatible".

**Not live-tested yet.** This version is v0.7.15-TEST plus three fixes and a new look for the launcher and the garage. The fixes are checked offline (package check, emulation
on the real program files), but have not run in a game yet. Two separate PCs have not been re-tested.

## New since v0.7.15-TEST

### Server
- **Crash guard after a level change** (code `D`, on in the preset, not live-tested yet):
  - After every level change the server waits until every player reports "ready". This covers going back to the menu,
    "Continue The Run" and the end credits.
  - If that report did not come for 60 s, the server tried to remove the stragglers through EA's online service and
    crashed in LAN. Now it simply keeps waiting.
  - If a player never reports "ready", the game stops at that point instead of the server crashing. Then end the session
    and start again.
- **1.51: the host's car is the hero of the cutscenes** (part of code `5`, on in the preset, not live-tested yet):
  - The host starts on the hero's slot (#7) like in single player, the guest on #1.
  - So the intro, the hilltop and the final jump show the host's car on both screens instead of an AI car.
  - The host is recognised by his nickname. If it does not match, the first player of the list becomes the hero.
  - Belongs to `G` (1.51 race start). If the host switches `G` off, their start switches `5` off as well; the guest only gets a warning.
  - With `5` off, 1.51 starts exactly as in v0.7.15-TEST.

### Client
- **13.41 tunnel: more exact catch-up** (code `7`, on in the preset as before, not live-tested yet):
  - The landing of your own catch-up teleport arrives through the server a few frames later. Until now `7` took it for an
    unexplained jump, and the check after it came only after 10 s instead of 1.5 s. Now the landing counts as expected.
  - New is a watch: if your own car lands at its old place again after the catch-up, it is moved up once more. It only
    goes forward, and there are at most two teleports per run.

### Launcher
- **New look:**
  - Side bar with "Play", "Garage", "Settings", "Fixes (test)" and "Help and repair".
  - At the top: the version and whether the game folder was found.
  - At the bottom: the update status, the test fixes that are off, and the start button, always in the same place.
  - Dark title bar and drop-down lists. Esc closes, Enter starts.
- Your own background picture ("Image…") is now the header picture of the "Play" page.
- The "Garage" page has an "Open garage" button. The "Fixes (test)" page explains its two status lines.
- The preset stays `QEHO680F`. `D` is new and on.
- A selection saved in the launcher before gets `D` switched on in addition.

### Garage
- **Car list:** grouped by tier 1–6 and "Fun (experimental)", favourites with a star.
- **Car view:** tier chip next to the name, packs as a toggle.
- **Vehicle presets:** their own row with symbol buttons. Dark title bar and drop-down lists.
- Name fixed: "Hennessey Venom GT" (was "Heynessey"). Favourites and saved presets are kept.

### Unchanged from v0.7.15-TEST
Everything from v0.7.15-TEST stays; the list is in PATCH-NOTES-EN.md right below this entry. Experimental and off in the
preset stay `6`, `8`, `0` and `F` (not live-tested yet) as well as Q, E, H and O (older attempts).

## Known issues
- **1.51 with the new start slot:** if the guest is the first to reach the takeover before the jump, his AI can slow down
  there until it is redirected. This is an assumption from the code review, it has not been seen yet. If it
  happens, switch `5` off.
- **13.41:**
  - The "One Last Shot" scene just before the tunnel takes only the triggering player's car to the tunnel entrance. The
    other player stays where he was until the catch-up brings him into the tunnel.
  - If a player is in the pause menu, the catch-up can fail to happen.
- **Cutscene after the last race:** Jack is invisible and the depth of field is wrong.
- **Pause menu:** in co-op the game does not pause and the AI keeps driving. If a player is in the pause menu, a
  checkpoint race can end with "Try Again".
- **Two separate PCs:** the black screen from v0.7.10 has not been re-tested.
- **Trains** are calculated on each client separately, so they are not in the same place for everyone. That is how the
  original game works.

---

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


# v0.7.15-TEST: story co-op 1.51 to the end, team finish, car select, tunnel 13.41

**Both players need exactly this version.** Otherwise the launcher reports "incompatible".

Tested on 2 Dec 2026 with two local clients on one PC: 1.51 complete, 1.2, checkpoint races, Vegas QTE with car select,
13.41 to the end. Two separate PCs have not been re-tested with this version.

## New since v0.7.10-TEST

### Story
- **1.51:**
  - The race starts like in single player: drive out of the garage, then the hilltop.
  - Hilltop scene, AI takeover and jump camera only apply to the player who triggers them. The other player keeps
    driving.
  - The bridge no longer crashes.
  - A crash restarts the race for both.
- **Checkpoint races** (2.1, 2.3B, 4.1, 6.22, 9.22, 12.32): the first player across the line ends the race for everybody.
  Everyone sees their own time in the HUD. Live-tested in 2.1.
- **Team finish 1.2 and 11.4:** the first player across the line ends the race for everybody; the second player no longer
  gets stuck. Seen live: 1.2 with both finishing; the forced end itself is not live-tested yet.
- **After the finish** everyone stops instead of rolling on. The ghost no longer blinks.
- **13.41 (subway tunnel):**
  - No more AI takeover in the tunnel.
  - Whoever is behind is brought up to the leader, also after a retry. At most once per run, never backwards.
- **13.4x:** Both players ride along in the intro.
- **QTEs:**
  - 10.4 → 10.5 continues without Select.
  - The Vegas QTE reaches the partner correctly.

### Cars
- **Car select** (1.3, 3.53, 11.C, 12.C):
  - Everyone picks and drives their own car.
  - The game continues once everybody has confirmed, at the latest 90 s after the first confirmation. The deadline itself
    has not yet run out in a live test.
  - The garage cars disappear only after the last confirmation.
- **Garage window:** the chosen car is kept after a retry and at checkpoints.

### Launcher and installation
- **"Experimental fixes …"** (top left in the launcher): every new fix has a tick box and can be switched off on its own
  if it gets in the way. The preset is the tested setting.
- **Antivirus:**
  - No more hidden PowerShell windows and no `.vbs` starters.
  - "ExecutionPolicy Bypass" remains in one central place only; the Setup.exe does without it.
  - The helper scripts open the game only with the rights they need.
  - This should make false alarms rarer. It has not been measured.

### Experimental, off in the preset
To try them, tick the box in the launcher:
- `6`: unlock the garage cars inside the game instead of by a script.
- `8`: QTE transfer through a memory page of the game's own.
- `0`: in 3.52 the traffic end waits for everybody.
- `F`: garage cars through the server instead of process access.

These four are not live-tested yet. Q, E, H and O are off in the preset as well (older attempts).

## Known issues
- **1.51 cutscenes:** in the intro and at the end the hero car is an AI car instead of a player car. A fix is in progress.
- **13.41:**
  - The "One Last Shot" scene just before the tunnel takes only the triggering player's car to the tunnel entrance. The
    other player stays where he was until the catch-up brings him into the tunnel a few seconds later.
  - If a player is in the pause menu, the catch-up can fail to happen. No wrong teleport happened in the test.
- **Cutscene after the last race:** Jack is invisible and the depth of field is wrong.
- **Server crash after waiting 60 s:** if not every player reports "ready" within 60 s after a level change, the server
  crashes. Seen after going back to the menu and starting an event from the debug menu, and during the credits at the end
  of the game. It did not happen between normal events. A fix is in progress.
- **Pause menu:** in co-op the game does not pause and the AI keeps driving. If a player is in the pause menu, a
  checkpoint race can end with "Try Again".
- **Two separate PCs:** the black screen from v0.7.10 has not been re-tested.
- **Trains** are calculated on each client separately, so they are not in the same place for everyone. That is how the
  original game works.

---

# v0.7.10-TEST — Guided setup / Geführte Installation

DE: OneDrive-Sicherung korrigiert: Cloud-Dateien werden kopiert und geprüft, echte Symlinks/Junctions weiterhin abgelehnt. Neues eigenständiges Setup-EXE mit DE/EN-Oberfläche. Spielordnerwahl,
automatischer Bezug der geprüften originalen LAN-Basis (ca.16MB), ZIP/7z-/Ordnerimport,
PowerShell7-Bereitstellung, Fortschritt und vollständige Fehlerdetails. Jede
Setup-Installation baut Client/Server und unsere Moddateien frisch aus der bekannten
LAN-Basis auf und schreibt sie erneut. Die technische LAN-Konfiguration wird neu
angelegt; ihre alte Fassung wird gesichert. Launcher-/Garageprofile, persönliche
Grafik-INI und Spielstände bleiben erhalten. Saves werden vorher frisch gesichert,
nachher auf Unverändertheit geprüft und niemals zurückgespielt.

Desktop-Verknüpfung und Launcher öffnen ohne dauerhaftes leeres Konsolenfenster.
Reparatur zeigt verständliche Ergebnisse statt JSON. Veraltete Startauto/ViewCars-
Anweisungen entfernt. Die bisherige Host-Enter-Abfrage bleibt bis zum Lobby-Umbau.

Native Gameplay-Patches unverändert aus0.7.8: QTE/Cutscene/Licht-Experimente behalten
ihre bisherigen Grenzen. Zwei lokale Clients zeigten im aktuellen Test das Menü;
Schwarzbild bei zwei PCs (auch mit dem Gast als Host) weiter ungeklärt. Neuinstallation
ist kein behaupteter Fix dafür. Kein neuer vollständiger Kampagnen-/Vier-PC-Nachweis.

EN: Fixed OneDrive backup: cloud placeholders are copied and checked, actual symbolic links/junctions remain rejected. New standalone bilingual Setup EXE: choose the game folder, download the verified
original LAN base (about16MB) or import it, prepare PowerShell7, see progress and
full error details. Every setup reconstructs and rewrites managed mod files from
the known original LAN base. The technical LAN configuration is regenerated and
its old copy backed up. Launcher/garage profiles, personal graphics INI and saves
are preserved. Current saves are backed up and checked, never restored.

Console-free launcher entry, desktop shortcut, readable repair results and retired
legacy starting-car instructions. Host Enter prompt remains until the lobby redesign.
Native patches unchanged from0.7.8. Remote black-screen issue remains unresolved;
fresh setup is not claimed to fix it. Existing experimental gameplay limits apply.

Download TheRun-Coop-v0.7.10-TEST-Setup.exe for the guided installer. The ZIP remains
available for portable/manual use. No complete game/server executables are included;
the original LAN base is fetched separately and checked against pinned SHA256.
