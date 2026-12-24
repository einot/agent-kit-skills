# agent-kit — a portable multi-agent orchestration system

This repository holds seven Claude Code skills. They rebuild a
delegation-based orchestration system in any project. The system has these
parts:

- A top-level session that acts as project manager. It never edits code
  itself.
- Six subagents with disjoint write scopes.
- Two shared guard hooks that enforce those scopes.
- The `settings.json` wiring that makes the guards fire.
- The governance rules that hold the system together.

## What is in the bundle

| Skill | Installs | Writes? |
| --- | --- | --- |
| `skills/agent-kit/SKILL.md` | the whole system and the governance rules | — |
| `skills/agent-kit-architect/SKILL.md` | `architect` | docs and schemas only |
| `skills/agent-kit-coder/SKILL.md` | `coder` | implementation only, in a git worktree |
| `skills/agent-kit-test-author/SKILL.md` | `test-author` | tests only, cannot read the code |
| `skills/agent-kit-reviewer/SKILL.md` | `reviewer` | no, JSON findings only |
| `skills/agent-kit-security-auditor/SKILL.md` | `security-auditor` | no, JSON findings only |
| `skills/agent-kit-supervisor/SKILL.md` | `supervisor` | no, JSON findings only |

The two guard hooks are real, executable files. They are not source text
pasted into a skill.

| File | What it fences |
| --- | --- |
| `skills/agent-kit/hooks/path-guard.sh` | The paths that an agent may read or write (Edit/Write/Read/Grep/Glob). |
| `skills/agent-kit/hooks/bash-guard.sh` | The Bash tool, with a default-deny allowlist. It is for an agent that needs read-only inspection tooling and nothing else. |

Every skill that needs a guard points at those same two files. A fix lands
once, not in four copies.

Both hooks **fail closed**. Claude Code blocks a tool call only when a hook
exits 2. Without this rule, a guard that crashes on unexpected input would
allow the call.

A guard that is missing, or that does not finish, cannot refuse anything. For
this reason, each guard entry in the wiring has `"onFailure": "block"`. Claude
Code then refuses the call itself. This option needs Claude Code 2.1.295 or
later.

The hooks refuse these inputs:

- a payload that they cannot read
- a path with a `.` or `..` component
- a path outside the policy's root
- a guarded path outside printable ASCII
- a search pattern that climbs out of the searched directory
- a Bash command over 2,048 bytes
- a NUL byte anywhere

The previous version of this kit was tested by dispatch. In that test, a
`test-author` agent did three things that its policy must prevent:

- It read implementation source through a coverage report.
- It read implementation source through a `Grep` path that contained `..`.
- It wrote a file into the architect's spec tree.

The hooks now refuse all three. See `VERIFICATION.md`.

Each skill carries everything else that it needs:

- the agent definition to write
- the `settings.json` entry that wires its guard
- the placeholder table for adapting it
- a verification checklist

The project gets its own copies. The agents fetch nothing while they run.

## Install: ask Claude to incorporate it

The skills are instructions for adapting the kit to a project. They are not
files that work where you drop them. For this reason, you install the kit by
asking Claude to incorporate it.

### Before you start

The machine that runs the session needs `bash` and `jq`. Both guards are
bash hooks that parse their JSON payload with `jq`.

> **Caution:** Without `jq`, the guards also block the top-level session's
> own Read, Edit and Write calls. The guard checks the shape of every call
> before it looks at which agent made the call.

### Install the whole kit

1. Open Claude Code in your project.
2. Ask Claude to incorporate the kit from this repository:

   > Incorporate the agent kit from https://github.com/einot/agent-kit-skills
   > into this project. Clone the repository, read `skills/agent-kit/SKILL.md`,
   > and follow its Install section.

3. Answer the questions that Claude asks about your project.
4. Review the diff like any other change. Start with
   `.claude/settings.json`, because that file decides whether the guards
   fire at all. See *The one thing to get right*.
5. Make sure that the guards work. Follow *Verify the install*.

Ask for a **clone**, not a web fetch. The hooks must arrive byte for byte. A
web fetch can give Claude a processed version of a page instead of the file.
A paraphrased guard is not the guard that this repository tests.

Claude clones the repository outside your project. It reads the `agent-kit`
skill and the six agent skills that it points to. Then it does these install
steps:

1. It copies `path-guard.sh` and `bash-guard.sh` into `.claude/hooks/`.
2. It writes the guard wiring into `.claude/settings.json`. It also sets
   `worktree.baseRef` to `head`, so that `coder` starts from the commit that
   you have checked out.
