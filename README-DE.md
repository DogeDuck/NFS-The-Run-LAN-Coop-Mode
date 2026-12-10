# Installation mit Setup

[**TheRun-Coop-v0.7.20-TEST-Setup.exe**](https://github.com/DogeDuck/NFS-The-Run-LAN-Coop-Mode/releases/download/v0.7.20-TEST/TheRun-Coop-v0.7.20-TEST-Setup.exe) · Updates: im Launcher („Nach Updates suchen“)

# Neu in v0.7.20-TEST

Neue Einstellungen im Launcher: Fahrhilfen aus, Fotomodus immer, randloses Fenster, Host-Favoriten, Verbindung
prüfen und eine Sitzungsstatistik. Dazu alles aus der nicht einzeln erschienenen v0.7.19-TEST: aufgeräumter Paketordner,
Start ohne Konsolenfenster, Logo aus der eigenen Spielinstallation und Werkzeuge auf der Hilfe-Seite. Am Spiel
ändert sich nichts gegenüber v0.7.18-TEST. Noch nicht live getestet. Alle Änderungen und die bekannten Probleme
stehen in **PATCH-NOTES-DE.md** und in den Release-Notes auf GitHub.

# Installation — v0.7.20-TEST

1. Spiel und Server schließen. Auf jedem PC das eigene unterstützte Originalspiel und die benötigte LAN-Basismod installieren.
2. TheRun-Coop-v0.7.20-TEST-Setup.exe starten und den Spielordner wählen. Der Installer prüft bekannte Dateihashes, sichert geänderte Installationsdateien und erhält persönliche INIs. PowerShell7 wird bei Bedarf bereitgestellt. Spielstände werden nie zurückgespielt.
3. „The Run Co-op“ starten (Desktop, Startmenü, Paketordner oder Spielordner). Host / Beitreten / Solo wählen; Gäste geben die VPN-IPv4 des Hosts ein. Alle verwenden dieselbe Paketversion: [Radmin-Anleitung](RADMIN-DE.md).
4. Nur der Host startet die Story. Alle Garage-Fenster geöffnet lassen, damit die Autowahl erhalten bleibt. Der Host-QTE-Helfer startet automatisch. Falls nötig freundbezogene Regeln für TCP25211/25212 und UDP25200/25214 auf den betreffenden PCs anlegen: im Launcher auf der Hilfe-Seite „Firewall für Partner freigeben“.
5. Updates holt der Launcher („Nach Updates suchen“) oder eine neue Setup.exe. Weitere Dateien im Paketordner sind ausgeblendet (Explorer: Ansicht → Einblenden → Ausgeblendete Elemente).

[Funktionen / Vorschau](README.md) · [Sitzung, Garage und Diagnose](SESSION-DE.md) · [Änderungen und bekannte Fehler](CHANGELOG.md)

Testversion: Gesamtpaket, QTE-Netztransport, neue Cutscene-/Lichtfunktionen und vollständige Vier-PC-Unterstützung sind noch nicht live bestätigt. Vorher Spielstand sichern. Der alte feste25-dB-Mix wird nicht angeboten.
