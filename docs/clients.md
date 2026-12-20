# Set up your coding agent

## Choose ClickUp and GitHub independently

**Default: hosted ClickUp + GitHub CLI.** Use official ClickUp MCP with browser-based OAuth and reuse `gh` sign-in across authorized GitHub repositories. No ClickUp desktop app, ClickUp CLI, personal ClickUp token, local helper or bridge is required. The installer checks GitHub sign-in; only the running agent can verify ClickUp OAuth and actual repository access.

Use `onboard --mode hosted --github cli` explicitly for this combination. `--mode hosted --github hosted` instead selects an existing approved hosted GitHub connection. **Strict remote-only** (`--mode remote-only`, legacy `--mode oauth`) requires both connections to be hosted and never invokes `gh`. Missing or banned selected backends mean STOP; do not automatically fall back.

**Local-helper** (`--mode local-helper`, legacy `--mode cli`) separately installs `cup`/`cu-work` and requires its own ClickUp token. Existing `setup`/`update` keep their local-helper semantics. Hosted operations use agent-instruction safeguards, outside helper receipts, locks and completion gates.

Installation does not need Node: [choose a route](#choose-an-installation-route) by what the machine has. Node 22+ is needed only for the npx route and for local-helper mode, because Krodak's `cup` is an npm package. The default GitHub backend also needs an already allowed GitHub CLI. See [modes and host constraints](modes.md).

Check [ClickUp’s current connection requirements](https://developer.clickup.com/docs/connect-an-ai-assistant-to-clickups-mcp-server) for each agent. If sign-in is refused, stop and report the problem. Preserve the selected connection.

**Choose the agent, not the editor.** For example, use the **Kilo** instructions when Kilo runs inside VS Code or Positron; use **Codex** when you run Codex there. These instructions are for local agents, not Copilot's GitHub-hosted cloud agent.

## One set of skills across agents

The seven skills cover setup, project selection, tool choice, usage, task work, GitHub links and handoff. Each agent reads the same `SKILL.md` instructions and supporting files. The optional `agents/openai.yaml` files supply menu details for agents that understand them. The workflow works without those menu details.

| Local agent | Personal skills folder | Try the usage skill | Project instructions to check |
| --- | --- | --- | --- |
| [Codex](https://learn.chatgpt.com/docs/build-skills) | `~/.agents/skills/` | `$clickup-usage` | [AGENTS.md](https://developers.openai.com/codex/guides/agents-md/) |
| [Claude Code](https://code.claude.com/docs/en/skills) | `~/.claude/skills/` | `/clickup-usage` | [CLAUDE.md and supported AGENTS.md settings](https://code.claude.com/docs/en/memory) |
| Another agent | Its documented skills folder | Ask for `clickup-usage` by name | The file that agent actually loads |

These examples use personal copies. A Claude Code plugin adds a prefix, for example `/clickup-skills:clickup-usage`. For a no-call check in any agent, ask “Use clickup-usage to recommend when to update ClickUp for a solo project. Explain what happens if an update is sent but confirmation fails. Make no calls or changes.”

### Sharing and updating

On machines that support folder links, each Codex skill folder can point to the corresponding Claude Code folder. For example, `~/.agents/skills/clickup-usage` can point to `~/.claude/skills/clickup-usage`. Keep all seven folders together under both locations. The link allows both agents to read a single copy. Separate copies also work.

1. Check each agent's skill list and any existing links. A `symlink` in the setup report means a folder points elsewhere. Check its destination and identify the installation method before updating.
2. Update a shared set once at its original location. Add a matching link for each new skill. Preserve customizations and keep backups outside the folders the agents search. If you use separate copies, update each with its original installer.
3. Open fresh sessions and check that each agent lists each skill once. Ask it to open the usage guide and its linked handoff instructions. Verify the selected connections separately before live work.

Before copying files for another agent, check whether it already lists all seven skills. Some agents read the shared folder directly. For example, run `copilot skill list` in a Copilot CLI version that supports it. If each skill appears once and the agent can open the usage and handoff guides, no extra copy is needed.

Sharing files does not share approvals, conversation history or call counts. [ClickUp applies a person's allowance across apps](https://developer.clickup.com/docs/connect-an-ai-assistant-to-clickups-mcp-server). A new chat may need the private handoff from the previous one.

### Resume an interrupted update

1. Carry over the approved scope, the last check and any wait ClickUp reported. Keep verified, unsent and uncertain changes separate. Include each intended action, its target, the stable label used to recognize it and any returned ID or explicit rejection. Keep task text and credentials out of the note.
2. If the note is incomplete, recover the missing facts before calling ClickUp. Respect the pause in the new agent. If the timing is unknown, wait for confirmation that access has returned.
3. Check uncertain changes first. A missing comment or restored field value can reflect a person's decision. Preserve it and flag the conflict. Retry only when fresh checks and positive evidence show that the original change never took effect.

### Another compatible agent

Confirm that it supports [Agent Skills](https://agentskills.io/specification) and can open related files and sibling skills. Check the agent's documentation for its skills folder. Use steps 3–7 of [the manual guide](../INSTALL.md) or run the following from a trusted source folder with Python 3.11 or later.

```bash
python3 scripts/install_skills.py --destination "/absolute/path/to/skills"
```

Replace the example path with the exact skills folder. Add `--update` to update copies made by that script. It checks for local edits before copying and leaves connection settings alone. An agent without automatic skill discovery may be able to open the files explicitly. Verify that ability before relying on it. For live work, verify that the agent supports the selected ClickUp and GitHub connections and can perform the required checks. Stop if it cannot.

## Choose an installation route

The route decides how the files arrive. The [selection](#choose-clickup-and-github-independently) decides which backends the agent uses, and every route installs the **hosted** selection unless you choose otherwise. Pick the first row this machine supports. Node.js is needed only for the npx route and for local-helper mode.

| What this machine has | Route | What you run |
| --- | --- | --- |
| Only the coding agent, plus one way to fetch files (git, `gh`, curl, PowerShell, a browser download) | **A. Agent-run manual install** | Paste the prompt below into the agent |
| GitHub CLI 2.90+ | **B. `gh skill`** (preview) | `gh skill install randrescastaneda/clickup-skills --all ...`, then register the MCP |
| Python 3.11+ and a clone or ZIP | **C. Python only** | `python3 scripts/setup.py onboard --client CLIENT` |
| Claude Code | **D. The client's plugin manager** | `claude plugin marketplace add randrescastaneda/clickup-skills` |
| Node 22+ and Python 3.11+ | **E. npx** | `npx --yes github:randrescastaneda/clickup-skills onboard --client CLIENT` |

`CLIENT` is `kilo`, `codex`, `claude`, `copilot` or `vscode` (VS Code Copilot Chat, which also needs `--project-dir /absolute/path/to/project`).

**Check each agent separately.** The same skills work in all supported agents. They can share the files through folder links or use separate copies. Each agent needs its own authorized ClickUp connection. If two agents already point to the same folders, update those folders once and check both agents.

**Warning: one method per agent.** Do not install the skills for the same agent with two methods (for example the npx installer and the Claude Code plugin, or `gh skill` and the Python installer), or at both user and project scope: every skill then appears twice. If the skills are already installed for that agent, upgrade them with the method that installed them, or remove that copy before installing with another method. Some agents also read other agents' skill folders, so after adding a second agent, check that each skill appears once in both.

### A. Agent-run manual install

Paste this into the coding agent:

```prompt
Install ClickUp Skills for <Kilo Code | Codex | Claude Code | Copilot CLI> on this machine.
Node.js is not available here. Read
https://raw.githubusercontent.com/randrescastaneda/clickup-skills/main/INSTALL.md
and follow it exactly. Do not write anything to ClickUp or GitHub.
Stop and ask me if anything conflicts with what is already installed.
```

The agent follows the [install runbook](../INSTALL.md): it fetches a pinned source, copies the listed skill folders, checks each file's SHA-256 against `skills/MANIFEST.json`, registers the official ClickUp MCP with the client's own command or an exact settings snippet, and reports. It runs no downloaded script.

### B. GitHub CLI (`gh skill`, preview)

Needs `gh` 2.90 or later. The `gh skill` command group is a preview and may change.

| Client | Install the skills (user scope) |
| --- | --- |
| Claude Code | `gh skill install randrescastaneda/clickup-skills --all --agent claude-code --scope user` |
| Copilot CLI | `gh skill install randrescastaneda/clickup-skills --all --agent github-copilot --scope user` |
| Kilo Code | `gh skill install randrescastaneda/clickup-skills --all --dir "$HOME/.kilo/skills"` |
| Codex | `gh skill install randrescastaneda/clickup-skills --all --dir "$HOME/.agents/skills"` |

Add `--pin TAG` once a release tag exists. For Kilo and Codex pass `--dir`: `gh` 2.95 writes `--agent kilo` to `~/.kilocode/skills` and `--agent codex` to `~/.codex/skills`, not the folders this project uses. Update with `gh skill update --all`, adding the same `--dir` for Kilo and Codex. `gh skill` rewrites each `SKILL.md` frontmatter, so these copies belong to `gh`.

Then register the official ClickUp MCP: `python3 scripts/setup.py onboard --client CLIENT --skip-skills` from a clone, or step 8 of the [install runbook](../INSTALL.md) (the client's own command or the settings snippet).

### C. Python only

```bash
git clone https://github.com/randrescastaneda/clickup-skills.git
cd clickup-skills
python3 scripts/setup.py onboard --client CLIENT
```

On Windows: `py -3 scripts\setup.py onboard --client CLIENT`. A ZIP download works instead of the clone. The `--mode`, `--github`, `--project-dir` and `--skip-skills` flags work as with npx. Update with `git pull` (or a new ZIP) and the same command.

The command ends with one `RESULT {...}` line of JSON for agents. Exit code 3 means installed, with `gh` still needing your sign-in; the GitHub backend was not switched. `python3 scripts/setup.py status --client CLIENT` shows what is installed and changes nothing.

### D. The client's own plugin manager

**Claude Code**, with no Node:

```bash
claude plugin marketplace add randrescastaneda/clickup-skills
claude plugin install clickup-skills@clickup-skills-marketplace
```

From a local clone, use a path starting with `./`, for example `claude plugin marketplace add ./clickup-skills`. The plugin supplies the ClickUp skills and the official ClickUp MCP (`clickup_official`) only. Plugin skills are namespaced (`clickup-skills:clickup-route`), so do not also install copies in `~/.claude/skills`.

**Copilot CLI** (from vendor documentation, untested here): `copilot plugin install randrescastaneda/clickup-skills`. GitHub's plugin reference says Copilot CLI reads a root `plugin.json` with an Agent Plugins `$schema`, a root `mcp.json` and a `skills/` folder, which this repository provides.

Codex has plugin marketplaces too, but OpenAI's documentation did not confirm the file a repository needs, so Codex uses routes A, B, C or E.

### E. npx

Needs Node 22+ and Python 3.11+:

```bash
npx --yes github:randrescastaneda/clickup-skills onboard --client CLIENT
```

## The npx route: two actions

**Prerequisites:** Your coding agent, Node.js 22+, Python 3.11+, Git, and GitHub CLI (`gh`, for the default GitHub backend) must be installed in the environment where the agent runs. Without Node, use routes A to D above; the agent verification in Action 2 is the same. The team must already have granted you access to its ClickUp Workspace and GitHub repository.

**Action 1 — Terminal.** Run the following from any directory in macOS Terminal or Windows PowerShell:

```bash
npx --yes github:randrescastaneda/clickup-skills onboard
```

Choose your agent when prompted; **press Enter for Kilo Code**. Or use one of the client-specific commands below to skip the chooser. This installs the ClickUp skills and the **official hosted ClickUp MCP**, reuses safe existing settings, and verifies/reuses GitHub CLI browser sign-in by default. It does **not** generate or request a ClickUp personal API token. The installer does not install GitHub MCP. To reuse an approved hosted connection instead of `gh`, append `--mode hosted --github hosted`; the agent then verifies that connection. A missing backend never triggers an automatic switch.

**Action 2 — Your coding agent.** Reload the agent and paste:

```prompt
Use clickup-setup to verify this ClickUp Skills installation. Discover all ClickUp
skills and the official ClickUp MCP. Connect it using the coding agent's browser
OAuth flow if needed. Verify read-only access to my ClickUp Workspace, List
and task, and to the intended GitHub repository using gh (or the explicitly selected hosted GitHub tool). Distinguish OAuth from local clickup_work authentication.
Report what passed and exactly what still needs me. Do not modify anything.
```

Only the **agent** can authorize and test ClickUp MCP OAuth. The terminal checks `gh` sign-in only when GitHub CLI is selected; it verifies neither hosted GitHub nor the ClickUp browser session. Do not authorize writes solely because the MCP server appears as `connected`.

## Client-by-client instructions

### Kilo Code — verified on macOS

```bash
npx --yes github:randrescastaneda/clickup-skills onboard --client kilo
```

- **Installed configuration:** `~/.config/kilo/kilo.jsonc` (`XDG_CONFIG_HOME` is respected). User skills go in `~/.kilo/skills/`.
- **Without Node:** route A, B (`gh skill install randrescastaneda/clickup-skills --all --dir "$HOME/.kilo/skills"`) or C (`python3 scripts/setup.py onboard --client kilo`).
- **Next:** Restart/reload Kilo. In the extension, open **Kilo Settings → Agent Behaviour → MCP Servers** (or the MCP settings panel) and check the `clickup_official` server. If it needs authorization, use the browser sign-in prompt. If the server already uses a different valid name, verify that name rather than adding a duplicate.
- **GitHub:** Default to the existing `gh` browser login. No manual repository-specific token or hosted GitHub MCP is required for this backend. Strict remote-only still needs an approved hosted connection; the earlier GitHub OAuth DCR attempt failed. An unchanged legacy installer-owned GitHub entry is disabled; user-edited entries remain preserved.
- **Skill reload:** On Kilo VS Code extension 7.8.18, the local report found full skill contents cached in the shared backend. After updating, use **Developer: Reload Window**, start a fresh task, and compare loader output with installed files. A new task alone did not reliably refresh the old backend.
- **Acceptance status:** This client has been tested with the official ClickUp OAuth flow and a bounded GitHub-linked task pilot. A future ClickUp write still needs explicit scope/approval.

[Official Kilo MCP instructions](https://kilo.ai/docs/automate/mcp/using-in-kilo-code).

### Codex CLI or Codex extension

```bash
npx --yes github:randrescastaneda/clickup-skills onboard --client codex
```

- **Installed configuration:** `~/.codex/config.toml` (`CODEX_HOME` is respected); user skills go in `~/.agents/skills/`. Codex CLI and its editor extension share the MCP configuration.
- **Without Node:** route A, B (`gh skill install randrescastaneda/clickup-skills --all --dir "$HOME/.agents/skills"`) or C (`python3 scripts/setup.py onboard --client codex`). Codex's own command, from its documentation and untested here, is `codex mcp add clickup_official --url https://mcp.clickup.com/mcp`.
- **Next:** Run `codex mcp list` to confirm `clickup_official`. If it requires OAuth, run `codex mcp login clickup_official` and complete the browser flow. In the Codex terminal UI, `/mcp` shows active servers.
- **GitHub:** Default to verified `gh` sign-in and actual repository reads. Use `--github hosted` to select an approved hosted connection; do not switch after an uncertain write. Strict remote-only forbids `gh`.

[Codex MCP documentation](https://developers.openai.com/codex/mcp). A generated configuration is **not** proof that this user's Codex session has connected.

### Claude Code

```bash
npx --yes github:randrescastaneda/clickup-skills onboard --client claude
```

- **Installed configuration:** `~/.claude.json`; user skills go in `~/.claude/skills/`.
- **Close Claude Code before the installer edits that file, or use its own command.** Claude Code rewrites `~/.claude.json` while it runs, so a change made by the installer or by hand can be lost. `claude mcp add --transport http clickup_official --scope user https://mcp.clickup.com/mcp` is safe while it runs. With the VS Code extension, `claude` may not be on PATH: the extension ships it under `resources/native-binary/` in its own folder.
- **Without Node:** the plugin (route D: `claude plugin marketplace add randrescastaneda/clickup-skills`, then `claude plugin install clickup-skills@clickup-skills-marketplace`), route A, B (`gh skill install randrescastaneda/clickup-skills --all --agent claude-code --scope user`) or C (`python3 scripts/setup.py onboard --client claude`).
- **Next:** Restart Claude Code. Use `claude mcp list` in your terminal or `/mcp` within Claude Code. Follow its browser OAuth authorization if `clickup_official` says it needs sign-in.
- **GitHub:** Reuse `gh` sign-in by default. An explicitly selected hosted GitHub connection has independent authorization and must pass repository reads.
- **Avoid duplicate installs:** The Claude Code marketplace plugin is a separate installation route. It supplies the ClickUp skills and the official ClickUp MCP (`clickup_official`) only; it adds no `clickup_work` or GitHub server. Use one method per agent: plugin skills are namespaced (`clickup-skills:clickup-route`), so a second copy in `~/.claude/skills` shows up as duplicates.

[Claude Code MCP documentation](https://code.claude.com/docs/en/mcp). Do not treat the editor's own chat or Claude Desktop settings as the Claude Code CLI settings.

### GitHub Copilot CLI — configuration tested; live ClickUp OAuth not yet accepted

```bash
npx --yes github:randrescastaneda/clickup-skills onboard --client copilot
```

- **Installed configuration:** `~/.copilot/mcp-config.json`; user skills go in `~/.copilot/skills/`.
- **Without Node:** route A, B (`gh skill install randrescastaneda/clickup-skills --all --agent github-copilot --scope user`) or C (`python3 scripts/setup.py onboard --client copilot`). `copilot plugin install randrescastaneda/clickup-skills` is documented by GitHub and untested here.
- **Next:** Run `copilot mcp list` or open `/mcp` in the Copilot CLI. Inspect `clickup_official` and follow any supported sign-in flow. Confirm an **authenticated ClickUp read** before performing any task work. If your Copilot CLI cannot complete OAuth, **stop** and report it; don't substitute an unverified token.
- **GitHub:** Default onboarding checks `gh`. To use Copilot CLI's existing GitHub MCP instead, select `--github hosted` and verify its required tools and repository access. Avoid adding a duplicate server.

[Copilot CLI MCP documentation](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-mcp-servers). **This target is the Copilot CLI, not VS Code Copilot Chat or Copilot's cloud agent.**

### GitHub Copilot Chat in VS Code (Agent mode) — project-scoped setup

```bash
npx --yes github:randrescastaneda/clickup-skills onboard --client vscode --project-dir /absolute/path/to/project
```

Replace the path with your **existing working repository** (quote it if it contains spaces). This is the only automatically supported VS Code MCP target; it does not configure a separate Copilot CLI session.

- **Installed configuration:** `.vscode/mcp.json` (top-level `servers`) and skills in `.github/skills/` in that project.
- **Without Node:** route A, or C (`python3 scripts/setup.py onboard --client vscode --project-dir /absolute/path/to/project`).
- **Next:** Open that folder in VS Code, approve Workspace Trust if requested, open Copilot Chat in **Agent mode**, and enable/authorize `clickup_official` in the available MCP server/tools controls. Check a read-only task call and repository access with the selected GitHub backend (`gh` by default).
- **Other agents in VS Code:** If you use the Kilo extension, Codex extension, or Claude Code there, select `--client kilo`, `--client codex`, or `--client claude` instead.

[VS Code MCP instructions](https://code.visualstudio.com/docs/agent-customization/mcp-servers). Do not assume `.vscode/mcp.json` is loaded by Copilot CLI.

### OpenCode and Posit Assistant — advanced/manual, not part of automatic onboarding

**OpenCode:** The repository provides portable skills and a generic MCP renderer, **not** a verified one-command OpenCode adapter. Use the [advanced manual repository instructions](https://github.com/randrescastaneda/clickup-skills#advanced-manual-installation--contributing); verify OpenCode's current skill directories, native MCP schema, browser OAuth, and the explicitly selected GitHub backend before relying on it. Do not paste another client's configuration into OpenCode.

**Posit Assistant in Positron:** This is different from Kilo/Claude/Codex *running inside Positron*. Posit Assistant supports global `~/.posit/assistant/settings.json` and project `.posit/assistant/settings.json` with a top-level `mcpServers` object. For the official ClickUp endpoint, configure a remote server with `url: https://mcp.clickup.com/mcp` and `auth: "oauth"`; in Assistant run `/mcp` and select **Sign in**. The repository has an advanced `python3 scripts/configure.py --client posit --profile official` renderer, but no fully tested automatic skills installer for Posit Assistant. Verify tool discovery, skill loading and permissions manually before writes.

[Posit Assistant MCP documentation](https://assistant.posit.co/docs/reference/mcp-servers/).

## If you want the token-backed, fully scoped local helper

The default hosted path uses agent-enforced scope, GitHub-first ordering, and duplicate checks. It **does not** have the local helper's operation journal, OS lock or scheduled sync worker. For those stricter local mechanisms, deliberately choose `--mode local-helper` (legacy alias `--mode cli`) and a client. This mode needs Node 22+, because Krodak's `cup` is an npm package:

```bash
npx --yes github:randrescastaneda/clickup-skills onboard --mode local-helper --client kilo
```

Replace `kilo` with `codex`, `claude` or `copilot` as appropriate. The installer then provisions the private Python runtime, `@krodak/clickup-cli@latest`, and local `clickup_work` MCP. The upstream ClickUp CLI may ask you to create a **personal API token** at [ClickUp Settings → Apps](https://app.clickup.com/settings/apps). Complete that prompt **in the terminal**, never in chat, and then bind your project with verified Workspace/List/root task IDs. A running `clickup_work` server without an authenticated CLI or project binding does **not** imply local-helper readiness. Hosted OAuth does not authenticate the helper. The installer writes `cu-work` and `cu-work.cmd` launchers to `~/.local/share/clickup-skills/bin` (or `CLICKUP_SKILLS_HOME/bin`), rewritten on every `setup` and `update`; add that folder to PATH to run `cu-work` from a shell. It does not edit shell profiles.

The older `setup --client CLIENT` and `update --client CLIENT` commands remain for advanced users and local-helper maintenance. For hosted ClickUp, rerun your original `onboard` command with the same client and backend flags to refresh managed skills and hosted configuration.

## Standard Vercel Skills CLI — alternative, not an extra step

To let Vercel manage skill files and this installer manage only MCP configuration, run:

```bash
npx skills add randrescastaneda/clickup-skills -g
npx --yes github:randrescastaneda/clickup-skills onboard --client kilo --skip-skills
```

For Vercel-managed local-helper mode add `--mode local-helper` to the second command. Use `npx skills check` and `npx skills update -g` to update its copies. For a separately installed local helper use `npx --yes github:randrescastaneda/clickup-skills update --client kilo --skip-skills`. Do not install the same skill directory with both managers.

## Configuration, permissions and rollout boundaries

| Location or service | Meaning |
| --- | --- |
| Personal MCP settings | Configures **one agent on this device**, not every teammate |
| `.clickup/project.json` | Approved objective, GitHub repo/base and ClickUp Workspace/List/root task scope; **no credentials** |
| Official hosted ClickUp MCP | Authenticates with browser OAuth inside the **current agent**; a connection indicator alone is not an authorization test |
| `gh` CLI (default hosted and local-helper) | Signs into GitHub in the current terminal environment. Verify repository write permission separately. |
| Native ClickUp–GitHub integration | Separate Workspace/repository administrator authorization; installing these skills does not enable it |

Settings are merged conservatively with private backups. Invalid/duplicate OAuth aliases or locally modified skill files stop installation. When GitHub CLI is selected, an unchanged previously installer-managed **Kilo** GitHub remote entry is disabled; user-edited entries are preserved. When hosted GitHub is selected, the existing remote entry is preserved even if installer-owned; verify its actual authentication rather than inferring failure from the earlier DCR attempt. A configured GitHub MCP is irrelevant to the default `gh` backend.

For a working task, the agent must establish exact Workspace, home List, root ancestry and GitHub owner/repo **before any writes**, and use the [guarded official-MCP protocol](../skills/clickup-github/references/official-mcp-issue-first.md). **No automatic background work or native synchronization** is installed.

**Validation:** Kilo Code on macOS passed a real OAuth/GitHub-linked task pilot. Other agents have checked configuration formats and cross-platform offline tests, but **have not all undergone live OAuth acceptance**. A Windows Kilo installation has offline CI coverage, not live editor validation.

## Advanced or manual contributor setup

The old checkout-based scripts, alternative community MCP profiles and custom renderers remain available to contributors. They are **not** required after `onboard` and should not be presented as additional end-user steps. Consult the [repository README](https://github.com/randrescastaneda/clickup-skills#advanced-manual-installation--contributing), [execution contract](contract.html), and [validation status](validation.html) when modifying a backend or its trust model.
