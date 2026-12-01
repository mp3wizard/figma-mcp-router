---
name: figma-mcp-router
description: "Read this skill before ANY Figma task to select the correct Figma MCP server or the figma-cli. Trigger on: design to code, motion to code, export video, animation, auto layout, grid layout, design tokens, token sync, variables, Code Connect, design system from code, component docs, parity check, slots, component set, FigJam, annotations, comments, capture website, HTML to Figma, import web page, import SVG icons, icon set, export assets, Mermaid diagram, design-system adherence, branch, render JSX, download assets, blame, version diff, changelog, Figma Slides, speaker notes, Figma Specs, PRD, generate image, send code to Figma, code layer, shaders, generative plugin, Weave, shared library, rate limit, 429, figma-cli. Thai triggers: งาน Figma ทุกประเภท, design token, ดึง token เป็น code, sync token กลับ Figma, สร้าง component, ตรวจ parity, ตรวจ drift, จัดการ design system, ดึง design system จาก code, FigJam board, annotation, generate code จาก design, batch variable, ดาวน์โหลด asset, ใครแก้ไฟล์, เทียบ version, สร้าง changelog, สไลด์, บทพูดสไลด์, ดึง component ข้ามไฟล์, ติด rate limit, ใช้ MCP หรือ CLI ตัวไหน."
metadata:
  version: "2.5.0"
---

<default_to_action>
Select and use the correct route immediately after reading this skill. Do not ask the user which tool to use — infer it from the Decision Matrix. When the match is ambiguous, run the TypeSafe router (below) instead of asking. If the task spans several routes, use them together per the complementary workflow.
</default_to_action>

<use_parallel_tool_calls>
Make independent Figma tool calls in parallel where results do not depend on each other. For example, read component specs and fetch token values simultaneously when neither depends on the other.
</use_parallel_tool_calls>

# Figma MCP Router

Picks one of three routes per task:

| Route | What it is | Wins at |
|---|---|---|
| **Official** | Figma-hosted remote MCP (first-party) | code-gen, Code Connect, DS discovery, asset I/O, motion/video/shaders, AI image generation, importing code into Figma Code, `use_figma` canvas writes incl. Slides speaker notes and Figma Specs |
| **Console** | Figma Console MCP (self-hosted, Desktop Bridge plugin) | DS operations: tokens, batch variables, audit, parity, docs, slots, FigJam edits, Slides structure, version forensics |
| **figma-cli** | Local CLI over Figma Desktop CDP (`figma-cli`, not an MCP) | JSX canvas writes with no API key and no quota, live-website recreate, CI drift checks |

> **Data as of 2026-12-01** · Official 50 tools (guide skills v2.2.246) · Console v2.5.1 (158 tools Local mode, 127 Cloud mode) · figma-cli v2.2.5
> Framelink / Sunnyside / Claude Talk to Figma are not installed here — do not route to them.

**Availability check first.** Route only to what is actually connected. Official tools may appear under more than one server prefix — match on tool name (`get_design_context`), not prefix. Some Official tools are gated per account (`generate_figma_design`, `generate_deck`, `html_to_figma`): treat them as unavailable unless they appear in the tool list. When `create_session` is in the tool list, call it once the fileKey is known (`fileKey` + short `description`) before any Official file tool, read-only ones included, and pass the returned `sessionId` to every call that accepts it. `generate_image` spends Figma AI credits on every call; `send_code_to_figma` into a Design file needs `whoami.code_layers_enabled`; for Figma Specs, check that `figma.spec` is defined in the first `use_figma` script (undefined = Specs not enabled on that plan, stop). figma-cli: `figma-cli status` must report both CDP and daemon connected. Console Cloud mode lacks Local-only tools (`figma_ds_*`, `figma_execute_across_files`, `figma_preview/publish/unpublish_code_connect`). Console v2.x Local mode lists only a core set: before using a tool from another toolset (`variables`, `components`, `parity`, `docs`, `debug`, `motion`, `figjam`, `slides`, `extraction`, `assets`, `codeconnect`, `inspect`), call `figma_enable_toolsets`; if the tool still is not listed, run it through `figma_call` (non-destructive tools only). `generate_vector_illustration` spends Figma AI credits like `generate_image`.

