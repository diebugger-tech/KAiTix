# KAiTix — AGENT.md
*Letztes Update: 2026-11-28*

Stand, offene Punkte und Erfahrungen. Regeln für Agenten: `AGENTS.md`. Bedienung und
Installation: `README.md`.

## Projekt

Intranet-only, Single-User: Dokumentation und Simulation von Rechenzentrums-Infrastruktur
(Racks, Kabel, PDUs, USV), Runbooks und Serverraum-Umbauten. Kein Monitoring, keine
Echtzeit-Daten, keine Automation.

| Komponente | Technik |
|---|---|
| Backend | FastAPI, async SQLAlchemy 2 + aiosqlite, Alembic |
| Frontend | SvelteKit (adapter-static), Svelte 5, TypeScript, Tailwind |
| Datenbank | SQLite (`data/kaitix.db`, nicht im Repo) |
| Betrieb | Container (Podman, Port 8080), manuell (8003/5175), Desktop-App (8790) |
| Desktop | Tauri 2 + PyInstaller (Installer), Git-Checkout-Launcher (Linux) |

Pfad `~/Projekte/aktiv/KAiTix` (Hauptordner auf `develop`, nicht für Agenten-Arbeit;
Features in eigenen Worktrees `~/Projekte/aktiv/KAiTix-<thema>`).

## Ausführungsmodell

- Andreas reviewt Pläne, bevor ausgeführt wird; nach jeder Änderung Verifikation.
- Bestehende Funktionen bleiben erhalten.
- Migrationen: Datei erzeugen und zeigen; ausführen macht Andreas
  (`/home/andreas/Projekte/aktiv/KAiTix/.venv/bin/alembic upgrade head`).
- Push, Merge und Releases nur auf Zuruf.

## Stand 2026-11-28

| Branch | Inhalt | Zustand |
|---|---|---|
| `main` | Serverraum-Umbau (PR #2): Kabeltyp-Katalog, Breakouts, Umbau mit Nachtrag und Druckliste | gemergt; `develop` hängt hinter `main` |
| `feature/umbau-pdf` | Umbau-Liste als PDF (`GET /umbau/{id}/pdf`, Knopf „PDF“) | committet, nicht gepusht |
| `feature/desktop` | Desktop-App aus dem Git-Checkout mit „Nach Updates suchen“ | gepusht; Test auf dem Notebook offen |
| `feature/desktop-pakete` | Installer Linux/Windows (Tauri + PyInstaller), Release-Workflow | committet, nicht gepusht; erstes Release `desktop-v0.1.0` offen |

- Migration `d4ed62bc8ae1` (Umbau: Nachtrag, Position, Länge) lief noch auf keiner
  echten DB. Die Desktop-Apps führen sie beim Start aus, nach Sicherung.

## Offene Punkte (priorisiert)

### Entscheidung nötig (Fachregeln Umbau)
Andreas hat festgelegt: freie B-Enden eines Breakouts sind normal; ein Umbau darf mit
offenen Seiten abgeschlossen werden (Inbetriebnahme regelt das Runbook). Der Code sagt
noch etwas anderes:
- `regeln.unvollstaendig` meldet „B-Enden fehlen (x von n Strängen)“ und sperrt das Einfrieren.
- `umbau_uebergang_sperrgrund` sperrt „abgeschlossen“, solange Enden gesteckt oder abgeklemmt sind.

### Als Nächstes
- Notebook-Test `feature/desktop`, dann Merge.
- `feature/desktop-pakete` pushen, PR (der Workflow baut dabei Linux und Windows),
  danach Tag `desktop-v0.1.0`.
- Codex-Analyse des Umbaus (Kabel mit zwei Enden, Papier/PDF) auswerten.
- USV-Audit im Frontend: Backend `GET /usv/audit/{id}` ist da, die Ansicht im
  USV-Bereich fehlt (Tab „Protokoll“ mit `usv_calculations` und VDE-Audit).

### Backlog
- Patch-Panel-Trace: Kabelverfolgung Switch → Patch → Server als eigene Funktion.
- USV-Vorlagen (Wöhrle 40 kW, Eaton 93PM …) als `usv_units` in die DB, damit sie im
  E-Plan wählbar sind; USV-Dropdown im E-Plan.
- Wöhrle-LFP-Strangspannung ist ein Platzhalter (400 V); vor echtem Beschaffungs-Export
  aus dem Datenblatt bestätigen.
- Blast-Radius-Hover (angeschlossene Geräte hervorheben), 3D-Legende, Kabel-Linien in
  der Rack-Frontansicht.
- PDU-Kollisionscheck mit physischer PDU-Länge (neues Feld im Hardware-Katalog).
- Phasen-Imbalance L1/L2/L3 dokumentieren.
- Natrium-Ionen-Batterien, sobald es Datenblätter gibt.
- Umbau, Version 1 bewusst ohne: Rückschreiben des Ist-Stands, Offline-Modus,
  Etiketten/QR, Strom, Breakouts in Topologie/Trace/Exporten (`docs/umbau.md`).
- Aus dem Code-Audit, nicht neu geprüft: CSV-Import verliert bei Rollback in der
  Schleife still Daten; Variablen-Scope-Fehler im EPLAN-Import.

## Erfahrungen

- **Serializer vollständig halten:** `rackreihe` fehlte im Topologie-Serializer und
  brach die Filter.
- **Eine Quelle statt zweitem State:** doppelter State (Batterietyp, Dimensionierungs-Last)
  lief still auseinander. Ein Verbraucher liest den zentralen Wert.
- **Defaults in Auslegungs-Werkzeugen** müssen zur gewählten Vorlage passen. Ein falscher
  fester Default (48 V) erzeugt plausible, aber falsche Zahlen.
- **Lazy Loading:** kaskadierendes `lazy="selectin"` auf Geräte-Abhängigkeiten machte den
  Kaltstart bis 40 s langsam; jetzt `lazy="raise"` und gezieltes `selectinload`.
- **Seed-Skripte** laufen gegen die async-Verbindung.
- **Nix-Shell und PyInstaller:** Nix setzt `PYTHONPATH` und `_PYTHON_SYSCONFIGDATA_NAME`
  auf Python 3.12; für den Server-Build leeren und ein Python mit Shared Library nehmen.
- **E-Plan schematisch:** 4 Blöcke mit gestrichelter Linie lesen sich besser als 32
  winzige Blöcke.

## Technische Referenz

```bash
# Entwicklung (in nix-shell)
make install && make dev-all
make dev-all BACKEND_PORT=8013 FRONTEND_PORT=5185   # zweite Instanz, z. B. Worktree

# Tests und Prüfung
pytest tests
make lint
cd frontend && npm run check && npm run build

# Migration erzeugen (nicht ausführen)
make migrate-create message='beschreibung'

# Container
podman compose -f compose.yml up --build -d          # http://localhost:8080

# Update auf einem anderen Rechner: README, „Update einer bestehenden Installation“
```

Git: Feature-Branch, nur eigene Dateien einzeln stagen, Commit-Nachricht im Stil
`feat(bereich): …`, Push und PR auf Zuruf.
