# Local Agent Logs: where they are and what they look like

Coding agents keep their history on disk, so these sources need no export. Check which exist (existence only) and offer them in Step 1.

The formats below are hints. They change between versions, some entries are less certain than others, and a single tool's folder usually holds more than one format: whatever each version wrote during the year. Look at records from the oldest, a middle and the newest file before writing a parser, and follow "Formats drift and records break" in `analysis-guide.md`.

| Tool | Usual location | Usual shape |
|---|---|---|
| Claude Code | `~/.claude/projects/<project-slug>/*.jsonl` | One JSONL per session. Records carry `type` (`user` / `assistant`), `timestamp` (UTC), `cwd`, `sessionId`, `message.content` (string or array of blocks), `message.usage` on replies. |
| Codex CLI | `~/.codex/sessions/YYYY/MM/DD/*.jsonl` | One JSONL per session; event records with a timestamp and a payload holding role and content. |
| pi | `~/.pi/agent/sessions/` or `~/.pi/sessions/` | JSONL session transcripts. |
| omp | `~/.omp/agent/sessions/` or `~/.omp/` | JSON or JSONL session logs. |
| Antigravity CLI | `~/.gemini/antigravity-cli/brain/*/.system_generated/logs/transcript.jsonl` | JSONL; `type` is `USER_INPUT` or `PLANNER_RESPONSE`, with `created_at` and `content`. |
| Cursor | macOS: `~/Library/Application Support/Cursor/User/workspaceStorage/*/state.vscdb`; Linux: `~/.config/Cursor/User/workspaceStorage/*/state.vscdb` | SQLite. Chat data sits in `ItemTable` under keys such as `aiService.prompts` and `composer.composerData`. Open read-only. |
| Cline / Roo | `…/Code/User/globalStorage/saoudrizwan.claude-dev/tasks/` | One folder per task with `api_conversation_history.json` and `ui_messages.json`. |

Other tools follow the same pattern: look for a `sessions` or `history` folder under the tool's dot-directory.

## Telling human text from everything else

This is where most miscounts come from. See "What counts as a user message" in `analysis-guide.md`. Things known to appear in `user`-role records:

- **Claude Code**: tool results arrive as `user` records whose content is an array containing `tool_result` blocks. Records flagged `isSidechain` are subagent turns. Records flagged `isMeta`, and text starting with `<command-name>`, `<local-command-stdout>` or `<system-reminder>`, are not typed by the person.
- **Codex CLI**: the first user items of a session are often injected blocks such as `<environment_context>` or `<user_instructions>`.
- **Antigravity**: user text is wrapped in `<USER_REQUEST>`, followed by `<ADDITIONAL_METADATA>` blocks to strip.

## Token usage

These tools record usage themselves; take their numbers (see "tokens" in `analysis-guide.md`). Usage normally sits on the assistant records, as a `usage` object or a token-count event, and some tools also keep a ready-made stats or usage file next to the sessions. Look for one before adding up transcripts: a tool that deletes old transcripts may still keep the year's totals.

## Projects

For tools that record a working directory, that directory is the project. Use only its last path segment as the name. Claude Code's project-slug folder name is the path with separators replaced; prefer the `cwd` field inside the records.

## Read-only

Do not modify, move or delete anything in these folders. Open SQLite files read-only (`file:...?mode=ro`), or copy them into `.yearbook/raw/` first if the app holds a lock. Scripts and outputs go under `.yearbook/`.
