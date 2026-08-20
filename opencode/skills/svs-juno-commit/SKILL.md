---
name: svs-juno-commit
description: Enforce legacy Juno commit footer requirements for repositories targeting git.svenskaspel.se, with Jira reference and semantic version impact.
---

## When to Apply

Apply this skill when creating a commit in a repository where the target remote points to `git.svenskaspel.se`.

Never apply this skill when targeting a GitHub repository.

Typical signals:

- `git remote -v` shows target URL (for example `upstream` or `origin`) containing `git.svenskaspel.se`
- User asks to follow Svenska Spel commit conventions
- Commit is intended for a branch that will be merged into a repo hosted on `git.svenskaspel.se`
- No target remote URL contains `github.com`

## Required Footer Format

Every commit message must include these footer lines at the end:

```text
#ref XXX-2345
version:patch
```

Rules:

1. `#ref` must include a Jira-style key, usually uppercase project code and number (for example `ABC-2345`).
2. `version:` must be one of: `patch`, `minor`, `major`.
3. Default to `version:patch` unless the change clearly requires `minor` or `major`.

## Version Selection Rules

- Use `version:patch` for fixes, refactoring, docs, tests, and internal non-breaking changes.
- Use `version:minor` for backwards-compatible new functionality.
- Use `version:major` for breaking changes (API contract break, behavior incompatibility, or required migration).

If impact is unclear, choose `patch` and state that assumption.

## Commit Workflow

1. Confirm this skill applies by checking target remote points to `git.svenskaspel.se` and not `github.com`.
2. Gather or infer Jira reference from branch name, task description, or user instruction.
3. Draft commit message subject/body according to repo style.
4. Append required footers exactly as final lines.
5. Validate final commit message before commit.

## Message Template

```text
<subject>

<optional body>

#ref <JIRA-KEY>
version:<patch|minor|major>
```

## Validation Checklist

- Commit message ends with both required footer lines.
- Jira key format looks valid (for example `TEAM-1234`).
- Version impact is present and uses allowed value.
- `patch` is used by default unless clear evidence supports `minor` or `major`.
