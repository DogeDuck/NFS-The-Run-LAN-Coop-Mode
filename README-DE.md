# Installation mit Setup

[**TheRun-Coop-v0.7.23-TEST-Setup.exe**](https://github.com/DogeDuck/NFS-The-Run-LAN-Coop-Mode/releases/download/v0.7.23-TEST/TheRun-Coop-v0.7.23-TEST-Setup.exe) · Updates: im Launcher („Nach Updates suchen“)

# Neu in v0.7.23-TEST

Die Mod verbessert die Startaufstellung in Chicago und die Übergabe nach Zwischensequenzen. Bei der Lawine in 6.3 bleibt die zusätzliche Fahr-KI aus. In 2.2 können die Spieler nach dem Intro weit auseinander sein. Ein Neustart des Rennens hat im lokalen Test geholfen. Lest **docs\PATCH-NOTES-DE.md** und verwendet auf allen PCs dieselbe Version.

# Installation — v0.7.23-TEST

Auf jedem PC muss eine eigene unterstützte PC-Version von The Run installiert sein. Schließe Spiel und Server vor der Installation. Bei einer bestehenden Installation kannst du direkt zu Schritt 4 gehen.

Das Setup sucht die LAN-Dateien zuerst lokal im Spielordner, in Installationssicherungen und im Cache. Von der LAN-Basis sind nur die beiden MIT-Komponenten `dinput8.dll` und `NFSTR_LANOnlineHelper.asi` enthalten. Fehlen Dateien, wähle dein eigenes LAN-v1-Archiv oder den entpackten Ordner. Das Setup lädt nur mit deiner ausdrücklichen Zustimmung fehlende LAN-Dateien von MEGA.

1. TheRun-Coop-v0.7.23-TEST-Setup.exe starten und den Spielordner wählen. Der Installer prüft bekannte Dateihashes, sichert geänderte Installationsdateien und erhält persönliche INIs. PowerShell 7 wird bei Bedarf bereitgestellt. Spielstände werden nie zurückgespielt.
2. „The Run Co-op“ starten (Desktop, Startmenü, Paketordner oder Spielordner). Host / Beitreten / Solo wählen; Gäste geben die VPN-IPv4 des Hosts ein. Alle verwenden dieselbe Paketversion: [Radmin-Anleitung](https://github.com/DogeDuck/NFS-The-Run-LAN-Coop-Mode/blob/main/docs/RADMIN-DE.md).
3. Wähle als Host die tatsächliche Spielerzahl inklusive dir selbst, also **2** für zwei Personen. Starte die Sitzung in der Lobby erst, wenn die vollständige Besetzung **12 Sekunden** lang gleich geblieben ist. Nur der Host wählt **THE RUN → Fortsetzen**. Host und Gast wählen jeweils ihr Auto und klicken beide auf **Fürs nächste Rennen übernehmen**. Lasst beide Garage-Fenster offen. Wenn ihr die Auswahl mehrfach geändert habt, startet der Host eine normale Etappe oder wählt **Restart Event**. Der Host-QTE-Helfer startet automatisch. Falls nötig freundbezogene Regeln für TCP25211/25212 und UDP25200/25214 auf den betreffenden PCs anlegen: im Launcher auf der Hilfe-Seite „Firewall für Partner freigeben“.
4. Updates holt der Launcher („Nach Updates suchen“) oder eine neue Setup.exe. Weitere Dateien im Paketordner sind ausgeblendet (Explorer: Ansicht → Einblenden → Ausgeblendete Elemente).

Koop beenden, „Letzte Installation rückgängig“ und die Diagnose-Werkzeuge sind Knöpfe im Launcher auf der Seite „Hilfe und Reparatur“. Verknüpfungen auf die früheren .cmd-Dateien dafür funktionieren nicht mehr.

Der Paketordner liegt nach der Installation im Spielordner und heißt `TheRun-Coop-v<Version>`. Die weiteren Anleitungen liegen dort unter `TheRun-Coop-v<Version>\docs\` (ausgeblendet, siehe Schritt 4) und auf GitHub: [Funktionen / Vorschau](https://github.com/DogeDuck/NFS-The-Run-LAN-Coop-Mode) · [Sitzung, Garage und Diagnose](https://github.com/DogeDuck/NFS-The-Run-LAN-Coop-Mode/blob/main/docs/SESSION-DE.md) · [Diagnose-Werkzeuge](https://github.com/DogeDuck/NFS-The-Run-LAN-Coop-Mode/blob/main/docs/DIAGNOSE.md) · [Änderungen und bekannte Fehler](https://github.com/DogeDuck/NFS-The-Run-LAN-Coop-Mode/blob/main/docs/CHANGELOG.md)

**Work in Progress.** Sichert eure Spielstände vor dem Test. In 2.2 kann der Gast nach dem Intro weit voraus sein. Beim lokalen Test brachte **Restart Event** beide wieder zusammen. Nutzt die Garage und meidet Tankstellen. QTEs, Kameras und die Steuerung nach der Pause können weiterhin Probleme machen. Das Zusammenspiel auf mehreren PCs bleibt zu prüfen.
