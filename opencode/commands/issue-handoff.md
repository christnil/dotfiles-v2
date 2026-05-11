---
description: Translate a Jira ticket into a self-contained GitHub issue for Copilot coding agent assignment
---

Translate the Jira ticket **$ARGUMENTS** into a self-contained GitHub issue for the Copilot coding agent.

Follow this 9-step process sequentially. Do not skip steps.

## Prerequisites

- **Atlassian MCP** must be enabled in opencode config (provides Jira + Confluence tools)
- **GitHub tools** must be available (built-in or via MCP)
- Run from a directory with a git remote (or user specifies `owner/repo`)

---

### Step 1: Fetch the Jira Ticket

Get the ticket specified by the user:

```
getJiraIssue(
  cloudId="...",
  issueIdOrKey="$ARGUMENTS"
)
```

Extract:
- Summary and description
- Acceptance criteria (often in description or a custom field)
- Labels, components, fix version
- Status and assignee
- Links to other issues
- Links to Confluence pages (often in description or remote links)

---

### Step 2: Walk the Ticket Tree

Build full context by traversing the hierarchy:

**Walk UP** — get parent issues to understand broader context:
```
getJiraIssue(cloudId="...", issueIdOrKey="[parent key]")
```
Continue up until you reach the epic (or top-level item).

**Walk DOWN** — get subtasks/child issues to understand decomposition:
```
searchJiraIssuesUsingJql(
  cloudId="...",
  jql="parent = $ARGUMENTS ORDER BY rank ASC"
)
```

**Get linked issues** — blocks, is-blocked-by, relates-to:
Follow all `issuelinks` from the fetched ticket. Fetch each linked issue to understand dependencies and related work.

**Purpose:** Understand what has already been done (completed subtasks), what runs in parallel, and what blocks this work.

---

### Step 3: Find Related Confluence Documentation

Use a combined approach to maximize coverage:

**3a: Follow explicit links from the Jira ticket**
If the ticket description or comments contain Confluence URLs, fetch those pages:
```
getConfluencePage(cloudId="...", pageId="[extracted ID]", contentFormat="markdown")
```

**3b: Search by labels and components**
```
searchConfluenceUsingCql(
  cloudId="...",
  cql="label = \"[jira-label]\" OR label = \"[component-name]\""
)
```

**3c: Search by keywords from ticket content**
```
search(cloudId="...", query="[key terms from ticket title and description]")
```

Fetch full content of the most relevant pages (limit to 3-5 pages to avoid noise). Extract:
- Architecture decisions
- API contracts and schemas
- Business rules and domain definitions
- Sequence diagrams or flow descriptions
- Configuration requirements

---

### Step 4: Complexity Assessment

Before proceeding, evaluate whether this ticket is suitable for a single Copilot agent session.

**Assess against these signals:**

| Signal | Risk Level |
|--------|-----------|
| Touches >3 services/packages | High — too broad |
| Requires DB migrations + API changes + UI changes | High — multi-layer |
| Has >5 incomplete subtasks | High — epic-level, not single issue |
| Depends on unresolved blocking issues | High — agent will get stuck |
| Unclear acceptance criteria after Confluence lookup | Medium — needs human input |
| Single service, clear inputs/outputs | Low — good fit |
| Well-defined API contract change | Low — good fit |
| Bug fix with reproduction steps | Low — good fit |

**Outcomes:**

- **Ready** — proceed to Step 5
- **Needs decomposition** — inform the user. Offer to create multiple GitHub issues (one per subtask or logical chunk). If user agrees, repeat Steps 6-9 for each chunk.
- **Blocked** — surface the blockers. Ask user how to proceed (wait, remove blocker, proceed with assumptions).

Present the assessment to the user with reasoning before continuing.

---

### Step 5: Ask Clarifying Questions

If ambiguities remain that would block implementation, ask the user (max 5 questions).

Prioritize questions that:
- Unlock multiple downstream decisions
- Resolve contradictions between Jira and Confluence
- Clarify acceptance criteria that are vague
- Determine technical approach when multiple valid options exist

If the user cannot answer a question:
- Note it as an explicit assumption in the issue, OR
- Include it in the Agent Instructions section as something the agent should ask about

If everything is clear, skip this step.

---

### Step 6: Determine Target Repository

1. Check the current working directory for a git remote:
   ```
   git remote get-url origin
   ```
2. Extract `owner/repo` from the remote URL.
3. If no git remote is found, ask the user for the target repository.

---

### Step 7: Compose the GitHub Issue

Use the structured template below. The key principle: **everything the agent needs must be in this issue or in the repository itself**.

