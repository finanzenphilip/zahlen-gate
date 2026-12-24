import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))
from zahlen_gate import finde_zahlen, lade, lies_zahl, main, ohne_beleg  # noqa: E402


def offen(entwurf, *quellen, **kw):
    return [f.text for f in ohne_beleg(entwurf, list(quellen), **kw)]


class Lesen(unittest.TestCase):
    def test_schreibweisen(self):
        for roh, soll in {
            "29,99": 29.99, "29.99": 29.99, "1.234": 1234, "1,234": 1234,
            "1.234,56": 1234.56, "1,234.56": 1234.56, "1.234.567": 1234567,
            "0,125": 0.125, "0.125": 0.125, "2026": 2026,
        }.items():
            with self.subTest(roh):
                self.assertEqual(lies_zahl(roh), soll)

    def test_datum_und_version_bleiben_text(self):
        self.assertEqual(lies_zahl("18.09.2026"), "18.09.2026")
        self.assertEqual(lies_zahl("2.1.0"), "2.1.0")

    def test_faktor_und_einheit(self):
        f = finde_zahlen("2,5 Mio. € Umsatz")[0]
        self.assertEqual((f.wert, f.einheit), (2_500_000, "EUR"))
        self.assertEqual(finde_zahlen("$15")[0].einheit, "USD")

    def test_listennummer_zaehlt_nicht(self):
        self.assertEqual([f.text for f in finde_zahlen("1. Erstens\n2) Zweitens 7")], ["7"])

    def test_zahl_im_wort_zaehlt_nicht(self):
        self.assertEqual(finde_zahlen("GA4 und H100"), [])


class Pruefen(unittest.TestCase):
    def test_gleiche_zahl_andere_schreibweise(self):
        self.assertEqual(offen("1.000 Euro", "€1,000"), [])

    def test_falscher_preis(self):
        self.assertEqual(offen("ab 60 €", "ab 280 €"), ["60 €"])

    def test_prozent_ist_nicht_euro(self):
        self.assertEqual(offen("15 €", "15 %"), ["15 €"])

    def test_mehrere_quellen(self):
        self.assertEqual(offen("3 und 5", "3", "5"), [])

    def test_toleranz(self):
        self.assertEqual(offen("rund 100", "98"), ["100"])
        self.assertEqual(offen("rund 100", "98", toleranz=5), [])

    def test_leere_quelle_belegt_nichts(self):
        self.assertEqual(offen("7 Tage", ""), ["7"])


class Aufruf(unittest.TestCase):
    def lauf(self, *args):
        aus = io.StringIO()
        with contextlib.redirect_stdout(aus), contextlib.redirect_stderr(io.StringIO()):
            code = main([str(a) for a in args])
        return code, aus.getvalue()

    def test_beispiel(self):
        b = WURZEL / "beispiel"
        code, aus = self.lauf(b / "entwurf.md", "--quelle", b / "preise.md", "--json")
        self.assertEqual(code, 1)
        self.assertEqual([(f["text"], f["zeile"]) for f in json.loads(aus)["ohne_beleg"]],
                         [("60 €", 3), ("20 Prozent", 5)])

    def test_sauberer_entwurf(self):
        p = WURZEL / "beispiel" / "preise.md"
        self.assertEqual(self.lauf(p, "--quelle", p)[0], 0)

    def test_datei_fehlt(self):
        self.assertEqual(self.lauf("gibtsnicht.md", "--quelle", "auchnicht.md")[0], 2)

    def test_html(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "seite.html"
            p.write_text("<style>\np{margin:99px}</style>\n<p>nur 12&nbsp;&euro;</p>", encoding="utf-8")
            f = finde_zahlen(lade(p))
            self.assertEqual([(x.wert, x.einheit, x.zeile) for x in f], [(12, "EUR", 3)])


if __name__ == "__main__":
    unittest.main()
