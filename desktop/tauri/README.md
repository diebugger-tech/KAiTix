# KAiTix-Installer für Linux und Windows

KAiTix als installierbare Desktop-App (Muster: GoTV `desktop/tauri`). Weder Python noch
Git noch npm sind auf dem Zielrechner nötig.

- **Tauri 2** (`desktop/tauri`) öffnet das Fenster. Linux nutzt WebKitGTK, Windows
  WebView2 (bei Windows 10/11 vorhanden).
- **KAiTix-Server** (`desktop/kaitix_server.py`): PyInstaller packt ihn mit Backend,
  gebauter Oberfläche und Migrationen zu einem Ordner (`desktop/pakete`). Die App legt
  ihn als Ressource bei und startet ihn auf `127.0.0.1:8790`.

## Herunterladen und installieren

Releases: https://github.com/diebugger-tech/KAiTix/releases

| System | Datei | Installieren |
|---|---|---|
| Windows 10/11 | `KAiTix-windows-x64-setup.exe` | Ausführen. Installiert für den eigenen Benutzer, ohne Administratorrechte. |
| Debian, Ubuntu | `KAiTix-linux-amd64.deb` | `sudo apt install ./KAiTix-linux-amd64.deb` |
| andere Linux | `KAiTix-linux-x86_64.AppImage` | `chmod +x KAiTix-linux-x86_64.AppImage` und starten |

[Code signing policy](../../CODE_SIGNING_POLICY.md) (Signatur der Windows-Dateien über die
SignPath Foundation, Antrag noch offen) · [Privacy policy](../../PRIVACY.md)

Die Installer sind **nicht signiert**:

- Windows zeigt beim ersten Start „Der Computer wurde durch Windows geschützt“
  (SmartScreen). Weiter mit **Weitere Informationen → Trotzdem ausführen**.
- Ist unter Windows 11 die **Intelligente App-Steuerung** an (Windows-Sicherheit → App- &
  Browsersteuerung), blockiert sie unsignierte Programme ganz, auch für Administratoren.
  Dann hilft erst die Signatur. Firmengeräte mit AppLocker/WDAC brauchen eine Freigabe
  durch die IT.
- Linux fragt nicht nach.

## Daten

| System | Ordner |
|---|---|
| Linux | `~/.local/share/kaitix/` |
| Windows | `%APPDATA%\kaitix\` |

Im Ordner liegen:

- `kaitix.db`: die Datenbank
- `sicherungen/`: Kopien der Datenbank vor Migrationen, die letzten 10
- `server.log`
- `hardware_types.json` und `cable_color_rules.json`

Bei einer neuen Datenbank lädt KAiTix Demo-Daten. Wer leer starten will, legt vor dem
ersten Start eine eigene `kaitix.db` in den Ordner, zum Beispiel aus `data/kaitix.db`.

Deinstallieren lässt die Daten stehen.

## Bedienung

- Desktop-Icon: Windows über das Häkchen **Desktop-Verknüpfung erstellen** am Ende des
  Installers (standardmäßig an). Linux: beim ersten Start einmal `KAiTix.desktop` auf
  den Schreibtisch (Icon `kaitix.png` im Datenordner, unter GNOME als vertrauenswürdig
  markiert). Gelöscht bleibt gelöscht (Markierung `desktop-verknuepfung` im Datenordner).
- Exporte (PDF, Excel, CSV) landen im Download-Ordner und öffnen sich danach.
- Links nach außen öffnet der System-Browser.
- Schließen beendet auch den Server.
- Die App öffnet nur ihren eigenen Server. Sie gibt ihm bei jedem Start eine neue
  Kennung mit und prüft sie. Ist Port 8790 belegt, startet sie nicht und sagt das.
  Ein anderer Port geht über die Umgebungsvariable `KAITIX_DESKTOP_PORT`, z. B. `8795`.
- Links nach außen öffnet nur der System-Browser, und nur `http(s)`. Downloads werden nur
  von KAiTix selbst angenommen.

## Updates

**Nach Updates suchen** (ⓘ oben rechts oder unten in der Seitenleiste) fragt beim Klick einmal
`api.github.com` nach dem neuesten Release, nie im Hintergrund. Ist eines neuer als die
installierte Version, zeigt KAiTix die Installer zum Herunterladen.

1. Den passenden Installer herunterladen.
2. KAiTix schließen.
3. Den Installer ausführen.

Die Daten bleiben erhalten. Stehen Migrationen aus, sichert KAiTix die Datenbank vorher.

## Release erstellen

Der Workflow `.github/workflows/desktop.yml` baut Linux und Windows und legt das Release
„KAiTix Desktop X.Y.Z“ an.

```bash
git tag desktop-v0.1.0
git push origin desktop-v0.1.0
```

- Alternativ: unter *Actions → Desktop-Apps → Run workflow* eine Version eingeben.
- Das Release entsteht als Entwurf und wird erst veröffentlicht, wenn beide Builds
  geklappt haben. Ein fehlgeschlagener Build hinterlässt einen Entwurf; nach dem Fix
  den Workflow erneut starten.
- Pull Requests, die `desktop/` oder den Workflow ändern, bauen nur. Die Installer
  hängen als Artefakte am Lauf, 7 Tage lang.
- Jedes Release bekommt die Installer zusätzlich mit festen Namen (Tabelle oben). Der
  Update-Knopf verlinkt `releases/latest/download/<Name>`.

## Lokal bauen (Linux)

```bash
# 1. Oberfläche
cd frontend && npm ci && npm run build && cd ..

# 2. Server (Python 3.13 mit Shared Library, z. B. /usr/bin/python3).
#    In einer Nix-Shell vorher PYTHONPATH und _PYTHON_SYSCONFIGDATA_NAME leeren.
sh desktop/pakete/server-bauen.sh /usr/bin/python3
desktop/pakete/dist/kaitix-server/kaitix-server --port 8799 --daten /tmp/kaitix-test

# 3. App (braucht WebKitGTK 4.1; auf diesem Rechner über nix-shell)
cd desktop/tauri
nix-shell -p pkg-config webkitgtk_4_1 gtk3 libsoup_3 openssl glib cairo pango \
  gdk-pixbuf atk harfbuzz librsvg --run 'cargo build'
```

Den Windows-Installer baut nur die CI.

## Aufbau

| Datei | Zweck |
|---|---|
| `desktop/tauri/src/main.rs` | Server starten, Fenster, Links, Downloads, Beenden |
| `desktop/tauri/tauri.conf.json` | Paketname, Version (in der CI aus dem Tag), Ziele `deb`, `appimage`, `nsis` |
| `desktop/tauri/static/index.html` | Startseite „KAiTix startet …“ und Fehleranzeige |
| `desktop/kaitix_server.py` | Datenbank sichern und migrieren, Demo-Daten, uvicorn |
| `desktop/pakete/kaitix-server.spec` | PyInstaller (onedir) |
| `desktop/pakete/requirements-paket.txt` | Laufzeit-Pakete, Versionen aus `requirements.txt` |
| `frontend/src/lib/desktopRelease.ts` | Update-Prüfung gegen GitHub |

## Grenzen

- Kein macOS.
- Kein automatisches Update. Installiert wird von Hand.
- Unter Windows läuft der Server weiter, wenn die App abstürzt. Dann im Task-Manager
  `kaitix-server` beenden, sonst meldet der nächste Start „Port belegt“. Unter Linux
  endet er mit der App.
- Je Rechner eine eigene Datenbank.
