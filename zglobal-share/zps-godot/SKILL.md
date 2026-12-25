---
name: zps-godot
description: >-
  Add, update and check ZPS Godot addons in a game with the `zps-godot` CLI. Use when a game needs an addon such as Firebase, AppsFlyer, IAP or Sentry, when asked which addons exist or to install every ZPS plugin, when asked to update its addons or see what is new in them, when its addons or plugins may be wrong, when its Android or iOS CI build with `zunner` needs setting up, when an addon's repo should publish it to the registry so games can add it, or when a `zps-godot` command fails.
allowed-tools: Bash(zps-godot --version) Read(//**/node_modules/@zp/zps-godot/docs/cli/**)
---

# zps-godot

!`zps-godot --version 2>&1 || echo "zps-godot: not installed"`

Before any other `zps-godot` command, read the folder the `docs` line above names, starting with its `README.md`: it holds the steps to follow and what to do on each error.

If the line above says zps-godot is not installed, or names no `docs` folder, run `npx -y --@zp:registry=https://npm.zingplay.dev/ @zp/zps-godot@latest setup`, which installs the CLI and names that folder; a bare `npx zps-godot` runs whatever npm package holds the name. When a sandbox refuses it, ask the user to type that line with `!`. Under nvm each Node has its own global packages, so when the user says it is installed, ask which Node their terminal runs.
