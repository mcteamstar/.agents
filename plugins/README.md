# plugins/

Plugin support across harnesses is fragmented — unlike MCP, which is a universal protocol that every harness speaks with minor config differences, plugins are not yet at consensus. `.agents` handles this by routing each system to what it natively supports:

| System | File | Harnesses |
|--------|------|-----------|
| [Agent Plugins](https://agent-plugins.org/) | `plugins.json` | Kiro, Antigravity, Codex, OpenCode |
| Claude plugin system | `claude.plugins.json` | Claude Code only |

OpenCode has no native Agent Plugins installer. `.agents` supports it by extracting the two portable components — skills directories and MCP server config — from each plugin's `plugin.json` and `mcp.json`, and injecting them directly into `opencode.json`. No npm required.

Plugins that ship both Agent Plugins and Claude formats (like ghostship) work across Kiro, AGY, Codex, and Claude — see [Dual-stack plugins](#dual-stack-plugins).

---

## Agent Plugins — Kiro, Antigravity, Codex

### File naming

| Pattern | Purpose | Gitignored |
|---------|---------|-----------|
| `plugins.json` | Canonical Agent Plugins list, installed to Kiro / AGY / Codex | No |
| `kiro.plugins.json` | Kiro overrides (alias, per-harness enable/disable) | No |
| `antigravity.plugins.json` | AGY overrides | No |
| `codex.plugins.json` | Codex overrides | No |

### Schema

Each key in `plugins.json` is the plugin's manifest name (from `plugin.json`):

```json
{
  "ghostship": {
    "url": "https://github.com/mcteamstar/ghostship",
    "subdir": ".claude-plugin",
    "enabled": true
  }
}
```

| Field | Required | Description |
|-------|----------|-------------|
| `path` | — | Local path to the plugin root. `${HOME}` is expanded. Mutually exclusive with `url`. |
| `url` | — | Git URL (HTTPS or SSH). Cloned to `plugins/.cache/<name>/` on first use, pulled on subsequent runs. Mutually exclusive with `path`. One of `path` or `url` is required. |
| `subdir` | No | Path within the cloned repo where the Agent Plugins `plugin.json` lives. Use when the plugin root is a subdirectory (e.g. `.claude-plugin` for dual-stack repos). |
| `ref` | No | Branch, tag, or commit to pin. Setup checks out this ref in the cache. |
| `enabled` | No | `true` by default. `false` uninstalls the plugin if present. |

### Kiro-specific: `alias`

Kiro supports renaming the installed power identity. Declare in `kiro.plugins.json`:

```json
{
  "ghostship": {
    "alias": "corsair"
  }
}
```

### Merge order

```
plugins.json
  ↓
<harness>.plugins.json   (enable/disable, alias for kiro)
```

### How each harness installs

| Harness | Mechanism | Notes |
|---------|-----------|-------|
| **Kiro** | `kiro-cli powers install <path>` | MCP declared in the power is NOT written to `mcp.json`. Supports `alias`. |
| **Antigravity** | `agy plugin install <path>` | Installs to `~/.gemini/config/plugins/`. Supports `alias` (patches manifest name). |
| **Codex** | `codex plugin marketplace add` + `codex plugin add` | Marketplace model; local or cloned path registered as marketplace. |
| **OpenCode** | Skills + MCP extraction | No native installer. Setup reads `plugin.json` and `mcp.json` from the plugin root and injects skills paths and MCP servers directly into `opencode.json`. Reads `plugins.json` + `opencode.plugins.json`. |

---

## Claude plugins — Claude Code only

Claude runs its own plugin system, independent of Agent Plugins. Declare Claude plugins in `claude.plugins.json`. Setup calls `claude plugin marketplace add` + `claude plugin add` using the cloned cache root as the marketplace path.

The plugin must have `.claude-plugin/marketplace.json` at the cache root (or at the local path for `path` entries).

### File naming

| Pattern | Purpose | Gitignored |
|---------|---------|-----------|
| `claude.plugins.json` | Claude plugins, installed to Claude Code only | No |

### Schema

Same `url`, `path`, `ref`, `enabled` fields as Agent Plugins. No `subdir` — Claude discovers the plugin root from `marketplace.json` internally. No `alias` support.

```json
{
  "ghostship": {
    "url": "https://github.com/mcteamstar/ghostship",
    "enabled": true
  }
}
```

---

## Dual-stack plugins

A dual-stack plugin ships one repo that works for both systems. The repo has an Agent Plugins `plugin.json` (inside a subdirectory) and a Claude `marketplace.json` at the root. Ghostship is the reference example.

**`plugins/plugins.json`** — Agent Plugins clients use `subdir` to find the manifest:
```json
{
  "ghostship": {
    "url": "https://github.com/mcteamstar/ghostship",
    "subdir": ".claude-plugin",
    "enabled": true
  }
}
```

**`plugins/claude.plugins.json`** — Claude installs natively from the same repo:
```json
{
  "ghostship": {
    "url": "https://github.com/mcteamstar/ghostship",
    "enabled": true
  }
}
```

**How it works:**
- Kiro / AGY / Codex: `subdir` points them at `.claude-plugin/` where the Agent Plugins `plugin.json` lives
- Claude: gets the repo root; finds `.claude-plugin/marketplace.json` there, which points Claude at `.claude-plugin/` as the plugin source

**Repo layout:**
```
ghostship/
├── marketplace.json          ← Claude marketplace descriptor (repo root)
└── .claude-plugin/
    ├── plugin.json           ← Agent Plugins manifest
    ├── marketplace.json      ← Claude marketplace source entry
    ├── mcp.json
    └── skills/
```

---

## Plugin vs MCP

| Use a **plugin** when | Use **MCP in `mcp/servers.json`** when |
|---|---|
| Skills come bundled with the server | No skills needed, just tools |
| The server is local or unauthenticated | The server requires auth (API key, Bearer token) |
| You want keyword-activated context loading | It's a remote or private endpoint |
| You want it portable and shareable | Config is per-user or per-environment |

Agent Plugins prohibits secrets in remote MCP URLs or headers. Auth goes in `mcp/servers.json` + `mcp/secrets.json`.

---

## Files in this directory

```
plugins.json              — Agent Plugins list (Kiro, AGY, Codex)
claude.plugins.json       — Claude plugin list (Claude Code only)
kiro.plugins.json         — Kiro overrides (alias, enable/disable)
```

Create other per-harness overrides as needed:
```
antigravity.plugins.json  — AGY overrides (optional)
codex.plugins.json        — Codex overrides (optional)
```
