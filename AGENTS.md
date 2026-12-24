# Regeln für Agenten in diesem Repo

Diese Datei liest Claude Code (oder ein anderer Coding-Agent) zuerst.

1. Der Prüfer bleibt regelbasiert. Kein Sprachmodell, kein Netzwerk, keine Abhängigkeit außer Python.
2. Erst der Test, dann die Änderung. `python3 -m unittest discover -s tests` muss vor jedem Commit grün sein.
3. Jede neue Schreibweise einer Zahl bekommt einen eigenen Test mit einem echten Beispielsatz.
4. Im Zweifel meldet der Prüfer zu viel statt zu wenig. Ein falscher Alarm kostet eine Minute, ein falscher Preis einen Kunden.
5. Grenzen stehen ehrlich im README. Was der Prüfer nicht kann, wird dort ergänzt, nicht verschwiegen.
6. Die Beispiele nennen nur erfundene Produkte und Preise.
