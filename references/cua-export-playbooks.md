# CUA Web Export Playbooks

Where each platform keeps its export button, and how to click through it with `cua-driver` when the user asks you to. The "UI Path" lines also serve as instructions you can give a user who prefers to export by hand. Exports land in `.yearbook/raw/<source>/`.

Status: only the DeepSeek section carries notes from a real `cua-driver` run. Treat the other paths as starting points and confirm each step by observing the page before you click.

---

## Universal CUA Operating Rules

1. **Locate the Browser First**:
   ```bash
   ~/.local/bin/cua-driver call list_apps
   ~/.local/bin/cua-driver call list_windows '{"pid": <BROWSER_PID>}'
   ```
   Pick the user's active logged-in Chrome / Arc / Safari / Edge window (`window_id`).
2. **Observe Narrowly, Act by `element_token`**:
   - Always pass `"query"` (e.g. `"导出"`, `"Export"`, `"Settings"`, `"数据"`) and `"include_screenshot": false` on `get_window_state` first to keep responses small and fast.
   - Use `run_steps` with `"observe": {...}` to batch known clicks and immediately inspect the delta.
   - Only capture screenshots (`"include_screenshot": true`) when the accessibility tree is ambiguous or an action reports `not driver-verified`.
3. **Hard Pause Points (NEVER Bypass — Hand Back to User)**:
   - Account login / QR code scan / SSO / 2FA
   - CAPTCHA / Cloudflare Turnstile / "Verify you are human"
   - **Browser permission dialogs** (for example, Chrome's separate popup window: `chat.deepseek.com 想获得以下权限：下载多个文件`) — **never click Allow on browser security dialogs yourself**; tell the user where the popup is and wait for them to click Allow.
   - Email download links (ChatGPT / Claude send export links via email).
4. **Always Verify the Downloaded Archive Before Moving On**:
   ```bash
   ls -lt ~/Downloads | head -n 8
   unzip -l ~/Downloads/<archive.zip> | head -n 30
   ```
   Never assume a newly downloaded `.zip` contains full year history until you check its file size, file list, and date range!
5. **Stage Cleanly**:
   ```bash
   mkdir -p .yearbook/raw/<source>
   cp ~/Downloads/<archive.zip> .yearbook/raw/<source>/
   unzip -o .yearbook/raw/<source>/<archive.zip> -d .yearbook/raw/<source>/unpacked
   ```

---

## Platform-by-Platform Playbooks

### 1. ChatGPT (`chatgpt`)
- **URL**: `https://chatgpt.com/`
- **UI Path**:
  1. Click bottom-left user profile avatar → **Settings（设置）**
  2. Click **Data controls（数据控制）**
  3. Click **Export data（导出数据）** → **Confirm export（确认导出）**
- **Async Delivery**: OpenAI emails a download link (usually 1–10 minutes). Ask the user to click the link in their email or drop the downloaded `.zip` into `.yearbook/raw/chatgpt/`.
- **Expected Contents**: `conversations.json` (can be 50–500 MB; uses a tree `mapping` dictionary keyed by node UUID with `create_time`, `author.role`, `content.parts`).

### 2. Claude (`claude`)
- **URL**: `https://claude.ai/`
- **UI Path**:
  1. Click bottom-left profile/initials menu → **Settings（设置）**
  2. Open **Privacy（隐私）** (or **Account / Data** depending on UI version)
  3. Click **Export Data（导出数据）**
- **Async Delivery**: Anthropic emails a temporary download link. Pause and ask the user to download the zip from their email into `~/Downloads` or `.yearbook/raw/claude/`.
- **Expected Contents**: `conversations.json` (array of conversations containing `uuid`, `name`, `created_at`, `chat_messages[]` with `sender: "human"|"assistant"`, `text`, `created_at`).

### 3. DeepSeek (`deepseek`) — Battle-Tested Notes
- **URL**: `https://chat.deepseek.com/`
- **UI Path** (verified with `cua-driver` on Chrome):
  1. Click bottom-left account/profile name (`AXStaticText` or `AXButton`) to open the menu.
  2. Click **系统设置 (Settings)** (note: web menu item may be `AXStaticText` without `AXPress`; `cua-driver` posts a center click—verify modal opened with `query: "数据"`).
  3. Click **数据管理 (Data Management)** (`AXButton`).
  4. Under **导出所有历史对话 (Export all chat history)**, click **导出 (Export)** (or **重新导出** if a prior export exists).
  5. Once ready, click **下载 (Download)**.
- **Real-World Gotchas (Important!)**:
  - **Multi-file download block**: Older DeepSeek accounts may trigger **two** downloads at once (`deepseek_data-*.zip` containing modern `conversations.json`, PLUS a tiny ~3 KB `old-version_conversations.zip` containing legacy 2024 CSV files).
  - Chrome often blocks the second file and opens a separate small popup window (`chat.deepseek.com 想获得以下权限：下载多个文件`). Detect it via `list_windows`, tell the user to click **允许 (Allow)** in Chrome, then click **下载** again if needed.
  - Always check `unzip -l`! If you only see `old-version_conversations.zip` (~3 KB with `chat.csv`/`coder.csv`), alert the user that modern 2025–2026 `conversations.json` was not in that zip and ask whether to retry **重新导出** or inspect their account state.

### 4. Google Gemini (`gemini`)
- **URL**: `https://takeout.google.com/`
- **UI Path**:
  1. Click **Deselect all（全部取消选择）**
  2. Search/scroll for **Gemini Apps（Gemini 应用）** / **My Activity → Gemini Apps** and check it.
  3. Scroll down → **Next step（下一步）** → **Create export（创建导出文件）**.
- **Async Delivery**: Google emails a Takeout archive link. Pause for user download.
- **Expected Contents**: HTML/JSON activity logs (`MyActivity.json` or `MyActivity.html`) containing timestamped prompts and responses.

### 5. Kimi (`kimi`) / 豆包 (`doubao`) / 千问 (`qwen`) / 元宝 (`yuanbao`): unverified
No export path has been verified for these platforms, and their settings change often. Do not promise the user that they can be included.
1. First check **Settings / 个人设置 / 隐私与数据 / 数据管理** via `cua-driver` for an official **导出对话 / 导出数据** button.
2. **If an official export exists**: Trigger it and save into `.yearbook/raw/<source>/`.
3. **If no official bulk export exists**:
   - Do **not** scrape aggressively or bypass login/anti-bot controls.
   - Offer the user two clean alternatives:
     - (a) If they already exported Markdown/JSON via their own browser extension or mobile backup, drop those files into `.yearbook/raw/<source>/`.
     - (b) Skip this platform for now (or record a lightweight manual summary) so the main report is not blocked.

---

## Cleanup Checklist

After all requested web sources are staged under `.yearbook/raw/<source>/`:
```bash
~/.local/bin/cua-driver call end_session '{"session":"yearbook-export"}'
```
Confirm `.yearbook/raw/` directory tree with `ls -la .yearbook/raw/` before launching exploration.
