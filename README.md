# figma-mcp-router

A Claude skill that picks the right tool for any Figma task, choosing between three routes:

| Route | What it is | Best at |
|---|---|---|
| **Official** | Figma-hosted remote MCP server | design-to-code, Code Connect, design-system discovery, asset I/O, motion/video/shaders, AI image generation, code import into Figma Code, `use_figma` canvas writes (incl. Slides speaker notes, Figma Specs) |
| **Console** | [Figma Console MCP](https://github.com/southleft/figma-console-mcp), self-hosted via the Desktop Bridge plugin | design-system operations: tokens, batch variables, audit, parity, docs, slots, FigJam, Slides structure, version forensics |
| **figma-cli** | [figma-cli](https://github.com/silships/figma-cli), local CLI over Figma Desktop CDP | JSX canvas writes with no API key and no quota, website recreate, CI drift checks |

Version **2.3.1** · data as of 2026-11-29 (Official 50 tools · Console v2.3.1 · figma-cli v2.2.5).

## How it works

[`SKILL.md`](skills/figma-mcp-router/SKILL.md) holds a **Decision Matrix**: one row per task type, with columns for the route, the primary tool, and a **Fallback**. If a route is unavailable or out of quota, Claude may only use that row's listed fallback. When the fallback is `none`, it stops and tells the user instead of switching to a different capability.

The skill also covers:

- seat-based rate limits (REST tiers 1–3 and Official MCP caps), with what to do after a 429
- plan-aware canvas writes
- reliability steps for each route
- multi-route workflows such as the token sync loop, the code → design-system bootstrap, and decks with speaker notes

## TypeSafe router

Claude handles clear tasks straight from the matrix. For ambiguous tasks, [`scripts/route.py`](skills/figma-mcp-router/scripts/route.py) asks [TypeSafe](https://docs.typesafe.ai)'s Jev model to pick a matrix row. Code then applies policy:

- **Availability:** checks which routes are actually connected.
- **Quota:** applies plan and seat limits.
- **Fallback:** if a route is out, uses that row's Fallback.
- **Warnings:** Weave cost gate and REST quota.

```bash
python3 skills/figma-mcp-router/scripts/route.py --task "add speaker notes to every slide" \
  --plan pro --seat dev --available official,console,figma-cli
```

| Flag | Values |
|---|---|
| `--plan` | `starter` (`free`), `pro`, `org` |
| `--seat` | `view`, `collab`, `dev`, `full` |
| `--available` | comma list of connected routes |
| `--official-exhausted` | Official hit 429 or its daily cap |
| `--dry-run` | print the request without calling the API |
| `--selftest` | offline parser + policy checks |
| `--eval` | 15 fixed task strings (EN + TH) against the live model |

The output is JSON with these fields:

- `route`, `tool`, `capability` and `fallback`
- `route_p`, the probability mass of the route the model picked, summed over its rows
- `row_p`, `top3` and `warnings`
- `rerouted_from`, present only when the fallback was used

The script uses only the Python standard library.

- **API key:** read from `TYPESAFE_API_KEY`, or from `~/.config/typesafe/env` if the variable isn't set.
- **Failure:** with no key, no network or a bad response, the script exits with code 2 and prints a `fallback` message. Claude then routes from the matrix, so routing never blocks.
- **Privacy:** the task string is sent to api.typesafe.ai, so the script refuses tasks that contain URLs, `figma.com` or strings that look like file keys. It also never follows redirects, so the key can't leak to another host.

## Install

This repository is a plugin marketplace with one plugin, `figma-mcp-router`. Installing it from GitHub keeps the skill in step with this repo.

**claude.ai / Claude Desktop / Cowork:** Customize → Plugins → Add → Add marketplace → enter `mp3wizard/figma-mcp-router`. Then add the `figma-mcp-router` plugin from Discover. Turn on **Sync automatically**, or use **Check for updates** after a push. The plugin syncs to Claude Code at its next start.

**Claude Code only:**

```bash
claude plugin marketplace add mp3wizard/figma-mcp-router
claude plugin install figma-mcp-router@mp3wizard-figma-mcp-router
```

Layout: `.claude-plugin/marketplace.json` lists the plugin, `.claude-plugin/plugin.json` is its manifest, and the skill lives in `skills/figma-mcp-router/` (`SKILL.md` + `scripts/route.py`).

## Maintaining

The Decision Matrix in `skills/figma-mcp-router/SKILL.md` is the single source of truth: `route.py` parses it at runtime. To add or change a capability, edit the matrix row and don't touch the script. Afterwards, run:

```bash
python3 skills/figma-mcp-router/scripts/route.py --selftest
python3 skills/figma-mcp-router/scripts/route.py --eval
```

Version history is in the Changelog section at the bottom of `SKILL.md`.

**Releasing:** bump `version` in `.claude-plugin/plugin.json` (and `metadata.version` in `SKILL.md`) on every change. Installed copies only update when that version changes.
