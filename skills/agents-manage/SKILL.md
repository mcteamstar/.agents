---
name: agents-manage
description: Manage MCP servers and plugins across agent harnesses via .agents. Use when adding, enabling, disabling, or configuring MCP servers or Agent Plugins — including git URL sources, per-harness overrides, secrets, and aliases.
version: 2.0.0
---

# .agents Management

Manage MCP servers and plugins across all agent harnesses. Both systems follow the same layered config model: a canonical JSON file, optional per-harness overrides, and `~/.agents/setup` to apply.

## MCP servers

Add tool servers (remote APIs, local processes) to all harnesses.

See `references/mcp.md` for the full reference: file layout, per-harness enable/disable, secrets, tool aliases, and reload instructions.

## Plugins

Install [Agent Plugins](https://agent-plugins.org/) that bundle skills and local MCP together as one unit. Supports local paths and git URL sources with automatic caching.

See `references/plugins.md` for the full reference: schema, git URL caching, Kiro alias, harness support, and the plugin vs MCP decision guide.

## When to use each

| Use **MCP** (`mcp/servers.json`) | Use **plugins** (`plugins/plugins.json`) |
|---|---|
| Remote or authenticated server | Local or unauthenticated server |
| Tools only, no skills | Skills bundled with the server |
| Per-user or per-environment config | Portable, shareable package |
| Auth via secrets.json | No secrets (spec prohibits them) |

## Applying changes

```bash
~/.agents/setup          # all harnesses
~/.agents/setup kiro     # one harness
```
