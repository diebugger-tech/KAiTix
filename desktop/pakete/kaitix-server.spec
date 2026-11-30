# PyInstaller-Spec: der KAiTix-Server als Ordner „kaitix-server“ (onedir).
# Bauen über desktop/pakete/server-bauen.sh. Die Tauri-App (desktop/tauri) legt den
# Ordner als Ressource ins Paket und startet kaitix-server bzw. kaitix-server.exe.
#
# onedir statt onefile: startet ohne Entpacken in ein Temp-Verzeichnis.
from pathlib import Path

from PyInstaller.utils.hooks import collect_submodules

ROOT = Path(SPECPATH).resolve().parents[1]  # noqa: F821 (von PyInstaller gesetzt)

hiddenimports = (
    collect_submodules("app")
    + collect_submodules("uvicorn")
    + collect_submodules("alembic")
    + [
        "db_init",
        "seed_testdata",
        "aiosqlite",
        "sqlalchemy.dialects.sqlite.aiosqlite",
        "sqlalchemy.dialects.sqlite.pysqlite",
        "logging.config",
        "python_multipart",
    ]
)

a = Analysis(  # noqa: F821
    [str(ROOT / "desktop" / "kaitix_server.py")],
    pathex=[str(ROOT), str(ROOT / "desktop"), str(ROOT / "scripts")],
    datas=[
        (str(ROOT / "frontend" / "build"), "frontend/build"),
        (str(ROOT / "alembic"), "alembic"),
        (str(ROOT / "alembic.ini"), "."),
        (str(ROOT / "data" / "hardware_types.json"), "data"),
        (str(ROOT / "app" / "data"), "app/data"),
    ],
    hiddenimports=hiddenimports,
    excludes=[
        "uvloop",
        "httptools",
        "watchfiles",
        "websockets",
        "pytest",
        "mypy",
        "tkinter",
    ],
    noarchive=False,
)
pyz = PYZ(a.pure)  # noqa: F821
exe = EXE(  # noqa: F821
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="kaitix-server",
    console=True,  # Ausgabe geht ins Log; die Tauri-App startet ohne Konsolenfenster
    upx=False,
)
coll = COLLECT(  # noqa: F821
    exe,
    a.binaries,
    a.datas,
    name="kaitix-server",
    upx=False,
)
