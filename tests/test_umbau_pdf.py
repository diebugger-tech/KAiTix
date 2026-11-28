"""Umbau-Liste als PDF (GET /api/v1/umbau/{id}/pdf) und die reine PDF-Funktion."""

import re
from datetime import datetime, timezone

import pytest
from httpx import AsyncClient
from reportlab import rl_config  # type: ignore
from sqlalchemy.ext.asyncio import AsyncSession

from app.domains.umbau import pdf
from app.domains.umbau.schemas import EndeOut, RackKurz, UmbauDetail
from tests.test_umbau import (
    API,
    HEADERS,
    _abklemmen,
    _anklemmen,
    _bis_wiederaufbau,
    _eingefroren,
    _szene,
    _umbau,
)

ERZEUGT = datetime(2026, 11, 28, 9, 30, tzinfo=timezone.utc)


@pytest.fixture
def unkomprimiert(monkeypatch):
    """PDF-Inhalt unkomprimiert, damit die Tests den Text im PDF finden."""
    monkeypatch.setattr(rl_config, "pageCompression", 0)


def _ende(id: int, seite: str, geraet: str, port: str, **felder) -> EndeOut:
    werte = dict(
        id=id,
        cable_id=1,
        seite=seite,
        ende_nr=1,
        soll_device_name=geraet,
        soll_port=port,
        soll_rack_name="R1",
        soll_position="HE 10",
        kabel_nr="KAB-0001",
        kabeltyp_name="Cat6A",
        kategorie="kupfer",
        status="gesteckt",
    )
    werte.update(felder)
    return EndeOut(**werte)


def _detail(enden: list[EndeOut], **felder) -> UmbauDetail:
    werte = dict(
        id=7,
        name="Serverraum Süd",
        status="rueckbau",
        erstellt_am=ERZEUGT,
        eingefroren_am=datetime(2026, 11, 27, 8, 0),
        eingefroren_von="andreas",
        racks=[RackKurz(id=1, name="R1"), RackKurz(id=2, name="R2")],
        enden=enden,
    )
    werte.update(felder)
    return UmbauDetail(**werte)


def _text(inhalt: bytes) -> str:
    """Sichtbarer Text des (unkomprimierten) PDFs, Textstücke aneinandergehängt."""
    stuecke = re.findall(rb"\(((?:[^()\\]|\\.)*)\) Tj", inhalt)
    roh = b"".join(stuecke)
    roh = re.sub(rb"\\([0-7]{3})", lambda m: bytes([int(m.group(1), 8)]), roh)
    roh = re.sub(rb"\\(.)", rb"\1", roh)
    return roh.decode("cp1252")


def _seiten(inhalt: bytes) -> int:
    return len(re.findall(rb"/Type /Page[^s]", inhalt))


# === Reine Funktionen =======================================================
def test_natuerliche_sortierung_zaehlt_zahlen_als_zahlen():
    ports = ["eth10", "eth2", "Eth1", "eth1/0/12", "eth1/0/3"]

    assert sorted(ports, key=pdf.natuerlich) == [
        "Eth1",
        "eth1/0/3",
        "eth1/0/12",
        "eth2",
        "eth10",
    ]


def test_dateiname_ist_ascii_und_kurz():
    assert pdf.dateiname(3, "Serverraum Süd / Straße 2") == (
        "umbau-3-serverraum-sud-strasse-2.pdf"
    )
    assert pdf.dateiname(4, "!!!") == "umbau-4.pdf"
    assert len(pdf.dateiname(5, "x" * 200)) <= len("umbau-5-.pdf") + 40


def test_gegenseiten_je_kabel_auch_bei_breakout_und_nachtrag():
    enden = [
        _ende(1, "A", "srv1", "eth0"),
        _ende(2, "B", "sw1", "Gi1"),
        _ende(3, "A", "sw1", "QSFP1", cable_id=2),
        _ende(4, "B", "srv2", "sfp2", cable_id=2, ende_nr=2),
        _ende(5, "B", "srv1", "sfp1", cable_id=2, ende_nr=1),
        _ende(6, "A", "srv1", "eth9", cable_id=None, nachtrag_nr=1, kabel_nr="NT-1"),
        _ende(7, "B", "sw1", "Gi9", cable_id=None, nachtrag_nr=1, kabel_nr="NT-1"),
    ]

    gegen = pdf._gegenseiten(enden)

    assert [e.id for e in gegen[1]] == [2]
    assert [e.id for e in gegen[3]] == [5, 4]
    assert [e.id for e in gegen[4]] == [3]
    assert [e.id for e in gegen[6]] == [7]


def test_pdf_enthaelt_beide_seiten_mit_rack_und_position(unkomprimiert):
    enden = [
        _ende(1, "A", "srv1", "eth0", soll_position="HE 12"),
        _ende(2, "B", "sw-core", "Gi1/0/1", soll_rack_name="R2", soll_position="HE 40"),
    ]

    inhalt = pdf.umbau_pdf(_detail(enden), erzeugt=ERZEUGT)

    text = _text(inhalt)
    assert inhalt.startswith(b"%PDF")
    assert "sw-core:Gi1/0/1 (R2 · HE 40)" in text  # Gegenseite von srv1:eth0
    assert "srv1:eth0 (R1 · HE 12)" in text  # Gegenseite von sw-core:Gi1/0/1
    assert "Status: Rückbau" in text
    assert "Seite 1 von 1" in text


