"""Server des installierten Desktop-Pakets (desktop/kaitix_server.py): Pfade und Umgebung."""

import os
import sys
from pathlib import Path

import pytest

DESKTOP = Path(__file__).resolve().parents[1] / "desktop"


@pytest.fixture
def kaitix_server(monkeypatch):
    monkeypatch.syspath_prepend(str(DESKTOP))
    import kaitix_server as modul

    return modul


def test_wurzel_ist_checkout_oder_pyinstaller_bundle(
    kaitix_server, monkeypatch, tmp_path
):
    assert kaitix_server.wurzel() == DESKTOP.parent

    monkeypatch.setattr(sys, "_MEIPASS", str(tmp_path), raising=False)
    assert kaitix_server.wurzel() == tmp_path


def test_umgebung_fuer_das_paket(kaitix_server, monkeypatch, tmp_path):
    umgebung = {"KAITIX_DESKTOP_REPO": "/irgendwo", "PATH": "/bin"}
    monkeypatch.setattr(os, "environ", umgebung)

    kaitix_server.umgebung_setzen(tmp_path, 8790, "1.2.3", "kennung-1")

    assert umgebung["DATABASE_URL"] == f"sqlite+aiosqlite:///{tmp_path / 'kaitix.db'}"
    assert umgebung["ALLOWED_ORIGINS"] == "http://127.0.0.1:8790,http://localhost:8790"
    assert umgebung["KAITIX_DESKTOP_VERSION"] == "1.2.3"
    assert umgebung["KAITIX_DATEIEN_DIR"] == str(tmp_path)
    assert umgebung["KAITIX_DESKTOP_INSTANZ"] == "kennung-1"
    assert "KAITIX_DESKTOP_REPO" not in umgebung  # kein git-Update im Paket


def test_vorlagen_nur_beim_ersten_start(kaitix_server, tmp_path):
    bundle = tmp_path / "bundle"
    (bundle / "data").mkdir(parents=True)
    (bundle / "app" / "data").mkdir(parents=True)
    (bundle / "data" / "hardware_types.json").write_text("[1]", encoding="utf-8")
    (bundle / "app" / "data" / "cable_color_rules.json").write_text(
        "{}", encoding="utf-8"
    )
    daten = tmp_path / "daten"
    daten.mkdir()
    (daten / "cable_color_rules.json").write_text('{"eigen": 1}', encoding="utf-8")

    kaitix_server.vorlagen_kopieren(daten, bundle)

    assert (daten / "hardware_types.json").read_text(encoding="utf-8") == "[1]"
    # Eigene Änderungen bleiben: vorhandene Dateien werden nicht überschrieben.
    assert (daten / "cable_color_rules.json").read_text(
        encoding="utf-8"
    ) == '{"eigen": 1}'
