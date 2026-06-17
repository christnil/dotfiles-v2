---
description: Extract a skill from a given source (URL, document, or description) into the shared skills directory
---

Extract a skill from the source material provided below and save it as a reusable OpenCode skill.

**Input:** $ARGUMENTS

---

## Context

Skills are stored in **`~/p/dotfiles-v2/opencode/skills/`**. This directory is already wired up to the OpenCode configuration — any skill placed there is automatically discovered and available across all projects.

Each skill lives in its own subdirectory and contains a single `SKILL.md` file:

```
~/p/dotfiles-v2/opencode/skills/
  └── <skill-name>/
      └── SKILL.md
```

---

## Step 1: Fetch the Source Material

Determine what kind of input you received:

**URL** (Confluence page, GitHub file, web page, etc.):
- Fetch the content using `WebFetch` or the appropriate MCP tool (e.g., `getConfluencePage` for Confluence URLs).
- If it is a GitHub file, use `github_get_file_contents`.

**Inline text or document content:**
- Use the provided text directly.

**Reference to a local file:**
- Read the file using the `Read` tool.

By the end of this step you must have the full source material loaded and readable.

---

## Step 2: Analyze and Extract the Skill

Read the source material carefully and identify:

1. **Core rules or principles** — what should the agent always do or never do?
2. **When to apply** — what signals indicate this skill is relevant?
3. **Concrete examples** — do/don't patterns, templates, or reference implementations.
4. **References** — links back to the authoritative source.

Focus on extracting **actionable, machine-readable rules** — not summaries or overviews. Each rule should be something an agent can follow during code generation, review, or design.

---

## Step 3: Choose a Skill Name

Pick a short, descriptive, kebab-case name for the skill directory. Follow these conventions:

- Use the document identifier if one exists (e.g., `arc0003-core-design-principles`)
- Otherwise use a descriptive slug (e.g., `dotnet-formatting`, `react-testing-patterns`)
- Keep it concise — 2-4 words separated by hyphens

Present the proposed name to the user for confirmation before proceeding.

---

## Step 4: Compose the SKILL.md

Write the skill file using this structure:

```markdown
---
name: <skill-name>
description: <one-line description — this appears in the skill list and must be clear enough for the agent to decide when to load the skill>
---

## When to Apply

<Clear list of signals/conditions that indicate this skill should be loaded.
Be specific — the agent uses this section to decide whether the skill is relevant.>

## Rules

<Numbered list of actionable rules. Each rule should:
- Start with a bold imperative verb
- Be self-contained and unambiguous
- Include enough detail to act on without referring back to the source>

## Examples

<Concrete do/don't examples illustrating key rules.
Use ### subheadings to group related examples.>

## References

<Links back to the authoritative source document(s).>
```

Adapt the sections as needed — some skills may need additional sections (e.g., `## Message Template`, `## Validation Checklist`, `## Workflow`). The key requirement is that the skill is **actionable and self-contained**.

---

## Step 5: Review with the User

Present the composed `SKILL.md` content to the user. Ask:

- "Does this accurately capture the rules from the source?"
- "Are there any rules to add, remove, or adjust?"
- "Is the skill name correct?"

Allow edits and refinement before writing the file.

---

## Step 6: Write the Skill File

After user approval, create the skill:

1. Create the directory: `~/p/dotfiles-v2/opencode/skills/<skill-name>/`
2. Write the file: `~/p/dotfiles-v2/opencode/skills/<skill-name>/SKILL.md`

```bash
mkdir -p ~/p/dotfiles-v2/opencode/skills/<skill-name>
```

Then use the `Write` tool to create the `SKILL.md` file.

---

## Step 7: Confirm

Report back to the user:

- Skill name and path
- The `description` value (what will appear in the skill list)
- Reminder: the skill is immediately available — no config changes needed

---

## Ground Rules

- **Be precise, not verbose.** Extract rules the agent can act on. Omit background prose, history, and rationale that does not change behavior.
- **Preserve intent.** Do not invent rules that are not in the source material. If something is ambiguous, ask the user rather than guessing.
- **One skill per invocation.** If the source contains multiple distinct topics, ask the user which to extract first, or propose splitting into multiple skills.
- **Do not duplicate existing skills.** Before writing, check `~/p/dotfiles-v2/opencode/skills/` for existing skills that cover the same topic. If overlap exists, inform the user and ask whether to merge or create a new skill.
- **Always get user confirmation** before writing the file. The user must review the content.
