# CyberEnte Bedrock-Add-on – Hinweise für KI-Agenten

Es gelten die Regeln von [minecraft-cyberente](https://github.com/keksgauner/minecraft-cyberente):
[rules.md](https://github.com/keksgauner/minecraft-cyberente/blob/master/docs/agents/rules.md) und
[conventions.md](https://github.com/keksgauner/minecraft-cyberente/blob/master/docs/agents/conventions.md). Hier nur, was
dieses Repo betrifft.

- **Eigenständig:** Bedrock-Add-on ohne Server und Plugin. Die Modelle, Texturen und Sounds sind Kopien aus dem
  Resource-Pack.
- **Version:** nur in `package.json` (und `package-lock.json`). Eine neue Version auf `master` löst das Release aus.
  In den Texten (`*.lang`) setzt der Build sie für `{version}` ein.
- **Aufbau:** ein Ordner bzw. eine Datei je Feature, siehe README. `addon.py` und `main.js` kennen keine Feature-Details.
- **IDs bleiben:** `UUID_BASE` (`scripts/addon.py`) und `cyberente_cars` nie ändern, sonst verlieren Welten das Add-on oder
  ihre Autos.
- **Prüfen:** `npm run build && npm test && npm run validate`. Ob es sich im Spiel richtig anfühlt, testet nur der User.
