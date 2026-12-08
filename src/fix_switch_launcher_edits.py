"""Phase 5 (Claude 25.11.2026): launcher switches for the experimental fixes and a ready diagnostic export.

Applied at package build time to a BUILT package directory (like partner_key_launcher_edits / lan_search_edits), only
for 0.7.15-EXPERIMENT packages. Text anchors must occur exactly once; newline style and BOM are kept; already applied
-> no change (apply_dir returns False for every file).

New files (from package_tools, Coop-FixSwitch.ps1 gets its letter catalog regenerated from fix_switches.py):
  Coop-FixSwitch.ps1        pure functions (PowerShell 5.1 + 7): letters <-> states, saved setting, env composition
  Coop-FixSwitchDialog.ps1  launcher section 'Experimentelle Fixes' (visible only for '*-EXPERIMENT') + export button
  Coop-FixSwitchExport.ps1  diagnostic test bundle (version, hashes, THERUN_FIX_OFF, launcher logs, dumps on consent)
Edited packaged files:
  Connect-Coop.ps1     dot-sources the two files, adds the controls, saves FixOff/FixKnown in launcher.json, passes
                       -FixOff <letters|-> to Start-Coop.ps1, -ValidateForm reports FixSwitches
  Start-Coop.ps1       -FixOff; client process gets the client letters, the host's server the server letters (H V);
                       session.json FixSwitches + launcher.log in the session folder
  Start-Diagnostics.ps1  -Action Export also builds the test bundle (works without Python); -CrashDumps Ask|Include|Skip
  Start-SessionTools.ps1 / Coop-SessionTools.ps1  (review 25.11., finding 4) the host's peer reply carries FixServer
                       (server letters of the host's NFSTR_Server.exe); Start-Coop.ps1 of a guest switches W off when
                       the host server has I off or does not report it: W (takeover table) only works together with I
  DIAGNOSE.md          privacy text for the bundle
26.11.2026: server letters C (car select waits for every human) and L (team finish 1.2/11.4) get their texts here;
THERUN_FIX_OFF codes may also be digits 0-9 (fix_switches.CODES): Start-Coop.ps1 -FixOff, the saved setting, the strict
reading of a hand-set variable, the host's FixServer reply and the export accept and show them like letters.
26.11. early: server code '1' (checkpoint team finish, checkpoint_coop_finish) is the first digit in the catalog.
26.11. day: client codes '2' (.cooptmr own record) and '3' (Eliminator START after a retry), server codes '4' (deadline
90 s for C) and '5' (start slots humans 3/4). The text of '1' says 'digit one', and the strict reading of a hand-set
variable rejects number words such as 'eins' or 'one' (Coop-FixSwitch.ps1 $script:CoopFixSwitchWords).
27.11. (PAKET-EXPERIMENT-2026-11-18.md section 15): client codes '7' (13.41 tunnel catch-up per player, whole candidate
off) and '9' (comparison code: part 1 only, catch-up at the first exit as before). Both are read by the candidate's own
routine copy (fix_switches.EXPERIMENT_CLIENT_OWN_BITS) and listed as client codes. The C text names the garage cars
hold (no own code). Preselection unchanged: off only QEHO, 7 and 9 are on.
27.11. abends (PAKET-EXPERIMENT-2026-11-18.md section 16): client code '6' (garage unlock inside the client,
garage_unlock_native_adapter, own routine copy: fix_switches.EXPERIMENT_CLIENT_GARAGE_BITS). Start-Coop.ps1 starts the
hidden Start-Job with Unlock-Coop-Garage.ps1 only when the package does not carry the unlock (package-manifest.json
garage_unlock_native) or the game process gets 6 in THERUN_FIX_OFF (Coop-FixSwitch.ps1 Test-CoopFixSwitchGarageScript);
launcher.log names the mode per start. Preselection unchanged (QEHO), 6 is on.
27.11. abends, after the review (REVIEW-2026-11-27-ABEND.md G1/G2): 6 has no automatic fallback and only unlocks with a
loaded level (E60AF7), the garage in the menu before the first stage would stay locked. The preselection is now QEHO6:
6 off, the garage unlock runs through Unlock-Coop-Garage.ps1 as before. Testing 6: -FixOff QEHO (or tick 6).
27.11. spaet (PAKET-EXPERIMENT-2026-11-18.md section 17, review G1): automatic fallback for 6. Start-Coop.ps1 gives every game process
its own THERUN_COOP_GARAGE_SHM name (Set-CoopGarageShmStartInfo); with 6 on it starts Invoke-CoopGarageWatch in a runspace
of its own process (Start-CoopGarageWatch: no second process, no job, no window). The watch only reads the page the client
creates (MemoryMappedFile.OpenExisting) and starts Unlock-Coop-Garage.ps1 when the stub reports DISABLED, or 120 s after
the first level sign (page seen, or working set >= 600 MB without a page) nothing is unlocked (PASSES 0).
launcher.log: garage-watch ... / garage-unlock ... mode=native ok / mode=fallback reason=... . Preselection stays QEHO6.
29.11.2026 (QTE-SHM-VERDRAHTUNG-2026-11-29.md): client code '8' (qte_shm_adapter, own routine copy:
experiment_switches.QTE_SHM_BITS): the QTE mirror over a named page the game creates itself. New package file
qte_mirror_shm.ps1 (from the project root, MemoryMappedFile only). Start-Coop.ps1 gives a game process with 8 on its own
THERUN_COOP_SHM=Local\\TheRunCoop-<GUID> (Set-CoopQteShmStartInfo, session.json QteShm, launcher.log qte-mirror ... mode=shm /
mode=net); Start-SessionTools.ps1 dot-sources Coop-FixSwitch.ps1 and starts qte_mirror_shm.ps1 instead of
qte_mirror_net.ps1 when session.json carries QteShm; if that script ends early while the game runs (exit 3 no page, 4 foreign
page, else an error) it starts qte_mirror_net.ps1 once with the old arguments (launcher.log qte-mirror ... mode=fallback).
With 8 off the game gets no variable and the session tools start qte_mirror_net.ps1 exactly as before. The preselection is
QEHO68 (8 off): test 8 with -FixOff QEHO6 (or tick 8).
29.11.2026 (VERDRAHTUNG-2026-11-29.md): server code '0' (vegas352_traffic_hold_adapter, own routine copy:
experiment_switches.VEGAS_TRAFFIC_BITS, 3.52 traffic end waits for every human, 20 s timeout) is the last catalog entry,
a server code like the letters (only the host's server gets it). It is off in the preselection, which is now QEHO680
(test 0 with -FixOff QEHO68 or by ticking 0). The text of 6 names the new menu link (code 6 unlocks in the menu, too).
The garage watch of 6 (Coop-FixSwitch.ps1 Invoke-CoopGarageWatch, REVIEW-2026-11-27-SPAET.md B1) no longer counts 'page
seen' as the first level: a level sign is now a working set >= 600 MB or CHECKS > OFFLINE on the page (online gate passed).
With every code off THERUN_FIX_OFF has 31 codes in the saved setting / -FixOff argument (limit 31, see the tests).
29.11.2026 late (GARAGE-SERVER-VERDRAHTUNG-2026-11-29.md): server code 'F' (garage_server_shm_adapter, own routine copy:
experiment_switches.GARAGE_SERVER_BITS, garage car keys from a page instead of process writes (WPM)) is the 32nd code and the last
catalog entry; off in the preselection, which is now QEHO680F. The 31 characters hold per process (Get-CoopFixSwitchEnvironment
splits the choice into the client and the server part, Assert-CoopFixSwitchLength checks both); the saved setting, the -FixOff
argument (an extra Start-Coop.ps1 pair raises the ValidatePattern to {1,63}) and FixServer carry both halves and allow 63.
Start-Coop.ps1 (host, package-manifest.json garage_server_shm, F not in the server's THERUN_FIX_OFF): one new name
THERUN_COOP_SERVER_GARAGE_SHM=Local\\TheRunCoopServerGarage-<GUID> (Get-CoopServerGarageShmPlan, session.json GarageServerShm)
for the host's garage window (with THERUN_COOP_SESSION_DIRECTORY, only around Start-GarageWindow.ps1) and for the host's
server (only around Start-Process, an inherited name is removed otherwise); launcher.log garage-server ... mode=shm|fallback.
The window writes the wishes onto the page (Garage-ServerWrite.ps1) and falls back to process writes (WPM) on its own.
02.12.2026 (RELEASE-0.7.15-TEST-BAU.md): also applied to the public 0.7.15-TEST (build_handback_package SWITCHES). The
launcher section shows for '*-EXPERIMENT' or package-manifest.json fix_switches=true (Test-CoopFixSwitchPackage, NAME_ONLY).
02.12.2026 late (VERDRAHTUNG-2026-12-02.md): server code 'D' (gamemode_lan_kick_guard_adapter, own routine copy:
experiment_switches.LAN_KICK_BITS, crash guard of the native 60 s ready timeout after a level change) is the 33rd code and
the last catalog entry; it was reserved before (fix_switches.RESERVED is empty now). It is ON in the preselection, which
stays QEHO680F (DEFAULT_OFF unchanged): with D off the native server crash 1A4A5A3 stays, the guard only acts on that path.
A saved choice whose FixKnown does not know D gets D from the preselection (on). 'All off' has 33 codes; per process
it stays at most 31 (client 20 + P R S, server 13). The text of 5 names S1 (1.51 host on the solo slot #7, no own code).
No new launcher function, no new package file.
03.12.2026 (KOPPLUNG-G5-2026-12-03.md): G/5 coupling like W/I. S1 (under server code 5) needs G (client, 1.51 race start;
SZENEN-AUTO-151-S1-2026-12-02.md risk 4), and the server never sees the client switches. Coop-FixSwitch.ps1: G off in the
host's game -> 5 off in the host's server (Add-CoopFixSwitchServerCoupling, record/launcher.log coupled=5, a warning); a guest
with G off whose host server has 5 on only gets a warning (Add-CoopFixSwitchPeerG5Warning): it cannot change the running
host server, and no coupling ever switches a fix on. Coop-FixSwitchDialog.ps1: 5 shows 'aus (braucht G)' / 'off (needs G)'
on the host while G is unticked, the note under the rows explains the coupling (host) or the risk (guest). Catalog unchanged.
check_dir: a '*-EXPERIMENT' package built before (4a1c4a6f/09817675) may carry both files without the coupling (BEFORE_G5,
like NAME_ONLY); both files must agree (result key g5_coupling), a package without the suffix needs the new copies.
06.12.2026 (FIX-TOOLTIPS-2026-12-06.md): tooltip per row in the launcher language. The catalog entries carry HelpDe/HelpEn,
a plain one- or two-sentence explanation for players from fix_switch_help.py (one place for launcher and notes); the dialog
shows it, wrapped, above the full row text ('Details:'), also over the state column and over the disabled rows of a guest
(Windows sends no mouse events to disabled controls, the scroll area shows the tooltip there). check_dir: a '*-EXPERIMENT'
package built before (e.g. 4a1834a6/79b74f3e, 06.12. 14:33) may carry both files without the tooltips (BEFORE_HELP, like
BEFORE_G5); both files must agree (result key help_tooltips). A BEFORE_G5 copy predates the tooltips as well.
08.12.2026 night (LIVE-ERGEBNISSE-2026-12-07.md): the preselection is QEWHIO680F (W and I off as well, see DEFAULT_OFF; X was
off for an hour and is on again at the user's request, with the release follow).
Only the preset changes; a saved choice keeps its letters because its FixKnown already knows W and I (until FixPreset, below).
08.12.2026 (VORAUSWAHL-UEBERNAHME-2026-12-08.md): the new preset reaches saved choices, too. Connect-Coop.ps1 also saves FixPreset
(the canonical preset at saving time; an extra pair SAVE_KNOWN -> SAVE_PRESET on the line of the FixKnown pair). Coop-FixSwitch.ps1
Read-CoopFixSwitchSetting passes it to Resolve-CoopFixSwitchSetting (third parameter); a choice without FixPreset was saved before
08.12. under $script:CoopFixSwitchLegacyDefaultOff = 'QEHO680F'. A known letter whose preset state changed since then follows the
new preset only where the saved choice still equals the old preset there (W and I go off for an untouched QEHO680F); an own choice
stays. Return key Redefault (e.g. 'WI'). check_dir: a '*-EXPERIMENT' package built before may carry Coop-FixSwitch.ps1 without it
(BEFORE_PRESET, kind 'before_preset'; the older kinds predate it as well) together with the old save line; reader and writer must
agree (result key fix_preset), a package without the suffix needs the new copies. Coop-FixSwitchDialog.ps1 is unchanged.
Nothing here starts the game, the launcher or a server, and nothing writes outside the given package directory.
"""
import argparse
import json
import re
from pathlib import Path