## Decision Matrix

The **Fallback** column is the only allowed substitute when the route is unavailable or quota-blocked. `none` = no equivalent: retry once, tell the user, stop. Never substitute a different capability.

| Task | MCP | Primary Tool | Fallback |
|------|-----|-------------|----------|
| Generate framework-specific code (React, Vue, SwiftUI…) from a static Figma design: layout, styles, components | Official | `get_design_context` | figma-cli: `figma-cli export-jsx` (React only) |
| Turn a Figma animation, transition or motion timeline into code (CSS @keyframes, motion.dev, React) | Official | `get_motion_context` (after `get_design_context`) | none |
| Render an animation timeline node to an MP4 video file | Official | `export_video` | Console: `figma_export_animation` |
| Export an animated frame as a GIF or WebM file | Console | `figma_export_animation` (Local writes the file, needs `overwrite: true` to replace; Cloud returns base64 up to 5 MB) | none |
| Generate Code Connect files (`.figma.ts`) from the repo's real component props, audit mapping drift for CI, or preview/publish them with the Code Connect CLI | Console | `figma_generate_code_connect`, `figma_audit_code_connect`, `figma_get_code_connect_map`; Local mode: `figma_preview_code_connect`, `figma_publish_code_connect`, `figma_unpublish_code_connect` (publish is a dry run first, confirm before the real run) | none |
| Map Figma components to codebase components with Code Connect | Official | `add_code_connect_map`, `get_code_connect_suggestions`, `send_code_connect_mappings` (never retry `CODE_CONNECT_MAPPING_ALREADY_EXISTS` / `_COMPONENT_NOT_PUBLISHED` / `_UNPUBLISHED` unchanged) | none |
| Find which components or tokens exist in the design system libraries (discovery, not export) | Official | `search_design_system` | Console: `figma_search_components` |
| Read which libraries are bound to the file | Official | `get_libraries` | Console: `figma_get_library_components` |
| Download icons or images from a file as real SVG/PNG/JPG/PDF files in batch | Official | `download_assets` | Console: `figma_export_assets` |
| Upload images or assets into a Figma file | Official | `upload_assets` | Console: `figma_import_image` |
| Import SVG icons or a whole icon folder as icon components and variant sets (from file names), color bound to a token variable, re-import updating in place | Console | `figma_import_svg` (`assets` toolset; `dryRun` first for large sets) | none |
| Generate a new vector icon, logo or illustration from a prompt | Official | `generate_vector_illustration` (spends Figma AI credits; confirm with the user first) | Console: `figma_import_svg` (agent writes the SVG; no credits) |
| Create or edit a new design on the canvas from a natural-language description (layout, frames, components; not AI raster image generation) | Official | `use_figma` (load `/figma-use` first) | figma-cli: `figma-cli render` |
| Write or read presenter speaker notes on Figma Slides | Official | `use_figma` + `/figma-use-slides` (`slide.speakerNotes`) | none |
| Generate a raster image from a prompt onto the canvas (new frame, or replace an existing image fill) | Official | `generate_image` (spends Figma AI credits; confirm with the user first) | none |
| Import a local code project into Figma Code (Make) or a Design code layer | Official | `send_code_to_figma` (load `figma-code-workflows`; call without upload for instructions, upload the archive, call again with the receipt within 1 h) | none |
| Read, write or comment on a Figma Spec (PRD, brief, RFC) | Official | `use_figma` + `/figma-spec` (`figma.spec` must be defined) | none |
| Generate a whole Figma Slides deck with content from a prompt | Official | `generate_deck` if connected, else `use_figma` + `/figma-use-slides` | Console: `figma_create_slide`, `figma_add_text_to_slide` (no speaker notes) |
| Write a new shader or edit a shader's source (effects and fills) | Official | `create_shader`, `update_shader`, `get_shader`, `list_shaders`, `list_file_shaders` | none |
| Apply an existing shader to a layer's fills, strokes or effects, or set an applied shader's properties by name | Console | `figma_list_shaders`, `figma_apply_shader` | none |
| Write a custom Figma plugin with UI into the team library | Official | `create_generative_plugin`, `update_generative_plugin`, `get_generative_plugin`, `list_generative_plugins` (load `figma-generative-plugins` first) | none |
| Build or edit a Weave workflow graph (nodes, edges, groups) or find a workflow by name | Official | `weave_get_node_catalog`, `weave_build_workflow`, `weave_get_workflow`, `weave_search_workspace` (load `figma-weave-workflows` first; running a workflow is not supported) | none |
| Run a specific Weave workflow or a named Weave AI image/video model from the agent | Official | `weave_find_model`, `weave_get_tool_inputs`, `weave_run_tool`, `weave_run_model` (+ upload, poll, cancel; first call only quotes) | none |
| Draw a new FigJam diagram (flowchart, sequence, architecture) from a description | Official | `generate_diagram` | Console: `figjam_generate_diagram` |
| Redraw a generated FigJam diagram in place from new Mermaid/JSON, or read a diagram or hand-drawn board back as Mermaid | Console | `figjam_replace_diagram`, `figjam_read_diagram`, `figjam_generate_diagram` (`figjam` toolset) | none |
| Capture a live running web UI into editable Figma design layers | Official | `generate_figma_design` (if connected) | Console: `figma_import_html` (binds the file's variables and text styles) |
| Convert HTML already in hand into Figma design layers | Official | `html_to_figma` (if connected) | Console: `figma_import_html` |
| Set auto layout or CSS-style grid layout on a frame (direction, gap, padding, wrap, grid tracks, spans) | Console | `figma_set_layout` | Official: `use_figma` |
| Find the code layers on a page or across a file (position, size, linked dev resources; creating/editing code layers is Official `send_code_to_figma`) | Console | `figma_get_code_layers` | none |
| Batch create or update 10+ variables or tokens | Console | `figma_batch_create_variables`, `figma_batch_update_variables` | figma-cli: `figma-cli variables` |
| Set up a full token architecture with collections and modes | Console | `figma_setup_design_tokens` | figma-cli: `figma-cli tokens` |
| Export Figma variables to code token files (DTCG, CSS, SCSS, Tailwind, TS, Style Dictionary, Tokens Studio), including values aliased from other libraries (≥ v2.5.0, read through the Desktop Bridge; `libraryTokens: "skip"` keeps the old behavior) | Console | `figma_export_tokens` | none |
| Import or sync token values from code (DTCG JSON, CSS, Tailwind config) into Figma variables, diff-aware, including motion tokens (TIMING/EASING from DTCG `duration`/`cubicBezier`) | Console | `figma_import_tokens` (CSS/Tailwind: `figma_ds_extract_tokens` first) | figma-cli: `figma-cli import` |
| Extract a design system from an existing app codebase: analyze, tokens, Storybook scaffold, verify | Console | `figma_ds_analyze`, `figma_ds_extract_tokens`, `figma_ds_extract_component`, `figma_ds_scaffold`, `figma_ds_setup_storybook`, `figma_ds_verify`, `figma_ds_status` (Local mode) | none |
| Check one component's design against its code for parity, interactively | Console | `figma_check_design_parity` | figma-cli: `figma-cli check` |
| Generate component documentation | Console | `figma_generate_component_doc` | none |
| Deep component spec or variant analysis for developers | Console | `figma_get_component_for_development_deep`, `figma_analyze_component_set` | none |
| Build a component set from a variant matrix (State × Size…) in one call | Console | `figma_create_component_set` | figma-cli: `figma-cli variants` |
| Create or fill component slots | Console | `figma_create_slot`, `figma_get_slots`, `figma_append_to_slot`, `figma_reset_slot`, `figma_add_slot_property` | figma-cli: `figma-cli slot` |
| Build a screen with the design system's real components and check adherence (gap notes, hand-built look-alikes, unbound values) in Figma or in generated code | Console | `figma_resolve_components`, `figma_bind_tokens`, `figma_audit_adherence`, `figma_audit_code_adherence`, `figma_check_library_parity` | none |
| Audit, lint or accessibility-scan a design system | Console | `figma_audit_design_system_report`, `figma_lint_design`, `figma_audit_component_accessibility`, `figma_scan_code_accessibility` | figma-cli: `figma-cli lint`, `figma-cli a11y` |
| Browse tokens or a design-system health dashboard as an interactive app in chat (token download, Ask to fix, Open in Figma) | Console | `figma_browse_tokens`, `figma_audit_design_system` (MCP Apps, ≥ v2.4.0, Local and Cloud; client must support MCP Apps) | Console: `figma_audit_design_system_report` / `figma_export_tokens` |
| Read or write design annotations | Console | `figma_get_annotations`, `figma_set_annotations` | figma-cli: `figma-cli annotate` |
| Post or read review comments on a file | Console | `figma_post_comment`, `figma_get_comments` | Official: `get_comments` (read only) |
| Create a branch of a main Design file | Official | `create_branch` (Organization/Enterprise plans only) | none |
| Edit an existing FigJam board: stickies, connectors, tables, code blocks, sections, auto-arrange | Console | `figjam_create_stickies`, `figjam_create_connector`, `figjam_create_table`, `figjam_create_code_block`, `figjam_create_section`, `figjam_auto_arrange` | figma-cli: `figma-cli figjam` |
| Restructure an existing Slides deck: add, duplicate, delete, reorder slides, backgrounds, transitions | Console | `figma_create_slide`, `figma_duplicate_slide`, `figma_delete_slide`, `figma_reorder_slides`, `figma_set_slide_background`, `figma_set_slide_transition` | Official: `use_figma` + `/figma-use-slides` |
| Find who edited a node, diff two versions, or build a changelog | Console | `figma_get_file_versions`, `figma_blame_node`, `figma_diff_versions`, `figma_generate_changelog` (uses REST quota) | none |
| Inspect a shared-library component by key or import library variables | Console | `figma_get_library_component_by_key`, `figma_get_library_variables`, `figma_import_library_variable` | none |
| Place an instance of an existing component on the canvas | Console | `figma_instantiate_component` | figma-cli: `figma-cli instantiate` |
| Run the same script across several open Figma files | Console | `figma_execute_across_files` (Local mode) | none |
| Debug a Figma plugin or read its console logs | Console | `figma_watch_console`, `figma_get_console_logs` | none |
| Render a screen or UI from JSX code onto the canvas | figma-cli | `figma-cli render`, `figma-cli render-batch` | Console: `figma_execute` |
| Recreate or screenshot a live website as a static Figma reference | figma-cli | `figma-cli recreate-url`, `figma-cli screenshot-url` | none |
| Fail a CI job on design-system drift against a committed snapshot, no model involved | figma-cli | `figma-cli snapshot`, `figma-cli check` | Console: `figma_check_design_parity` |
| Round-trip a DESIGN.md file with Figma (extract the file to DESIGN.md, import it back) | figma-cli | `figma-cli extract`, `figma-cli import` | none |
| Apply, read or remove Figma Motion animations on a layer (presets, custom animation styles, keyframe tracks) or manage custom animation styles | Console | `figma_apply_animation`, `figma_get_animations`, `figma_remove_animation`, `figma_manage_animation_styles` | figma-cli: `figma-cli motion` |

### Default routing rule

- **Discovery + shipping to code** (search, libraries, codegen, Code Connect, assets, motion-to-code, MP4 video, writing shaders) → **Official**
- **Operations** (create / edit / audit / sync / batch / forensics, applying motion/shaders/layout) → **Console**
- **JSX canvas writes, CI drift, or no Official access** → **figma-cli**

### Write canvas — plan-aware

- Pro+ with Dev/Full seat → **Official** `use_figma` (first-party; writes Design, FigJam, Slides — not Make)
- Starter (free) plan, View/Collab seat, or Official quota exhausted → that row's Fallback (usually `figma-cli render`)
- Batch DS-structured writes → **Console** (plan-independent)

Speaker notes are Official-only: Console's 16 Slides tools do not touch notes and `speakerNotes` is not in the public Plugin API typings (1.140.0). Checked from typings only — if Figma exposes it, `figma_execute` could write notes.

---

## TypeSafe router (ambiguous tasks)

When the task matches **no row clearly, or rows on different routes**, ask TypeSafe's Jev model to pick the row. Clear single-row match → skip this and act.

```bash
python3 "<this skill's base directory>/scripts/route.py" --task "<one-line task>" \
  --plan pro --seat dev --available official,console,figma-cli
```

Always quote the path (the installed skill directory contains spaces).

- Required: `--plan` starter|pro|org (`free` = `starter`) · `--seat` view|collab|dev|full · `--available` = routes that passed the availability check. Add `--official-exhausted` after a 429 or daily cap.
- Output JSON: `route`, `tool`, `capability`, `fallback`, `route_p` (probability mass of the picked row's route across all its rows — before any fallback), `row_p`, `top3`, `warnings`, and `rerouted_from` when the Fallback column was used.
- If the returned `tool` is not in your tool list (gated Official tools such as `generate_figma_design`), use `fallback`.
- Jev only picks the capability row. Code owns policy: availability, plan/seat quota, Weave cost gate, REST-quota warnings — always via the row's Fallback column, never by jumping to a different capability.
- `low_confidence` (route mass < 0.5) or route `none_of_above` → use the default routing rule; mention `top3` to the user.
- The Decision Matrix above is the single source of options and fallbacks — edit rows here, not in the script.
- Key: `TYPESAFE_API_KEY` env, else `~/.config/typesafe/env`. No key / no network / bad response → exit 2 with `fallback` — route from the matrix yourself, never block.
- Privacy: the task string is sent to api.typesafe.ai. The script refuses URLs, `figma.com` and file-key-like strings. Never include client names or node content.
- `--selftest` checks parsing and policy offline; `--eval` runs a fixed set of real task strings against the live model.

---

## Rate limits — seat decides, not call frequency

| Limit | View / Collab | Dev/Full · Starter | Dev/Full · Pro | Dev/Full · Org+ |
|---|---|---|---|---|
| REST Tier 1 (file, nodes, image export) | 6 / month | 10 / min | 15 / min | 20 / min |
| REST Tier 2 (version history, variables, comments) | 5 / min | 25 / min | 50 / min | 100 / min |
| REST Tier 3 (file metadata, components/styles, POST variables) | 10 / min | 50 / min | 100 / min | 150 / min |
| Official MCP | 6 / month | 6 / month | 200 / day + 10 / min | 600 / day + 20 / min |

- **Uses REST quota:** Console version/diff/blame tools (blame ≈ log₂(N) calls; `figma_get_file_versions` pages 50 at a time, diff costs 2 per comparison + 2 per component).
- **No quota:** figma-cli (CDP), Console writes via Desktop Bridge.
- Official exempt calls: `add_code_connect_map`, `generate_figma_design`, `whoami`.
- **On 429:** let Console finish its own retry (3 tries, honors `Retry-After` up to 30s, 50-snapshot cache) → narrow scope (one component, short version range) → move non-REST work to figma-cli / Console bridge → tell the user the real fix is a Dev/Full seat on Pro or higher.

---

## Reliability & Fallback Protocol

**Official MCP timeout** (large files / rate limit):
1. Retry once automatically
2. Use the row's Fallback; if it is `none`, tell the user and stop — do not substitute another capability
3. Always notify user: `"⚠️ Official MCP timed out. Switched to <fallback> to continue."`
4. Never silent-fail — always surface which route is active

**Console Desktop Bridge not responding:**
1. Wait ~15s — plugin auto-reconnect probe fires every 12s
2. Still down → `figma_diagnose` / `figma_reconnect`
3. Still down → re-import plugin manifest (Plugins → Development → Import from manifest → `~/.figma-console-mcp/plugin/manifest.json`)
4. Do not suggest restarting Claude or killing ports — unless the upgrade's release notes require a client restart (e.g. v1.38.2). v2.0.0, v2.1.1 and v2.1.2 need a plugin re-import; v2.2.x - v2.5.x are server-only

**figma-cli not connected:** `figma-cli status` → `figma-cli connect` (waits for Plugin API). Daemon older than CLI restarts itself (v2.2.4+).

**Console safety notes:**
- `figma_export_tokens` needs ≥ v1.40.1 (earlier versions could overwrite the token file with another file's data and report success). Confirm the active file first; prefer `strategy: "merge"`. Composed colors export correctly from v1.40.9. From v2.5.0 aliases into other libraries resolve to real values (needs the Desktop Bridge; without it the export falls back and says so), and `figma_import_tokens` never creates or changes library variables.
- `figma_set_fills` / `figma_set_strokes` accept CSS colors (`oklch()`, `lab()`, `color(display-p3 …)`, `hsl()`) from v1.46.0; `figma_set_text` sets `textWrapStyle` and `fontVariations` without resending text.
- Multi-file work: `figma_navigate` with `lock: true` pins the target file so writes cannot land in the designer's file; check `figma_list_open_files.targetLocked` before batch writes.

---

## Complementary Workflow

All routes can run in the same session.

```
1. Token/variable architecture setup  →  Console (figma_setup_design_tokens)
2. Component creation                 →  Console (systematic) | Official use_figma (agent-guided) | figma-cli render (JSX / no seat)
3. Code generation from final design  →  Official (get_design_context + get_motion_context + Code Connect)
4. Parity / drift detection           →  Console (figma_check_design_parity) | figma-cli check (CI)
5. Component docs + annotations       →  Console (figma_generate_component_doc)
```

**Cross-MCP library pipeline:**
```
discover (Official: search_design_system)
  → inspect       (Console: figma_get_library_component_by_key)
  → instantiate   (Console: figma_instantiate_component)
  → import tokens (Console: figma_get_library_variables → figma_import_library_variable)
```

**Token sync loop:**
```
figma_export_tokens  →  edit values in repo (DTCG JSON)  →  figma_import_tokens (dry-run → apply)
```

**Code → design system bootstrap (Console Local mode):**
```
figma_ds_analyze → figma_ds_extract_tokens → figma_import_tokens → figma_ds_scaffold → figma_ds_verify
```

**Deck with speaker notes:**
```
structure (Console slide tools or Official use_figma) → notes (Official use_figma slide.speakerNotes)
```

When in doubt: **Console for building, Official for discovery + shipping to code, figma-cli for JSX/CI or when there is no Official access.**

---

## Changelog

- **2.5.0 · 2026-12-01** — Console v2.4.1 → v2.5.1 (158 tools Local / 127 Cloud, unchanged): `figma_export_tokens` and the Token Browser resolve variables aliased from other libraries (export row and safety note updated); the bridge falls back to `127.0.0.1` when `::1` is unreachable. Official unchanged at 50 tools, guide skills v2.2.239 → v2.2.246.
- **2.4.0 · 2026-11-30** — Console v2.3.1 → v2.4.1 (158 tools Local unchanged, Cloud 124 → 127): MCP Apps (`figma_browse_tokens`, `figma_audit_design_system`) open again, run in Cloud Mode, and add Ask to fix, Open in Figma and token downloads (new matrix row); the audit now detects the primitive tier by structure; a disconnected pinned file no longer lets commands run in another file. Official unchanged (50 tools, no new guide commits).
- **2.3.1 · 2026-11-29** — Packaging only: the repo is now a plugin marketplace (`.claude-plugin/marketplace.json` + `plugin.json`, skill under `skills/figma-mcp-router/`), so claude.ai and Claude Code can install and update it from GitHub instead of a manual upload. Routing content unchanged.
- **2.3.0 · 2026-11-29** — Console v1.46.0 → v2.3.1 (130 → 158 tools Local, 124 Cloud): toolsets (call `figma_enable_toolsets` before non-core tools), design-system adherence (`figma_resolve_components`, `figma_audit_adherence`, `figma_audit_code_adherence`, `figma_check_library_parity`, `figma_bind_tokens`), assets (`figma_import_svg`, `figma_import_image`, `figma_export_assets`), FigJam diagrams (`figjam_generate_diagram` / `_replace_` / `_read_`), Code Connect generate/map/audit/publish, `figma_import_html`. Official 42 → 50 tools: `get_comments`, `create_branch`, `generate_vector_illustration`, `weave_build_workflow`, `weave_get_node_catalog`, `weave_get_workflow`, `weave_search_workspace`, `weave_request_report`; skills v2.2.239 (`figma-3d-transforms`, `figma-weave-workflows`, `send_code_to_figma` via GitHub/git). Seven rows added; fallbacks for asset download/upload, diagrams, HTML/web import and comments now point to the new Console tools.
- **2.2.0 · 2026-10-31** — Console v1.40.9 → v1.46.0 (121 → 130 tools): motion tools (`figma_apply_animation`, `figma_get_animations`, `figma_remove_animation`, `figma_manage_animation_styles`, `figma_export_animation`), `figma_get_code_layers`, motion tokens in `figma_import_tokens`, `figma_list_shaders` / `figma_apply_shader`, `figma_set_layout`, CSS colors and text wrap/variable-font axes. Motion authoring moves from figma-cli to Console (figma-cli is the fallback). Official still 42 tools: `create_session` added, `list_file_components_for_code_connect` gone; skills v2.2.174 (finer Code Connect errors, Specs checked via `figma.spec`).
- **2.1.0 · 2026-10-21** — Official 40 → 42 tools: `generate_image` (AI image to canvas, spends credits) and `send_code_to_figma` (local project → Figma Code / code layer); new Official skills `figma-spec` (Figma Specs) and `figma-code-workflows`; three matrix rows added. Console unchanged at v1.40.9 (open PRs #138/#139 not merged); figma-cli still v2.2.5 (unreleased Slides-connect fix on main).
- **2.0.0 · 2026-10-03** — figma-cli v2.2.5 added as third route; per-row Fallback column; TypeSafe router script; rate-limit section (seat-based). Official 25 → 40 tools (generative plugins, Weave, shaders writable, `get_figma_skill`); speaker notes via `use_figma` (Official-only). Console v1.40.9 composed-color token fix. Rows also added for features shipped since 2026-06-11: Official motion/video/shaders and `list_file_components_for_code_connect` (18 → 25); Console component set (v1.34), slots (v1.35), target lock (v1.36), audit report (v1.37), across-files (v1.39), `figma_ds_*` (v1.40.0). Web capture corrected to `generate_figma_design` (gated).
- **2026-06-11** — `use_figma` GA (paid); asset I/O, token export/import, forensics, Slides, shared-library rows; Discovery→Official / Operations→Console.
- **2026-03** — Official added `use_figma` write canvas (then beta), Code Connect suggestion engine.
