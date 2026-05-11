---
name: ai-maturity-agent-instructions
description: Guide for writing AI agent instructions (AGENTS.md, copilot-instructions.md, skills, prompts) that score well on the SpelTech AI maturity scale (levels 0–5).
---

## When to Apply

Apply this skill when:

- Writing or reviewing `AGENTS.md`, `.github/copilot-instructions.md`, or other AI agent instruction files
- Setting up a new repository that will be assessed by the AI maturity analyzer
- Improving a repository's AI maturity level
- Deciding which agent assets (skills, prompts, custom agents) to create
- Configuring GitHub rulesets for Copilot PR review

## Overview

The SpelTech AI maturity analyzer scores repositories on levels 0–5 based on how well they support AI-assisted development. The tool fetches GitHub metadata, clones the repo, runs static checks (level 0), and then uses an LLM to evaluate levels 1–5 with a fail-fast approach (stops at the first failed level).

Understanding what the analyzer checks at each level lets you write instructions and structure assets that clearly demonstrate maturity.

## Prefer Provider-Agnostic Files

**Always prefer `AGENTS.md` over provider-specific files** like `.github/copilot-instructions.md`, `.claude/CLAUDE.md`, or `.codex/config.toml`.

`AGENTS.md` is the emerging cross-tool standard. It is read by GitHub Copilot, Claude Code, OpenAI Codex, OpenCode, and other AI coding tools. Writing guidance once in `AGENTS.md` avoids maintaining duplicate content across provider-specific locations.

**When to use `AGENTS.md`:**
- Architecture, domain context, coding conventions, workflow rules, testing expectations
- Build/run/test commands
- Anti-patterns and constraints
- Anything that applies regardless of which AI tool is being used

**When provider-specific files are justified:**
- `.github/instructions/*.instructions.md` — path-scoped instructions that only apply when editing specific files (e.g., `kotlin.instructions.md` for `**/*.kt`). This is a Copilot feature with no cross-tool equivalent.
- `.github/copilot-instructions.md` — only when you need Copilot-specific behavior that differs from the general guidance (rare)
- `.claude/` or `.codex/` — only for tool-specific configuration that has no `AGENTS.md` equivalent

**Rule of thumb**: If the guidance is useful to any AI agent regardless of provider, it belongs in `AGENTS.md`. If it only makes sense for one specific tool, use that tool's config location. When in doubt, put it in `AGENTS.md`.

## Pre-flight Requirements (Must Pass Before Any Level)

The analyzer skips a repository entirely (never scores it) if any of these are missing:

1. **At least one AI instruction or agent asset exists** — any of the following satisfies this (prefer `AGENTS.md`):
   - `AGENTS.md` (root) — **recommended, provider-agnostic**
   - `.github/copilot-instructions.md`
   - `.github/instructions/*.instructions.md`
   - `.codex/config.toml`
   - `.github/agents/*` or `.claude/agents/*`
   - `.github/skills/*`, `.claude/skills/*`, or `.agents/skills/*`

2. **Sufficient Svenska Spel contributors** — the repo must have SvS-affiliated contributors.

3. **Recent workflow activity** — at least one GitHub Actions workflow run within the last 30 days.

## Level 0: Basic Repository Requirements (Static Check)

Checked without AI. All three must be true:

| Criterion | Requirement |
|---|---|
| README exists | `README.md` (case-insensitive) must exist |
| Basic documentation | README content > 100 characters |
| Active commits | At least one commit within the last 90 days |

### What to do

- Keep your README meaningful (not just a title).
- Commit regularly; dormant repos get level 0.

## Level 1: Foundational Agent Guidance

The analyzer asks: "Does this repo give AI agents usable, repository-specific guidance?"

### What it looks at

Files: `AGENTS.md`, `.github/copilot-instructions.md`, `.github/instructions/**/*.instructions.md`, `.claude/**/*.md`, `.agents/**/*.md`, `.codex/config.toml`, `.github/agents/**`, `.claude/agents/**`

### Pass criteria

At least one instruction or custom-agent artifact contains **clear, repository-specific guidance** for AI contributors. Generic boilerplate or placeholder content fails.

### What to include in your instructions

