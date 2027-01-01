# Installation mit Setup

[**TheRun-Coop-v0.7.24-TEST-Setup.exe**](https://github.com/DogeDuck/NFS-The-Run-LAN-Coop-Mode/releases/download/v0.7.24-TEST/TheRun-Coop-v0.7.24-TEST-Setup.exe) · Updates: im Launcher („Nach Updates suchen“)

# Neu in v0.7.24-TEST

Das optionale Italian Pack lässt sich über **Hilfe und Reparatur** aus einer eigenen ZIP oder einem Ordner installieren. Alle Mitspieler brauchen denselben Stand. Die Garage zeigt sieben zusätzliche Serienwagen. Die experimentellen Schalter findet ihr im Entwicklermodus. Weitere Änderungen stehen in **docs\PATCH-NOTES-DE.md**.

# Installation — v0.7.24-TEST

Auf jedem PC muss eine eigene unterstützte PC-Version von The Run installiert sein. Schließe Spiel und Server vor der Installation. Bei einer bestehenden Installation kannst du direkt zu Schritt 4 gehen.

Das Setup sucht die LAN-Dateien zuerst lokal im Spielordner, in Installationssicherungen und im Cache. Von der LAN-Basis sind nur die beiden MIT-Komponenten `dinput8.dll` und `NFSTR_LANOnlineHelper.asi` enthalten. Fehlen Dateien, wähle dein eigenes LAN-v1-Archiv oder den entpackten Ordner. Das Setup lädt nur mit deiner ausdrücklichen Zustimmung fehlende LAN-Dateien von MEGA.

1. TheRun-Coop-v0.7.24-TEST-Setup.exe starten und den Spielordner wählen. Der Installer prüft bekannte Dateihashes, sichert geänderte Installationsdateien und erhält persönliche INIs. PowerShell 7 wird bei Bedarf bereitgestellt. Spielstände werden nie zurückgespielt.
2. „The Run Co-op“ starten (Desktop, Startmenü, Paketordner oder Spielordner). Host / Beitreten / Solo wählen; Gäste geben die VPN-IPv4 des Hosts ein. Alle verwenden dieselbe Paketversion: [Radmin-Anleitung](https://github.com/DogeDuck/NFS-The-Run-LAN-Coop-Mode/blob/main/docs/RADMIN-DE.md).
3. Wähle als Host die tatsächliche Spielerzahl inklusive dir selbst, also **2** für zwei Personen. Starte die Sitzung in der Lobby erst, wenn die vollständige Besetzung **12 Sekunden** lang gleich geblieben ist. Nur der Host wählt **THE RUN → Fortsetzen**. Host und Gast wählen jeweils ihr Auto und klicken beide auf **Fürs nächste Rennen übernehmen**. Lasst beide Garage-Fenster offen. Wenn ihr die Auswahl mehrfach geändert habt, startet der Host eine normale Etappe oder wählt **Restart Event**. Der Host-QTE-Helfer startet automatisch. Falls nötig freundbezogene Regeln für TCP25211/25212 und UDP25200/25214 auf den betreffenden PCs anlegen: im Launcher auf der Hilfe-Seite „Firewall für Partner freigeben“.
4. Updates holt der Launcher („Nach Updates suchen“) oder eine neue Setup.exe. Weitere Dateien im Paketordner sind ausgeblendet (Explorer: Ansicht → Einblenden → Ausgeblendete Elemente).

Koop beenden, „Letzte Installation rückgängig“ und die Diagnose-Werkzeuge sind Knöpfe im Launcher auf der Seite „Hilfe und Reparatur“. Verknüpfungen auf die früheren .cmd-Dateien dafür funktionieren nicht mehr.

Der Paketordner liegt nach der Installation im Spielordner und heißt `TheRun-Coop-v<Version>`. Die weiteren Anleitungen liegen dort unter `TheRun-Coop-v<Version>\docs\` (ausgeblendet, siehe Schritt 4) und auf GitHub: [Funktionen / Vorschau](https://github.com/DogeDuck/NFS-The-Run-LAN-Coop-Mode) · [Sitzung, Garage und Diagnose](https://github.com/DogeDuck/NFS-The-Run-LAN-Coop-Mode/blob/main/docs/SESSION-DE.md) · [Diagnose-Werkzeuge](https://github.com/DogeDuck/NFS-The-Run-LAN-Coop-Mode/blob/main/docs/DIAGNOSE.md) · [Änderungen und bekannte Fehler](https://github.com/DogeDuck/NFS-The-Run-LAN-Coop-Mode/blob/main/docs/CHANGELOG.md)

## Optionales Italian Pack

1. Schließt Spiel und Server. Unter **Hilfe und Reparatur → Italian Pack** öffnet **Zum Download** die [Release-Seite der Autoren](https://github.com/D3M1EN/DLC-ITALIAN-PACK/releases/tag/v1.2.0). Ladet unter **Assets** die ZIP für v1.2.0 (rund 310 MB). Die Koop-Mod enthält keine Inhalte des Italian Packs.
2. Wählt eure ZIP oder den entpackten Ordner mit `Data` und `Update`. Bestätigt **Paket installieren**. Der Launcher prüft 126 Dateien und sichert die Dateien, die er ersetzt. **Paket entfernen** erfordert diese passende Sicherung. Sichert euren Spielstand separat.
3. Startet eine neue Sitzung über **Hosten** und **Beitreten**. Spielt alle ohne Italian Pack oder installiert auf jedem PC die vollständige Version 1.2.0. Bei gemischten oder unvollständigen Installationen bleibt der Koop-Start gesperrt. Scheitert die Prüfung, behaltet die Sicherung und prüft vor einem neuen Versuch den Pack-Status auf jedem PC.

Bei aktivem Italian Pack setzen Setup und Launcher Änderungen am Film-Experience-Audiomix aus. Frühere Änderungen können hörbar bleiben.

Unter **Fixes (Test)** zeigt der **Entwicklermodus** die einzelnen experimentellen Schalter. Beim Ausblenden bleibt eure Auswahl gespeichert. **Empfehlung übernehmen** setzt die Auswahl für eure aktuelle Rolle nach Bestätigung zurück. Die Änderungen gelten beim nächsten Spielstart.

**Work in Progress.** Sichert euren Spielstand. Startet ihr in **2.2** weit auseinander, probiert **Restart Event**. Nutzt die Garage und meidet Tankstellen. QTE-Timing, Kamerasprünge, Licht und Steuerung nach der Pause müssen weiter geprüft werden. Der Launcher hat lokal alle 126 Dateien des Italian Packs erkannt. Gemeinsame Fahrtests mit den sieben Autos stehen aus.