import fix_switch_help
import fix_switches as fs

ROOT = Path(__file__).resolve().parent
TOOLS = ROOT / 'package_tools'
FILES = ('Coop-FixSwitch.ps1', 'Coop-FixSwitchDialog.ps1', 'Coop-FixSwitchExport.ps1',
         'qte_mirror_shm.ps1')                   # 29.11.: code 8, QTE mirror over the game's page (source: project root)
SOURCE_DIRS = {'qte_mirror_shm.ps1': ROOT}       # every other new file comes from package_tools
# Recommendation for a first 2-PC test (binding letter plan LAUF-2026-11-25-STAND.md: H, Q, E and O off;
# O = exit for everybody is a live-test-only candidate).
# 27.11. abends (REVIEW-2026-11-27-ABEND.md G1/G2): 6 is off in the preselection, the script stays the default garage unlock.
# 29.11.: 8 is off in the preselection, too: qte_mirror_net.ps1 stays the default QTE mirror until 8 is live-tested.
# 29.11. (VERDRAHTUNG-2026-11-29.md): server code 0 (3.52 traffic hold) is off as well until it is live-tested.
# 29.11. late (GARAGE-SERVER-VERDRAHTUNG-2026-11-29.md): server code F (garage over the page) is off until it is live-tested.
# 02.12. late (VERDRAHTUNG-2026-12-02.md): server code D (crash guard) stays ON, so DEFAULT_OFF is unchanged (preset QEHO680F);
# S1 follows 5 and is on as well.
# 08.12. night (LIVE-ERGEBNISSE-2026-12-07.md, ROADMAP-2026-12-08.md): W, X and I are off in the preselection, too.
# W + I keep AI takeover and input lock at the trigger only; the user decided on 07.12. that during an in-race scene
# everybody sees it and the AI drives every car (native behaviour). X redirected the 2.5 intro track onto the host car
# and never released it live (swallowed 0, releases 0): the host car jumped and flipped for ~20 s after the start.
# Preset now QEWXHIO680F (client part QEWX68, server part HIO0F). A saved choice keeps its letters (FixKnown has W X I).
# 08.12. ~00:03, user: "schalte x Standard mäßig ein": X is ON again, now with the release follow at EF1AFF
# (track_slots_release_adapter). Preset QEWHIO680F (client part QEW68, server part HIO0F).
DEFAULT_OFF = 'HQEOWI680F'
# Short descriptions (DE, EN). Letters that fix_switches.py does not know are ignored; a letter added there without an
# entry here falls back to experiment_switches.LETTERS (German text for both languages), so the build never fails.
DESCRIPTIONS = {
    # 05.12. (S1-NEU-2026-12-05.md): A also switches the 1.51 scene swap #7<->#2 (client half of S1-neu under 5)
    'A': ('F1 Startplatz-Alias: Szenen nehmen dein Auto statt Startplatz 7. Dazu 1.51: Intro und Ende zeigen den Menschen '
          'auf #2 (den Host) als Helden, der KI-Camaro spielt den geparkten Wagen (gehört zu 5). Neu: In Szenen mitten im Rennen '
          'fährt die KI die anderen Spieler',
          'F1 grid alias: scenes use your car instead of grid slot 7. Also 1.51: intro and ending show the human on #2 '
          '(the host) as the hero, the AI Camaro plays the parked car (belongs to 5). New: in cutscenes during a race the AI '
          'drives the other players'),
    'T': ('1.51 Sprung-Spur auf das eigene Auto', '1.51 jump track on your own car'),
    'U': ('1.51 KI-Übernahme und Sprung-Kamera nur am Auslöser', '1.51 AI takeover and jump camera only at the trigger'),
    'Q': ('Renn-Intro: jeder sieht seine eigene Figur (.qtelbus)', 'Race intro: everyone sees their own driver (.qtelbus)'),
    'J': ('Jack sitzt im Auto seines Spielers (J2)', "Jack rides in his own player's car (J2)"),
    'K': ('Gast überspringt die 1.51-Innenraum-Kameras (K1)', 'Guest skips the 1.51 in-car camera shots (K1)'),
    'E': ('Stage-Ende im LAN direkt ins nächste Kapitel', 'Stage end in LAN goes straight to the next chapter'),
    'G': ('1.51-Rennstart wie im Solo (Garagen-Ausfahrt, Bergkuppe)', '1.51 race start like solo (garage exit, hilltop)'),
    'H': ('Server: kein Gruppenversatz beim Renn-Outro (11.4)', 'Server: no group offset in the race outro (11.4)'),
    'V': ('Server: 3.52-Festnahme zählt einmal pro Lauf', 'Server: the 3.52 arrest counts once per run'),
    # 0.7.15 rebuild 25.11. (binding letter plan LAUF-2026-11-25-STAND.md)
    'B': ('1.51 Hügel-Tor: Bergkuppen-Szene nur für den Spieler an der Kuppe', '1.51 hilltop gate: hilltop scene only for the player at the hilltop'),
    'Z': ('Szenen-Lade-Halt: Szene wartet, bis der Abschnitt geladen ist (1.1, 3.3, 10.6, 13.41)', 'Scene-load hold: a scene waits until its section is loaded (1.1, 3.3, 10.6, 13.41)'),
    # 05.12. (JACK-SICHTBAR-2026-12-05.md): Y also keeps the figures visible in scenes that start from the car
    'Y': ('Jack-Figur: 3.52 neu anzeigen, sobald die eigene Figur da ist; Jack bleibt in Szenen aus dem Auto sichtbar '
          '(1.51- und 13.41-Intro, Schluss-Szene), auch der Fahrer des Mitspielers',
          "Jack figure: 3.52 show Jack again once your own figure exists; Jack stays visible in scenes that start from the car "
          "(1.51 and 13.41 intro, final scene), the teammate's driver too"),
    'M': ('13.41 Tunnel: versteckte Minikarte ohne 30-fps-Limit und ohne KI', '13.41 tunnel: hidden minimap without 30 fps cap and without AI'),
    'W': ('KI-Übernahme und Szene nur am Auslöser, 7 Missionen ohne 1.51 (gehört zu I)', 'AI takeover and scene only at the trigger, 7 missions without 1.51 (belongs to I)'),
    'X': ('Intro-Spuren 2.5, 6.1, 6.21 auf das Host-Auto', 'Intro tracks 2.5, 6.1, 6.21 on the host car'),
    'I': ('Server: Eingabesperre nur für den Spieler am Auslöser (gehört zu W)', 'Server: input lock only for the player at the trigger (belongs to W)'),
    'N': ('Server: kein Abschnitts-Sprung nach Retry in 11.4 und 13.4', 'Server: no section warp after a retry in 11.4 and 13.4'),
    'O': ('Server: Aussteigen für alle (3.53, 10.5, 10.6), nur Live-Test', 'Server: leave the car for everybody (3.53, 10.5, 10.6), live test only'),
    # 26.11. (AUTOWAHL-STAGE-ENDE-2026-11-26.md, TEAM-ZIEL-2026-11-26.md); D stays reserved (client checkpoint getter)
    # Review 26.11. Befund 4: C has no timeout yet and THERUN_FIX_OFF is read once per server process, so the text says
    # how to get out of a hanging garage. Recommendation unchanged (C on, DEFAULT_OFF stays HQEO).
    # 26.11. day: the deadline is code 4 (90 s); with 4 off C has no timeout as before, the escape text stays.
    # 27.11.: the garage cars hold has no own code, it follows C (AUTOWAHL-GARAGENAUTOS-2026-11-26.md section 3)
    'C': ('Server: Autowahl wartet auf alle Menschen (1.3, 3.53, 11.C, 12.C), Frist 90 s über Code 4 (mit 4 aus ohne Frist). '
          'Die Garagenautos verschwinden erst nach der letzten Bestätigung oder mit der Freigabe. '
          'Hängt die Garage: Sitzung beenden und mit C aus neu starten (C aus wirkt erst nach Server-Neustart)',
          'Server: car select waits for every human (1.3, 3.53, 11.C, 12.C), 90 s deadline via code 4 (with 4 off no timeout). '
          'The garage cars disappear only after the last confirmation or with the release. '
          'If the garage hangs: end the session and restart with C off (C off only takes effect after a server restart)'),
    'L': ('Server: Team-Ziel 1.2, 11.4 und 13.41, der erste Mensch im Ziel beendet das Rennen für alle (13.41: gemeinsamer Sieg)',
          'Server: team finish 1.2, 11.4 and 13.41, the first human at the finish ends the race for everybody (13.41: shared win)'),
    # 26.11. early (CHECKPOINT-KOOP-2026-11-26.md section 4): first digit code, server only
    '1': ('Server (Ziffer eins): Team-Ziel Checkpoint-Rennen (2.1, 2.3B, 4.1, 6.22, 9.22, 12.32): der erste Mensch im Ziel beendet für alle, '
          'Zeitkonto vom Mitspieler',
          'Server (digit one): team finish in checkpoint races (2.1, 2.3B, 4.1, 6.22, 9.22, 12.32): the first human at the finish ends it '
          'for everybody, time bank from the teammate'),
    # 26.11. day (PAKET-EXPERIMENT-2026-11-18.md section 13): every finished candidate in the package
    '2': ('Checkpoint-Timer zeigt deine eigene Zeit, nicht die von Spieler 0 (.cooptmr). Neu: TRY AGAIN wertet deine eigene '
          'Zeit, auch wenn sie spät ankommt',
          'Checkpoint timer shows your own time, not the one of player 0 (.cooptmr). New: TRY AGAIN judges your own time, '
          'even if it arrives late'),
    '3': ('Eliminator: der neue Gegner nach einem Retry kommt an (nur der doppelte START des laufenden Gegners wird verworfen)',
          'Eliminator: the new rival after a retry gets through (only a duplicate START of the running rival is dropped)'),
    '4': ('Server: Frist 90 s für die Autowahl (C): wer dann noch wählt, behält sein altes Auto; ohne C wirkungslos',
          'Server: 90 s deadline for the car select (C): whoever still chooses keeps the old car; no effect without C'),
    # 02.12. late: S1 (story_grid_151_hero_adapter) has no code of its own, it follows 5; it needs G on (1.51 race start)
    # 05.12. (S1-NEU-2026-12-05.md): S1-neu, the host starts on #2 (not on the hero slot #7: no scripted drive any more)
    '5': ('Server: Startplätze für Spieler 3 und 4 hinter dem Feld (33 von 39 Rennen), Spieler 1 und 2 wie bisher. '
          'Dazu 1.51: der Host startet auf #2, der Gast auf #1, die KI behält den Helden-Platz #7; '
          'die Szenen zeigen den Host als Helden über A (gehört zu G und A)',
          'Server: start slots for players 3 and 4 behind the field (33 of 39 races), players 1 and 2 as before. '
          'Also 1.51: the host starts on #2, the guest on #1, the AI keeps the hero slot #7; '
          'the scenes show the host as the hero via A (belongs to G and A)'),
    # 27.11. abends (section 16): code 6 (garage_unlock_native_adapter, own switch routine); off = the old script as fallback
    # 27.11. abends after the review (G1/G2): test function, off in the preselection; the text says why
    # 29.11. (GARAGE-MENU-2026-11-29.md): the menu link E6073A unlocks in the menu, too; automatic fallback since 27.11. spaet
    '6': ('Garagenautos (Ziffer sechs): das Spiel schaltet sie selbst frei, ohne das Hintergrund-Skript Unlock-Coop-Garage.ps1, '
          'seit 29.11. auch im Menü vor der ersten Stage. Testfunktion; schaltet das Spiel nicht frei, startet automatisch das Skript. '
          'Aus (Vorauswahl) = das Skript läuft wie bisher',
          'Garage cars (digit six): the game unlocks them itself, without the background script Unlock-Coop-Garage.ps1, '
          'since 29 Nov also in the menu before the first stage. Test function; if the game does not unlock them, the script starts automatically. '
          'Off (preset) = the script runs as before'),
    # 27.11. (section 15): code 7 and its comparison code 9 (tunnel1341_catchup_adapter, own switch routine)
    '7': ('13.41-Tunnel (Ziffer sieben): wer bei der ersten Einfahrt weit hinten ist, wird nach 4,5 s hinter den Führenden geholt, auch mit M. '
          'Neu: Pausieren kurz nach dem Start führt an der Einfahrt nicht mehr zu einem falschen Zurücksetzen',
          '13.41 tunnel (digit seven): whoever is far behind at the first entry is brought behind the leader after 4.5 s, also with M. '
          'New: pausing right after the start no longer causes a wrong teleport at the entry'),
    '9': ('13.41-Tunnel (Ziffer neun, Vergleich zu 7): Nachholen je Spieler; aus = nur der echte Minikarten-Zustand, Nachholen erst bei der ersten Ausfahrt',
          '13.41 tunnel (digit nine, comparison for 7): catch-up per player; off = only the real minimap state, catch-up at the first exit'),
    # 29.11. (QTE-SHM-VERDRAHTUNG-2026-11-29.md): code 8 (qte_shm_adapter, own switch routine); off = qte_mirror_net.ps1 as before
    '8': ('QTE-Spiegel (Ziffer acht): das Spiel legt eine eigene Speicherseite an, der Spiegel nutzt nur diese, ohne Zugriff auf den Spielprozess. '
          'Testfunktion; kommt die Seite nicht, startet automatisch der bisherige Spiegel qte_mirror_net.ps1. '
          'Aus (Vorauswahl) = qte_mirror_net.ps1 wie bisher',
          'QTE mirror (digit eight): the game creates a memory page of its own, the mirror uses only that page, without access to the game process. '
          'Test function; if the page does not appear, the previous mirror qte_mirror_net.ps1 starts automatically. '
          'Off (preset) = qte_mirror_net.ps1 as before'),
    # 29.11. (VERDRAHTUNG-2026-11-29.md): server code 0 (vegas352_traffic_hold_adapter, own switch routine); off = as before
    '0': ('Server (Ziffer null): 3.52 Vegas, Verkehrs-Ende: wer zuerst ankommt, wartet, bis alle Menschen da sind (höchstens 20 s). '
          'Testfunktion. Aus (Vorauswahl) = wie bisher, der Erste am Verkehrs-Ende beendet 3.52 für alle',
          'Server (digit zero): 3.52 Vegas, traffic end: whoever arrives first waits until every human is there (at most 20 s). '
          'Test function. Off (preset) = as before, the first one at the traffic end ends 3.52 for everybody'),
    # 29.11. late (GARAGE-SERVER-VERDRAHTUNG-2026-11-29.md): server code F (garage_server_shm_adapter, own switch routine)
    'F': ('Server (Buchstabe F): Garagenautos ohne Zugriff auf den Server-Prozess: das Garage-Fenster des Hosts legt eine '
          'Speicherseite an, der Server liest dort bei jedem Spawn das gewählte Auto. Testfunktion; öffnet der Server die Seite nicht, '
          'schreibt das Fenster automatisch wie bisher. Aus (Vorauswahl) = wie bisher, das Fenster schreibt in den Server-Prozess',
          'Server (letter F): garage cars without access to the server process: the host garage window creates a memory page, '
          'the server reads the chosen car there at every spawn. Test function; if the server does not open the page, the window '
          'writes as before automatically. Off (preset) = as before, the window writes into the server process'),
    # 02.12. late (VERDRAHTUNG-2026-12-02.md): server code D (gamemode_lan_kick_guard_adapter, own switch routine); ON in the preset
    'D': ('Server (Buchstabe D): Absturz-Schutz nach einem Level-Wechsel. Meldet sich 60 s lang nicht jeder bereit '
          '(z. B. Menü, lange Zwischensequenz, Abspann), wollte der Server Spieler über Blaze entfernen und stürzte im LAN ab. '
          'An (Vorauswahl) = der Server wartet weiter; aus = wie bisher, der Server stürzt dann ab',
          'Server (letter D): crash guard after a level change. If not everybody reports ready for 60 s (e.g. menu, long '
          'cutscene, credits), the server tried to remove players through Blaze and crashed in LAN. '
          'On (preset) = the server keeps waiting; off = as before, the server then crashes'),
}
BLOCK = re.compile(r'# BEGIN FIX CATALOG.*?# END FIX CATALOG', re.S)
PS_QUOTES = '‘’‚‛'          # PowerShell treats these as single quotes, too
# 02.12.2026 (RELEASE-0.7.15-TEST-BAU.md): Test-CoopFixSwitchPackage recognises a switch package by package-manifest.json
# fix_switches=true besides the version '*-EXPERIMENT' (public 0.7.15-TEST, same EXEs and launcher). Packages built before
# (e.g. outputs/experiment-0.7.15, installed 498961ae/0c394aa6) carry the name-only copy. In a '*-EXPERIMENT' package it
# behaves identically, so check_dir accepts exactly that older copy there; a package without the suffix needs the new one.
# (new text, text before 02.12.) - each new text exactly once in package_tools/Coop-FixSwitch.ps1.
NAME_ONLY = (
    ("Die Auswahl gilt nur fuer Pakete mit Version '*-EXPERIMENT' oder\n"
     "# mit package-manifest.json fix_switches=true (seit 02.12., Test-CoopFixSwitchPackage).\n",
     "Die Auswahl gilt nur fuer Pakete mit Version '*-EXPERIMENT'.\n"),
    ("# 02.12.2026 (RELEASE-0.7.15-TEST-BAU.md): Paketmerkmal statt Name. Schaltbar ist ein Paket mit Version '*-EXPERIMENT' (wie\n"
     "# bisher, aeltere Experimente tragen kein Feld) oder mit package-manifest.json fix_switches=true (JSON-Wahrheitswert), z. B.\n"
     "# die oeffentliche 0.7.15-TEST mit denselben EXEs. Ohne beides bleibt alles wie in 0.7.14 (Variable nur geerbt).\n"
     "function Test-CoopFixSwitchPackage(", "function Test-CoopFixSwitchPackage("),
    ("        if(([string]$manifest.version) -cmatch '-EXPERIMENT$'){return $true}\n"
     "        return (($manifest.fix_switches -is [bool]) -and $manifest.fix_switches)\n",
     "        return ([string]$manifest.version) -cmatch '-EXPERIMENT$'\n"),
)
# 03.12.2026 (KOPPLUNG-G5-2026-12-03.md): the G/5 coupling as the two files looked before it (packaged_file(before_g5=True)).
# Per file, in this order: (start, end, text before 03.12.) - the start text occurs exactly once; the span from it up to the
# first end text after it (end None = only the start text) is replaced by the old text.
BEFORE_G5 = {
    'Coop-FixSwitch.ps1': (
        ('# 03.12.2026 (KOPPLUNG-G5-2026-12-03.md): 5 gehoert zu G.', '\n# BEGIN FIX CATALOG', ''),
        ('nur die W/I- und die G/5-Kopplung greifen', None, 'nur die W/I-Kopplung greift'),
        ('(Add-CoopFixSwitchServerCoupling (Add-CoopFixSwitchCoupling $result $result.Server) -Raw))', None,
         '(Add-CoopFixSwitchCoupling $result $result.Server))'),
        ('(Add-CoopFixSwitchServerCoupling (Add-CoopFixSwitchCoupling $result $result.Server)))', None,
         '(Add-CoopFixSwitchCoupling $result $result.Server))'),
        ('# 03.12.2026 (KOPPLUNG-G5-2026-12-03.md): G/5-Kopplung.', '# Server-Buchstaben aus der Antwort des Hosts', ''),
        ('(Add-CoopFixSwitchPeerG5Warning (Add-CoopFixSwitchCoupling $FixEnvironment $server) $server)', None,
         '(Add-CoopFixSwitchCoupling $FixEnvironment $server)'),
    ),
    'Coop-FixSwitchDialog.ps1': (
        ("        FixSwitchNeedsG='off (needs G)'", "        DiagnosticsExport='Export diagnostics", ''),
        ("        FixSwitchNeedsG='aus (braucht G)'", "        DiagnosticsExport='Diagnose", ''),
        ('        # 03.12. (KOPPLUNG-G5-2026-12-03.md): 5 gehoert zu G', '        $label.Text=$text;', ''),
        ('-and !$needsI -and !$needsG)', None, '-and !$needsI)'),
        ('    if($null -eq $Dialog.NoteBase)', '    $off=Get-CoopFixSwitchDialogOff $Dialog', ''),
        ('# 03.12.2026 (KOPPLUNG-G5-2026-12-03.md): G abgewaehlt', '# "Alle neuen Fixes aus"', ''),
    ),
}