Put the following in `AGENTS.md` (not in provider-specific files unless there's a reason):

- **Architecture overview** — what the service does, key modules, how they interact
- **Domain context** — bounded context, important business rules, terminology
- **Coding conventions** — naming, error handling patterns, preferred libraries
- **Workflow rules** — branching strategy, commit message format, review expectations
- **What NOT to do** — anti-patterns, forbidden approaches, known pitfalls

### Example structure for `AGENTS.md`

```markdown
# AGENTS.md

## Architecture
This is a Kotlin Spring Boot service that manages player limits.
Key modules: api/ (REST controllers), domain/ (business logic), infra/ (persistence).

## Coding Conventions
- Use sealed classes for domain errors, never throw exceptions from domain layer
- All database access goes through repository interfaces in domain/
- DTOs live in api/dto/ and must not leak into domain/

## Patterns
- CQRS: commands go through CommandHandler, queries through QueryHandler
- Events are published via the outbox table, never directly

## Testing
- Unit tests for domain logic (no Spring context)
- Integration tests use Testcontainers for Postgres
- Run: `./gradlew test`
```

## Level 2: Executable Agent Workflow

The analyzer asks: "Could an AI agent build, run, validate, or inspect this project using documented commands?"

### What it looks at

Everything from Level 1, plus: `package.json`, `Makefile`, `Justfile`, `docker-compose*.yml`, `Dockerfile`, `.github/workflows/**`, `.github/prompts/**`, `.claude/prompts/**`

Also uses **GitHub metadata** to check for recent AI-assisted workflow activity (Copilot agent runs, Copilot-related workflows).

### Pass criteria

Both must be true:
1. Actionable build/run/test commands are documented for agents
2. GitHub metadata shows recent AI-assisted activity (e.g., Copilot agent workflow runs)

### What to include

- **Explicit commands** an agent can run (put these in `AGENTS.md`):
  ```markdown
  ## Build & Run
  - Build: `./gradlew build`
  - Run locally: `docker-compose up`
  - Run tests: `./gradlew test`
  - Lint: `./gradlew ktlintCheck`
  ```
- **Environment setup** — what env vars are needed, how to get test credentials
- **Prompt files** (optional positive signal) in `.github/prompts/`
- **References to external skills** with explanation of how they're used

### How to get AI-assisted activity

- Use GitHub Copilot coding agent on issues/PRs
- Enable Copilot-powered workflows (PR descriptions, commit messages)
- Have at least one Copilot-related workflow active in the last 30 days

## Level 3: Quality and Test Automation

The analyzer asks: "Does the repo have meaningful automated test infrastructure visible to AI agents?"

### What it looks at

Test files (`tests/**`, `**/*.test.*`, `**/*.spec.*`, `**/*.feature`), test tooling config (`jest.config.*`, `vitest.config.*`, `pytest.ini`, etc.), CI workflows, coverage tooling, build configs with quality gates.

### Pass criteria

Tests exist, tooling is declared, and CI or documented workflows run them. Extra credit when agent instructions explicitly tell AI to run/add tests.

### What to include in agent instructions

Add a testing section to `AGENTS.md`:

```markdown
## Testing Requirements
- Every new feature must include unit tests
- Run `npm test` before committing — all tests must pass
- Coverage threshold: 80% (enforced in CI)
- Integration tests live in `test/integration/` and require `docker-compose up -d`

## When Modifying Code
1. Run existing tests first: `npm test`
2. Add tests for new behavior
3. Update tests if behavior changes
4. Never delete tests without explanation
```

### Strengthening signals

- Coverage configuration (`.coveragerc`, `codecov.yml`, `nyc.config.*`)
- BDD/integration tests (Gherkin `.feature` files)
- Central build config enforcing quality gates (e.g., `Directory.Build.props` with `TreatWarningsAsErrors`)
- CI workflows that gate on test/lint results

## Level 4: Reusable Agent Assets

The analyzer asks: "Does the repo invest in reusable AI assets beyond a single instruction file?"

### What it looks at

Skills directories (`.github/skills/**`, `.claude/skills/**`, `.agents/skills/**`), custom agent definitions (`.codex/config.toml`, `.github/agents/**`, `.claude/agents/**`), prompt files (`.github/prompts/**`, `.claude/prompts/**`)

### Pass criteria

The repository shows an **intentional reusable agent setup** through skills, external skill references, custom agents, or a structured combination.

### What to create

Prefer provider-agnostic locations (`.agents/`) over provider-specific ones (`.github/`, `.claude/`). Use provider-specific directories only when assets genuinely require a specific tool.

1. **Skills** — reusable instruction sets for specific tasks:
   ```
   .agents/skills/                          # Provider-agnostic (preferred)
   ├── database-migrations/
   │   └── SKILL.md
   ├── api-versioning/
   │   └── SKILL.md
   └── error-handling/
       └── SKILL.md
   ```

2. **Custom agents** — specialized agent definitions (these are inherently provider-specific since each tool has its own agent format):
   ```
   .github/agents/                          # Copilot agents
   ├── reviewer.md
   └── test-writer.md
   ```

3. **Prompt files** — reusable prompt templates:
   ```
   .github/prompts/                         # Copilot prompts
   ├── fix-bug.md
   ├── add-feature.md
   └── refactor.md
   ```

4. **External skill references** — document shared skills in `AGENTS.md`:
   ```markdown
   ## Available Skills
   This repo uses shared organization skills from `~/.config/opencode/skills/`:
   - `arc0007-api-products` — RESTful API design rules
   - `arc0041-microservice-best-practices` — Idempotency, stateless design
   ```

### Tips

- Skills should be domain-specific, not generic ("how to add a database migration to THIS service" rather than "what is a database migration")
- Each skill should be self-contained with clear "when to apply" criteria
- Custom agents work best when they have a focused responsibility

## Level 5: Automated AI Governance

The analyzer asks: "Does the repo have GitHub-native AI governance via automatic Copilot PR review in active rulesets?"

### Pass criteria

**Mandatory**: Automatic Copilot pull-request review enabled in an active GitHub branch ruleset.

Supporting signals (strengthen the case):
- Reusable agent assets from Level 4
- Recent Copilot review activity visible in workflow runs
- Quality guidance that reinforces durable AI-enabled workflow

### How to enable

1. Go to repository Settings → Rules → Rulesets
2. Create or edit a ruleset targeting your default branch
3. Under "Require code review", enable **Copilot code review** as a required reviewer
4. Ensure the ruleset status is **Active** (not disabled/evaluate)

### What the analyzer checks via GitHub API

- Fetches repository rulesets
- Looks for an active ruleset with Copilot PR review configured
- Cross-references with workflow activity showing actual Copilot review runs

## General Best Practices

### Structure your repo for discoverability

The analyzer reads specific file paths. Place content where it will be found, preferring provider-agnostic files:

```
your-repo/
├── AGENTS.md                              # Primary agent guidance (provider-agnostic)
├── README.md                              # Basic documentation
├── .agents/
│   └── skills/                            # Provider-agnostic skills (preferred)
│       └── domain-events/SKILL.md
├── .github/
│   ├── instructions/
│   │   ├── kotlin.instructions.md         # Path-scoped rules (Copilot-specific feature)
│   │   └── testing.instructions.md
│   ├── agents/
│   │   └── reviewer.md                    # Copilot agent definitions
│   ├── prompts/
│   │   └── fix-bug.md                     # Copilot prompt templates
│   └── workflows/
│       └── ci.yml                         # CI with tests
└── test/                                  # Test files
```

Note: `.github/copilot-instructions.md` is omitted — its content belongs in `AGENTS.md` unless you have Copilot-specific overrides. Provider-specific directories (`.claude/`, `.codex/`) should only be added when genuinely needed for tool-specific config.

### Write for machines, not just humans

- Be explicit about commands (don't assume the agent knows your toolchain)
- State constraints clearly ("never do X", "always do Y before Z")
- Include expected output or success criteria when possible
- Reference specific file paths rather than vague descriptions

### Keep instructions current

- Stale instructions (referencing deleted files, old commands) weaken the score
- The analyzer can detect mismatches between documented commands and actual project structure
- Update agent instructions when you change build tooling, test frameworks, or project structure

### Fail-fast awareness

The analyzer stops at the first failed level. A repository at level 3 that adds a skills directory but has broken test documentation might still fail at level 3 before level 4 is ever evaluated. Fix lower levels first.
