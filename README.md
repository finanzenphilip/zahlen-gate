# zahlen-gate

Findet Zahlen in einem KI-Entwurf, die in keiner Quelle stehen. Zum Beispiel den falschen Preis im LinkedIn-Post.

```
$ python3 zahlen_gate.py beispiel/entwurf.md --quelle beispiel/preise.md
❌ beispiel/entwurf.md:3  60 €  steht in keiner Quelle
❌ beispiel/entwurf.md:5  20 Prozent  steht in keiner Quelle
4 Zahlen geprüft, 2 ohne Beleg
```

Exit-Code 1 stoppt die Pipeline, bevor der Text rausgeht. Kein Sprachmodell, keine Abhängigkeiten, nur Python.

## Warum

Sprachmodelle schreiben flüssig und erfinden dabei manchmal Zahlen. Ein zweites Modell als Prüfer kostet Geld und kann sich ebenfalls irren. Ob eine Zahl in der Quelle steht, lässt sich mit festen Regeln prüfen.

Die Idee stammt aus meinem Chat-Assistenten, der im Dauerbetrieb läuft. Dort prüft ein größerer Filter auch Daten, Namen und Kürzel. Dieses Repo ist eine kleine, neu geschriebene Fassung nur für Zahlen.

## Benutzen

```
python3 zahlen_gate.py entwurf.md --quelle preise.md --quelle fakten.md
python3 zahlen_gate.py seite.html --quelle preise.md --json
python3 zahlen_gate.py entwurf.md --quelle daten.md --toleranz 2
```

- Liest deutsche und englische Schreibweise: `1.234,56` und `1,234.56`, `2,5 Mio.`, `€15`, `15 Euro`.
- Unterscheidet Einheiten: `15 €` ist nicht durch `15 %` belegt.
- Exit-Codes: 0 alles belegt, 1 Zahl ohne Beleg, 2 Datei nicht lesbar.

## Einbauen

Als Schritt in GitHub Actions, damit kein Entwurf mit unbelegter Zahl gemergt wird:

```yaml
- run: python3 zahlen_gate.py content/entwurf.md --quelle quellen/preise.md
```

Oder lokal als Git-Hook in `.git/hooks/pre-commit`:

```sh
python3 zahlen_gate.py content/entwurf.md --quelle quellen/preise.md || exit 1
```

Schreibt ein Agent den Entwurf, läuft der Prüfer danach als fester Schritt. Der Agent bekommt die Meldung zurück und korrigiert, bevor ein Mensch den Text sieht. Die Regeln für Agenten in diesem Repo stehen in `AGENTS.md`.

## Grenzen

- Prüft, ob eine Zahl in der Quelle vorkommt, nicht ob sie dort dasselbe bedeutet. Tauscht der Entwurf zwei echte Preise, fällt das nicht auf.
- `1.234` gilt als eintausendzweihundertvierunddreißig, nicht als 1,234.
- Ausgeschriebene Zahlen („drei Nutzer“) und Minuszeichen erkennt es nicht.
- Ein Mensch gibt den Text trotzdem frei.

## Tests

```
python3 -m unittest discover -s tests
```

Gebaut mit Claude Code.