# 06.12.2026 (FIX-TOOLTIPS-2026-12-06.md): the dialog as built before the tooltips (packaged_file(before_help=True)), same span
# form as BEFORE_G5. Coop-FixSwitch.ps1 only loses the HelpDe/HelpEn fields of its catalog (catalog_block(help=False)).
TIP_DISABLED_LINE = ("    $rowsPanel.Tag=$built;$rowsPanel.Add_MouseMove({param($sender,$e)Update-CoopFixSwitchDisabledTip $sender.Tag $e.Location})"
                     ";$rowsPanel.Add_MouseLeave({param($sender,$e)Update-CoopFixSwitchDisabledTip $sender.Tag $null})"
                     "   # 06.12.: Tooltip auch ueber deaktivierten Haken\n")
BEFORE_HELP = {
    'Coop-FixSwitchDialog.ps1': (
        ('# 06.12.2026 (FIX-TOOLTIPS-2026-12-06.md): Tooltip je Zeile.', '# Zwei Zeilen fuer den Hauptdialog', ''),
        ('$tip.SetToolTip($box,(Get-CoopFixSwitchTooltip $entry))', None, '$tip.SetToolTip($box,$box.Text)'),
        (';$tip.SetToolTip($state,$tip.GetToolTip($box))', None, ''),
        (';Tip=$tip;TipLetter=$null}', None, '}'),
        (TIP_DISABLED_LINE, None, ''),
        (';Tips=@($probe.Boxes.Values|ForEach-Object{$probe.Tip.GetToolTip($_)})', None, ''),
    ),
}


