![CyberEnte Bedrock-Addon](images/banner.png)

> CyberEnte Bedrock-Addon – Addon für die Bedrock Edition von Minecraft. Für den CyberEnte-Server.

[![Release](https://img.shields.io/github/v/release/keksgauner/minecraft-cyberente-bedrock-addon?label=Release&style=for-the-badge)](https://github.com/keksgauner/minecraft-cyberente-bedrock-addon/releases/latest)
[![Build](https://img.shields.io/github/actions/workflow/status/keksgauner/minecraft-cyberente-bedrock-addon/ci.yaml?branch=master&label=Build&style=for-the-badge)](https://github.com/keksgauner/minecraft-cyberente-bedrock-addon/actions)

![Die sieben Autos](images/preview.png)

## 📦 Inhalt

- 🚗 [Sieben Autos](docs/cars.md) zum Craften, Fahren und Umfärben. Das Kampfauto beißt zu

Frühe Version: Sitzposition, Tempo und Steuerung werden noch im Spiel getestet.

## 📥 Installation

Voraussetzung: Minecraft Bedrock Edition ab **1.26.0**.

1. Lade [`CyberEnte-bedrock-<Version>-mc<Minecraft>.mcaddon`](https://github.com/keksgauner/minecraft-cyberente-bedrock-addon/releases/latest)
   herunter und öffne die Datei mit Minecraft.
2. Aktiviere in den Welteinstellungen das Verhaltenspaket und das Ressourcenpaket „CyberEnte“.

Schon eine ältere Version drauf? Dann [so aktualisieren](docs/update.md), sonst bleibt die Welt auf der alten.

## 🔨 Rezepte

<img src="images/recipes/vehicle_classic.svg" alt="Rezept: Klassisches Auto" width="400">
<img src="images/recipes/vehicle_sports.svg" alt="Rezept: Sportwagen" width="400">
<img src="images/recipes/vehicle_sedan.svg" alt="Rezept: Limousine" width="400">
<img src="images/recipes/vehicle_compact.svg" alt="Rezept: Kleinwagen" width="400">
<img src="images/recipes/vehicle_van.svg" alt="Rezept: Bus" width="400">
<img src="images/recipes/vehicle_rover.svg" alt="Rezept: Raumauto" width="400">
<img src="images/recipes/vehicle_battle.svg" alt="Rezept: Kampfauto" width="400">

## 📚 Mehr

[Autos: Steuerung und Rezepte](docs/cars.md) · [Aktualisieren](docs/update.md) · [Entwickeln](docs/development.md) ·
[Java-Addon](https://github.com/keksgauner/minecraft-cyberente-java-addon) · [Wie alles zusammenhängt](https://github.com/keksgauner/minecraft-cyberente/blob/master/docs/architecture.md)

## 🧪 Selbst bauen

Mit Python ab 3.11 und Node.js ab 24, Einrichtung in [Entwickeln](docs/development.md):

```bash
npm run build      # build/CyberEnte-bedrock-*.mcaddon
npm test           # Spiellogik in einer Simulation
npm run validate   # Mojangs Addon-Prüfung
```

## 👥 Autoren

🐤 [@CyberEnte](https://www.github.com/cyberente) · 🍪 [@KeksGauner](https://www.github.com/keksgauner)

Modelle, Texturen und Sounds in `assets/` stehen unter der [MIT-Lizenz](assets/LICENSE), für den Code ist noch keine festgelegt.
Kein offizielles Minecraft-Produkt. Nicht von Mojang oder Microsoft genehmigt oder mit ihnen verbunden.
