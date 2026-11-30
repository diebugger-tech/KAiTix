# AGENTS.md — KAiTix
> Regeln und Wegweiser für Coding-Agenten (Claude Code, Codex, Goose, opencode).
> Aktueller Stand und offene Punkte: `AGENT.md`. Bedienung und Installation: `README.md`.

## Was KAiTix ist

**Plan. Simulate. Document.** Werkzeug für MSP-Techniker zur Dokumentation von
Rechenzentrums-Infrastruktur: Racks, Geräte, Kabel, PDU-Belegung, USV-Dimensionierung,
Ausfall-Simulation (Blast Radius), Runbooks und Serverraum-Umbauten.

- **Intranet-Only:** keine Cloud, keine externen APIs, keine Internet-Exponierung.
- **Single-User:** eine Instanz, ein Team, kein Login.
- **Kein Live-Monitoring:** Werte kommen aus der Datenbank, nie von Geräten.
  Simulation ist reine Berechnung auf dokumentierten Daten.
- Kentix und andere Geräte: nur die physische Installation dokumentieren.
- Vorgänger: ServerFlow (sync CLI). Dessen Dateien sind nur noch Referenz für
  Domänenwissen.

### HARDREGEL: niemals einbauen
- ❌ Auth-Middleware (JWT, OAuth, Basic-Auth, SSO)
- ❌ Session-Management (Cookies, Server-Side Sessions)
- ❌ Multi-User, Rollen, Permissions
- ❌ WebSockets oder Polling-Loops
- ❌ Externe API-Calls zur Laufzeit (SNMP, REST an Geräte)
- ❌ Live-Dashboards mit Auto-Refresh

**Einzige Ausnahme** (Andreas, 2026-11-28): Im installierten Desktop-Paket fragt
„Nach Updates suchen“ **nur beim Klick** `api.github.com/repos/diebugger-tech/KAiTix/releases/latest`
(`frontend/src/lib/desktopRelease.ts`). Keine Prüfung im Hintergrund, kein
automatischer Download.

### ADR: Livedaten-Mustererkennung gehört nicht zu KAiTix
Messverläufe, ML und Predictive auf Livedaten leben im Projekt CabellistPro. KAiTix
sammelt per Design keine Zeitreihen. Die Grenze ist eine bewusste Entscheidung, keine
technische Hürde.

## Arbeitsregeln

### Verboten
```
❌ DB-Migrationen ohne Review anwenden; Migrationsdateien erzeugen ja, ausführen macht Andreas
❌ Bestehende Migrationsdateien ändern (einmal generiert = unveränderlich)
❌ Force-Push auf main oder develop; direkter Push auf main
❌ git add -A / git add . — nur eigene Dateien einzeln stagen
❌ data/, .env, .key-Dateien, Secrets committen; Binärdateien > 1 MB committen
❌ git reset --hard ohne Sicherung
❌ Tests löschen oder abschwächen, damit sie grün werden
❌ Bilder in docs/screenshots/ ändern oder deren Verweise in Dokus entfernen
❌ pip install global oder außerhalb der venv
```

### Vor jedem Task
1. `git branch --show-current` und `git status`: keine fremden offenen Änderungen.
2. Arbeit auf einem Feature-Branch (`feature/<thema>`), Merge nur per PR nach Review.
3. `pytest tests` ist grün (außer der Task behebt genau den roten Test).

### Commits
Conventional Commits, deutsch, Imperativ: `feat(umbau): …`, `fix(desktop): …`,
`docs: …`, `chore: …`, `refactor: …`, `test: …`. Überschrift unter 72 Zeichen, Body bei
größeren Änderungen. Kein pre-commit-Hook; vorher `make format` und `make lint`.

### Befunde außerhalb des Auftrags
In `docs/agent-befunde.md`: Fundstelle Pflicht, kein Lösungsvorschlag, höchstens 5 je
Phase. Danach im Auftrag weiterarbeiten.

## Stack und Konventionen

- **Backend:** FastAPI, SQLAlchemy 2 async (`select()`-Stil), aiosqlite, Alembic mit
  `render_as_batch`, Pydantic v2, 100 % Type Hints. Domänen unter `app/domains/<name>/`
  (models, schemas, services, router).
- **SQLite:** kein `with_for_update`. Gleichzeitigkeit über bedingtes
  `UPDATE … WHERE status = erwartet` und rowcount.
- **NOT-NULL-Spalten in Migrationen** brauchen `server_default`, wenn die Tabelle Zeilen hat.
- **Fehler:** zentrale Exception-Handler, keine Stacktraces an den Client.
- **Frontend:** SvelteKit (adapter-static), Svelte 5 Runes, TypeScript, Tailwind,
  lucide. Kein `...props`-Spread in Layout-Komponenten (SSR). three.js nur in `onMount`,
  Aufräumen in `onDestroy`.
- **Eine Quelle statt zweitem State:** Werte, die mehrere Stellen brauchen, zentral halten
  (Beispiele: `topologyColors.ts`, Regeln in `app/domains/umbau/regeln.py`).
- **Tests:** `pytest tests` (asyncio_mode=auto, httpx.AsyncClient). Das alte
  `test_pdus.py` im Wurzelordner braucht eine laufende DB, daher `tests` angeben.