# 08.12.2026 (VORAUSWAHL-UEBERNAHME-2026-12-08.md): Coop-FixSwitch.ps1 as built before FixPreset (packaged_file(before_preset=True)),
# same span form as BEFORE_G5; OLD_SETTING is the exact text of both setting functions before 08.12.
OLD_SETTING = """function Resolve-CoopFixSwitchSetting([AllowNull()]$Saved,[AllowNull()]$Known){
    $all=Get-CoopFixSwitchLetters;$default=ConvertTo-CoopFixOffLetters $script:CoopFixSwitchDefaultOff
    if($null -eq $Saved){return [ordered]@{Off=$default;Source='default';NewLetters=''}}
    if($Saved -isnot [string] -or $Saved -notmatch '^[A-Za-z0-9]{0,63}$'){return [ordered]@{Off=$default;Source='invalid';NewLetters=''}}
    $knownLetters=if($Known -is [string] -and $Known -match '^[A-Za-z0-9]{0,64}$'){ConvertTo-CoopFixOffLetters $Known}else{$all}
    $upper=$Saved.ToUpperInvariant();$off='';$new=''
    foreach($letter in $all.ToCharArray()){
        if($knownLetters.IndexOf($letter) -ge 0){if($upper.IndexOf($letter) -ge 0){$off+=$letter}}
        else{$new+=$letter;if($default.IndexOf($letter) -ge 0){$off+=$letter}}
    }
    return [ordered]@{Off=$off;Source='saved';NewLetters=$new}
}
function Read-CoopFixSwitchSetting([string]$Path){
    $saved=$null;$known=$null
    try{
        if($Path -and (Test-Path -LiteralPath $Path -PathType Leaf) -and (Get-Item -LiteralPath $Path).Length -le 1MB){
            $json=Get-Content -LiteralPath $Path -Raw -Encoding UTF8|ConvertFrom-Json
            if($json -and $json.PSObject.Properties.Name -contains 'FixOff'){$saved=$json.FixOff}
            if($json -and $json.PSObject.Properties.Name -contains 'FixKnown'){$known=$json.FixKnown}
        }
    }catch{return [ordered]@{Off=(ConvertTo-CoopFixOffLetters $script:CoopFixSwitchDefaultOff);Source='unreadable';NewLetters=''}}
    return Resolve-CoopFixSwitchSetting $saved $known
}
"""
BEFORE_PRESET = {
    'Coop-FixSwitch.ps1': (
        ('#   uebernehmen die neue Vorauswahl dort, wo sie noch der alten folgen (FixPreset, VORAUSWAHL-UEBERNAHME-2026-12-08.md).', None,
         '#   behalten ihre Buchstaben.'),
        ('# 08.12.2026 (VORAUSWAHL-UEBERNAHME-2026-12-08.md): $Preset = FixPreset', '# Strenges Lesen einer von Hand gesetzten THERUN_FIX_OFF.',
         OLD_SETTING),
    ),
}


def revert_spans(spans, name, text, what):
    """Replace each (start, end, old) span: from the start text (exactly once) up to the first end text after it (end None =
    only the start text) by the old text. LF text in, LF text out; drift raises ValueError."""
    for start, end, old in spans:
        if text.count(start) != 1: raise ValueError('%s: %s text not unique/absent: %r' % (name, what, start[:60]))
        i = text.index(start)
        j = i + len(start) if end is None else text.find(end, i + len(start))
        if j < 0: raise ValueError('%s: %s end text absent: %r' % (name, what, end[:60]))
        text = text[:i] + old + text[j:]
    return text


def before_g5_text(name, text):
    """The text of a BEFORE_G5 file without the G/5 coupling (LF text in, LF text out)."""
    return revert_spans(BEFORE_G5[name], name, text, 'G/5')


def before_help_text(name, text):
    """06.12.: the text of a file without the tooltips (LF text in, LF text out; files without tooltip code unchanged)."""
    return revert_spans(BEFORE_HELP.get(name, ()), name, text, 'tooltip')


def before_preset_text(name, text):
    """08.12.: the text of a file without FixPreset (LF text in, LF text out; files without preset code unchanged)."""
    return revert_spans(BEFORE_PRESET.get(name, ()), name, text, 'FixPreset')