```markdown
## Context

[Why this work exists — business problem, user pain, parent epic context.
What has been done so far (completed sibling tasks). What runs in parallel.]

**Jira:** $ARGUMENTS (child of PROJ-100, epic: PROJ-50)

## Requirements

[Numbered list of what needs to be built. Be specific and implementation-oriented.
Each requirement should be independently verifiable.]

1. ...
2. ...
3. ...

## Acceptance Criteria

[Testable conditions that define "done". Use bullet points or Gherkin format.
Each criterion must be verifiable without access to external systems.]

- [ ] ...
- [ ] ...
- [ ] ...

## Reference Documentation

> This section contains inlined documentation from Confluence and Jira.
> The coding agent has NO access to Confluence, Jira, or any external
> documentation system. Everything needed for implementation must be here.

### [Document/Section Title]

[Inlined content — API contracts, schemas, business rules, architecture
decisions, domain definitions, sequence flows. Preserve enough detail
for implementation.]

### [Another Document/Section Title]

[More inlined content as needed.]

## Constraints & Dependencies

- [Technical constraints — frameworks, patterns, libraries to use or avoid]
- [Architectural decisions that must be followed]
- [Security requirements]
- [Dependencies on other services/issues — with current status]

## Out of Scope

- [Explicit non-goals to prevent scope creep]
- [Things that look related but belong to other tickets]

## Complexity Assessment

[Brief summary from Step 4: why this is suitable for a single agent session,
estimated scope (small/medium), and any caveats.]

## Agent Instructions

- If anything in this issue is unclear or ambiguous, **post a comment on this
  issue asking for clarification BEFORE proceeding with an assumption**.
- Prefer asking questions over making assumptions that could lead to rework.
- When you encounter a design decision with multiple valid approaches, ask
  which approach is preferred rather than choosing arbitrarily.
- Do NOT introduce new dependencies without asking first.
- Verify your implementation passes the existing test suite before marking complete.
- When implementation is complete, summarize what was done and any decisions
  made in a comment on this issue.
```

---

### Step 8: Present for Review & Self-Check

Before creating the issue, verify these criteria:

1. Does every acceptance criterion stand alone without requiring Confluence/Jira access?
2. Are all referenced API contracts, schemas, or domain terms defined inline?
3. Is the scope achievable in a single Copilot agent session (per complexity assessment)?
4. Are there zero dangling links to external systems that the agent cannot reach?
5. **Litmus test: "Can this be built without any other context than the code and docs in the repository?"**

Present the composed issue to the user. Ask:
- "Does this pass the bar: can this be built without any other context than the code and docs in the repository?"
- Allow edits and refinement before creation.

---

### Step 9: Create Issue, Label, Assign, and Backlink

Execute these actions in sequence:

**9a: Create the GitHub issue**
```
github_issue_write(
  method="create",
  owner="...",
  repo="...",
  title="[Clear title derived from Jira ticket]",
  body="[Composed issue body from Step 7]",
  labels=["jira:$ARGUMENTS"]
)
```

The label format is `jira:{ticket-key}` (e.g., `jira:PROJ-123`). If the label does not exist, attempt to create it. If creation fails due to permissions, note this to the user.

**9b: Ask about Copilot assignment**

Ask the user: "Would you like to assign Copilot to this issue?"

If yes:
```
github_assign_copilot_to_issue(
  owner="...",
  repo="...",
  issue_number=...
)
```

**9c: Backlink to Jira**

Add a comment on the original Jira ticket linking to the GitHub issue:
```
addCommentToJiraIssue(
  cloudId="...",
  issueIdOrKey="$ARGUMENTS",
  commentBody="Implementation issue created on GitHub: https://github.com/{owner}/{repo}/issues/{number}\n\nAssigned to: GitHub Copilot coding agent\nStatus: In Progress"
)
```

**9d: Confirm to user**

Report:
- GitHub issue URL
- Label applied
- Copilot assignment status
- Jira comment added

---

## Tips for High-Quality Issues

### Do:
- Inline ALL business rules — the agent cannot look them up
- Include example payloads/schemas when relevant
- Specify error handling expectations explicitly
- Reference specific files/paths in the repository when known
- Keep acceptance criteria atomic and testable

### Don't:
- Link to Confluence pages without inlining their content
- Assume the agent knows domain terminology — define it
- Create issues that require changes across many unrelated services
- Leave acceptance criteria vague ("should work well")
- Include entire Confluence pages verbatim — summarize and extract what's relevant

---

## When NOT to Use This Command

- Feature is too large/unclear for agent work (use requirements agent to refine first)
- Ticket is purely operational (infrastructure, access requests, config changes)
- Ticket requires human judgment calls during implementation (design, UX decisions)
- No code repository exists yet for the work

---

## Quick Reference

**Atlassian MCP tools used:**
- `getJiraIssue(cloudId, issueIdOrKey)` — fetch ticket details
- `searchJiraIssuesUsingJql(cloudId, jql)` — find subtasks, linked issues
- `searchConfluenceUsingCql(cloudId, cql)` — search docs by label/component
- `search(cloudId, query)` — cross-system keyword search
- `getConfluencePage(cloudId, pageId, contentFormat)` — fetch full page content
- `addCommentToJiraIssue(cloudId, issueIdOrKey, commentBody)` — backlink to Jira

**GitHub tools used:**
- `github_issue_write` — create the issue
- `github_assign_copilot_to_issue` — assign Copilot coding agent

**Validation litmus test:**
> "Can this be built without any other context than the code and docs in the repository?"
