# Installation mit Setup

[**TheRun-Coop-v0.7.21-TEST-Setup.exe**](https://github.com/DogeDuck/NFS-The-Run-LAN-Coop-Mode/releases/download/v0.7.21-TEST/TheRun-Coop-v0.7.21-TEST-Setup.exe) · Updates: im Launcher („Nach Updates suchen“)

# Neu in v0.7.21-TEST

Aufgeräumtes Paket: Die Programmteile liegen jetzt in den Ordnern `app`, `docs`, `licenses` und `diagnostics`,
Bau- und Testdateien sind nicht mehr dabei, und es gibt keine .cmd-Dateien mehr. Die Diagnose startet über Knöpfe
im Launcher. Verknüpfungen für Launcher, Garage, Partner-Fenster und Autowahl stellt das Update auf den Starter
um. Alle Funktionen bleiben. Am Spiel ändert sich nichts gegenüber v0.7.18-TEST. Getestet am 14.12.2026 auf einem PC
(Update von v0.7.20-TEST, Start als Host), noch nicht mit zwei Spielern. Alle Änderungen und die bekannten
Probleme stehen in **docs\PATCH-NOTES-DE.md** und in den Release-Notes auf GitHub.

# Installation — v0.7.21-TEST

Voraussetzung auf jedem PC: das eigene unterstützte Originalspiel; Spiel und Server sind geschlossen. Die LAN-Basis richtet das Setup mit ein. Die Setup.exe liegt im Download neben dieser Anleitung oder ist oben verlinkt. Ist die Mod schon installiert, entfällt Schritt 1: Updates holt der Launcher (Schritt 4).

1. TheRun-Coop-v0.7.21-TEST-Setup.exe starten und den Spielordner wählen. Der Installer prüft bekannte Dateihashes, sichert geänderte Installationsdateien und erhält persönliche INIs. PowerShell7 wird bei Bedarf bereitgestellt. Spielstände werden nie zurückgespielt.
2. „The Run Co-op“ starten (Desktop, Startmenü, Paketordner oder Spielordner). Host / Beitreten / Solo wählen; Gäste geben die VPN-IPv4 des Hosts ein. Alle verwenden dieselbe Paketversion: [Radmin-Anleitung](https://github.com/DogeDuck/NFS-The-Run-LAN-Coop-Mode/blob/main/docs/RADMIN-DE.md).
3. Nur der Host startet die Story. Alle Garage-Fenster geöffnet lassen, damit die Autowahl erhalten bleibt. Der Host-QTE-Helfer startet automatisch. Falls nötig freundbezogene Regeln für TCP25211/25212 und UDP25200/25214 auf den betreffenden PCs anlegen: im Launcher auf der Hilfe-Seite „Firewall für Partner freigeben“.
4. Updates holt der Launcher („Nach Updates suchen“) oder eine neue Setup.exe. Weitere Dateien im Paketordner sind ausgeblendet (Explorer: Ansicht → Einblenden → Ausgeblendete Elemente).

Koop beenden, „Letzte Installation rückgängig“ und die Diagnose-Werkzeuge sind Knöpfe im Launcher auf der Seite „Hilfe und Reparatur“. Verknüpfungen auf die früheren .cmd-Dateien dafür funktionieren nicht mehr.

Der Paketordner liegt nach der Installation im Spielordner und heißt `TheRun-Coop-v<Version>`. Die weiteren Anleitungen liegen dort unter `TheRun-Coop-v<Version>\docs\` (ausgeblendet, siehe Schritt 4) und auf GitHub: [Funktionen / Vorschau](https://github.com/DogeDuck/NFS-The-Run-LAN-Coop-Mode) · [Sitzung, Garage und Diagnose](https://github.com/DogeDuck/NFS-The-Run-LAN-Coop-Mode/blob/main/docs/SESSION-DE.md) · [Diagnose-Werkzeuge](https://github.com/DogeDuck/NFS-The-Run-LAN-Coop-Mode/blob/main/docs/DIAGNOSE.md) · [Änderungen und bekannte Fehler](https://github.com/DogeDuck/NFS-The-Run-LAN-Coop-Mode/blob/main/docs/CHANGELOG.md)

Testversion: Gesamtpaket, QTE-Netztransport, neue Cutscene-/Lichtfunktionen und vollständige Vier-PC-Unterstützung sind noch nicht live bestätigt. Vorher Spielstand sichern. Der alte feste +25-dB-Mix wird nicht angeboten.
