# Plugin Management Reference

Plugins follow the same layered model as MCP. All config lives in `~/.agents/plugins/`.

## File layout

```
plugins/plugins.json              ← canonical plugin list (all harnesses)
plugins/<harness>.plugins.json    ← per-harness overrides (create when needed)
plugins/.cache/                   ← git URL clone cache (gitignored)
```

## Schema

```json
{
  "my-plugin": {
    "path": "/absolute/or/${HOME}/relative/path",
    "enabled": true
  }
}
```

Or with a git URL (setup clones automatically):

```json
{
  "my-plugin": {
    "url": "https://github.com/owner/repo",
    "subdir": "path/within/repo",
    "ref": "main",
    "enabled": false
  }
}
```

| Field | Description |
|-------|-------------|
| `path` | Local plugin root. `${HOME}` expanded. Mutually exclusive with `url`. |
| `url` | Git repo URL. Clones to `plugins/.cache/<name>/` on first use, pulls on subsequent runs. |
| `subdir` | Plugin root within the cloned repo (for repos where the plugin isn't at the root). |
| `ref` | Branch, tag, or commit to pin. Default branch if omitted. |
| `enabled` | `true` by default. `false` suppresses across all harnesses and uninstalls if already installed. |

## Kiro alias

Kiro supports a post-install rename of the power's identity. Skills keep their original names. Add to `plugins/kiro.plugins.json`:

```json
{
  "ghostship": {
    "alias": "corsair"
  }
}
```

## Harness support

| Harness | Mechanism | Notes |
|---------|-----------|-------|
| **Kiro** | `kiro-cli powers install` | MCP managed internally; not written to `mcp.json`. Alias supported. |
| **Claude Code** | `claude plugin marketplace add` + `claude plugin add` | Agent Plugins sources auto-adapted. No alias. |
| **Codex** | `codex plugin marketplace add` + `codex plugin add` | No alias. |
| **OpenCode** | Not supported | npm/TypeScript plugin system is unrelated. |

## Adding a plugin

1. Add an entry to `plugins/plugins.json` with a `path` or `url`
2. For git URLs, setup handles cloning automatically
3. If using Kiro and you want a different installed name, add `alias` to `plugins/kiro.plugins.json`
4. Run `~/.agents/setup`

## Git URL cache

Clones land in `plugins/.cache/<name>/` (gitignored). To force a fresh clone, delete the cache directory and re-run setup.
