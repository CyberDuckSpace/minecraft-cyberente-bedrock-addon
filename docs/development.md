# Entwickeln

Voraussetzungen: Python ab 3.11 und Node.js ab 24.

```bash
git clone https://github.com/CyberDuckSpace/minecraft-cyberente-bedrock-addon.git
cd minecraft-cyberente-bedrock-addon
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
npm ci
npm run build      # build/CyberEnte-bedrock-*.mcaddon
npm test           # Spiellogik in einer Simulation
npm run validate   # Mojangs Addon-Prüfung
```

| Ordner | Inhalt |
|---|---|
| `src/<feature>/` | Spiellogik (Script API), `src/main.js` meldet die Features an |
| `scripts/` | `build.py` baut alles, `addon.py` ist der gemeinsame Teil, dazu je Feature eigene Dateien (`cars.py`, `car_lights.py`, `car_exhaust.py` …) |
| `assets/<feature>/` | Werte, Modelle, Texturen, Sounds und Texte (`texts/*.lang`) |

Neues Feature: je einen Ordner in `src/` und `assets/` und eine Datei in `scripts/` anlegen, dann in `src/main.js` und
`scripts/build.py` eintragen. Texte sammelt der Build selbst ein.

Neues Auto: Modell, dazu Werte, Lenkrad und Auspuff in `assets/cars/cars.json` (Pixel ab Automitte, −Z ist vorne). Die Lampen
findet der Build selbst. Wo alles sitzt, zeigt `build/preview-night.png`.

Modelle, Texturen und Sounds der Autos stammen aus dem
[CyberEnte-Resource-Pack](https://github.com/CyberDuckSpace/minecraft-cyberente-resource-pack).

## 🧪 Kampfauto für den Server

Auf einem Java-Server mit Geyser läuft kein Addon. `scripts/server_car.py` macht deshalb aus demselben Kampfauto eine Fassung nur fürs
Resource-Pack: Räder, Lenkrad, Maul, Licht und Auspuff bleiben, aber alles, was hier die Entity oder das Skript weiß, sagt dort
CyberEnte-Space über Eigenschaften (`color`, `speed`, `driven`, `dark`, `braking`, `bite`). Der Build legt sie nach `build/server`, ins Pack kommt sie so:

```bash
python3 scripts/server_car.py ../minecraft-cyberente-resource-pack/bedrock   # danach dort pnpm run format
```

Im Resource-Pack liegt die Fassung seit 4.2.0. Zu sehen ist sie erst, wenn ein Admin sie [einschaltet](https://github.com/CyberDuckSpace/minecraft-cyberente-space/blob/master/docs/configuration/vehicles.md#kampfauto-auf-bedrock).
Auf einem echten Gerät hat sie noch niemand geprüft.

Der Name `cyberente_server` ist ein anderer als `cyberente_cars`, damit beides nebeneinander installiert sein kann.

## 🚀 Neue Version veröffentlichen

`npm version patch --no-git-tag-version` ausführen, committen und nach `master` bringen. GitHub baut das Addon dann
selbst, setzt den Tag `v<Version>` und erstellt das Release mit Änderungsliste. Ohne neue Version passiert nichts.
Minecraft nimmt ein Update nur mit höherer Version an.
