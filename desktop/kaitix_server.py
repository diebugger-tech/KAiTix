"""kaitix_server.py - Server des installierten KAiTix-Pakets (.deb, AppImage, Windows).

Die Tauri-App (desktop/tauri) startet dieses Programm; PyInstaller packt es mit
Backend, gebauter Oberfläche und Migrationen zu einem Ordner (desktop/pakete). Auf dem
Zielrechner braucht es weder Python noch Git noch npm.

Ablauf:
1. Datenbank in --daten/kaitix.db. Stehen Migrationen aus, wird sie vorher nach
   --daten/sicherungen/ kopiert (wie beim Git-Launcher desktop/kaitix_desktop.py).
2. Neue Datenbank aus den Modellen, sonst alembic upgrade head (scripts/db_init.py).
3. Neue Datenbank: Demo-Daten laden (--demo 0 oder KAITIX_DEMO_DATEN=0 schaltet ab).
4. uvicorn im selben Prozess, nur auf 127.0.0.1.

Zum Testen ohne Paket:
    .venv/bin/python desktop/kaitix_server.py --port 8791 --daten /tmp/kaitix-test
"""

import argparse
import asyncio
import os
import shutil
import sys
from pathlib import Path

from kaitix_desktop import (
    STANDARD_PORT,
    code_revision,
    db_revision,
    melde,
    sichern,
    standard_daten,
)

HIER = Path(__file__).resolve().parent
ENTWICKLUNGSVERSION = "0.0.0-dev"
# JSON-Dateien, die KAiTix zur Laufzeit schreibt: Vorlage im Bundle -> Datenordner.
VORLAGEN = {
    "hardware_types.json": Path("data") / "hardware_types.json",
    "cable_color_rules.json": Path("app") / "data" / "cable_color_rules.json",
}


def wurzel() -> Path:
    """Ordner mit app/, alembic/, alembic.ini und frontend/build.

    Im PyInstaller-Paket das entpackte Bundle, sonst der Checkout.
    """
    gepackt = getattr(sys, "_MEIPASS", None)
    return Path(gepackt) if gepackt else HIER.parent


def umgebung_setzen(daten: Path, port: int, version: str, instanz: str = "") -> None:
    """Vor dem ersten Import von app.*: die Einstellungen lesen die Umgebung beim Import."""
    os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{daten / 'kaitix.db'}"
    os.environ["ALLOWED_ORIGINS"] = f"http://127.0.0.1:{port},http://localhost:{port}"
    os.environ["KAITIX_DESKTOP_VERSION"] = version
    # Kennung dieses Starts: die Tauri-App erkennt daran ihren eigenen Server.
    os.environ["KAITIX_DESKTOP_INSTANZ"] = instanz
    # Der Programmordner ist im Paket schreibgeschützt (/usr/lib, AppImage, Programme).
    os.environ["KAITIX_DATEIEN_DIR"] = str(daten)
    # Das Paket hat keinen Git-Checkout: kein git-Update anbieten.
    os.environ.pop("KAITIX_DESKTOP_REPO", None)


def vorlagen_kopieren(daten: Path, root: Path) -> None:
    """Hardware-Katalog und Farbregeln beim ersten Start in den Datenordner legen."""
    for name, quelle in VORLAGEN.items():
        ziel = daten / name
        if not ziel.exists() and (root / quelle).exists():
            shutil.copyfile(root / quelle, ziel)


def db_vorbereiten(daten: Path, root: Path, demo: bool) -> None:
    db = daten / "kaitix.db"
    neu = not db.exists()
    vorher = db_revision(db)
    if vorher is not None and vorher != code_revision(root):
        melde(f"Migrationen ausstehend ({vorher}); Sicherung: {sichern(db, vorher)}")

    import db_init  # scripts/db_init.py

    asyncio.run(db_init.main(str(root / "alembic.ini")))
    if neu and demo:
        import seed_testdata  # scripts/seed_testdata.py

        melde("Neue Datenbank: lade Demo-Daten")
        asyncio.run(seed_testdata.main(if_empty=True))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="KAiTix-Server (installiertes Paket)")
    parser.add_argument("--port", type=int, default=STANDARD_PORT)
    parser.add_argument("--daten", type=Path, default=standard_daten())
    parser.add_argument("--version", default=ENTWICKLUNGSVERSION)
    parser.add_argument(
        "--instanz", default="", help="Kennung dieses Starts (von der App)"
    )
    parser.add_argument(
        "--demo",
        choices=("0", "1"),
        default=os.environ.get("KAITIX_DEMO_DATEN", "1"),
        help="Neue Datenbank mit Demo-Daten füllen (Standard 1)",
    )
    args = parser.parse_args(argv)

    root = wurzel()
    # frontend/build und alembic.ini liegen relativ zum Bundle.
    os.chdir(root)
    for pfad in (root, root / "scripts"):
        if str(pfad) not in sys.path:
            sys.path.insert(0, str(pfad))

    daten: Path = args.daten.expanduser()
    daten.mkdir(parents=True, exist_ok=True)
    umgebung_setzen(daten, args.port, args.version, args.instanz)

    melde(f"KAiTix {args.version}, Daten {daten}")
    vorlagen_kopieren(daten, root)
    db_vorbereiten(daten, root, args.demo == "1")

    import uvicorn

    from app.main import app

    melde(f"Server startet auf http://127.0.0.1:{args.port}")
    # asyncio und h11: gibt es auf jedem System, ohne uvloop/httptools.
    uvicorn.run(app, host="127.0.0.1", port=args.port, loop="asyncio", http="h11")
    return 0


if __name__ == "__main__":
    sys.exit(main())