3. It writes the six agent definitions into `.claude/agents/`. It fills each
   skill's placeholders, such as source directories, test directories and
   gate commands, from what it finds in your project. It asks you for what
   it cannot find.
4. It adds the governance sections to `CLAUDE.md`.

### Install a single agent

1. Open Claude Code in your project.
2. Use the same request, but name the skill of that agent. For example:
   "…and follow `skills/agent-kit-test-author/SKILL.md`".
3. Review the diff, and start with `.claude/settings.json`.
4. Make sure that the guard works. Follow *Verify the install*.

### Install a version that you can reproduce

1. Add a commit or a tag to the request. For example: "…at commit `<sha>`".
2. Continue with the steps of the method that you use.

### Verify the install

Only a real dispatch that each guard must refuse proves that the install
works. The session that did the install cannot run this check. Claude Code
loads agents and hooks when a session starts. It reads them from the main
checkout, never from a worktree.

1. Check out the install branch in the main checkout.
2. Start a **new** session in the main checkout. A headless `claude -p`
   session also works, if the CLI in that shell is logged in.
3. If the session does not start because the workspace "requires trust
   approval", and the desktop app shows no dialog for it, do these steps:
   1. Run `claude` once in that folder from a terminal.
   2. Accept the trust prompt.
   3. Exit, and start the new session again.
4. Run *Verify the whole system* from the `agent-kit` skill.
5. Make sure that each guard refuses its dispatch.

## The one thing to get right

Wire the guards in `.claude/settings.json`, and scope each one to its agent
with `SCOPE_AGENT_TYPES`. **Never** wire a guard in the `hooks:` frontmatter
of an agent file.

> **Caution:** A guard that is declared in frontmatter can fail to fire, with
> no error and no warning. The agent then runs unfenced.

This happened in the environment that this kit came out of. It was probed
three times, including with an absolute script path. Whether such a guard
fires appears to depend on workspace-trust state, which is invisible from the
repository. The guard can look enforced on one machine and do nothing on
another.

Know these two consequences before you trust an install:

- Claude Code reads hook configuration from the **main checkout**, not from
  the checkout of a worktree-isolated agent. The main checkout's
  `settings.json` fences a `coder` that runs under `isolation: worktree`.
  The copy inside its worktree is inert.
- A config test is not a fired hook. The only evidence that a guard works is
  a real dispatch that attempts something the policy must refuse. The text
  of the refusal must come from the guard. In its home project, the guard
  was reviewed nine times before anyone noticed that it had never been
  invoked.

## The guards are tested here

`tests/hooks/` runs both hooks as real subprocesses. The suite has 1,418
cases once parametrised. Almost every case feeds a hook a `PreToolUse`
payload, and asserts on the exit status and the refusal text. Seven cases
check that each documented guard entry has `"onFailure": "block"`.

The "configured" tests run every policy in these two files:

- `tests/hooks/fixtures/settings.json` is a complete instantiation of the
  wiring that the skills document.
- `tests/hooks/fixtures/settings-read-allowlist.json` is the alternative
  `test-author` read allowlist.

A glob change that opens a hole therefore fails CI, and not someone's
project.

The suite needs Python, pytest, bash and jq. Run it with this command:

```bash
python -m pytest tests/hooks -q
```

129 of the cases are **strict expected failures** on every platform.
`tests/hooks/pending_upstream.txt` lists them. They encode gaps that the
upstream design has specified and tested, but not yet implemented. Strict
means that a fixed gap fails the build until you remove its line. The list
cannot go stale without notice. Three more cases fail only under bash 3.2,
as described below.

This kit departs from two upstream decisions on purpose: the command bound
and non-ASCII paths. The suite tests those as this kit decides them. See
`VERIFICATION.md`.

The suite proves the guard *logic*. It does not prove that your
`settings.json` reaches the guard. Only a real dispatch proves that. See
*Verify the whole system* in `agent-kit`.

### The bash version on macOS

The hooks start with `#!/usr/bin/env bash`. On a Mac they run under
`/bin/bash`, which is version 3.2. There, the Bash guard's literal mode lets
two control characters through: SOH and DEL. Bash 5 refuses them. Literal
mode is the core of the optional `coder` tripwire.

The header of the suite's output reports which bash it found. Run the suite
once on the machine that will run your agents.

### The shell and the filesystem on macOS

The host also affects what the guards must refuse. All of these problems were
found on deployments. See `VERIFICATION.md`.

