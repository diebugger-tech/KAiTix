"""Umbau-Liste als PDF: zum Verschicken per E-Mail und zum Arbeiten auf Papier.

Gleicher Inhalt wie die Druckliste im Browser (UmbauDruck.svelte): alle Enden nach
Rack und Gerät, mit Soll-Port, Gegenseite samt Rack und HE, Kabel, Typ, Abhakfeldern
für Abklemmen und Anklemmen und einer Spalte für Notizen von Hand. Zeigt den Stand
zum Erzeugungszeitpunkt. Reine Funktion ohne Datenbankzugriff.
"""

import re
import unicodedata
from datetime import datetime, timezone
from functools import partial
from io import BytesIO
from typing import Any, Optional, Sequence
from xml.sax.saxutils import escape

from reportlab.lib import colors  # type: ignore
from reportlab.lib.pagesizes import A4, landscape  # type: ignore
from reportlab.lib.styles import ParagraphStyle  # type: ignore
from reportlab.lib.units import mm  # type: ignore
from reportlab.pdfgen.canvas import Canvas  # type: ignore
from reportlab.platypus import (  # type: ignore
    KeepTogether,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.domains.umbau import regeln
from app.domains.umbau.schemas import EndeOut, UmbauDetail

SEITE = landscape(A4)
RAND = 12 * mm
OHNE_RACK = "Ohne Rack"
GEBUCHT = "X"

# Spaltenbreiten in mm; „Ist / Bemerkung“ bekommt den Rest der Seitenbreite.
SPALTEN = (
    ("Port (Soll)", 30),
    ("Gegenseite", 78),
    ("Kabel", 28),
    ("Typ · Farbe · Länge", 52),
    ("Ab", 11),
    ("An", 11),
)
IST_SPALTE = "Ist / Bemerkung"


def _stile() -> dict[str, ParagraphStyle]:
    def stil(name: str, **werte: Any) -> ParagraphStyle:
        return ParagraphStyle(
            name, **{"fontName": "Helvetica", "fontSize": 8, "leading": 10, **werte}
        )

    return {
        "titel": stil("titel", fontName="Helvetica-Bold", fontSize=15, leading=19),
        "kopf": stil("kopf", fontSize=9, leading=12),
        "rack": stil(
            "rack", fontName="Helvetica-Bold", fontSize=12, leading=15, spaceBefore=4
        ),
        "geraet": stil("geraet", fontName="Helvetica-Bold", fontSize=9, leading=12),
        "zelle": stil("zelle"),
        "fett": stil("fett", fontName="Helvetica-Bold"),
        "klein": stil(
            "klein", fontSize=7, leading=9, textColor=colors.HexColor("#555555")
        ),
        "th": stil("th", fontName="Helvetica-Bold", fontSize=7.5, leading=9),
        "haken": stil("haken", fontName="Helvetica-Bold", fontSize=10, alignment=1),
        "fuss": stil("fuss", fontSize=8, leading=11),
    }


# --- Hilfen -------------------------------------------------------------------
def _status(status: str) -> str:
    return regeln.UMBAU_STATUS_LABEL.get(status, status)


def _t(wert: object) -> str:
    """Text sicher für Paragraph (reportlab liest Paragraph-Text als Mini-XML)."""
    return escape(str(wert))


def natuerlich(text: str) -> list[Any]:
    """Sortierschlüssel, der Zahlen als Zahlen sortiert: eth2 vor eth10."""
    return [
        (0, int(teil)) if teil.isdigit() else (1, teil.casefold())
        for teil in re.split(r"(\d+)", text)
        if teil
    ]


def ortszeit(wert: Optional[datetime]) -> str:
    """Zeitpunkt in Ortszeit. Gespeichert wird UTC ohne Zeitzone."""
    if wert is None:
        return "—"
    if wert.tzinfo is None:
        wert = wert.replace(tzinfo=timezone.utc)
    return wert.astimezone().strftime("%d.%m.%Y %H:%M")


def dateiname(umbau_id: int, name: str) -> str:
    """ASCII-Dateiname für den Download, z. B. umbau-3-serverraum-sued.pdf."""
    ascii_name = (
        unicodedata.normalize("NFKD", name.replace("ß", "ss"))
        .encode("ascii", "ignore")
        .decode()
    )
    kurz = re.sub(r"[^a-z0-9]+", "-", ascii_name.lower()).strip("-")[:40].strip("-")
    return f"umbau-{umbau_id}-{kurz}.pdf" if kurz else f"umbau-{umbau_id}.pdf"


def _laenge(ende: EndeOut) -> str:
    if ende.laenge_m is None:
        return ""
    return f"{ende.laenge_m:g}".replace(".", ",") + " m"


def _ort(ende: EndeOut) -> str:
    return " · ".join(t for t in (ende.soll_rack_name, ende.soll_position) if t)


# --- Inhalt -------------------------------------------------------------------
def _gegenseiten(enden: Sequence[EndeOut]) -> dict[int, list[EndeOut]]:
    """Je Ende die Enden der anderen Seite desselben Kabels."""
    je_kabel: dict[str, list[EndeOut]] = {}
    for ende in enden:
        je_kabel.setdefault(regeln.kabel_schluessel(ende), []).append(ende)
    return {
        ende.id: sorted(
            (
                andere
                for andere in je_kabel[regeln.kabel_schluessel(ende)]
                if andere.seite != ende.seite
            ),
            key=lambda andere: (andere.ende_nr, natuerlich(andere.soll_port)),
        )
        for ende in enden
    }


def _gruppen(enden: Sequence[EndeOut]) -> list[tuple[str, str, list[EndeOut]]]:
    """(Rack, Gerät, Enden) sortiert nach Rack, Gerät und Port."""
    je_geraet: dict[tuple[str, str], list[EndeOut]] = {}
    for ende in enden:
        rack = ende.soll_rack_name or OHNE_RACK
        je_geraet.setdefault((rack, ende.soll_device_name), []).append(ende)
    return [
        (rack, geraet, sorted(liste, key=lambda e: natuerlich(e.soll_port)))
        for (rack, geraet), liste in sorted(
            je_geraet.items(),
            key=lambda eintrag: (natuerlich(eintrag[0][0]), natuerlich(eintrag[0][1])),
        )
    ]


def _zeile(
    ende: EndeOut, gegenseite: list[EndeOut], stile: dict[str, ParagraphStyle]
) -> list[Any]:
    if gegenseite:
        gegen = "<br/>".join(
            f"<b>{_t(andere.soll_device_name)}:{_t(andere.soll_port)}</b>"
            + (f" <font size=7>({_t(_ort(andere))})</font>" if _ort(andere) else "")
            for andere in gegenseite
        )
    else:
        gegen = "—"
    kabel = _t(ende.kabel_nr or "—")
    if ende.nachtrag_nr is not None:
        kabel += " (NT)"
    typ = " · ".join(t for t in (ende.kabeltyp_name, ende.farbe, _laenge(ende)) if t)
    ist = ""
    if ende.status == regeln.ANGEKLEMMT_ABWEICHEND:
        ist = f"<b>{_t(ende.ist_device_name or '')}:{_t(ende.ist_port or '')}</b>"
        if ende.abweichung_grund:
            ist += f" · {_t(ende.abweichung_grund)}"
    abgeklemmt = ende.status != regeln.GESTECKT
    angeklemmt = ende.status in (regeln.ANGEKLEMMT, regeln.ANGEKLEMMT_ABWEICHEND)
    return [
        Paragraph(_t(ende.soll_port), stile["fett"]),
        Paragraph(gegen, stile["zelle"]),
        Paragraph(kabel, stile["zelle"]),
        Paragraph(_t(typ), stile["zelle"]),
        Paragraph(GEBUCHT if abgeklemmt else "", stile["haken"]),
        Paragraph(GEBUCHT if angeklemmt else "", stile["haken"]),
        Paragraph(ist, stile["zelle"]),
    ]


def _tabelle(
    enden: list[EndeOut],
    gegenseiten: dict[int, list[EndeOut]],
    stile: dict[str, ParagraphStyle],
) -> Table:
    breiten = [b * mm for _, b in SPALTEN]
    breiten.append(SEITE[0] - 2 * RAND - sum(breiten))
    kopf = [Paragraph(_t(titel), stile["th"]) for titel, _ in SPALTEN]
    kopf.append(Paragraph(IST_SPALTE, stile["th"]))
    zeilen = [kopf] + [_zeile(e, gegenseiten[e.id], stile) for e in enden]
    tabelle = Table(zeilen, colWidths=breiten, repeatRows=1)
    tabelle.setStyle(
        TableStyle(
            [
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#888888")),
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E6E6E6")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 1), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 1), (-1, -1), 5),
            ]
        )
    )
    return tabelle


def _kopfzeilen(umbau: UmbauDetail, stile: dict[str, ParagraphStyle]) -> list[Any]:
    f = umbau.fortschritt
    nachtraege = len({e.nachtrag_nr for e in umbau.enden if e.nachtrag_nr is not None})
    eingefroren = ortszeit(umbau.eingefroren_am)
    if umbau.eingefroren_von:
        eingefroren += f" von {umbau.eingefroren_von}"
    zeile1 = (
        f"Racks: {', '.join(r.name for r in umbau.racks)} · "
        f"Status: {_status(umbau.status)} · "
        f"eingefroren {eingefroren}"
    )
    zeile2 = (
        f"{f.enden_gesamt} Enden · {f.abgeklemmt + f.angeklemmt} abgeklemmt · "
        f"{f.angeklemmt} angeklemmt"
    )
    if f.abweichend:
        zeile2 += f", davon {f.abweichend} abweichend"
    if nachtraege:
        kabel = "nachgetragenes Kabel" if nachtraege == 1 else "nachgetragene Kabel"
        zeile2 += f" · {nachtraege} {kabel} (nicht in der Kabelliste)"
    teile: list[Any] = [Paragraph(f"Umbau: {_t(umbau.name)}", stile["titel"])]
    if umbau.beschreibung:
        teile.append(Paragraph(_t(umbau.beschreibung), stile["kopf"]))
    teile += [
        Paragraph(_t(zeile1), stile["kopf"]),
        Paragraph(_t(zeile2), stile["kopf"]),
    ]
    return teile


def _inhalt(umbau: UmbauDetail, stile: dict[str, ParagraphStyle]) -> list[Any]:
    gegenseiten = _gegenseiten(umbau.enden)
    inhalt = _kopfzeilen(umbau, stile)
    letztes_rack: Optional[str] = None
    for rack, geraet, enden in _gruppen(umbau.enden):
        block: list[Any] = []
        if rack != letztes_rack:
            block.append(Paragraph(_t(rack), stile["rack"]))
            letztes_rack = rack
        position = enden[0].soll_position
        titel = _t(geraet) + (f" · {_t(position)}" if position else "")
        block += [
            Spacer(1, 2 * mm),
            Paragraph(titel, stile["geraet"]),
            Spacer(1, 1 * mm),
            _tabelle(enden, gegenseiten, stile),
        ]
        # Rack-Überschrift, Gerätename und Tabelle zusammenhalten; lange Tabellen
        # brechen trotzdem um, die Kopfzeile wiederholt sich dann (repeatRows).
        inhalt.append(KeepTogether(block))
    inhalt += [
        Spacer(1, 8 * mm),
        Paragraph(
            "Rückbau geprüft: ______________________ Datum: __________"
            "&nbsp;&nbsp;&nbsp;&nbsp;"
            "Wiederaufbau geprüft: ______________________ Datum: __________",
            stile["fuss"],
        ),
        Spacer(1, 3 * mm),
        Paragraph(
            "Ab / An: X = in KAiTix gebucht, leeres Feld = von Hand abhaken. "
            "NT = im Rückbau nachgetragen, nicht in der Kabelliste. "
            "Gegenseite: Gerät:Port (Rack · Position).",
            stile["klein"],
        ),
    ]
    return inhalt


# --- Seitenrahmen -------------------------------------------------------------
class _Seitenrahmen(Canvas):  # type: ignore[misc]
    """Kopf und Fuß auf jeder Seite, mit „Seite x von y“ (zweiter Durchlauf)."""

    def __init__(self, *args: Any, kopf: str, fuss: str, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._kopf = kopf
        self._fuss = fuss
        self._seiten: list[dict[str, Any]] = []

    def showPage(self) -> None:  # noqa: N802 (reportlab-API)
        self._seiten.append(dict(self.__dict__))
        self._startPage()

    def save(self) -> None:
        gesamt = len(self._seiten)
        for zustand in self._seiten:
            self.__dict__.update(zustand)
            self._rahmen(gesamt)
            super().showPage()
        super().save()

    def _rahmen(self, gesamt: int) -> None:
        breite, hoehe = SEITE
        self.saveState()
        self.setFont("Helvetica", 7.5)
        self.setFillColor(colors.HexColor("#444444"))
        self.drawString(RAND, hoehe - 8 * mm, self._kopf)
        self.drawRightString(
            breite - RAND, hoehe - 8 * mm, f"Seite {self._pageNumber} von {gesamt}"
        )
        self.drawString(RAND, 6 * mm, self._fuss)
        self.restoreState()


def umbau_pdf(umbau: UmbauDetail, erzeugt: Optional[datetime] = None) -> bytes:
    """Die Umbau-Liste als PDF (A4 quer)."""
    erzeugt = erzeugt or datetime.now(timezone.utc)
    stile = _stile()
    puffer = BytesIO()
    dokument = SimpleDocTemplate(
        puffer,
        pagesize=SEITE,
        leftMargin=RAND,
        rightMargin=RAND,
        topMargin=14 * mm,
        bottomMargin=12 * mm,
        title=f"Umbau: {umbau.name}",
        author="KAiTix",
    )
    kopf = f"KAiTix · Umbau: {umbau.name}"
    fuss = (
        f"Stand {ortszeit(erzeugt)} · "
        f"Status {_status(umbau.status)} · "
        "Stand zum Erzeugungszeitpunkt, spätere Buchungen fehlen"
    )
    dokument.build(
        _inhalt(umbau, stile),
        canvasmaker=partial(_Seitenrahmen, kopf=kopf, fuss=fuss),
    )
    return puffer.getvalue()