def ps(text):
    if any(q in text for q in PS_QUOTES): raise ValueError('typographic single quote in %r' % text)
    return text.replace("'", "''")


def _report_letters():
    try:
        import experiment_switches as xs
        return dict(xs.LETTERS)
    except Exception:                            # catalog still builds from fix_switches alone
        return {}


def qte_shm_bits():
    """29.11.: code 8 (registered in experiment_switches, not fix_switches). No fallback on an import error: a catalog
    without 8 would leave 8 ON in every game (the launcher could not switch it off), so the build has to stop instead."""
    import experiment_switches as xs
    return dict(xs.QTE_SHM_BITS)


def vegas_traffic_bits():
    """29.11.: server code 0 (registered in experiment_switches, not fix_switches). No fallback, same reason as code 8."""
    import experiment_switches as xs
    return dict(xs.VEGAS_TRAFFIC_BITS)


def garage_server_bits():
    """29.11. late: server code F (registered in experiment_switches, not fix_switches). No fallback, same reason as code 8."""
    import experiment_switches as xs
    return dict(xs.GARAGE_SERVER_BITS)


def lan_kick_bits():
    """02.12. late: server code D (registered in experiment_switches, not fix_switches). No fallback, same reason as code 8."""
    import experiment_switches as xs
    return dict(xs.LAN_KICK_BITS)


def catalog():
    """[(letter, side, de, en)] in report order (experiment_switches.LETTERS), then any further letter of fix_switches."""
    client = list(fs.EXPERIMENT_CLIENT_BITS) + list(fs.EXPERIMENT_CLIENT_OWN_BITS)   # 27.11.: 7/9 (own routine copy)
    client += list(getattr(fs, 'EXPERIMENT_CLIENT_GARAGE_BITS', {}))                  # 27.11. abends: 6 (own routine copy)
    client += [k for k in qte_shm_bits() if k not in client]                          # 29.11.: 8 (own routine copy)
    server = list(fs.EXPERIMENT_SERVER_BITS)
    server += [k for k in vegas_traffic_bits() if k not in server and k not in client]   # 29.11.: 0 (own routine copy)
    server += [k for k in garage_server_bits() if k not in server and k not in client]   # 29.11. late: F (own routine copy)
    server += [k for k in lan_kick_bits() if k not in server and k not in client]        # 02.12. late: D (own routine copy)
    report = _report_letters()
    order = [k for k in report if k in client or k in server]
    order += [k for k in client + server if k not in order]
    rows = []
    for letter in order:
        de, en = DESCRIPTIONS.get(letter) or ((report.get(letter) or ('Fix ' + letter,))[0],) * 2
        rows.append((letter, 'Client' if letter in client else 'Server', de, en))
    return rows


def default_off():
    letters = [r[0] for r in catalog()]
    return ''.join(k for k in letters if k in DEFAULT_OFF)


def legacy_client():
    """0.7.14 client letters (P R S): kept from an inherited THERUN_FIX_OFF, not shown in the launcher."""
    return ''.join(fs.BITS)


def help_texts(letter, de, en):
    """06.12.: (HelpDe, HelpEn) of a catalog row: fix_switch_help.HELP, else the row text itself (a new code never breaks the build)."""
    return fix_switch_help.HELP.get(letter) or (de, en)


def catalog_block(help=True):
    """help=False: the block as built before 06.12. (no HelpDe/HelpEn, packaged_file(before_help=True))."""
    lines = ['# BEGIN FIX CATALOG (fix_switch_launcher_edits.py erzeugt diesen Block beim Paketbau neu aus fix_switches.py)',
             '$script:CoopFixSwitchCatalog=@(']
    for letter, side, de, en in catalog():
        tip = ";HelpDe='%s';HelpEn='%s'" % tuple(ps(t) for t in help_texts(letter, de, en)) if help else ''
        lines.append(" [ordered]@{Letter='%s';Side='%s';De='%s';En='%s'%s}" % (letter, side, ps(de), ps(en), tip))
    lines += [')', "$script:CoopFixSwitchDefaultOff='%s'" % default_off(), "$script:CoopFixSwitchLegacyClient='%s'" % legacy_client(),
              '# END FIX CATALOG']
    return '\n'.join(lines)


def packaged_file(name, name_only=False, before_g5=False, before_help=False, before_preset=False):
    """Bytes of a new file as it goes into the package: UTF-8 with BOM, CRLF, catalog regenerated.
    name_only=True: Coop-FixSwitch.ps1 as built before 02.12. (package detection by '*-EXPERIMENT' only, NAME_ONLY).
    before_g5=True: Coop-FixSwitch.ps1 / Coop-FixSwitchDialog.ps1 as built before 03.12. (no G/5 coupling, BEFORE_G5; no
    tooltips either). before_help=True: both files as built before 06.12. (no tooltips, BEFORE_HELP).
    before_preset=True: Coop-FixSwitch.ps1 as built before 08.12. FixPreset (BEFORE_PRESET); every older copy lacks it, too."""
    before_help = before_help or before_g5
    before_preset = before_preset or before_help or name_only
    text = (SOURCE_DIRS.get(name, TOOLS) / name).read_text(encoding='utf-8-sig').replace('\r\n', '\n')
    if before_preset: text = before_preset_text(name, text)
    if before_help: text = before_help_text(name, text)
    if before_g5: text = before_g5_text(name, text)
    if name == 'Coop-FixSwitch.ps1':
        if len(BLOCK.findall(text)) != 1: raise ValueError('Coop-FixSwitch.ps1: catalog block missing or not unique')
        text = BLOCK.sub(lambda _: catalog_block(help=not before_help), text)
        if name_only:
            for new, old in NAME_ONLY:
                if text.count(new) != 1: raise ValueError('Coop-FixSwitch.ps1: package detection text not unique/absent: %r' % new[:60])
                text = text.replace(new, old)
    return b'\xef\xbb\xbf' + text.replace('\n', '\r\n').encode('utf-8')


def package_version(dest):
    """package-manifest.json version of a package directory ('' if unreadable)."""
    try: return str(json.loads((Path(dest) / 'package-manifest.json').read_text(encoding='utf-8-sig')).get('version', ''))
    except (OSError, ValueError, AttributeError): return ''


def file_kind(dest, name):
    """'current' = as generated now; only in a '*-EXPERIMENT' package also 'name_only' (Coop-FixSwitch.ps1 before 02.12.),
    'before_g5' (Coop-FixSwitch.ps1 / Coop-FixSwitchDialog.ps1 before 03.12.), 'before_help' (both before 06.12.) or
    'before_preset' (Coop-FixSwitch.ps1 before 08.12. FixPreset); None = missing or different."""
    target = Path(dest) / name
    if not target.is_file(): return None
    data = target.read_bytes()
    if data == packaged_file(name): return 'current'
    if not package_version(dest).endswith('-EXPERIMENT'): return None
    if name in BEFORE_PRESET and data == packaged_file(name, before_preset=True): return 'before_preset'
    if name in TIP_FILES and data == packaged_file(name, before_help=True): return 'before_help'
    if name in BEFORE_G5 and data == packaged_file(name, before_g5=True): return 'before_g5'
    if name == 'Coop-FixSwitch.ps1' and data == packaged_file(name, name_only=True): return 'name_only'
    return None


def file_ok(dest, name):
    """A new file of the package is as generated; a '*-EXPERIMENT' package may carry the name-only Coop-FixSwitch.ps1 or
    both G/5 files from before 03.12."""
    return file_kind(dest, name) is not None


def g5_coupling(dest):
    """03.12.: True = both files with the G/5 coupling, False = both without it (older '*-EXPERIMENT' package), None = mixed
    or a file missing/different."""
    kinds = {file_kind(dest, name) for name in BEFORE_G5}
    if kinds <= {'current', 'name_only', 'before_help', 'before_preset'}: return True   # 06.12./08.12.: these copies have G/5
    return False if kinds == {'before_g5'} else None


TIP_FILES = ('Coop-FixSwitch.ps1', 'Coop-FixSwitchDialog.ps1')   # 06.12.: catalog with HelpDe/HelpEn + dialog tooltips


def help_tooltips(dest):
    """06.12.: True = both files with the tooltips, False = both from before them (older '*-EXPERIMENT' package: before_help or
    before_g5), None = mixed or a file missing/different."""
    kinds = {file_kind(dest, name) for name in TIP_FILES}
    if kinds <= {'current', 'name_only', 'before_preset'}: return True     # 08.12.: the copy before FixPreset has the tooltips
    return False if kinds <= {'before_help', 'before_g5'} else None


# 08.12.2026 (VORAUSWAHL-UEBERNAHME-2026-12-08.md): the save line of Connect-Coop.ps1 before and after FixPreset (pair 4 writes
# SAVE_KNOWN, the extra pair at the end of EDITS['Connect-Coop.ps1'] turns it into SAVE_PRESET). The preset is written in the
# canonical form of the catalog that saves it, the same form Resolve-CoopFixSwitchSetting compares.
SAVE_KNOWN = "$s['FixKnown']=Get-CoopFixSwitchLetters}"
SAVE_PRESET = "$s['FixKnown']=Get-CoopFixSwitchLetters;$s['FixPreset']=ConvertTo-CoopFixOffLetters $script:CoopFixSwitchDefaultOff}"


def fix_preset(dest):
    """08.12.: True = Connect-Coop.ps1 saves FixPreset and Coop-FixSwitch.ps1 reads it, False = neither (older '*-EXPERIMENT'
    package), None = mixed, a file missing/different or no save line. Mixed is never accepted: a reader without a writer would
    treat every later save as one from before 08.12. and take an own W/I choice back to the preset each time."""
    kind = file_kind(dest, 'Coop-FixSwitch.ps1')
    target = Path(dest) / 'Connect-Coop.ps1'
    if kind is None or not target.is_file(): return None
    launcher = target.read_bytes()
    writes = SAVE_PRESET.encode('utf-8') in launcher
    if not writes and SAVE_KNOWN.encode('utf-8') not in launcher: return None
    return writes if writes == (kind == 'current') else None


