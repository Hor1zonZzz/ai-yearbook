# Cua Driver Setup & Preflight Guide

This is optional. The yearbook works from local agent logs alone, and a user can always export a web platform by hand. Read this only when the user asks you to operate the browser for them (SKILL.md, Step 6, route 3).

**[Cua Driver](https://cua.ai/cua-driver)** (`https://github.com/trycua/cua`) lets you drive the user's own logged-in browser to click through a platform's export screen. Nothing is uploaded and no cookies are copied.

---

## 1. Preflight Check

Before installing anything, check if `cua-driver` is already available:

```bash
CUA_BIN="$(command -v cua-driver || echo "$HOME/.local/bin/cua-driver")"
"$CUA_BIN" --version
"$CUA_BIN" permissions status
"$CUA_BIN" status
"$CUA_BIN" doctor
```

If `cua-driver status` shows the daemon is running and permissions are granted, skip straight to `references/cua-export-playbooks.md`.

---

## 2. Installation

### macOS & Linux (Standalone CLI — Recommended Lightweight Path)

Run the official installer (no `sudo` needed; installs into `~/.local/bin` and `~/.cua-driver`, and auto-connects Claude Code / Codex / Cursor / Factory Droid):

```bash
/bin/bash -c "$(curl -fsSL https://cua.ai/driver/install.sh)"
```

Useful installer flags if needed:
- `--no-connect`: skip auto-connecting local agents
- `--no-test`: skip the post-install self-test

### macOS 26+ Alternative (GUI App)

If the user prefers a GUI app with automatic updates:
1. Download **Cua Spaces** from `https://cua.ai/download/mac`.
2. Open the app, sign in (or click **Skip for now**), approve permissions, and click **Test now** on the Cua Driver tab.

### Windows

Follow the official quickstart at `https://cua.ai/docs/cua-driver/quickstart` (PowerShell installer).

---

## 3. Granting macOS Permissions (Human-in-the-Loop)

On macOS, Cua Driver requires two TCC permissions for `CuaDriver.app`:
1. **Accessibility（辅助功能）**
2. **Screen & System Audio Recording（录屏与系统录音）**

Trigger the interactive permission helper:
```bash
~/.local/bin/cua-driver permissions grant
```

**Important**: Unless the host owner explicitly authorized unattended setup, **ask the user to flip these two switches manually** in **System Settings → Privacy & Security**.
- If `CuaDriver` does not appear automatically in the list, instruct the user to click `+` and select `/Applications/CuaDriver.app`, then accept if macOS asks to relaunch `CuaDriver`.

---

## 4. Connect Agents & Verify

To wire or inspect agent connections later:
```bash
~/.local/bin/cua-driver connect                  # Connect detected agents (Claude Code, Codex, Cursor, etc.)
~/.local/bin/cua-driver connect --client claude  # Connect a specific client
~/.local/bin/cua-driver mcp-config               # Print generic MCP config JSON
```

Verify live control works:
```bash
~/.local/bin/cua-driver permissions status
~/.local/bin/cua-driver status
~/.local/bin/cua-driver call list_apps
```

---

## 5. Session Hygiene & Cleanup

- Always pass a named session when automating exports, e.g. `"session": "yearbook-export"`.
- When finished exporting all platforms, clean up only your session:
  ```bash
  ~/.local/bin/cua-driver call end_session '{"session":"yearbook-export"}'
  ```
- **Do NOT run `cua-driver stop`** if the user may be sharing the daemon with other tools or sessions.
- If the user ever wants to uninstall completely:
  ```bash
  /bin/bash -c "$(curl -fsSL https://cua.ai/driver/uninstall.sh)"
  ```
