# Changelog

## v2.0.0

**Breaking changes**

### Prompts removed — migrate to skills

The `prompts/` directory is no longer supported. `setup` no longer wires prompts into any harness. Skills are the universal invocation primitive across all supported harnesses and replace prompts entirely.

**What changed per harness:**

| Harness | Old behaviour | New behaviour |
|---------|--------------|---------------|
| Kiro | `prompts/*.md` symlinked to `~/.kiro/prompts/`; invoked as `/prompt-name` | Skills in `skills/*/SKILL.md` symlinked to `~/.kiro/skills/`; invoked as `/skill-name` |
| Claude Code | `prompts/*.md` symlinked to `~/.claude/commands/`; invoked as `/prompt-name` | Skills in `skills/*/SKILL.md` symlinked to `~/.claude/skills/`; invoked as `/skill-name` |
| OpenCode | `prompts/*.md` symlinked to `~/.config/opencode/commands/`; invoked as `/prompt-name` | Skills invoked as `$skill-name` |
| Codex | `prompts/*.md` stubbed as explicit-only skills under `~/.codex/skills/agent-prompts/` | Skills registered directly in `~/.codex/config.toml` `skills.config` |

**Migration:** For each file in your `prompts/` directory, create a skill directory under `skills/`:

```
skills/
└── my-skill/
    └── SKILL.md
```

```markdown
---
name: my-skill
description: What this skill does and when to invoke it.
---

(paste your prompt body here)
```

Then run `setup` to wire the new skill into all harnesses. If your fork still has a `prompts/` directory, `setup` will print a warning on each run until it is removed.

### `manage-mcp` renamed to `agents-manage`

The built-in MCP management skill has been renamed and expanded to cover both MCP and plugin management.

- `/manage-mcp` → `/agents-manage` in Kiro and Claude Code
- `$manage-mcp` → `$agents-manage` in OpenCode

Update any saved invocations or references accordingly.

### Plugin management via `plugins/plugins.json`

Plugins can now be declared in `plugins/plugins.json` and optionally overridden per-harness. `setup` installs, updates, and uninstalls plugins in each harness automatically. URL-based entries (GitHub repos) are cloned to `plugins/.cache/` on first use.

See `plugins/README.md` for the schema and usage.

### MCP `enabled` field — `disabled` removed

All `mcp/*.servers.json` and `mcp/*.secrets.json` files now use `enabled: true/false` as the canonical field. The `disabled` field is no longer accepted — `setup` will abort with an error if any `disabled` key is detected.

**Migration:** In every per-harness `mcp/*.servers.json` file in your fork, replace:
- `"disabled": true` → `"enabled": false`
- `"disabled": false` → `"enabled": true`

Servers with no `enabled` field default to disabled.

---

## v1.1.0

- Added Antigravity (agy / Gemini CLI) harness support
- Added Codex harness support with TOML config, skills registration, and MCP wiring
- Added OpenCode v2 support (skills, AGENTS.md, MCP servers, permissions)
- Added Kiro MCP tool alias support via `mcp/kiro.servers.json` `@aliases`
- Added Kiro v3 permissions config
- Bug fixes and reliability improvements to setup

---

## v1.0.0

Initial stable release.