INIT_CONTROLS = ("Initialize-CoopFixSwitchControls -Form $form -PackageDirectory $PSScriptRoot -LauncherFile $launcherFile -StateRoot $stateRoot"
                 "   # 25.11.: Experimentelle Fixes + Diagnose-Knopf, links oben\n")
EXPORT_BRANCH = """# 25.11.2026 (fix_switch_launcher_edits): Export = lokales Testpaket fuer 2-PC-Tests, auch ohne Python
# (Coop-FixSwitchExport.ps1: Version, Hashes, THERUN_FIX_OFF, Launcher-Protokolle, Dumps nur mit Zustimmung).
# Mit Python und vorhandener Aufnahme entsteht vorher wie bisher das Aufnahme-ZIP.
if($Action -eq 'Export'){
 $testBundle=Join-Path $PSScriptRoot 'Coop-FixSwitchExport.ps1'
 if(Test-Path -LiteralPath $testBundle -PathType Leaf){
  $captureNote='no-capture'
  if(!$pythonReady){$captureNote='python-missing'}
  elseif(Test-Path -LiteralPath $latest){
   $capture=[IO.Path]::GetFullPath(([IO.File]::ReadAllText($latest)).Trim())
   $prefix=[IO.Path]::GetFullPath($root).TrimEnd('\\')+'\\'
   if($capture.StartsWith($prefix,[StringComparison]::OrdinalIgnoreCase)){
    $archive=Join-Path $root ((Split-Path -Leaf $capture)+'-'+(Get-Date -Format 'HHmmss')+'.zip')
    & $PythonPath $tool export $capture $archive
    if($LASTEXITCODE -eq 0){Write-Host ('Lokales Diagnosepaket: '+$archive);$captureNote='python-export'}else{$captureNote='python-export-failed'}
   }else{$captureNote='invalid-capture-path'}
  }
  $global:LASTEXITCODE=0
  [void](& $testBundle -CrashDumps $CrashDumps -CaptureNote $captureNote)
  return
 }
}
"""
DIAGNOSE_SECTION = """
## Testpaket für 2-PC-Tests (0.7.15-EXPERIMENT)

`Diagnose-Exportieren.cmd` und der Launcher-Knopf **Diagnose für den Test exportieren** erstellen zusätzlich ein
lokales Testpaket unter `%LOCALAPPDATA%\\TheRunStoryCoop\\Diagnostics\\Testpakete`. Python ist dafür nicht nötig.

Inhalt: Paketversion, Client- und Server-Hash (Paket und installierte EXE), die Schalter `THERUN_FIX_OFF`
(gespeicherte Auswahl, Werte für Host und Gast, zuletzt gestartete Sitzung), `launcher.json`, die Launcher-Protokolle
der letzten drei Sitzungen (`session.json`, `session-status.json`, `launcher.log`, `garage-unlock.log`, `events*.jsonl`)
und eine beendete Diagnoseaufnahme mit derselben Dateiliste wie oben.

- Keine Spielstände: `SaveBeforeStart`, `save-manifest.json` und `Dokumente\\NFSTR` werden nie gelesen.
- In allen Textdateien werden IPv4-Adressen und Benutzerpfade ersetzt.
- Absturz-Dumps (`%LOCALAPPDATA%\\CrashDumps`, nur Spiel und Server, höchstens vier aus 14 Tagen) und das letzte
  Absturzdiagnose-ZIP kommen **nur nach Zustimmung** dazu. Dumps enthalten Speicherinhalte (z. B. Namen, IP-Adressen).
  Ohne Rückfrage: `Diagnose-Exportieren.cmd -CrashDumps Include` bzw. `-CrashDumps Skip`.
- Kein Upload. Ihr entscheidet, wem ihr das ZIP gebt.

## Experimentelle Fixes im Launcher

In Paketen mit `-EXPERIMENT` hat der Launcher links oben **Experimentelle Fixes …**. Haken = Fix aktiv. Die Auswahl
wird pro Windows-Benutzer in `launcher.json` gespeichert und beim Start als `THERUN_FIX_OFF` an das Spiel und beim
Host an den Server übergeben. Server-Fixes legt nur der Host fest. Eine von Hand gesetzte Variable gilt weiter für
direkte Starts (`Start-Host.cmd`); beim Start aus dem Launcher gilt für die angezeigten Buchstaben die Auswahl dort.
"""
# Review 25.11. (findings 4, 10, 11): appended to DIAGNOSE_SECTION by two more pairs that anchor on its text, so a package
# built with the first version of the section still reverts cleanly (test fixture) and the section text above stays.
DIAGNOSE_PRIVACY = ("- In allen Textdateien und im Bericht werden IPv4-, IPv6- und MAC-Adressen, Spielernamen, der Rechnername und\n"
                    "  Benutzerpfade ersetzt, auch in UTF-16-Dateien. Der ZIP-Name enthält nur die Rolle.\n")
DIAGNOSE_REVIEW = """Von Hand nur Buchstaben eintragen, `-` heißt „alles an“. Wörter wie `none` oder `keine` werden mit Warnung ignoriert
(sie würden sonst N, O, E bzw. K, E, I, N abschalten).

**W gehört zu I:** W (KI-Übernahme nur am Auslöser) wirkt nur zusammen mit dem Server-Fix I des Hosts. Ist I beim
Host aus, schaltet der Start W bei allen Spielern ab. Der Gast erfährt die Server-Auswahl bei der Versionsprüfung.
"""

# 27.11. abends (code 6): the Start-Job block of Start-Coop.ps1 as built, and the same block behind the code-6 check
GARAGE_JOB = ("    $garageJob=Start-Job -ScriptBlock {\n"
              "        param($worker,$gamePid,$directory,$log)\n"
              "        & $worker -GameProcessId $gamePid -GameDirectory $directory -LogPath $log\n"
              "    } -ArgumentList (Join-Path $PSScriptRoot 'Unlock-Coop-Garage.ps1'),$client.Id,$game,"
              "$(if($DiagnosticsEnabled){Join-Path $session 'garage-unlock.log'}else{$null})\n")
GARAGE_JOB_GATED = ("    # 27.11. abends (Code 6): Garage-Freischaltung im Spiel; Unlock-Coop-Garage.ps1 nur noch als Rueckfall mit 6 aus\n"
                    "    $garageValue=Get-CoopFixSwitchStartValue $info\n"
                    "    Write-CoopFixSwitchLog $session (Format-CoopFixSwitchGarageLine $PSScriptRoot $garageValue ([string]$client.Id))\n"
                    "    if(Test-CoopFixSwitchGarageScript $PSScriptRoot $garageValue){" + GARAGE_JOB[4:-1] + "}\n")
# 27.11. spaet (PAKET-EXPERIMENT-2026-11-18.md section 17): with 6 on the watch (runspace in this process) is the automatic fallback
GARAGE_WATCH = ("    else{$garageWatch=Start-CoopGarageWatch $PSScriptRoot @{GameProcessId=$client.Id;ShmName=$garageShm;"
                "Worker=(Join-Path $PSScriptRoot 'Unlock-Coop-Garage.ps1');GameDirectory=$game;"
                "WorkerLog=$(if($DiagnosticsEnabled){Join-Path $session 'garage-unlock.log'}else{''});SessionDirectory=$session}}"
                "   # 27.11. spaet (6 an): Statusseite lesen, sonst Rueckfall\n")
GARAGE_JOB_STOP = "    if($garageJob){Stop-Job -Job $garageJob -ErrorAction SilentlyContinue;Remove-Job -Job $garageJob -Force -ErrorAction SilentlyContinue}\n"
# 29.11. (code 8): anchors are lines the 27.11. pairs above write (pairs apply in list order; undo runs in reverse)
GARAGE_SHM_LINE = "    $garageShm=Set-CoopGarageShmStartInfo $info   # 27.11. spaet (Code 6): eigene Statusseite je Spielprozess\n"
QTE_SHM_LINE = ("    $qteShm=Set-CoopQteShmStartInfo $info $PSScriptRoot;if($qteShm){$record['QteShm']=$qteShm}"
                "   # 29.11. (Code 8): eigene QTE-Seite je Spielprozess, nur mit 8 an (sonst keine Variable)\n")
QTE_LOG_LINE = "    Write-CoopFixSwitchLog $session (Format-CoopQteMirrorLine $PSScriptRoot $garageValue ([string]$client.Id) $qteShm)   # 29.11. (Code 8)\n"
SESSION_TOOLS_LOAD = ("if(Test-Path -LiteralPath (Join-Path $PSScriptRoot 'Coop-FixSwitch.ps1') -PathType Leaf){. (Join-Path $PSScriptRoot 'Coop-FixSwitch.ps1')}"
                      "   # 29.11. (Code 8): QTE-Spiegel ueber die Seite des Spiels\n")
QTE_NET_START = "   $qteWorker=[Diagnostics.Process]::Start($info)\n"
QTE_SHM_START = ("   $qteShm=if(Get-Command Get-CoopQteShmSession -ErrorAction SilentlyContinue){Get-CoopQteShmSession $record $PackageDirectory}else{''}"
                 "   # 29.11. (Code 8): '' = 8 aus, wie bisher\n"
                 "   if($qteShm){$qteNet=$info;$qteWorker=Start-CoopQteShmMirror $info $qteShm $PackageDirectory $directory ([string]$record.Client.Id)}"
                 "   # $qteNet = Rueckfall qte_mirror_net.ps1\n"
                 "   else{$qteWorker=[Diagnostics.Process]::Start($info)}\n")
