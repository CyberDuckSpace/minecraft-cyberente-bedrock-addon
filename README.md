# 🦆 CyberEnte Bedrock-Addon

[![Release](https://img.shields.io/github/v/release/keksgauner/minecraft-cyberente-bedrock-addon?label=Release&style=for-the-badge)](https://github.com/keksgauner/minecraft-cyberente-bedrock-addon/releases/latest)
[![CI](https://img.shields.io/github/actions/workflow/status/keksgauner/minecraft-cyberente-bedrock-addon/ci.yaml?branch=master&label=CI&style=for-the-badge)](https://github.com/keksgauner/minecraft-cyberente-bedrock-addon/actions/workflows/ci.yaml)

> Ein **Addon für die Minecraft Bedrock Edition** (Handy, Konsole, Windows), gemacht für den privaten CyberEnte-Server.
> Läuft auch ohne Server, ohne Plugin und ohne Experimente. Den Anfang machen sieben fahrbare Autos, weitere Inhalte können folgen.

**Stand:** frühe Version. Sitzposition, Tempo und Steuerung werden noch im Spiel getestet.

## 📥 Installation

Voraussetzung: Minecraft Bedrock Edition ab **1.26.0**.

1. Lade [CyberEnte.mcaddon](https://github.com/keksgauner/minecraft-cyberente-bedrock-addon/releases/latest/download/CyberEnte.mcaddon)
   herunter und öffne die Datei mit Minecraft.
2. Aktiviere in den Welteinstellungen das Verhaltenspaket und das Ressourcenpaket „CyberEnte“.
3. Such im Kreativinventar nach „Sportwagen“ und tippe damit auf den Boden.

### 🔄 Aktualisieren

Das Addon behält immer dieselben IDs. Zwei Einträge „CyberEnte“ sind normal: ein Verhaltens- und ein Ressourcenpaket.
Stehen dort mehr, sind es ältere Versionen.

1. Mach eine Kopie der Welt und öffne sie bis zum letzten Schritt nicht, sonst können aufgestellte Autos verschwinden.
2. Lösche unter *Einstellungen → Speicher* die alten CyberEnte-Pakete (nicht die Welt).
3. Öffne die neue `CyberEnte.mcaddon`.
4. Entferne in den Welteinstellungen beide Pakete und aktiviere sie neu. Eine Welt behält sonst die alte Version.

## 🚗 Autos

![Die sieben Autos](images/preview.png)

Sieben Autos mit eigenem Tempo und 2 bis 6 Sitzplätzen, 12 Farben, sechs Hupen und Tacho.

### 🎮 Steuerung

| Aktion | So geht es |
|---|---|
| Fahren | einsteigen und normal laufen, das Auto lenkt in Blickrichtung |
| Hupen | als Fahrer angreifen/schlagen (am PC Linksklick) |
| Zubeißen (nur Kampfauto) | wie Hupen: angreifen/schlagen |
| Aussteigen | schleichen oder springen |
| Menü | neben dem Auto schleichen und es antippen: Farbe, Hupe, Einpacken |

### ⚔️ Kampfauto

- **Rammen:** Ab 14 km/h verletzt es Mobs, die im Weg stehen. Bei Vollgas (54 km/h) reicht es für einen Zombie.
- **Maul:** Beim Angreifen reißt es auf, schießt nach vorne und beißt zu. Das macht 5 Herzen Schaden,
  höchstens einmal pro Sekunde. Dabei hupt das Auto.
- **Sicher sind** gezähmte Tiere, Dorfbewohner und andere Spieler.

Für die Java Edition gibt es das Kampfauto im
[Java-Addon](https://github.com/keksgauner/minecraft-cyberente-java-addon).

### 🔨 Rezepte

An der Werkbank, die Zutat **X** bestimmt das Auto:

| | | |
|---|---|---|
| **X** | Glas | **X** |
| Eisenbarren | Redstone-Block | Eisenbarren |
| Leder | | Leder |

| Auto | Zutat X | Tempo (geplant) |
|---|---|---|
| Klassisches Auto | Eisenbarren | 43 km/h |
| Sportwagen | Goldbarren | 72 km/h |
| Limousine | Kupferbarren | 54 km/h |
| Kleinwagen | Quarz | 36 km/h |
| Bus | Truhe | 32 km/h |
| Raumauto | Diamant | 43 km/h |
| Kampfauto | Eisenschwert | 54 km/h |

### ⚠️ Bekannte Grenzen

- Die Autos sind nicht für Wasser gemacht.
- Jeder Mitspieler kann jedes leere Auto einpacken.

## 🧪 Kompilieren aus dem Quellcode

Voraussetzungen: Python ab 3.11 und Node.js ab 24.

```bash
git clone https://github.com/keksgauner/minecraft-cyberente-bedrock-addon.git
cd minecraft-cyberente-bedrock-addon
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
npm ci
npm run build      # build/CyberEnte.mcaddon
npm test           # Spiellogik in einer Simulation
npm run validate   # Mojangs Addon-Prüfung
```

| Ordner | Inhalt |
|---|---|
| `src/<feature>/` | Spiellogik (Script API), `src/main.js` meldet die Features an |
| `scripts/` | `build.py` baut alles, `addon.py` ist der gemeinsame Teil, dazu je Feature eigene Dateien (`cars.py`, `car_animations.py`) |
| `assets/<feature>/` | Werte, Modelle, Texturen, Sounds und Texte (`texts/*.lang`) |

Neues Feature: je einen Ordner in `src/` und `assets/` und eine Datei in `scripts/` anlegen, dann in `src/main.js` und
`scripts/build.py` eintragen. Texte sammelt der Build selbst ein.

Modelle, Texturen und Sounds der Autos stammen aus dem
[CyberEnte-Resource-Pack](https://github.com/keksgauner/minecraft-cyberente-resource-pack).

## 🚀 Neue Version veröffentlichen

`npm version patch --no-git-tag-version` ausführen, committen und nach `master` bringen. GitHub baut das Addon dann
selbst, setzt den Tag `v<Version>` und erstellt das Release mit Änderungsliste. Ohne neue Version passiert nichts.
Minecraft nimmt ein Update nur mit höherer Version an.

## 📄 Lizenz

Modelle, Texturen und Sounds in `assets/` stehen unter der [MIT-Lizenz](assets/LICENSE). Für den restlichen Code ist noch keine Lizenz
festgelegt.

## 👥 Autoren

- 🐤 [@CyberEnte](https://www.github.com/cyberente)
- 🍪 [@KeksGauner](https://www.github.com/keksgauner)

Kein offizielles Minecraft-Produkt. Nicht von Mojang oder Microsoft genehmigt oder mit ihnen verbunden.
