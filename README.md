# Filament-Bestand

Web-App für den Filamentbestand am 3D-Drucker mit AMS: Restgewicht je Spule, Warnung vor dem Druck, ob die Spule reicht,
„Gedruckt“ und „Abgebrochen bei x %“ ziehen ab. Laptop und Handy sehen denselben Stand.

**App:** https://bastimueller213-png.github.io/filament-bestand/

## Einrichten (einmal pro Gerät)
1. Link öffnen. Am iPhone in Safari: Teilen › „Zum Home-Bildschirm“, danach nur noch vom Home-Bildschirm starten
   (Safari-Tab und Home-Bildschirm-App haben getrennte Speicher).
2. Auf ⚙ bzw. „Verbinden“ tippen und dem Link „Schlüssel bei GitHub erstellen“ folgen. Name und Recht
   (Contents: Read and write) sind schon ausgefüllt. Bei „Repository access“ **Only select repositories** und
   `filament-bestand-daten` wählen, „Generate token“, Schlüssel kopieren und in der App einfügen.
3. Der Schlüssel bleibt nur auf diesem Gerät. Gerät verloren? Bei GitHub unter Settings › Developer settings ›
   Personal access tokens › Fine-grained tokens den Schlüssel des Geräts löschen.

## Wie der Abgleich funktioniert
- Der Bestand liegt als `bestand.json` im **privaten** Repo `filament-bestand-daten`, nicht in diesem öffentlichen Repo.
- Die App liest die Datei beim Öffnen, alle 10 Sekunden und beim Zurückholen in den Vordergrund.
- Jede Änderung wird sofort als Commit gespeichert. Haben zwei Geräte fast gleichzeitig gespeichert, holt die App den
  neuesten Stand und wendet ihre Änderung darauf an. So geht nichts verloren.
- Offline bleiben Änderungen auf dem Gerät und werden nachgeholt (oben steht dann „Offline · n offen“).

## Neue Version veröffentlichen
In `index.html` ändern, `APP_VERSION` dort und `CACHE_VERSION` in `sw.js` hochzählen, committen, pushen.
Nach 1–2 Minuten ist sie online, in der App erscheint „Neue Version ist da › Aktualisieren“.

## Lokal testen
`py tests/mock_api.py 8768` startet die App mit einem nachgebauten GitHub (Beispieldaten aus `tests/beispiel.json`,
Schlüssel: beliebiger Text). `http://localhost:8768` und `http://127.0.0.1:8768` sind zwei getrennte „Geräte“.
Lokal spricht die App nie mit dem echten GitHub.