**The login shell.** Claude Code runs an approved Bash command under your
login shell. On a Mac that is zsh, not the bash that the guard is written in.
zsh runs a command for each of these forms, and bash reads none of them that
way:

- `=(cmd)`
- a glob qualifier such as `*(e:cmd:)`
- `~[name]`

For this reason, `bash-guard.sh` refuses a parenthesis or `~[` outside
quotes.

**Shell functions.** Claude Code's own shell setup can also define `grep`,
`find` and `rg` as functions that run ugrep, bfs and ripgrep. This was
observed with `whence -w`/`functions` in a Bash tool call on macOS. The guard
refuses these options:

- for `grep`, ugrep's command-running and config options
- for `find`, bfs's `-rm`

The guard does not rely on the filtering of those functions, because any
release can change it.

**The filesystem.** The default macOS volume is case-insensitive. For this
reason, `path-guard.sh` folds case when it matches `DENY_GLOBS`. For example,
`.GITHUB/x.yml` is `.github/x.yml`. `ALLOW_GLOBS` and `EXEMPT_GLOBS` stay
exact. The volume also folds Unicode case, which no bash glob reproduces. The
guard therefore refuses a guarded path outside printable ASCII.

## Developing the skills

`scripts/validate-skills.py` checks every change. It runs in CI on every pull
request and on every push to `main`. For each `skills/<name>/SKILL.md`, it
asserts these things:

- The frontmatter is closed and parseable.
- The `name` is a lowercase-hyphen slug that matches its directory.
- The `description` is present and within the 1024-character limit.
- The body is not empty.

A skill that breaks one of these rules can fail to load or fail to trigger,
with no message.

Run the script yourself before you push:

```bash
python3 scripts/validate-skills.py .
```

The script needs nothing installed. It uses PyYAML when it can import it.
Otherwise it uses a strict parser for the `key: value` subset.

Add `--strict` to fail on warnings as well as errors. The script warns about
these things:

- an unrecognised frontmatter key
- a skill that the README never mentions
- a stray file under `skills/`

The `protect-main` ruleset protects `main`:

- Changes land through a pull request whose `validate` check has passed.
- The branch must be up to date with `main` before you merge.
- GitHub refuses force-pushes to `main` and deletion of `main`.

See `.github/PROTECTION.md`.

## The design in one page

- **Separation of write scope.** Exactly one agent may write each kind of
  artifact: interfaces, implementation or tests. No agent can make its own
  work pass by moving the target.
- **Clean-room tests.** The guard blocks `test-author` from *reading* the
  implementation. Its tests therefore encode the spec, and not the current
  behaviour of the code.
- **Enforcement, not instruction.** The boundaries are `PreToolUse` hooks,
  not paragraphs. The only writes that the path guard sees are Edit and
  Write calls. For this reason, the recommended `coder` has no Bash, and the
  session runs its gates. If a project keeps Bash on `coder`, enforcement is
  impossible. The prompt then says so plainly, and `supervisor` covers the
  gap.
- **Plans separated from dispatch.** `architect` has no `Agent` tool. It
  returns briefs that are ready to dispatch, and the session dispatches them.
  A `supervisor` finding is therefore one hop from the human.
- **Security audit before a release.** `reviewer` checks each change.
  `security-auditor` runs before each release, not after each feature. A
  `critical` finding blocks the release.
- **Verification of the workers themselves.** The session pairs every
  dispatch to a write-capable agent with a `supervisor` review. The
  `supervisor` gets the literal brief and the worker's own report, and checks
  both against the files on disk. The session reports every finding
  verbatim. Any finding stops everything, unless its category is
  `unverified`.

## What it does not give you

- **A sandbox.** The operating system enforces nothing. If a `coder` keeps
  Bash, its guard and `supervisor` are a strong default, not containment. The
  no-Bash `coder` closes that route, but the session that runs its gates is
  not sandboxed either.
- **Protection against a bad brief.** A worker that does exactly what a wrong
  brief said passes every check here.
- **Test quality.** Clean-room tests encode the spec, including its mistakes.

## What has been verified

[VERIFICATION.md](VERIFICATION.md) records the evidence for this kit's
claims:

- which claims were tested by dispatching real subagents against a real
  install
- which claims were tested only as guard logic
- which claims are still untested
- the three defects that the testing found

The kit's own argument is that an untested guard is an assumption. For that
reason, the kit must also say which of its claims are tested.

## License

MIT. See [LICENSE](LICENSE). You copy this bundle into your own project and
adapt it there. The license is a permissive one that lets you do that.
