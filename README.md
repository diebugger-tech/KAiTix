# KAiTix — Plan. Simulate. Document.

**Infrastruktur-Dokumentation & Showroom-Tool für Rechenzentrumsinfrastruktur**

[![License: AGPL-v3](https://img.shields.io/badge/License-AGPL%20v3-blue.svg)](https://www.gnu.org/licenses/agpl-3.0)
[![Python: 3.11+](https://img.shields.io/badge/Python-3.11+-green.svg)](https://www.python.org/)
[![Node: 20+](https://img.shields.io/badge/Node-20+-brightgreen.svg)](https://nodejs.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.136%2B-009688.svg)](https://fastapi.tiangolo.com/)
[![Svelte 5](https://img.shields.io/badge/Svelte-5.0-ff3e00.svg)](https://svelte.dev/)
[![SQLite](https://img.shields.io/badge/SQLite-3-blue.svg)](https://sqlite.org/)

KAiTix ist ein hochspezialisiertes Planungs-, Simulations- und Dokumentationswerkzeug für MSP-Techniker und IT-Teams. Es dient als Single Source of Truth für die visuelle Darstellung von Racks, PDU-Steckdosenbelegungen, Kabelverbindungen und USV-Dimensionierungen sowie für die Simulation von Ausfallszenarien (Blast Radius). Bei einem **Serverraum-Umbau** führt KAiTix durch Abklemmen und Wiederanklemmen jedes Kabelendes, mit Protokoll und Druckliste.

> [!NOTE]
> **Plan. Simulate. Document.**  
> KAiTix verzichtet bewusst auf Live-Monitoring (keine SNMP/API-Abfragen) oder Echtzeitdaten. Die Stärke von KAiTix liegt in der präzisen Modellierung und der Vorhersage von Was-wäre-wenn-Szenarien (z. B. kaskadierende Strom-/Netzwerkausfälle, Phasen-Ungleichgewicht oder USV-Redundanz).

---

## Schnellstart

**Als Desktop-App (Windows, Linux):** Installer unter
[Releases](https://github.com/diebugger-tech/KAiTix/releases/latest) herunterladen und
ausführen. Kein Python, kein Node, kein Container nötig. Schritte:
[Variante D](#variante-d--desktop-app-installer-windows-linux).

**Als Server im Netz (Container):**

```bash
git clone https://github.com/diebugger-tech/KAiTix.git
cd KAiTix
cp .env.example .env
podman compose up --build
```

Danach im Browser öffnen: **http://localhost:8080**

> [!IMPORTANT]
> Die App ist ausschließlich über **`http://localhost:8080`** erreichbar — nicht über `0.0.0.0`, `:8003`, `:3000` oder `:5175`. Das sind Bind-Adressen bzw. interne Ports (Container) oder der Dev-Server der manuellen Installation. Mehr dazu in der [Installationsanleitung](#installationsanleitung).

---

## Screenshots

![Landingpage](docs/screenshots/Landingpage.png)
*Landingpage — Serverraum-Infrastruktur. Dokumentiert & Simuliert.*

![Rack-Ansicht](docs/screenshots/Rack-Ansicht.png)
*Rechenzentrum Racks — Detaillierte Ansicht der Hardware, Rack-Belegung und PDU-Steckdosen*

![Topologie 3D](docs/screenshots/Topologie%203D.png)
*Topologie 3D — Interaktive 3D-Orbit-Ansicht mit Raycasting (klickbaren Geräten) und gebogenen 3D-Kabeln (Bezier Curves) zur rack-übergreifenden Visualisierung*

![USV-Auslegungsplanung](docs/screenshots/USV-Auslegungsplanung%20.png)
*USV-Auslegungsplanung — N+1 Simulator für Batterie- und Stromausfall-Szenarien*

![Runbook Orchestrator Planer](docs/screenshots/Runbook%20Orchestrator%20Planer%20.png)
*Runbook Orchestrator — Drag & Drop Planer für Shutdown- und Startup-Sequenzen*

![E-Plan Stromlaufplan](docs/screenshots/E-Plan.png)
*E-Plan — Dynamisch generierter allpoliger Stromlaufplan mit PDF-Export*

---

## Features & Funktionalitäten

### 1. Rack- & Geräte-Dokumentation
* **U-genaue Positionierung:** Geräte (Server, Switches, Firewalls, Kentix-Komponenten) mit präzisen U-Höhen, TDP-Werten und Seriennummern dokumentieren.
* **0U-PDU-Validierung:** Maximale PDU-Höhen- und Positionskontrolle (z. B. Ausschluss von 47HE-PDUs in 42HE-Racks; nur eine vertikale PDU pro Seite).

### 2. VM-Landschaft
* **Abhängigkeiten & Zuordnung:** Virtuelle Maschinen mit Host-Server-Zuordnung, Hypervisor-Typ und Abhängigkeitsgraph (`depends_on`).
* **Visualisierung:** Interaktives Graphen-Diagramm mit Bezier-Kurven. Hover-Effekt hebt direkte Vorgänger und Nachfolger hervor.

### 3. Runbook Orchestrator
* **Drag & Drop Planer:** Shutdown- und Startup-Sequenzen komfortabel via Weboberfläche in Layer einteilen.
* **Interaktives Protokoll:** Schritt-für-Schritt-Ausführung mit namentlichem Audit-Trail (Wer hat wann welchen Schritt abgehakt/zurückgenommen).
* **Startup auto-generiert:** Automatische Umkehrung eines Shutdown-Runbooks auf Knopfdruck.
* **Print-Laufzettel:** Für den RZ-Einsatz optimierte Druckansicht (PDF/Print) mit visuellen Rack Elevations und Checklisten.

### 4. USV-Simulation & Phasenlast-Berechnung
* **N+1 Dimensionierung:** Berechnung der minimalen Anzahl an USV- und Batteriemodulen, die für eine Autonomiezeit bei Phasenungleichgewicht (L1/L2/L3) erforderlich sind.
* **VDE Protokoll-Tab:** On-the-Fly Audit und Visualisierung von USV-Compliance-Status und Berechnungs-Historien direkt im Modal der Geräteansicht.
* **Phasenlasten:** Berechnung und Warnung bei Asymmetrie der Stromlasten über die drei Phasen (inklusive Phasen-Imbalance Widget).
* **Detail-Dimensionierung:** Korrekte Hochvolt-Strangspannungen und Entladeschluss-Faktoren für reale Kabel- und Sicherungsdimensionierung bei Ausfall-Szenarien.
* **Phase Optimizer Sprint:** `phase_optimizer.py` als Wrapper über `PhaseBalancer`
* **Neue Endpoints:** `POST /api/v1/power/phase/optimize/{rack_id}` und `/apply`
* **Frontend:** Imbalance-Badge, Optimizer-Button, Dropdown-Warn-Icon

### 5. Predictive Analytics & Konsistenz-Validierung
* **Konsistenz-Validator:** Erkennt vollautomatisch logische Doku-Fehler wie U-Slot-Überlappungen, fehlende Phasen-Zuordnungen für Stromverbraucher und Netzwerk-Port-Doppelbelegungen.
* **Kaskadierende Ausfälle (Blast Radius):** Was passiert, wenn ein Core-Switch oder eine PDU ausfällt?
* **Redundanz-Check:** Erkennung isolierter oder stromloser Server sowie mitgerissener VMs und betroffener Runbook-Sequenzen.

### 6. EPLAN CSV Import & Kabeltyp-Mapping
* **Kabelimport:** EPLAN-Kabelverbindungslisten komfortabel per CSV hochladen.
* **Spaltenzuordnung:** Flexibler Parser mit dynamischem Spaltenmapping und automatischer Normierung freier Kabeltypen (z. B. `LWL-LC` zu standardisierten Enum-Werten wie `LC-LC`).

### 7. Kabellisten-Export
* **Multi-Format-Export:** Download der Verkabelungsliste als CSV, XLSX (via `openpyxl`) oder ODS (via `odfpy`).

### 8. Stromlaufplan & Topologie
* **Grafische Darstellung:** Interaktiver 2D-SVG Topologie-Graph zur rack-übergreifenden Visualisierung **sowie eine 3D-Orbit-Ansicht (three.js)** für komplexe RZ-Standorte.
* **Allpoliger Stromlaufplan:** Darstellung der PDU- und USV-Verbindungspfade als SVG mit direktem PDF-Export. Normgerecht gezeichnet mit 4-poligen Leistungsschaltern (MCCB), voreilenden Neutralleitern zur Vermeidung von Sternpunktverschiebungen und korrekter DC-Batterieabsicherung.

### 9. UX & Interface Design
* **Slate & Emerald Dark Theme:** KAiTix nutzt eine hochkontrastige, augenschonende "Slate & Emerald" Farbpalette, die speziell auf die Anforderungen in dunklen RZ-Umgebungen und auf maximale Lesbarkeit bei dichten Datentabellen und Metriken ausgelegt ist.
* **Effiziente Filter:** Schnelle 2-Wege-Synchronisation von Standort-, Reihen- und Rack-Filtern zum sofortigen Wechseln zwischen Rechenzentren.
* **Virtuelle Maschinen & Topology UI:** Umfassend überarbeitete Sidebar-Ansichten und Suchfunktionen für schnelle Navigation.

### 10. Referenz & Lernbereich
* **IPv6 Referenz:** Integriertes Cheat-Sheet für das IPv6-Design (VLAN-Mapping, ULAs, IID-Berechnung), direkt abrufbar aus der Navigation.

### 11. Serverraum-Umbau & Kabeltyp-Katalog
* **Kabeltyp-Katalog:** Kabeltypen mit Kategorie und Anzahl Enden je Seite, z. B. Breakout QSFP+ → 4× SFP+. Pflege unter *Infrastruktur → Kabeltypen*.
* **Breakout-Kabel:** Jeder Strang eines Breakouts hat sein eigenes Ziel-Gerät und seinen eigenen Port.
* **Umbau begleiten:** Unter *Betrieb → Umbau* Racks wählen, Kabel je Gerät erfassen, Soll-Stand einfrieren, jedes Stecker-Ende abklemmen und nach dem Umbau am Soll-Port wieder anklemmen. Ein anderer Port geht nur mit Grund. Jede Buchung steht mit Name und Zeit im Protokoll. Im Rückbau gefundene, nicht dokumentierte Kabel lassen sich nachtragen; eine Druckliste dient als Arbeitsliste und Nachweis.
* **Details:** Ablauf, Regeln und Grenzen in [docs/umbau.md](docs/umbau.md).


---

## Architektur & Design-Prinzipien

KAiTix folgt einem bewusst einfachen und fokussierten Design. Diese Prinzipien sind **nicht verhandelbar** — sie schützen das Tool vor unnötiger Komplexität.

- **Intranet-Only** — keine Cloud, keine externen APIs, läuft vollständig im lokalen Netzwerk. Keine Internet-Exponierung vorgesehen.
- **Single-User** — kein Auth-System, kein Session-Management, kein Multi-User. Gedacht für einen Techniker / Admin im gesicherten Intranet.
- **Kein Live-Monitoring** — KAiTix dokumentiert und simuliert, liest aber keine Echtzeit-Daten aus. Kein SNMP-Polling, kein Live-Dashboard, keine automatischen Aktionen.
- **Plan. Simulate. Document.** — nicht überwachen, nicht automatisieren. Werte kommen aus der Datenbank, nicht von Geräten.

> [!IMPORTANT]
> KI-Agenten und Entwickler: Bitte **keine** Auth-Middleware, Session-Management, Multi-User-Features oder Echtzeit-Polling-Komponenten einbauen. Das wäre ein Bug, kein Feature.

---

## Tech Stack

* **Backend:** FastAPI, SQLAlchemy 2.0 (Async), Alembic, SQLite (aiosqlite)
* **Frontend:** Svelte 5 (Runes), SvelteKit (adapter-static), TypeScript, Tailwind, Three.js (für 3D-Visualisierung)
* **Deployment:** Podman/Docker (Single-Image Architektur)
* **Desktop-App:** Tauri 2 (Fenster), PyInstaller (Server ohne Python-Installation), Releases über GitHub Actions

---

## Installationsanleitung

**Welche Adresse öffne ich im Browser?**

| Variante | Browser-URL |
|---|---|
| A — Container (empfohlen) | **http://localhost:8080** |
| B — Manuelle Installation | http://localhost:5175 (API-Doku: http://localhost:8003/docs) |
| C, D — Desktop-App | eigenes Fenster, kein Browser nötig (intern http://127.0.0.1:8790) |

### VARIANTE A — Container (Empfohlen)

Mit Podman/Docker müssen Sie **weder Python noch Node noch SQLite lokal installieren**.
Alle Abhängigkeiten werden automatisch im Container installiert:

* Das **`Containerfile`** installiert Python 3, Node 22, nginx und baut Backend + Frontend.
* **`compose.yml`** baut das kompakte Single-Image für Backend, Frontend und SQLite.
* Beim allerersten Start werden automatisch Demo-Daten geladen (nur in eine leere DB).

#### Einzige Voraussetzung

Auf einem frischen System wird **nur die Container-Engine** benötigt — sie ist das einzige,
was sich nicht selbst installieren kann. Einmalig unter Ubuntu / Debian:

```bash
sudo apt update && sudo apt install -y podman podman-compose
```
*(Alternativ Docker Desktop. Podman wird empfohlen: rootless, kein privilegierter Daemon.)*

#### Starten in 3 Befehlen

> [!TIP]
> Jeden Befehl **einzeln** kopieren. Die Zeilen sind bewusst kommentarfrei, damit das
> Einfügen in zsh/bash sauber durchläuft (zsh meldet sonst `command not found: #`).

**1. Repository klonen**
```bash
git clone https://github.com/diebugger-tech/KAiTix.git
cd KAiTix
```

**2. Umgebungsvariablen kopieren** (Defaults reichen für den Erststart)
```bash
cp .env.example .env
```

**3. Stack bauen & starten** (rootless empfohlen; alternativ `docker compose up --build`)
```bash
podman compose up --build
```
> KAiTix nutzt ab sofort eine **robuste Single-Image-Architektur** (Multi-Stage Static Build). Backend (FastAPI) und Frontend (SvelteKit) laufen im selben Container und werden gemeinsam über uvicorn (Port 8003 intern) ausgeliefert. Das reduziert Overhead und verhindert Sync-Probleme zwischen mehreren Containern.

Danach ist die Anwendung im Browser erreichbar unter: **http://localhost:8080**

> [!IMPORTANT]
> Im Browser **`http://localhost:8080`** öffnen. **Nicht** `0.0.0.0` und **nicht** die
> internen Ports `:3000` (Frontend) oder `:8003` (Backend) — das sind containerinterne
> Adressen, die der Browser nicht erreicht (`ERR_CONNECTION_REFUSED`). Alles läuft
> gebündelt über Port **8080**.

Zugriff von einem anderen Rechner im LAN: `http://<IP-des-Servers>:8080` — dafür die Adresse
vorher in der `.env` bei `ALLOWED_ORIGINS` eintragen (z. B. `http://192.168.1.100:8080`).

> [!NOTE]
> Beim **ersten** Start werden automatisch Demo-Daten geladen (Racks, Geräte, VMs,
> Runbooks). Das passiert nur, solange die Datenbank leer ist — bestehende Daten werden
> nie überschrieben. Abschaltbar via `SEED_DEMO_DATA=false` in der `.env`.

**Nützliche Befehle** (jeweils einzeln einfügen):

| Befehl | Wirkung |
|---|---|
| `podman compose down` | Stoppen (Daten bleiben im Volume erhalten) |
| `podman compose down -v` | Stoppen **und** Datenbank-Volume löschen (Reset) |
| `podman compose logs -f` | Logs live verfolgen |
| `podman compose watch` | Auto-Rebuild bei Quelländerungen (Entwicklung) |

---

### VARIANTE B — Manuelle Installation (Linux/Mac/Windows)

Falls Sie die Anwendung direkt auf Ihrem System installieren und ausführen möchten.

#### Voraussetzungen
* **Python 3.11+**
* **Node 20+**

#### Installationsschritte

1. **Umgebungsvariablen anlegen**
   ```bash
   cp .env.example .env
   ```
   *Wichtig:* Die SQLite-Datenbank wird standardmäßig automatisch in `./data/kaitix.db` angelegt (`DATABASE_URL=sqlite+aiosqlite:///data/kaitix.db`).

2. **Python-Abhängigkeiten installieren**

   > **Hinweis für Ubuntu 24.04+ / Debian 12+:** Aufgrund von PEP 668 muss ein virtuelles Environment angelegt werden. Systemweises `pip install` wird blockiert.

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

3. **Datenbank-Migrationen ausführen (Alembic)**
   ```bash
   alembic upgrade head
   ```

4. **Node.js 20+ installieren (falls noch nicht vorhanden)**

   > **Hinweis für Ubuntu / Debian:** Node.js ist nicht im Standard-Repository enthalten. Verwenden Sie NodeSource:

   ```bash
   curl -fsSL https://deb.nodesource.com/setup_22.x | bash -
   sudo apt-get install -y nodejs
   ```

5. **Frontend einrichten & starten**
   ```bash
   cd frontend
   npm install
   npm run dev
   ```
   *(Das Svelte5-Frontend läuft standardmäßig unter http://localhost:5175)*

6. **Backend starten (in einem separaten Terminal, im Hauptverzeichnis)**
   ```bash
   source .venv/bin/activate
   uvicorn app.main:app --reload --port 8003
   ```
   *(Das FastAPI-Backend läuft unter http://localhost:8003, API-Doku unter http://localhost:8003/docs. Ohne `--port 8003` startet uvicorn auf 8000 — dann findet das Frontend die API nicht.)*

7. **Im Browser öffnen:** **http://localhost:5175**

   Die Oberfläche läuft über Vite (Port 5175), das alle `/api`-Aufrufe an das Backend auf Port 8003 weiterleitet.

> [!IMPORTANT]
> uvicorn meldet beim Start `Uvicorn running on http://0.0.0.0:8003`. `0.0.0.0` ist nur die Bind-Adresse
> („lausche auf allen Netzwerkschnittstellen") und **keine** Adresse für den Browser. Immer `localhost`
> (oder die IP des Rechners im LAN) verwenden.

#### Schnellstart mit make

Sind `.venv` und `frontend/node_modules` einmal eingerichtet (Schritte 1–5), reichen danach:

| Befehl | Wirkung |
|---|---|
| `make dev-all` | Backend + Frontend parallel starten |
| `make status` | Prüfen, was auf 8003/5175 läuft |
| `make stop` | Backend + Frontend beenden (auch wenn das Terminal schon zu ist) |
| `make restart-all` | Stoppen, aufräumen, neu starten |

Danach im Browser: **http://localhost:5175**

---

### VARIANTE C — Desktop-App aus dem Git-Checkout (Linux, für Entwicklung)

KAiTix als eigenes Fenster aus dem Checkout, mit Knopf **Nach Updates suchen**
(git fetch/pull). Gedacht, um neue Stände zwischen eigenen Rechnern zu ziehen.
Braucht git, Python und npm. Daten in `~/.local/share/kaitix/`.

```bash
sh desktop/install.sh
```

Danach im App-Menü **KAiTix** starten. Details, Updates und Grenzen:
[desktop/README.md](desktop/README.md).

---

### VARIANTE D — Desktop-App-Installer (Windows, Linux)

KAiTix als installiertes Programm mit eigenem Fenster. Läuft nur auf dem eigenen
Rechner (`127.0.0.1`), ohne Server im Netz. Python, Node und Git sind **nicht** nötig.

#### Herunterladen

Aus dem neuesten Release, ohne GitHub-Konto:

| System | Direkt-Download |
|---|---|
| Windows 10/11 | [KAiTix-windows-x64-setup.exe](https://github.com/diebugger-tech/KAiTix/releases/latest/download/KAiTix-windows-x64-setup.exe) |
| Debian, Ubuntu, Mint | [KAiTix-linux-amd64.deb](https://github.com/diebugger-tech/KAiTix/releases/latest/download/KAiTix-linux-amd64.deb) |
| andere Linux | [KAiTix-linux-x86_64.AppImage](https://github.com/diebugger-tech/KAiTix/releases/latest/download/KAiTix-linux-x86_64.AppImage) |

Im Terminal (Linux):

```bash
cd ~/Downloads
wget https://github.com/diebugger-tech/KAiTix/releases/latest/download/KAiTix-linux-amd64.deb
```

<details>
<summary>Testversion aus einem Pull Request (vor dem Release)</summary>

Jeder Build eines Pull Requests hängt die Installer 7 Tage lang an den Lauf. Das braucht
eine Anmeldung bei GitHub:

1. Unter *Actions → Desktop-Apps* den Lauf öffnen, links **Summary**, ganz unten
   *Artifacts*: `kaitix-windows` oder `kaitix-linux` herunterladen (ZIP).
2. ZIP entpacken. Die Installer liegen danach im Ordner `kaitix-windows` bzw.
   `kaitix-linux`; apt braucht den Pfad dorthin:
   `sudo apt install ~/Downloads/kaitix-linux/KAiTix-linux-amd64.deb`

Im Terminal mit angemeldetem `gh`:
`gh run download <Lauf-Nummer> -R diebugger-tech/KAiTix -n kaitix-linux -D ~/Downloads/kaitix-linux`

</details>

#### Windows 10/11

1. `KAiTix-windows-x64-setup.exe` herunterladen.
2. Doppelklick. Erscheint „Der Computer wurde durch Windows geschützt“ (SmartScreen):
   **Weitere Informationen → Trotzdem ausführen**. Der Installer ist noch nicht signiert.
   - Windows 10: Das reicht, eine härtere Sperre gibt es dort nicht.
   - Windows 11 mit eingeschalteter **Intelligenter App-Steuerung** (Windows-Sicherheit →
     App- & Browsersteuerung): Sie blockiert unsignierte Programme ganz, auch für
     Administratoren. Bis zur Signatur hilft nur, sie auszuschalten.
   - Firmengeräte mit AppLocker/WDAC: Freigabe durch die IT nötig.
3. Installieren. Es sind keine Administratorrechte nötig, KAiTix wird nur für den
   eigenen Benutzer installiert.
4. Auf der letzten Seite ist **Desktop-Verknüpfung erstellen** angehakt: KAiTix liegt
   dann mit Icon auf dem Desktop und im Startmenü.

Daten: `%APPDATA%\kaitix\` (Datenbank `kaitix.db`, Sicherungen, `server.log`).

#### Linux: Debian, Ubuntu, Mint

```bash
sudo apt install ~/Downloads/KAiTix-linux-amd64.deb
```

`apt` braucht den Pfad zur Datei (`./` nur, wenn man im selben Ordner steht). Oder
Doppelklick auf das `.deb`: das App Center zeigt „Möglicherweise unsicher“ (gilt für
jedes Paket außerhalb des Stores), dann **Installieren**.

Danach **KAiTix** im App-Menü öffnen.

#### Linux: andere Distributionen (AppImage)

```bash
chmod +x ~/Downloads/KAiTix-linux-x86_64.AppImage
~/Downloads/KAiTix-linux-x86_64.AppImage
```

Daten unter Linux: `~/.local/share/kaitix/`.

Beim ersten Start legt KAiTix unter Linux einmal eine Verknüpfung mit Icon auf den
Schreibtisch (`~/Schreibtisch/KAiTix.desktop`). Wer sie löscht, bekommt sie nicht wieder.
Zeigt Ubuntu Icons auf dem Schreibtisch nicht an: KAiTix im App-Menü starten,
Rechtsklick auf das Dock-Icon, **An Dash anheften**.

#### Was beim ersten Start passiert

- KAiTix legt die Datenbank an und lädt Demo-Daten. Das dauert einige Sekunden.
- Eigene Daten übernehmen: vor dem ersten Start eine vorhandene `kaitix.db` (z. B.
  `data/kaitix.db` aus einer anderen Installation) in den Datenordner kopieren.
  Ausstehende Migrationen laufen beim Start, vorher wird gesichert.

**ⓘ oben rechts** („Über KAiTix“): Version, Datenordner, Nach Updates suchen, **Fehler
melden** und **Idee vorschlagen** (GitHub-Formular mit vorausgefüllter Version), Änderungen,
Anleitung.

Bedienung, Grenzen und wie Releases entstehen: [desktop/tauri/README.md](desktop/tauri/README.md).

---

## Update einer bestehenden Installation

Die Datenbank `data/kaitix.db` liegt **nicht** im Repository. Jeder Rechner hat seine eigene
Datenbank und braucht nach einem Update die neuen Migrationen.

**Desktop-App (Variante C und D):** **ⓘ oben rechts → Nach Updates suchen** (auch unten in
der Seitenleiste).

- Variante C holt die neuen Commits und baut neu.
- Variante D fragt beim Klick GitHub nach dem neuesten Release und zeigt die Installer
  zum Herunterladen. KAiTix schließen, Installer ausführen. Die Daten bleiben, vor
  Migrationen sichert KAiTix die Datenbank.

> [!WARNING]
> Vor jedem Update die Datenbank sichern. Migrationen ändern das Schema; zurück geht es nur
> über die Sicherung.

### Update — Variante A (Container)

Jeden Befehl einzeln einfügen:

```bash
cd KAiTix
```
```bash
cp data/kaitix.db data/kaitix.db.bak
```
```bash
git pull
```
```bash
podman compose up --build
```

Die Migrationen laufen beim Containerstart automatisch (`scripts/db_init.py` führt
`alembic upgrade head` aus). Bestehende Daten bleiben erhalten.

### Update — Variante B (manuell)

```bash
cd KAiTix
cp data/kaitix.db data/kaitix.db.bak
git pull
source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
cd frontend && npm install && cd ..
make restart-all
```

Ohne `alembic upgrade head` fehlen neue Tabellen und Spalten; betroffene Seiten melden dann
einen Serverfehler (500).

Kurzform in der nix-shell mit aktivem venv: `make update` (pullt den aktuell ausgecheckten
Branch, installiert Python- und Frontend-Abhängigkeiten und migriert; `make update BRANCH=main`
wechselt vorher auf `main`). Danach `make restart-all`.

`make dev` und `make dev-all` brechen mit einer Meldung ab, wenn die Datenbank nicht auf dem
Migrationsstand des Codes ist (überspringen mit `SKIP_DB_CHECK=1`).

### Update — Variante D (Installer)

KAiTix vorher schließen. Datenbank, Sicherungen und Einstellungen bleiben erhalten; stehen
Migrationen an, sichert KAiTix die Datenbank beim nächsten Start automatisch.

Ob es etwas Neues gibt: in KAiTix **ⓘ oben rechts → Nach Updates suchen**.

**Linux (.deb):**

```bash
cd ~/Downloads
wget -O KAiTix-linux-amd64.deb https://github.com/diebugger-tech/KAiTix/releases/latest/download/KAiTix-linux-amd64.deb
sudo apt install ./KAiTix-linux-amd64.deb
```

Meldet apt „ist schon die neueste Version“, obwohl neu installiert werden soll (z. B. nach
einer Testversion mit gleicher Nummer): `sudo apt install --reinstall ./KAiTix-linux-amd64.deb`

**Linux (AppImage):** neue Datei herunterladen, die alte ersetzen, `chmod +x` wie bei der
Installation.

**Windows (PowerShell):**

```powershell
$datei = "$env:USERPROFILE\Downloads\KAiTix-windows-x64-setup.exe"
Invoke-WebRequest https://github.com/diebugger-tech/KAiTix/releases/latest/download/KAiTix-windows-x64-setup.exe -OutFile $datei
Start-Process $datei
```

Oder den Installer im Browser herunterladen und per Doppelklick starten. Er installiert
über die vorhandene Version; SmartScreen fragt wie beim ersten Mal.

### Einen Feature-Branch vor dem Merge testen

```bash
cp data/kaitix.db data/kaitix.db.bak
git fetch origin
git switch <branch>
```

Danach dieselben Schritte wie oben ab `pip install` (bzw. `podman compose up --build`).

Zurück auf `main`: erst `git switch main`, dann die Sicherung zurückkopieren
(`cp data/kaitix.db.bak data/kaitix.db`). Die Datenbank kennt sonst Migrationen, die es auf
`main` noch nicht gibt, und `alembic upgrade head` bricht ab.

---

## Demo-Daten laden (Seeding)

Um KAiTix mit Beispieldaten zu testen (2 Racks, 8 Geräte, 6 VMs, 2 Runbooks), führen Sie folgendes Skript aus:

```bash
# Mit aktivem venv und konfigurierten Datenbank-Zugangsdaten in .env:
PYTHONPATH=. python3 scripts/seed_testdata.py
```

---

## Makefile-Referenz (Lokale Entwicklung)

| Befehl | Beschreibung |
|---|---|
| `make dev` | Backend starten (Port 8003) |
| `make dev-frontend` | Frontend starten (Port 5175) |
| `make dev-all` | Backend + Frontend parallel starten |
| `make stop` | Backend + Frontend beenden |
| `make stop-backend` | Nur Backend beenden |
| `make stop-frontend` | Nur Frontend beenden |
| `make restart-all` | Stoppen, aufräumen, `dev-all` neu starten |
| `make status` | Service-Status (Ports, venv, nix-shell) anzeigen |
| `make install` | Python- und Frontend-Abhängigkeiten installieren (in nix-shell) |
| `make update` | Aktuellen Branch pullen (`BRANCH=main` möglich), dann `install` + `migrate-apply` |
| `make test` | `pytest` ausführen |
| `make lint` | Code mit `ruff` und `mypy` prüfen |
| `make format` | Code mit `ruff` formatieren |
| `make migrate-create message="..."` | Neue Alembic-Datenbankmigration erstellen |
| `make migrate-apply` | Alembic-Migrationen auf Datenbank anwenden |
| `make db-shell` | Datenbank-Shell öffnen |
| `make clean` | Temporäre Dateien (Caches, `__pycache__`, Backups) entfernen |
| `make clean-bak` | Nur `*.bak`-Dateien entfernen |
| `make check-branch` | Prüfen, ob auf einem erlaubten Branch gearbeitet wird |
| `make -n <target>` | Dry-Run: zeigt die Befehle eines Targets, ohne sie auszuführen |

**Browser-URLs (lokale Entwicklung):** UI http://localhost:5175 · API-Doku http://localhost:8003/docs

**Andere Ports**, z. B. für eine zweite Instanz aus einem Git-Worktree parallel zur ersten:

```bash
make dev-all BACKEND_PORT=8013 FRONTEND_PORT=5185
```

Vite leitet `/api` dann automatisch an das Backend auf `BACKEND_PORT` weiter.

---

## Lizenz

[AGPL-3.0](LICENSE) — Freie Nutzung im eigenen Unternehmen. Modifikationen, die als SaaS betrieben werden, müssen unter der gleichen Lizenz veröffentlicht werden.
