# .agents

Unified configuration for AI coding agents. One repo to manage context, skills, MCP servers, and plugins across [Claude Code](https://code.claude.com/docs), [Kiro](https://kiro.dev/cli/), [OpenCode](https://github.com/opencode-ai/opencode), [Antigravity](https://antigravity.google/), and [Codex](https://github.com/openai/codex).

Fork this repo, commit your own configuration, and run `setup` to wire everything into your local agent harnesses.

⚠️ **Your fork will contain personal context, conventions, and potentially sensitive configuration. Consider making it a private repository.**

## Installation

```bash
# Fork this repo on GitHub, then clone your fork
git clone git@github.com:YOUR_USER/.agents.git ~/.agents

# Run setup (installs symlinks and merges MCP config)
~/.agents/setup
```

`setup` will:
1. Create a `~/.agents` symlink if you cloned elsewhere
2. Symlink skills into each harness's skills directory
3. Symlink context files into each harness's rules/steering directory
4. Install Agent Plugins (local path or git URL) into each harness
5. Merge MCP server config (with secrets) into each harness's native format

Re-run `setup` after any change to this repo.

### Prerequisites

macOS or Linux. Windows is not supported.

Python 3 and at least one of these agents installed:
- [Claude Code](https://code.claude.com/docs) (`claude`)
- [Kiro CLI](https://kiro.dev/cli/) (`kiro-cli`)
- [OpenCode](https://github.com/opencode-ai/opencode) (`opencode`)
- [Antigravity](https://antigravity.google/) (`agy`) — Google Antigravity CLI, successor to Gemini CLI
- [Codex](https://github.com/openai/codex) (`codex`) — OpenAI Codex CLI

On Python < 3.11, Codex support requires the TOML parser backport:

```bash
pip install tomli
```

(Python 3.11+ has `tomllib` in the standard library and needs nothing extra.)

`setup` auto-detects which are installed and skips the rest. You can also target one:

```bash
~/.agents/setup claude
~/.agents/setup kiro
~/.agents/setup opencode
~/.agents/setup antigravity
~/.agents/setup codex
```

### The `--yolo` flag

```bash
~/.agents/setup --yolo
```

This persistently disables permission prompts in all harnesses (auto-approves tool use). It requires double confirmation. Use at your own risk.

For Codex, `~/.agents/setup --yolo codex` sets `approval_policy = "never"`
and `sandbox_mode = "danger-full-access"`, and sets each configured MCP
server's default and existing per-tool approval modes to `"approve"`,
including servers provided by configured plugins.
Ordinary setup runs preserve these MCP approval settings. Restart Codex
after applying the settings. Managed policies can still restrict access.

Run the setup regression tests with `python3 -m unittest discover -s tests -v`. Tests live under `tests/feature/` (cross-harness behaviour) and `tests/harness/` (harness-specific). They use isolated tmp directories and no real credentials.

## Structure

```
~/.agents/
├── setup               — wires everything into each harness
├── context/            — shared context loaded every session
│   └── CONTEXT.md      — standing directives, conventions, project notes
├── skills/             — reusable skill definitions (SKILL.md per directory)
├── plugins/            — Agent Plugins definitions
│   ├── plugins.json    — canonical plugin list (harness-agnostic)
│   └── README.md       — schema, merge order, harness support
├── mcp/                — MCP server definitions and secrets
│   ├── servers.json    — canonical server definitions (committed)
│   ├── secrets.json    — API keys for servers (gitignored)
│   └── README.md       — schema, merge order, enabled field docs
├── config/             — harness-specific config (--yolo settings, etc.)
├── tests/              — setup regression tests
│   ├── feature/        — cross-harness behaviour tests
│   └── harness/        — harness-specific tests
└── harnesses/          — auto-generated symlinks to agent config dirs
```

## Usage

### Adding context

Drop `.md` files in `context/`. These are loaded into every agent session as standing instructions — use them for coding conventions, project architecture, team preferences, etc.

```bash
echo "Always use TypeScript strict mode." > ~/.agents/context/typescript.md
~/.agents/setup
```

### Adding skills

Create a directory under `skills/` with a `SKILL.md` file:

```bash
mkdir ~/.agents/skills/deploy
cat > ~/.agents/skills/deploy/SKILL.md << 'EOF'
---
name: deploy
description: Deploy services to production via CI/CD pipelines.
---

# Deploy

## How to Use
...
EOF

~/.agents/setup
```

Skills are agent-readable instructions that teach the agent how to perform specific tasks.

### Adding MCP servers

Add server definitions to `mcp/servers.json`:

```json
{
  "my-server": {
    "command": "npx",
    "args": ["my-mcp-server@latest"],
    "env": {}
  }
}
```

If the server needs secrets, create `mcp/secrets.json` (gitignored):

```json
{
  "my-server": {
    "env": {
      "API_KEY": "sk-..."
    }
  }
}
```

Then run `~/.agents/setup` to merge into all harnesses.

### Adding MCP tool aliases (kiro only)

kiro flattens all MCP tool names into a single namespace, so two servers exposing a tool with the same name will collide. kiro supports `toolAliases` in its agent config to remap `server::tool` to a distinct name.

Declare aliases in `mcp/kiro.servers.json` (create it if it doesn't exist) under a top-level `@aliases` key:

```json
{
  "@aliases": {
    "@corsair/crews": "corsair_crews",
    "@corsair/launch": "corsair_launch",
    "@corsair/dispatch": "corsair_dispatch"
  }
}
```

`setup` merges these into `toolAliases` in `~/.kiro/agents/general.json` on every run. The merge is non-destructive — aliases you declare overwrite matching keys, but any `toolAliases` entries not present in `kiro.servers.json` are left untouched.

> **Note on stale aliases:** `setup` never removes aliases. If you delete an entry from `kiro.servers.json`, you must also manually remove it from `~/.kiro/agents/general.json`.

Then run `~/.agents/setup kiro` to apply.

## Plugins

Plugin support is fragmented across harnesses. [Agent Plugins](https://agent-plugins.org/) is natively supported by Kiro, Antigravity, and Codex — declare those in `plugins/plugins.json`. OpenCode has no native Agent Plugins installer but `.agents` supports it by extracting skills and MCP directly from each plugin manifest. Claude Code uses its own plugin system — declare those in `plugins/claude.plugins.json`.

Plugins that ship both Agent Plugins and Claude formats work across all five harnesses. See [`plugins/README.md`](plugins/README.md) for the dual-stack pattern, schema, and harness details.

## MCP configuration

Server config is layered and merged in order:

1. `mcp/servers.json` — base definitions (committed)
2. `mcp/<harness>.servers.json` — per-harness overrides (create when needed; not committed by default)
3. `mcp/secrets.json` — secrets for all harnesses (gitignored)
4. `mcp/<harness>.secrets.json` — per-harness secrets (gitignored)

Later layers deep-merge into earlier ones, so overrides only need the fields they change.

### Enabling/disabling servers

New servers default to **disabled**. Set `"enabled": true` in a per-harness override file to activate a server:

```json
// mcp/kiro.servers.json
{
  "my-server": { "enabled": true }
}
```

Then re-run `setup`. The `enabled` field is translated to each harness's native format automatically.

`setup` will abort with a clear error if any `mcp/*.servers.json` or `mcp/*.secrets.json` file uses the old `disabled` field — see `CHANGELOG.md` for the migration steps.

## How it maps to each harness

| What | Claude | Kiro | OpenCode | Antigravity | Codex |
|------|--------|------|----------|-------------|-------|
| Context | `~/.claude/rules/*.md` | `~/.kiro/steering/*.md` | `~/.config/opencode/AGENTS.md` (generated) | `~/.gemini/config/AGENTS.md` | `~/.codex/AGENTS.md` |
| Skills | `~/.claude/skills/*/` | `~/.kiro/skills/*/` | `config.skills` in `opencode.json` | `~/.gemini/config/skills/*/` | `skills.config` in `~/.codex/config.toml` |
| Plugins | `~/.claude/plugins/` | `~/.kiro/powers/installed/` | `opencode.json` skills + mcp.servers | `~/.gemini/config/plugins/` | `~/.codex/plugins/` |
| MCP | `~/.claude.json` → `mcpServers` | `~/.kiro/settings/mcp.json` → `mcpServers` | `~/.config/opencode/opencode.json` → `mcp.servers` | `~/.gemini/config/mcp_config.json` → `mcpServers` | `~/.codex/config.toml` → `mcp_servers` |

## License

MIT
