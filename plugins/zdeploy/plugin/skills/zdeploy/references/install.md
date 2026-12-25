# Installing zdeploy CLI

> **You only need the CLI for CLI mode** (project has a `Dockerfile`). HTTP mode runs entirely from the skill scripts and does not require the CLI.

## Install

**Recommended — one-line installer (macOS / Linux):**

```bash
curl -sL https://deploy.zingplay.com/cli/install | bash
```

Downloads the latest CLI tarball from the portal and installs `zdeploy` globally, together
with the bundled Claude skill. The same command updates an existing install — it detects
what's there.

No `sudo` needed. If the current npm global prefix isn't writable (a system Node on
`/usr/local`), the installer relocates the prefix to `~/.npm-global` — which needs no root —
and adds it to your PATH. That change persists in your npm config, so later
`npm install -g` and `zdeploy update` also work without sudo.

**Windows (PowerShell):**

```powershell
irm https://deploy.zingplay.com/cli/install.ps1 | iex
```

Same idea for Windows. npm's default prefix there (`%APPDATA%\npm`) is already user-writable
and on PATH, so no admin rights are needed — the script just checks Node and installs the tarball.
(Git Bash / WSL users can use the `curl … | bash` line above instead.)

Requires Node ≥ 18. Check with `node --version`; if missing, grab the LTS installer from
[nodejs.org](https://nodejs.org/). The installer needs no GitLab access — it pulls a prebuilt
tarball from `deploy.zingplay.com`, so it works from any terminal without credentials.

**Fallback — install straight from the repo** (if the portal installer fails, e.g. network
policy blocks `deploy.zingplay.com`). This points npm at the internal GitLab repo, so you need
Node ≥ 18 and GitLab credentials (SSH key or HTTPS helper), and the skill installs separately:

```bash
npm install -g git+https://gitlab.zingplay.com/linhtn5/zps-zdeploy.git
zdeploy skill install
```

## Log in (browser SSO)

```bash
zdeploy login
```

Since CLI v2.1.0 this opens `https://deploy.zingplay.com/cli-setup` in your browser, listens on a loopback callback, and exchanges a one-time token for credentials. **No interactive prompt** — the agent can drive it directly.

Credentials are saved to `~/.config/zdeploy-easy.env` (chmod 600). The CLI and the skill scripts (`auth.sh` / `deploy.sh`) read the same file, so logging in once via either entry point is enough for both modes.

If the SSO times out (5 min) or you're on a headless / SSH-only box without a browser, fall back to manual:

```bash
zdeploy login --manual
```

This prompts for the server URL (`https://zdeploy.zingplay.com`) and an API key generated in Dokploy UI → Settings → Profile → API/CLI → Generate Token.

Run `zdeploy verify` afterwards to confirm the token works.

## Migrating from older versions

- **CLI ≤ v2.0.x** stored credentials in `~/.config/zdeploy/config.json`. v2.1.0+ moved everything to `~/.config/zdeploy-easy.env` (the file `auth.sh` was already using). `zdeploy update` and `zdeploy login` both auto-migrate the JSON file on first run, then delete it. No manual action required.
- **Skill < v2.0.0** lived at `~/.claude/skills/zdeploy-tool/` (or the legacy flat file `zdeploy-tool.md`). `zdeploy skill install` (v2.0.0+) detects the old layout, removes it, and installs the new `zdeploy/` folder. `zdeploy update` triggers the same migration.
