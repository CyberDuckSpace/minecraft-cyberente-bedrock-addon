![CyberEnte Bedrock-Addon](images/banner.png)

> CyberEnte Bedrock-Addon – Addon für die Bedrock Edition von Minecraft. Für den CyberEnte-Server.

[![Release](https://img.shields.io/github/v/release/CyberDuckSpace/minecraft-cyberente-bedrock-addon?label=Release&style=for-the-badge)](https://github.com/CyberDuckSpace/minecraft-cyberente-bedrock-addon/releases/latest)
[![Build](https://img.shields.io/github/actions/workflow/status/CyberDuckSpace/minecraft-cyberente-bedrock-addon/ci.yaml?branch=master&label=Build&style=for-the-badge)](https://github.com/CyberDuckSpace/minecraft-cyberente-bedrock-addon/actions)

![Die sieben Autos](images/preview.png)

## 📦 Inhalt

- 🚗 [Sieben Autos](docs/cars.md) zum Craften, Fahren und Umfärben, mit Licht im Dunkeln. Das Kampfauto beißt zu

Frühe Version: Sitzposition, Tempo und Steuerung werden noch im Spiel getestet.

## 📥 Installation

Voraussetzung: Minecraft Bedrock Edition ab **1.26.0**.

1. Lade [`CyberEnte-bedrock-<Version>-mc<Minecraft>.mcaddon`](https://github.com/CyberDuckSpace/minecraft-cyberente-bedrock-addon/releases/latest)
   herunter und öffne die Datei mit Minecraft.
2. Aktiviere in den Welteinstellungen das Verhaltenspaket und das Ressourcenpaket „CyberEnte“.

Schon eine ältere Version drauf? Dann [so aktualisieren](docs/update.md), sonst bleibt die Welt auf der alten.

## 📚 Mehr

[Autos](docs/cars.md) · [Rezepte](docs/recipes.md) · [Aktualisieren](docs/update.md) · [Entwickeln](docs/development.md) ·
[Java-Addon](https://github.com/CyberDuckSpace/minecraft-cyberente-java-addon) · [Wie alles zusammenhängt](https://github.com/CyberDuckSpace/minecraft-cyberente/blob/master/docs/architecture.md)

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