PEER_TICK = "  if($listener){Receive-CoopPeerRequests $listener $peerState}\n"
# 29.11. late (code F): -FixOff carries both halves (client + server part, each at most 31 characters in its process)
FIXOFF_31 = "[ValidatePattern('^(-|[A-Za-z0-9]{1,31})?$')][string]$FixOff=''"
FIXOFF_63 = "[ValidatePattern('^(-|[A-Za-z0-9]{1,63})?$')][string]$FixOff=''"
# 29.11. late (code F): one page name per host session for the host's garage window and server ('' = F off / guest / no adapter)
SERVER_GARAGE_PLAN = ("$serverGarageShm=Get-CoopServerGarageShmPlan $fixEnv $PSScriptRoot;if($serverGarageShm){$record['GarageServerShm']=$serverGarageShm}"
                      "   # 29.11. spaet (Code F): Seite fuer Host-Server und Host-Garage-Fenster, nur mit F an\n")
GARAGE_WINDOW_START = "        & (Join-Path $PSScriptRoot 'Start-GarageWindow.ps1') -GamePid $client.Id -RelayOnly:($Role -eq 'Guest') -Language $script:CoopLanguage\n"
GARAGE_WINDOW_FAILED = "    }catch{Write-Host (Get-CoopText GarageFailed -Values @((ConvertTo-CoopUserError $_.Exception.Message)))}\n"
SERVER_FIX_PREVIOUS = "        $previousCoopFixOff=[Environment]::GetEnvironmentVariable('THERUN_FIX_OFF','Process')\n"
SERVER_FIX_ENTER = "            Enter-CoopFixSwitchServerEnvironment $fixEnv   # 25.11.: Server-Buchstaben (H, V) nur fuer den Host-Server\n"
SERVER_FIX_EXIT = "            Exit-CoopFixSwitchServerEnvironment $previousCoopFixOff\n"
SERVER_STARTED_LOG = ("        Write-CoopFixSwitchLog $session ('server-started pid='+$server.Id+' THERUN_FIX_OFF='+(Format-CoopFixSwitchValue "
                      "$(if($fixEnv.Managed){$fixEnv.Server}else{$fixEnv.Inherited})))\n")
QTE_FALLBACK = ("  if($qteNet -and $qteWorker -and $qteWorker.HasExited -and !$observed.HasExited){$qteWorker=Step-CoopQteMirrorFallback $qteWorker $qteNet $directory ([string]$record.Client.Id);$qteNet=$null}"
                "   # 29.11. (Code 8): Seite kam nicht -> einmal qte_mirror_net.ps1\n")

EDITS = {
    'Connect-Coop.ps1': [
        ("$launcherFile=Join-Path $stateRoot 'launcher.json'\n",
         "$launcherFile=Join-Path $stateRoot 'launcher.json'\n"
         "# 25.11.2026: Experimentelle Fixes (THERUN_FIX_OFF) und Diagnose-Testpaket (fix_switch_launcher_edits)\n"
         ". (Join-Path $PSScriptRoot 'Coop-FixSwitch.ps1')\n. (Join-Path $PSScriptRoot 'Coop-FixSwitchDialog.ps1')\n"),
        ("$graphicsButton=New-Object Windows.Forms.Button;$graphicsButton.Location=New-Object Drawing.Point(20,374)",
         INIT_CONTROLS + "$graphicsButton=New-Object Windows.Forms.Button;$graphicsButton.Location=New-Object Drawing.Point(20,374)"),
        ("    $memeNames.Text=Get-CoopText MemeNames\n}\n", "    $memeNames.Text=Get-CoopText MemeNames\n    Update-CoopFixSwitchSummary\n}\n"),
        ("    # Persoenlich: Grafik-Werte fuer die Definitive-Edition-INI.\n",
         "    # Persoenlich (25.11.): abgeschaltete experimentelle Fixes und die dabei bekannten Buchstaben (neue bekommen die Empfehlung).\n"
         "    if($script:CoopFixSwitchesEnabled){$s['FixOff']=[string]$script:CoopFixOff;$s['FixKnown']=Get-CoopFixSwitchLetters}\n"
         "    # Persoenlich: Grafik-Werte fuer die Definitive-Edition-INI.\n"),
        ("        if($diagnosticsBox.Checked){$command+=' -DiagnosticsEnabled'}\n",
         "        if($diagnosticsBox.Checked){$command+=' -DiagnosticsEnabled'}\n"
         "        if($script:CoopFixSwitchesEnabled){$command+=' -FixOff '+(Quote-CoopLiteral (ConvertTo-CoopFixOffArgument $script:CoopFixOff))}   # 25.11.: THERUN_FIX_OFF\n"),
        (";Graphics=$script:Graphics;GraphicsDialog=", ";FixSwitches=(Get-CoopFixSwitchFormState);Graphics=$script:Graphics;GraphicsDialog="),
        # 08.12. (VORAUSWAHL-UEBERNAHME-2026-12-08.md): also save the preset at saving time (an extra pair on the line above,
        # so packages built before still revert cleanly)
        (SAVE_KNOWN + "\n", SAVE_PRESET + "   # 08.12.: Vorauswahl beim Speichern (FixPreset)\n"),
    ],
    'Start-Coop.ps1': [
        ("')\n$ErrorActionPreference='Stop'\n", "',[ValidatePattern('^(-|[A-Za-z0-9]{1,31})?$')][string]$FixOff='')\n$ErrorActionPreference='Stop'\n"),
        (". (Join-Path $PSScriptRoot 'Coop-Lobby.ps1')\n",
         ". (Join-Path $PSScriptRoot 'Coop-Lobby.ps1')\n. (Join-Path $PSScriptRoot 'Coop-FixSwitch.ps1')   # 25.11.: THERUN_FIX_OFF aus dem Launcher (nur -EXPERIMENT)\n"),
        ("$startCar=Get-CoopStartCar $StartCarId\n",
         "$startCar=Get-CoopStartCar $StartCarId\n"
         "$fixEnv=Get-CoopFixSwitchEnvironment -Role $Role -FixOff $FixOff -Inherited ([Environment]::GetEnvironmentVariable('THERUN_FIX_OFF','Process')) "
         "-Experiment (Test-CoopFixSwitchPackage $PSScriptRoot) -Setting (Read-CoopFixSwitchSetting (Join-Path $script:CoopStateRoot 'launcher.json'))\n"),
        ("}|ConvertTo-Json;return}\n", ";FixSwitches=(Get-CoopFixSwitchRecord $fixEnv)}|ConvertTo-Json;return}\n"),
        ("$record.Version=(Get-CoopCompatibility $PSScriptRoot).Version\n",
         "$record.Version=(Get-CoopCompatibility $PSScriptRoot).Version\n$record['FixSwitches']=Get-CoopFixSwitchRecord $fixEnv\n"
         "Write-CoopFixSwitchLog $session (Format-CoopFixSwitchLogLine $fixEnv $Role $record.Version)\n"),
        ("    $info.EnvironmentVariables['THERUN_STORY_HOST_NAME']=",
         "    Set-CoopFixSwitchStartInfo $info $fixEnv   # 25.11.: Client-Buchstaben aus dem Launcher (sonst geerbt wie bisher)\n"
         "    $garageShm=Set-CoopGarageShmStartInfo $info   # 27.11. spaet (Code 6): eigene Statusseite je Spielprozess\n"
         "    $info.EnvironmentVariables['THERUN_STORY_HOST_NAME']="),
        ("    $client=[Diagnostics.Process]::Start($info)\n",
         "    $client=[Diagnostics.Process]::Start($info)\n"
         "    Write-CoopFixSwitchLog $session ('client-started pid='+$client.Id+' THERUN_FIX_OFF='+(Format-CoopFixSwitchValue $(if($info.EnvironmentVariables.ContainsKey('THERUN_FIX_OFF')){$info.EnvironmentVariables['THERUN_FIX_OFF']}else{''})))\n"),
        ("        $previousCoopMemeNames=[Environment]::GetEnvironmentVariable('THERUN_MEME_NAMES','Process')\n",
         "        $previousCoopMemeNames=[Environment]::GetEnvironmentVariable('THERUN_MEME_NAMES','Process')\n"
         "        $previousCoopFixOff=[Environment]::GetEnvironmentVariable('THERUN_FIX_OFF','Process')\n"),
        ("            $env:THERUN_MEME_NAMES=$(if($MemeNames){'1'}else{'0'})\n",
         "            $env:THERUN_MEME_NAMES=$(if($MemeNames){'1'}else{'0'})\n"
         "            Enter-CoopFixSwitchServerEnvironment $fixEnv   # 25.11.: Server-Buchstaben (H, V) nur fuer den Host-Server\n"),
        ("            [Environment]::SetEnvironmentVariable('THERUN_MEME_NAMES',$previousCoopMemeNames,'Process')\n",
         "            [Environment]::SetEnvironmentVariable('THERUN_MEME_NAMES',$previousCoopMemeNames,'Process')\n"
         "            Exit-CoopFixSwitchServerEnvironment $previousCoopFixOff\n"),
        ("        $record.Server=Get-CoopProcessRecord $server $serverExe\n",
         "        $record.Server=Get-CoopProcessRecord $server $serverExe\n"
         "        Write-CoopFixSwitchLog $session ('server-started pid='+$server.Id+' THERUN_FIX_OFF='+(Format-CoopFixSwitchValue $(if($fixEnv.Managed){$fixEnv.Server}else{$fixEnv.Inherited})))\n"),
        ("    $record.Status='stopped'\n", "    Write-CoopFixSwitchLog $session 'stopped'\n    $record.Status='stopped'\n"),
        # 27.11. abends (code 6): the garage unlock runs inside the client; the hidden Start-Job with Unlock-Coop-Garage.ps1 only
        # as the fallback with 6 off (or a package without garage_unlock_native). The value is exactly the game's.
        (GARAGE_JOB, GARAGE_JOB_GATED + GARAGE_WATCH),
        # 27.11. spaet: the watch ends with the session (after the game process was stopped)
        ("$garageJob=$null\n", "$garageJob=$null;$garageWatch=$null;$garageShm=''\n"),
        (GARAGE_JOB_STOP, GARAGE_JOB_STOP + "    if($garageWatch){Stop-CoopGarageWatch $garageWatch}\n"),
        # review 25.11. (finding 4): a guest's W needs I on the host server (FixServer in the host's peer reply)
        ("if($Role -eq 'Guest'){$hostSession=Test-CoopPeerVersion -PackageDirectory $PSScriptRoot -HostAddress $HostAddress -Nickname $Nickname}\n",
         "if($Role -eq 'Guest'){$hostSession=Test-CoopPeerVersion -PackageDirectory $PSScriptRoot -HostAddress $HostAddress -Nickname $Nickname}\n"
         "if($Role -eq 'Guest'){$fixEnv=Add-CoopFixSwitchPeerCoupling $fixEnv $hostSession}   # 25.11. Review: W nur mit I des Host-Servers\n"),
        # 29.11. (code 8): THERUN_COOP_SHM only with 8 on (after the client letters are set), session.json QteShm for the
        # session tools, one launcher.log line per game process
        ("$garageJob=$null;$garageWatch=$null;$garageShm=''\n", "$garageJob=$null;$garageWatch=$null;$garageShm='';$qteShm=''\n"),
        (GARAGE_SHM_LINE, GARAGE_SHM_LINE + QTE_SHM_LINE),
        (GARAGE_WATCH, GARAGE_WATCH + QTE_LOG_LINE),            # after the code-6 block (GARAGE_JOB_GATED stays contiguous)
        # 29.11. late (code F): -FixOff up to 63 characters (an extra pair, so packages built with {1,31} still revert cleanly)
        (FIXOFF_31, FIXOFF_63),
        # 29.11. late (code F): page name for the host's server and garage window, only with F on (anchors written above)
        ("$garageJob=$null;$garageWatch=$null;$garageShm='';$qteShm=''\n", "$garageJob=$null;$garageWatch=$null;$garageShm='';$qteShm=''\n" + SERVER_GARAGE_PLAN),
        (GARAGE_WINDOW_START, "        $previousCoopServerGarage=Enter-CoopServerGarageWindowEnvironment $serverGarageShm $session"
                              "   # 29.11. spaet (Code F): Seitenname + Sitzungsordner nur fuer dieses Fenster\n" + GARAGE_WINDOW_START),
        (GARAGE_WINDOW_FAILED, GARAGE_WINDOW_FAILED + "    Exit-CoopServerGarageWindowEnvironment $previousCoopServerGarage   # 29.11. spaet (Code F)\n"),
        (SERVER_FIX_PREVIOUS, SERVER_FIX_PREVIOUS + "        $previousCoopServerGarageShm=[Environment]::GetEnvironmentVariable('THERUN_COOP_SERVER_GARAGE_SHM','Process')"
                                                    "   # 29.11. spaet (Code F)\n"),
        (SERVER_FIX_ENTER, SERVER_FIX_ENTER + "            Enter-CoopServerGarageShmEnvironment $serverGarageShm   # 29.11. spaet (Code F): Seitenname nur mit F an, sonst entfernt\n"),
        (SERVER_FIX_EXIT, SERVER_FIX_EXIT + "            Exit-CoopServerGarageShmEnvironment $previousCoopServerGarageShm\n"),
        (SERVER_STARTED_LOG, SERVER_STARTED_LOG + "        Write-CoopFixSwitchLog $session (Format-CoopServerGarageLine $PSScriptRoot $fixEnv ([string]$server.Id) $serverGarageShm)"
                                                  "   # 29.11. spaet (Code F)\n"),
    ],
    'Coop-SessionTools.ps1': [
        (" return [ordered]@{Protocol=1;Status=$status;Version=$State.Version;", " $peerReply=[ordered]@{Protocol=1;Status=$status;Version=$State.Version;"),
        ("Source='launcher-heartbeats-not-native-race-state'}\n",
         "Source='launcher-heartbeats-not-native-race-state'}\n"
         " if($State.Contains('FixServer')){$peerReply['FixServer']=[string]$State['FixServer']}   # 25.11.: Server-Buchstaben des Host-Servers (W braucht I)\n"
         " return $peerReply\n"),
    ],
    'Start-SessionTools.ps1': [
        ("$peerState=New-CoopPeerState $compat $record.Nickname ([int]$record.MaxPlayers) ([int]$record.Difficulty)\n",
         "$peerState=New-CoopPeerState $compat $record.Nickname ([int]$record.MaxPlayers) ([int]$record.Difficulty)\n"
         "if($record.Role -eq 'Host' -and $record.FixSwitches){$peerState['FixServer']=[string]$record.FixSwitches.Server}   # 25.11.: Gaeste schalten W ab, wenn hier I aus ist\n"),
        # 29.11. (code 8): qte_mirror_shm.ps1 instead of qte_mirror_net.ps1 when session.json carries QteShm; fallback once
        (". (Join-Path $PSScriptRoot 'Coop-SessionTools.ps1')\n", ". (Join-Path $PSScriptRoot 'Coop-SessionTools.ps1')\n" + SESSION_TOOLS_LOAD),
        (QTE_NET_START, QTE_SHM_START),
        (PEER_TICK, QTE_FALLBACK + PEER_TICK),
    ],
    'Start-Diagnostics.ps1': [
        (" [switch]$CheckOnly\n)\n", " [switch]$CheckOnly,\n [ValidateSet('Ask','Include','Skip')][string]$CrashDumps='Ask'\n)\n"),
        ("if(!$pythonReady){throw 'Python 3.10+ erforderlich.", EXPORT_BRANCH + "if(!$pythonReady){throw 'Python 3.10+ erforderlich."),
    ],
    'DIAGNOSE.md': [
        ("Der Export enthält nur ausgewählte Logs und Berichte, keine Saves oder Dumps.\nEin Crashdump kann separat erforderlich sein.\n",
         "Der Export enthält nur ausgewählte Logs und Berichte, keine Saves. Absturz-Dumps kommen nur nach\n"
         "ausdrücklicher Zustimmung in das Testpaket (siehe unten), sonst kann ein Crashdump separat erforderlich sein.\n"),
        ("Diagnosewerkzeug nicht repariert oder als Erfolg umgedeutet.\n", "Diagnosewerkzeug nicht repariert oder als Erfolg umgedeutet.\n" + DIAGNOSE_SECTION),
        ("- In allen Textdateien werden IPv4-Adressen und Benutzerpfade ersetzt.\n", DIAGNOSE_PRIVACY),
        ("beim Start aus dem Launcher gilt für die angezeigten Buchstaben die Auswahl dort.\n",
         "beim Start aus dem Launcher gilt für die angezeigten Buchstaben die Auswahl dort.\n" + DIAGNOSE_REVIEW),
    ],
}
MARKER = {'Connect-Coop.ps1': b'Initialize-CoopFixSwitchControls', 'Start-Coop.ps1': b'Get-CoopFixSwitchEnvironment',
          'Start-Diagnostics.ps1': b'Coop-FixSwitchExport.ps1', 'DIAGNOSE.md': b'## Testpaket f\xc3\xbcr 2-PC-Tests',
          'Coop-SessionTools.ps1': b"$peerReply['FixServer']", 'Start-SessionTools.ps1': b"$peerState['FixServer']"}


