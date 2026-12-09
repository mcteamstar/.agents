# mcp/

MCP server configuration for all agent harnesses (Claude, Kiro, OpenCode, Antigravity, Codex).

## File naming convention

Every file in this directory follows one of these patterns:

| Pattern | Purpose | Gitignored |
|---------|---------|-----------|
| `servers.json` | Canonical server definitions, shared across all harnesses | No |
| `<harness>.servers.json` | Per-harness config overrides (env tweaks, enabled state) | No |
| `secrets.json` | Secret values applied to all harnesses | Yes |
| `<harness>.secrets.json` | Secret values for one harness only | Yes |
| `*.example` | Copy-and-fill templates for gitignored files | No |

All files share the same top-level schema: an object keyed by server name, values merged via deep merge.

## Schema

```json
{
  "<server-name>": {
    "command": "...",
    "args": ["..."],
    "env": {
      "KEY": "value"
    },
    "type": "stdio",
    "enabled": false
  }
}
```

Only `servers.json` is expected to have the full definition for each server. All other files only need to include the fields they want to override.

### `enabled` state

`setup` translates the canonical `enabled` field to each harness's native format. `enabled: true/false` is the only accepted field — using the old `disabled` key causes `setup` to abort with a migration error.

| Case | Behaviour |
|------|-----------|
| `"enabled": true` | Server is activated in the harness config |
| `"enabled": false` | Server is disabled in the harness config |
| `enabled` absent | Defaults to disabled |

**Harness translation:**

| Harness | Native field | How `setup` applies it |
|---------|-------------|------------------------|
| Kiro | `disabled` | `enabled: true` → no `disabled` key; `enabled: false` or absent → `disabled: true` |
| Claude | `disabled` | same as Kiro |
| Antigravity | `disabled` | same as Kiro |
| OpenCode | (omission) | `enabled: true` → server included; `enabled: false` or absent → server omitted |
| Codex | `enabled` | passed through as-is |

#### Migration from `disabled` (v2.0.0 breaking change)

If your fork's `mcp/*.servers.json` or `mcp/*.secrets.json` files use `disabled`, rename the field with the value inverted before running `setup`:

- `"disabled": true` → `"enabled": false`
- `"disabled": false` → `"enabled": true`

`setup` will print an error naming each offending file and key if `disabled` is detected.

## Merge order

`setup` applies layers in this order for each harness, with later layers winning:

```
servers.json
  ↓
<harness>.servers.json   (harness config: env, enabled, etc.)
  ↓
secrets.json             (shared secrets: API keys)
  ↓
<harness>.secrets.json   (harness-specific secrets, optional)
```

## Current servers

| Server | Command | Notes |
|--------|---------|-------|
| `playwright` | `npx @playwright/mcp@latest` | Browser automation |

## Adding a new server

1. Add the full definition to `servers.json`
2. To enable it, add `"enabled": true` to `servers.json` or a specific `<harness>.servers.json`
3. If it needs secrets, add them to `secrets.json` (or a harness-specific `.secrets.json`)
4. Run `~/.agents/setup` to apply

## Adding MCP tool aliases (kiro only)

Kiro flattens all MCP tool names into a single unprefixed namespace. When two servers expose identically-named tools (e.g. `carrier::crews` and `corsair::crews`), only one is reachable. Other harnesses handle this natively (Claude: `server__tool`, Codex: `mcp__server__tool`, OpenCode/Antigravity: `server_tool`).

Declare aliases in `kiro.servers.json` under a top-level `@aliases` key:

```json
{
  "@aliases": {
    "corsair::crews": "corsair_crews",
    "corsair::launch": "corsair_launch"
  }
}
```

Each entry maps `"server::tool"` to a distinct alias name. `setup` merges these into `toolAliases` in `~/.kiro/agents/general.json` on every run. The merge is non-destructive: declared aliases overwrite matching keys; any `toolAliases` entries not present in `kiro.servers.json` are left unchanged.

> **Stale aliases are never removed automatically.** If you delete an entry from `kiro.servers.json`, you must also manually remove the corresponding key from `~/.kiro/agents/general.json`.

## Files in this directory

```
servers.json              — canonical definitions
secrets.json              — shared secrets (gitignored)
secrets.json.example      — template for secrets.json
```

Create per-harness files as needed:

```
<harness>.servers.json    — per-harness overrides (optional, not committed by default)
<harness>.secrets.json    — per-harness secrets (gitignored, optional)
```