def test_pdf_zeigt_buchungen_abweichung_und_nachtrag(unkomprimiert):
    enden = [
        _ende(1, "A", "srv1", "eth0", status="angeklemmt"),
        _ende(
            2,
            "B",
            "sw1",
            "Gi1",
            status="angeklemmt_abweichend",
            ist_device_name="sw1",
            ist_port="Gi7",
            abweichung_grund="Port defekt",
        ),
        _ende(3, "A", "srv1", "eth5", cable_id=None, nachtrag_nr=1, kabel_nr="NT-1"),
        _ende(4, "B", "sw1", "Gi5", cable_id=None, nachtrag_nr=1, kabel_nr="NT-1"),
    ]

    inhalt = pdf.umbau_pdf(_detail(enden, status="wiederaufbau"), erzeugt=ERZEUGT)

    text = _text(inhalt)
    assert "sw1:Gi7 · Port defekt" in text
    assert "NT-1 (NT)" in text
    assert "1 nachgetragenes Kabel" in text


def test_pdf_maskiert_sonderzeichen(unkomprimiert):
    enden = [
        _ende(1, "A", "srv<1>&co", "eth0"),
        _ende(2, "B", "sw1", "Gi1"),
    ]

    inhalt = pdf.umbau_pdf(_detail(enden, name="A & B <Test>"), erzeugt=ERZEUGT)

    text = _text(inhalt)
    assert "srv<1>&co" in text
    assert "Umbau: A & B <Test>" in text


def test_lange_liste_bricht_um_und_zaehlt_seiten(unkomprimiert):
    enden = []
    for i in range(1, 81):
        enden += [
            _ende(2 * i, "A", "srv1", f"eth{i}", cable_id=i, kabel_nr=f"KAB-{i:04d}"),
            _ende(2 * i + 1, "B", "sw1", f"Gi{i}", cable_id=i, kabel_nr=f"KAB-{i:04d}"),
        ]

    inhalt = pdf.umbau_pdf(_detail(enden), erzeugt=ERZEUGT)

    seiten = _seiten(inhalt)
    assert seiten > 2
    text = _text(inhalt)
    assert f"Seite {seiten} von {seiten}" in text
    # Natürliche Reihenfolge: eth2 vor eth10
    assert text.index("eth2sw1:Gi2 ") < text.index("eth10sw1:Gi10 ")


# === API ====================================================================
async def test_pdf_nach_dem_einfrieren(client: AsyncClient, db: AsyncSession):
    _, umbau = await _eingefroren(client, db)

    response = await client.get(f"{API}/{umbau['id']}/pdf")

    assert response.status_code == 200, response.text
    assert response.headers["content-type"] == "application/pdf"
    assert response.headers["content-disposition"] == (
        f'attachment; filename="umbau-{umbau["id"]}-umbau-test.pdf"'
    )
    assert response.content.startswith(b"%PDF")


async def test_pdf_nach_dem_wiederaufbau_mit_abweichung(
    client: AsyncClient, db: AsyncSession, unkomprimiert
):
    szene, umbau = await _eingefroren(client, db)
    await _bis_wiederaufbau(client, umbau)
    ende_sw = next(e for e in umbau["enden"] if e["soll_port"] == "Gi1")
    antwort = await _anklemmen(
        client,
        umbau["id"],
        ende_sw["id"],
        ist_device_id=szene.sw1.id,
        ist_port="Gi2",
        grund="Gi1 defekt",
    )
    assert antwort.status_code == 200, antwort.text

    response = await client.get(f"{API}/{umbau['id']}/pdf")

    assert response.status_code == 200
    text = _text(response.content)
    assert "umbau-sw1:Gi2 · Gi1 defekt" in text
    assert "umbau-sw1:Gi1 (Umbau-R1)" in text  # Gegenseite von srv1:eth0 (Soll)
    assert "Status: Wiederaufbau" in text


async def test_pdf_vor_dem_einfrieren_ist_409(client: AsyncClient, db: AsyncSession):
    szene = await _szene(db)
    umbau = await _umbau(client, szene)

    response = await client.get(f"{API}/{umbau['id']}/pdf")

    assert response.status_code == 409
    assert "Einfrieren" in response.json()["detail"]


async def test_pdf_unbekannter_umbau_ist_404(client: AsyncClient):
    response = await client.get(f"{API}/999999/pdf", headers=HEADERS)

    assert response.status_code == 404


async def test_pdf_aendert_nichts(client: AsyncClient, db: AsyncSession):
    _, umbau = await _eingefroren(client, db)
    ende = umbau["enden"][0]
    assert umbau["status"] == "rueckbau"
    assert (await _abklemmen(client, umbau["id"], ende["id"])).status_code == 200
    vorher = (await client.get(f"{API}/{umbau['id']}")).json()

    assert (await client.get(f"{API}/{umbau['id']}/pdf")).status_code == 200

    nachher = (await client.get(f"{API}/{umbau['id']}")).json()
    assert nachher == vorher
