#!/usr/bin/env python3
"""zahlen-gate: findet Zahlen in einem Entwurf, die in keiner Quelle stehen.

    python3 zahlen_gate.py entwurf.md --quelle preise.md --quelle fakten.md

Exit 0 = jede Zahl belegt, 1 = mindestens eine Zahl ohne Beleg, 2 = Aufruf falsch.
Nur Regeln, kein Sprachmodell, keine Abhängigkeiten.
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

FAKTOR = {
    "k": 1e3, "tsd": 1e3, "tausend": 1e3,
    "mio": 1e6, "million": 1e6, "millionen": 1e6,
    "mrd": 1e9, "milliarde": 1e9, "milliarden": 1e9, "billion": 1e9, "bn": 1e9,
}
EINHEIT = {
    "%": "%", "prozent": "%", "percent": "%",
    "€": "EUR", "eur": "EUR", "euro": "EUR",
    "$": "USD", "usd": "USD", "dollar": "USD",
}

ZAHL = re.compile(
    r"(?<![\w.,])"
    r"(?P<vor>[€$]\s?)?"
    r"(?P<zahl>\d+(?:[.,]\d+)*)"
    r"(?:\s?(?P<faktor>k|Tsd|Tausend|Mio|Million(?:en)?|Mrd|Milliarden?|billion|bn)\b\.?)?"
    r"(?:\s?(?P<nach>%|€|\$|(?:EUR|Euro|USD|Dollar|Prozent|percent)\b))?",
    re.IGNORECASE,
)
LISTENPUNKT = re.compile(r"^\s*\d+[.)]\s+")


@dataclass(frozen=True)
class Fund:
    text: str
    wert: float | str  # str bei Datum oder Version, dort zählt der Wortlaut
    einheit: str | None
    zeile: int


def lies_zahl(roh: str) -> float | str:
    """'1.234,56', '1,234.56', '1.234' und '29,99' in eine Zahl umwandeln."""
    punkte, kommas = roh.count("."), roh.count(",")
    if punkte and kommas:
        dezimal = "." if roh.rfind(".") > roh.rfind(",") else ","
        tausend = "," if dezimal == "." else "."
        ganz, _, rest = roh.rpartition(dezimal)
        if dezimal in ganz or not _gruppen_ok(ganz, tausend):
            return roh
        return float(f"{ganz.replace(tausend, '')}.{rest}")
    if punkte or kommas:
        zeichen = "." if punkte else ","
        if _gruppen_ok(roh, zeichen):
            return float(roh.replace(zeichen, ""))
        if roh.count(zeichen) == 1:
            return float(roh.replace(",", "."))
        return roh  # 18.09.2026 oder 2.1.0
    return float(roh)


def _gruppen_ok(ganz: str, zeichen: str) -> bool:
    kopf, *rest = ganz.split(zeichen)
    return kopf != "0" and 1 <= len(kopf) <= 3 and all(len(g) == 3 for g in rest)


def finde_zahlen(text: str) -> list[Fund]:
    funde = []
    for nr, zeile in enumerate(text.splitlines(), 1):
        zeile = LISTENPUNKT.sub("", zeile)
        for m in ZAHL.finditer(zeile):
            wert = lies_zahl(m["zahl"])
            if m["faktor"] and not isinstance(wert, str):
                wert *= FAKTOR[m["faktor"].lower()]
            einheit = EINHEIT.get((m["nach"] or m["vor"] or "").strip().lower())
            funde.append(Fund(m.group().strip(), wert, einheit, nr))
    return funde


def passt(a: Fund, b: Fund, toleranz: float = 0.0) -> bool:
    """Gleicher Wert. Nennen beide eine Einheit, muss auch sie gleich sein."""
    if a.einheit and b.einheit and a.einheit != b.einheit:
        return False
    if isinstance(a.wert, str) or isinstance(b.wert, str):
        return a.wert == b.wert
    grenze = max(abs(b.wert) * toleranz / 100, 1e-9 * max(1.0, abs(b.wert)))
    return abs(a.wert - b.wert) <= grenze


def ohne_beleg(entwurf: str, quellen: list[str], toleranz: float = 0.0) -> list[Fund]:
    belegt = [f for q in quellen for f in finde_zahlen(q)]
    return [f for f in finde_zahlen(entwurf) if not any(passt(f, b, toleranz) for b in belegt)]


def lade(pfad: Path) -> str:
    text = pfad.read_text(encoding="utf-8")
    if pfad.suffix.lower() in {".html", ".htm"}:
        leer = lambda m: "\n" * m.group().count("\n") + " "  # Zeilennummern erhalten
        text = re.sub(r"(?is)<(script|style)\b.*?</\1>", leer, text)
        text = html.unescape(re.sub(r"(?s)<[^>]+>", leer, text))
    return text


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Findet Zahlen im Entwurf, die in keiner Quelle stehen.")
    ap.add_argument("entwurf", type=Path)
    ap.add_argument("--quelle", type=Path, action="append", required=True, help="mehrfach möglich")
    ap.add_argument("--toleranz", type=float, default=0.0, help="erlaubte Abweichung in Prozent (Standard 0)")
    ap.add_argument("--json", action="store_true", help="Ausgabe für andere Programme")
    a = ap.parse_args(argv)
    try:
        entwurf, quellen = lade(a.entwurf), [lade(q) for q in a.quelle]
    except (OSError, UnicodeDecodeError) as e:
        print(f"Datei nicht lesbar: {e}", file=sys.stderr)
        return 2
    offen, gesamt = ohne_beleg(entwurf, quellen, a.toleranz), len(finde_zahlen(entwurf))
    if a.json:
        print(json.dumps({"geprueft": gesamt, "ohne_beleg": [asdict(f) for f in offen]}, ensure_ascii=False, indent=2))
    else:
        for f in offen:
            print(f"❌ {a.entwurf}:{f.zeile}  {f.text}  steht in keiner Quelle")
        print(f"{gesamt} Zahlen geprüft, {len(offen)} ohne Beleg")
    return 1 if offen else 0


if __name__ == "__main__":
    sys.exit(main())
