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
Schwarzbild bei zwei PCs (auch mit Yasin als Host) weiter ungeklärt. Neuinstallation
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
