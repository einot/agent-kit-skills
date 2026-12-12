# Protecting `main`

The rule for this repository is: **nothing reaches `main` except through a
pull request whose `validate` check has passed.**

The `protect-main` ruleset enforces this rule on the server. The ruleset is
active. To read back exactly what applies, run this command at any time. It
changes nothing.

```bash
gh api repos/einot/agent-kit-skills/rules/branches/main
```

## What the ruleset enforces

| Rule | Effect |
| --- | --- |
| `pull_request` | GitHub refuses direct pushes to `main`. Merges go through a PR. |
| `required_status_checks` | `validate` must pass, and the branch must be up to date with `main` (`strict`). |
| `non_fast_forward` | GitHub refuses force-pushes to `main`. |
| `deletion` | `main` cannot be deleted. |

### The approval count

`required_approving_review_count` is **0**. A solo maintainer cannot approve
their own pull request, so a count of 1 would lock you out of your own
repository.

When there is a second maintainer, raise the count to 1:

1. Set `required_approving_review_count` to 1 in
   `.github/ruleset-main.json`.
2. Apply the file to the ruleset:

   ```bash
   gh api -X PUT repos/einot/agent-kit-skills/rulesets/23732658 --input .github/ruleset-main.json
   ```

3. Make sure that the new count applies. This command changes nothing:

   ```bash
   gh api repos/einot/agent-kit-skills/rules/branches/main
   ```

### Commits without a GitHub account

GitHub also applies `require_extra_approval_for_unattributed_changes`. This
rule demands an extra approval for a commit whose author email is not linked
to a GitHub account. A solo maintainer cannot supply that approval. Always
commit with an email that is attached to your account.

To check the attribution of a pull request, run this command. It changes
nothing.

```bash
gh api repos/einot/agent-kit-skills/pulls/<n>/commits \
  --jq '.[] | "\(.sha[0:7]) \(.commit.author.email) -> \(.author.login // "UNATTRIBUTED")"'
```

## Why the repository is public

Branch protection and rulesets are a paid feature on **private**
repositories. Both the classic branch-protection API and the rulesets API
return this error:

```
403 Upgrade to GitHub Pro or make this repository public to enable this feature.
```

The repository was made public to get enforcement. The alternative is GitHub
Pro, which allows the same rules on a private repository.

Two files hold the rules, so that you can recreate them or move them to
another repository without working them out again:

- `.github/ruleset-main.json` holds the ruleset payload.
- `.github/branch-protection-main.json` holds the equivalent
  classic-protection payload.

## Bypassing, deliberately

The ruleset has no bypass actors. The rules bind everyone, including the
owner. If CI itself breaks and you must land a fix by hand, use one of these
two methods.

### Method 1: add yourself as a bypass actor

1. Add yourself as a bypass actor in the ruleset.
2. Land the fix.

### Method 2: turn off enforcement for a short time

> **Caution:** While `enforcement` is `evaluate`, the ruleset only reports. It
> does not protect `main` from anyone.

1. Set `enforcement` to `evaluate`:

   ```bash
   gh api -X PUT repos/einot/agent-kit-skills/rulesets/23732658 -f enforcement=evaluate
   ```

2. Land the fix.
3. Set `enforcement` back to `active`:

   ```bash
   gh api -X PUT repos/einot/agent-kit-skills/rulesets/23732658 -f enforcement=active
   ```

4. Make sure that `enforcement` is `active`. This command changes nothing:

   ```bash
   gh api repos/einot/agent-kit-skills/rulesets/23732658 --jq .enforcement
   ```

## Local pre-push guard

The server-side rules are the real enforcement. A local hook only catches an
honest mistake earlier, before GitHub rejects the push. `.githooks/pre-push`
refuses a direct push to `main` and runs the validator.

To turn the hook on, run this command:

```bash
git config core.hooksPath .githooks
```

To turn the hook off, run this command:

```bash
git config --unset core.hooksPath
```

The hook is advisory. `git push --no-verify` skips it.
