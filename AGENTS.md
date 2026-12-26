# CyberEnte Bedrock-Add-on – Hinweise für KI-Agenten

Es gelten die Regeln von [minecraft-cyberente](https://github.com/keksgauner/minecraft-cyberente):
[rules.md](https://github.com/keksgauner/minecraft-cyberente/blob/master/docs/agents/rules.md) und
[conventions.md](https://github.com/keksgauner/minecraft-cyberente/blob/master/docs/agents/conventions.md). Hier nur, was
dieses Repo betrifft.

- **Eigenständig:** Bedrock-Add-on ohne Server und Plugin. `assets/` ist eine Kopie aus dem Resource-Pack.
- **Version:** nur in `package.json` (und `package-lock.json`). Eine neue Version auf `master` löst das Release aus.
- **UUIDs** in `scripts/build.py` entstehen aus festen Namen. Nie ändern, sonst verlieren Welten das Add-on.
- **Prüfen:** `npm run build && npm test && npm run validate`. Ob es sich im Spiel richtig anfühlt, testet nur der User.
