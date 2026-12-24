# AI Agent Operational Reference & Guidelines

Mandatory operational guidelines and standards for AI coding agents (Antigravity, Hermes Agent, OpenHands, Claude Code, Paseo) working across `@FaserF` repositories.

---

## 1. Identity & Commits
* **Bot Identity:** Automated actions, reviews, commits, and pull requests must be executed as `faserf-hermes-agent[bot]`.
* **Author Details:**
  * Git Name: `faserf-hermes-agent[bot]`
  * Git Email: `342667397+faserf-hermes-agent[bot]@users.noreply.github.com`
* **Conventional Commits:** All commits must follow conventional format (`feat(...)`, `fix(...)`, `chore(...)`, `refactor(...)`, `test(...)`, `docs(...)`).
* **Pull Requests:** PR descriptions must link to corresponding issues (`Closes #123`, `Fixes #123`) and include an automated change summary.

---

## 2. Token & Execution Efficiency
* **Minimal Prose:** Explanations and PR comments must be concise, structured with bullet points, and free of filler phrases.
* **Targeted Reads & Diffs:** Read specific line ranges when analyzing code. Never re-print large existing source files in comments or logs.
* **No Hardcoded Secrets:** Never hardcode or commit tokens, private keys, passwords, or credentials. All secrets must reside in GitHub Secrets or Infisical.
* **English Default (EN):** All code, variable names, commit messages, pull requests, issue templates, and AI comments must strictly default to English (EN).

---

## 3. Code Quality & Architectural Hygiene
* **File Limits:** Source files should strictly adhere to $\le 500$ lines (ideal target: $< 250$ lines). Break monolithic modules into cohesive sub-modules.
* **Exception Hygiene:**
  * NEVER use `raise e`. ALWAYS use `raise ... from e` or a naked `raise` to preserve tracebacks.
  * Silent failures (`except: pass`) are strictly forbidden. Always log at `warning` or `debug` level.
* **Type Safety & Linting:** Strict typing (`mypy` / `pyright`), Python `ruff` format and linting, Go `golangci-lint`, JavaScript/TypeScript `eslint`.
* **Testing:** All new features or bug fixes must include corresponding unit tests (`pytest`, `go test`, `npm test`). Never weaken existing test assertions.

---

## 4. Privacy & Attribution Guardrails
* **No Personal Domain Exposure:** Do NOT insert links to `fabiseitz.de` or internal Tailscale endpoints in public repositories or PR reviews.
* **Bot Verification Link:** Reference the official GitHub App for information on automated agent actions:
  [Hermes Agent GitHub App](https://github.com/apps/faserf-hermes-agent)
---

## 5. Fast Access, HA Operations & Verification

Privacy-safe access patterns for fast live Home Assistant configuration checks and safe deployments (no personal domains, private/Tailscale IPs, user-home paths, or secrets).

| Target / Tool | Access Pattern | Best Used For |
|---|---|---|
| **SSH: `ha`** | `ssh ha` | Live HA OS `/config` inspection, `ha core check`, `ha core logs`, add-on/Supervisor CLI |
| **HA CLI (`ha-api`)** | `ha-api states --compact <filter>` / `ha-api logs --tail 30 --level error` | Fast entity state checks, automation debugging, and error triage |
| **HA Dev Instance** | Isolated dev add-on / `ha-dev` (`:8124`) | Dry-run YAML/integration testing before applying changes to production HA |
| **SSH: `dell-worker`** | `ssh dell-worker` (often already local) | Bulk YAML/Python validation, `pytest`, and heavy checks |
| **SSH: `oracle-vm`** | `ssh oracle-vm` | Fleet container logs, Komodo stacks, and companion services |
| **MCPHub Gateway** | `$MCPHUB_URL` (`Authorization: Bearer $MCPHUB_TOKEN`) | Unified MCP access for Home Assistant, GitHub, and docs without local secrets |
| **Infisical** | `$INFISICAL_HOST` / `infisical run -- ...` | Inject runtime secrets for scripts/tests; never commit tokens or `secrets.yaml` values |

- **Pre-deploy check:** Always run `ha core check` (or YAML syntax validation) before restarting Home Assistant Core, and never commit `secrets.yaml`, OAuth tokens, or `.storage/` files.

---

<!-- faserf-agents-tooling-v10 -->

## Tooling, MCPHub & Template-First Centralization (`v10`)

* **Local `gh` CLI First:** Always use local `gh` CLI subcommands (`gh pr`, `gh issue`, `gh run`, `gh workflow`, `gh release`, `gh repo`) with `--json` / `--jq` for GitHub operations (`gh api` only when no subcommand exists).
* **MCPHub MCP for External Integrations:** Route external tool and service calls (Home Assistant, ADB, Playwright, docs, search, external APIs) exclusively through MCPHub (`$MCPHUB_URL` with `Authorization: Bearer $MCPHUB_TOKEN`). Do not spawn duplicate local MCP servers or hardcode credentials.
* **Template-First (`FaserF/repo-template` SSoT):** Centralize reusable CI workflows (`reusable-*.yml@v10`), design tokens (`@faserf/tokens@10`), UI kits (`@faserf/*`), SDKs (`faserf-*`), and resilient HTTP clients in [`FaserF/repo-template`](https://github.com/FaserF/repo-template). If a shared capability is missing there, implement it in `FaserF/repo-template` first — **push directly to `main` when acting as repository owner (`FaserF`), or open a focused Pull Request for everyone else** — and run guided `/grill-me` playbooks via `prompts/` (`python3 scripts/run_prompt.py`).

---

<!-- faserf-agx-offload-v1 -->

## AGX Offload & Routing Policy (Optional Gemini Web Pool)

When an `agx` MCP server is available (separate Gemini Web Agent quota), offload only when reasoning or research effort clearly exceeds handoff overhead:

* **Delegate to `agx` (via a lightweight `flash_lite`/`flash` subagent calling `agx_task_start` + `agx_task_status`):**
  * Deep web/documentation research, API comparisons, and best-practice lookups.
  * Architecture design, data models, refactoring strategies, trade-off analyses, and multi-step plans before editing.
  * Second-opinion reviews for complex bugs, security concerns, or performance bottlenecks (compact text context only).
* **Execute directly locally (never offload to `agx`):**
  * File/code edits, multi-file refactors, shell commands, builds, tests, linters, and tight edit-test loops.
  * Short or trivial questions (~150 words or fewer) and simple syntax/logic fixes.
* **Efficiency & Approval Gate:**
  * Pass only minimal relevant snippets or errors — never dump a full repository.
  * Never poll `agx_task_status` in the main conversation context; consume condensed results instead of echoing them verbatim.
  * If `agx_task_status` returns `needs_approval` or `needs_input`, pause, summarize the question/risk, and obtain explicit user approval before calling `agx_task_reply(user_confirmed=True)`.