- **Prüfen vor dem Commit:** `make lint` (ruff + mypy), Frontend `npm run check` und
  `npm run build`.

## Wegweiser für die Domänen

| Bereich | Code | Hinweise |
|---|---|---|
| Racks, Geräte, PDUs, VMs | `app/domains/hardware/` | 1 PDU je 0U-Seite (`_check_side_conflict`); `min_rack_hoehe` gegen `rack.hoehe_u`; 0U-Spalte im Rack-Diagramm immer in voller Rackhöhe; Hardware-Katalog als JSON (`hardware_types.json`) |
| Kabel, Interfaces, Kabeltypen | `app/domains/cabling/` | Port-Wahrheit sind `cables.von_*`/`nach_*` als Text; `typ` kommt aus `kabeltypen.alt_typ`; Breakout: bei `enden_b > 1` tragen genau `enden_b` Stränge (`cable_strands`) das Ziel |
| USV, Strom, VDE-Audit | `app/domains/power/` (`services/usv_calc.py`, `routers/usv.py`) | `/usv/simulate`, `/usv/simulate/fault`, `/usv/audit/{id}`; Rack-PDUs mit CEE-16A-3P brauchen 3P+N-Absicherung (C16A) gegen Sternpunktverschiebung; bei Strangausfall (N-1) tragen die übrigen Stränge die volle Last |
| E-Plan-Stromlaufplan | `frontend/src/routes/(app)/eplan/` | normgerecht: MCCB 3P+N, Bypass mechanisch verriegelt, Rack-Abgänge als RCBO Typ B 30 mA C16A, DC-Trenner NH00 125 A gG 440 VDC |
| Simulation (Blast Radius) | `app/domains/simulation/` | nur Berechnung, keine Live-Daten |
| Runbooks | `app/domains/runbooks/` | Checklisten für Techniker, keine Automation |
| Netz, IPAM | `app/domains/network/` | GET-only |
| Import, Export, PDF | `app/domains/import_export/` | EPLAN-Parser `services/eplan_parser.py`; Exporte CSV/XLSX/ODS in `services/exports/`; PDFs mit reportlab |
| Serverraum-Umbau | `app/domains/umbau/` | **vor Änderungen `docs/umbau.md` lesen**; Regeln in `regeln.py` gelten für Anzeige und Server; Soll ist Textkopie, der Umbau schreibt nicht in `cables`; Strom gehört nicht dazu |
| Desktop-App | `app/domains/desktop/`, `desktop/` | siehe unten |

### Desktop-App
- **Git-Checkout (Linux):** `desktop/README.md`. `desktop/kaitix_desktop.py` startet
  uvicorn auf 127.0.0.1:8790, sichert die DB vor Migrationen, Update per git
  (`/desktop/update/*`, nur mit `KAITIX_DESKTOP_REPO`, nur 127.0.0.1, Header
  `X-KAiTix-Update`, lokale Origin, feste Befehle).
- **Installer (Linux .deb/AppImage, Windows .exe):** `desktop/tauri/README.md`. Tauri 2
  (`desktop/tauri`) startet den PyInstaller-Server `desktop/kaitix_server.py`
  (`desktop/pakete`) mit einer Kennung je Start und öffnet nur diesen. Der Server setzt
  `KAITIX_DESKTOP_VERSION` (Paket-Modus) und `KAITIX_DATEIEN_DIR` (JSON-Dateien in den
  Datenordner). Releases: Tag `desktop-vX.Y.Z` → `.github/workflows/desktop.yml`.
- In beiden Modi: `TrustedHostMiddleware` nur für 127.0.0.1/localhost (DNS-Rebinding).
- „Über KAiTix“ (`$lib/components/AppInfo.svelte`, Links in `$lib/appInfo.ts`): Version,
  Datenordner, Updates, GitHub-Formulare `.github/ISSUE_TEMPLATE/fehler.yml` und `idee.yml`.
  Die Feld-IDs der Formulare werden per URL vorausgefüllt; beim Umbenennen beide Seiten ändern.

## Ports und Make

- Backend `8003` (`make dev`), Frontend `5175` (`make dev-frontend`), beides `make dev-all`.
- Zweite Instanz: `make dev-all BACKEND_PORT=8013 FRONTEND_PORT=5185`.
- Container: Host `8080`. Desktop-App: `8790`.
- `make help` listet alle Targets: `update`, `check-db`, `test`, `lint`, `format`,
  `migrate-create message='…'`, `migrate-apply`, `restart-all`, `stop`, `status`, `clean`.

## Bekannte Bugs

| Bug | Ursache | Status |
|---|---|---|
| Internal Server Error auf /hardware bei voller Platte | `hardware_types.json` lässt sich nicht schreiben | bekannt |
| USV-Kalkulation rechnet alle Rack-Geräte der USV zu | Filter nur über `rack_id`, nicht über den Stromkreis | bekannt; Weg: Join `distribution_circuits → panels → usv_unit_id` |
| mypy: 5 Meldungen in `simulation/services.py`, `virtual_machines.py`, `cabling/services.py` | implizites Optional, fehlende Annotation | bekannt |