def pairs(name, nl=b'\n'):
    return [(old.encode('utf-8').replace(b'\n', nl), new.encode('utf-8').replace(b'\n', nl)) for old, new in EDITS[name]]


def apply(path):
    """Edit one packaged file in place. True = changed, False = already applied."""
    p = Path(path); b = p.read_bytes(); name = p.name
    if MARKER[name] in b: return False
    nl = b'\r\n' if b'\r\n' in b else b'\n'
    for old, new in pairs(name, nl):
        if b.count(old) != 1: raise ValueError('%s: anchor not unique/absent: %r' % (name, old[:70]))
        b = b.replace(old, new)
    p.write_bytes(b); return True


def install(dest, name):
    """Copy one new file into the package. True = written, False = identical file already there."""
    data = packaged_file(name); target = Path(dest) / name
    if target.is_file() and target.read_bytes() == data: return False
    target.write_bytes(data); return True


def apply_dir(dest):
    """All edits for one built package directory: {file name: changed}. Every value is True on a fresh build."""
    dest = Path(dest)
    if not (dest / 'Connect-Coop.ps1').is_file() or not (dest / 'package-manifest.json').is_file():
        raise ValueError('%s is not a built package directory' % dest)
    result = {name: install(dest, name) for name in FILES}
    result.update({name: apply(dest / name) for name in EDITS})
    return result


def check_dir(dest):
    """Read-only check of a package directory: every marker present and every new file as generated."""
    dest = Path(dest)
    files = {name: file_ok(dest, name) for name in FILES}
    edits = {name: MARKER[name] in (dest / name).read_bytes() for name in EDITS}
    g5 = g5_coupling(dest)                       # 03.12.: both G/5 files from the same build
    tips = help_tooltips(dest)                   # 06.12.: both tooltip files from the same build
    preset = fix_preset(dest)                    # 08.12.: FixPreset reader and writer from the same build
    return dict(files=files, edits=edits,
                ok=all(files.values()) and all(edits.values()) and g5 is not None and tips is not None and preset is not None,
                g5_coupling=g5, help_tooltips=tips, fix_preset=preset, letters=''.join(r[0] for r in catalog()), default_off=default_off())


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('package', type=Path, help='built package directory')
    parser.add_argument('--apply', action='store_true', help='apply the edits (default: only check)')
    args = parser.parse_args()
    if args.apply: print(json.dumps(apply_dir(args.package), indent=2))
    print(json.dumps(check_dir(args.package), indent=2))


if __name__ == '__main__':
    main()
