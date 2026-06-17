---
description: Refine a Jira ticket with more information, better structure, and enriched context from its hierarchy and Confluence
---

Refine the Jira ticket **$ARGUMENTS** by enriching it with better structure, fuller context, and clearer requirements — updating the ticket in place.

Follow this 7-step process sequentially. Do not skip steps.

## Prerequisites

- **Atlassian MCP** must be enabled in opencode config (provides Jira + Confluence tools)
- The ticket must be editable (not in a terminal status like Done/Closed)

---

### Step 1: Fetch the Jira Ticket

Get the ticket specified by the user:

```
getJiraIssue(
  cloudId="...",
  issueIdOrKey="$ARGUMENTS"
)
```

Extract and note:
- Summary and description (current state)
- Acceptance criteria (often in description or a custom field)
- Labels, components, fix version
- Status and assignee
- Links to other issues
- Links to Confluence pages (often in description or remote links)
- Comments (may contain decisions or clarifications)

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

Fetch full content of the most relevant pages (limit to 3-5 pages to avoid noise). Use these to:
- Understand the domain and write better requirements/acceptance criteria
- Identify relevant links to include in the ticket (with brief summaries)
- Surface constraints or dependencies not mentioned in the ticket
- Verify that the ticket's scope aligns with documented architecture/design

**Note:** The goal is NOT to copy Confluence content into the ticket. It's to understand the context well enough to write precise requirements, and to link the relevant pages so the implementer can find them.

---

### Step 4: Analyse Current State & Identify Gaps

Compare what the ticket currently contains against what a well-structured ticket needs.

**Check for these common gaps:**

| Gap | Symptom |
|-----|---------|
| Missing context | No mention of why this work exists or which epic/initiative it serves |
| Vague requirements | Phrases like "implement the feature", "make it work" without specifics |
| No acceptance criteria | No testable definition of done |
| Missing dependencies | Blocking issues or required services not mentioned |
| Undefined scope | No explicit out-of-scope items — invites scope creep |
| Orphaned references | Links to Confluence pages without summarising the relevant content |
| Missing technical details | No mention of affected services, APIs, or data models |
| Unclear priority signals | No sizing, no complexity indication |

**Assess complexity:**

| Signal | Complexity |
|--------|-----------|
| Single service, clear inputs/outputs | Small |
| Well-defined API contract change | Small–Medium |
| Bug fix with reproduction steps | Small |
| Touches 2-3 services/packages | Medium |
| Requires DB migrations + API changes | Medium–Large |
| Touches >3 services, unclear boundaries | Large — may need decomposition |
| Has >5 incomplete subtasks already | Epic-level — refine children instead |

---

### Step 5: Ask Clarifying Questions

If ambiguities remain that would significantly improve the ticket, ask the user (max 5 questions).

Prioritize questions that:
- Unlock multiple downstream decisions
- Resolve contradictions between Jira and Confluence
- Clarify acceptance criteria that are vague
- Determine technical approach when multiple valid options exist
- Establish what is explicitly out of scope

If the user cannot answer a question:
- Note it as an open question in the ticket
- Tag it clearly so it's visible to whoever picks up the work

If everything is clear from the gathered context, skip this step.

---

### Step 6: Compose the Refined Description

Rewrite the ticket description using the structured template below. Preserve any existing information — the goal is to ADD context and IMPROVE structure, not to lose details.

**Important: This is NOT a self-contained document.** Unlike a GitHub issue for an external agent, this ticket lives in Jira where the reader has full access to Confluence and parent tickets. Therefore:
- **Link to Confluence pages** rather than inlining their full content. A brief summary of what the link contains is helpful, but don't duplicate the source.
- **Reference parent/epic tickets by key** — don't copy their content into every child. The reader can navigate the hierarchy.
- Only add detail to THIS ticket that is specific to THIS unit of work. Context that applies to the whole epic belongs in the epic.

```markdown
## Context

[One or two sentences on why this work exists — enough to orient the reader.
Don't repeat what's already in the parent/epic; just reference it.]

**Parent:** [PARENT-KEY] — [parent summary]
**Epic:** [EPIC-KEY] — [epic summary]

## Requirements

[Numbered list of what needs to be built. Be specific and implementation-oriented.
Each requirement should be independently verifiable.]

1. ...
2. ...
3. ...

## Acceptance Criteria

[Testable conditions that define "done". Use checkbox format.
Each criterion must be verifiable.]

- [ ] ...
- [ ] ...
- [ ] ...

## Technical Notes

[Brief notes specific to THIS ticket's implementation. Link to Confluence
for detailed specs — don't duplicate them here. Only add detail that the
reader cannot easily find by following the links or reading the parent.]

- Affected services/components: ...
- Key APIs/endpoints: ...
- Relevant docs: [link to Confluence page] — [one-line summary of what it covers]

## Dependencies & Blockers

- [Blocking issues with current status]
- [Services or teams this depends on]
- [External dependencies (APIs, infrastructure, etc.)]

## Out of Scope

- [Explicit non-goals to prevent scope creep]
- [Things that look related but belong to other tickets]

## Open Questions

- [Unresolved ambiguities that need answers before or during implementation]
- [Decisions that the implementer or PO needs to make]

## Complexity & Sizing

- **Complexity:** [Small / Medium / Large]
- **Reasoning:** [Brief justification based on Step 4 assessment]
- **Suggested approach:** [If applicable — recommended implementation strategy]
```

**Adaptation rules:**
- Omit sections that have no content (e.g., if there are no open questions, drop that section)
- If the ticket is a bug, replace "Requirements" with "Reproduction Steps" + "Expected Behaviour" + "Root Cause (if known)"
- If the ticket is a spike/investigation, replace "Requirements" with "Questions to Answer" and "Acceptance Criteria" with "Definition of Done for Investigation"
- Preserve any custom fields or formatting conventions already used in the project

---

### Step 7: Update the Ticket & Confirm

**7a: Present the refined description to the user**

Show the composed description and ask:
- "Does this capture everything correctly?"
- "Any sections to add, remove, or adjust?"

Allow edits and refinement before updating.

**7b: Update the Jira ticket**

```
editJiraIssue(
  cloudId="...",
  issueIdOrKey="$ARGUMENTS",
  fields={
    "description": "[Composed description from Step 6]"
  }
)
```

If the summary is vague or unclear, also propose an improved summary:
```
editJiraIssue(
  cloudId="...",
  issueIdOrKey="$ARGUMENTS",
  fields={
    "summary": "[Improved summary]",
    "description": "[Composed description from Step 6]"
  }
)
```

**7c: Add a comment noting the refinement**

```
addCommentToJiraIssue(
  cloudId="...",
  issueIdOrKey="$ARGUMENTS",
  commentBody="Ticket refined with enriched context from parent/child tickets and Confluence documentation. Sections added: Context, Requirements, Acceptance Criteria, Technical Notes, Dependencies, Out of Scope, Complexity Assessment."
)
```

**7d: Confirm to user**

Report:
- Summary of what was added/changed
- Sections included in the refined ticket
- Any open questions that still need answers
- Suggested next steps (e.g., "resolve open questions", "ready for sprint", "consider decomposing into subtasks")

---

## Tips for High-Quality Refinement

### Do:
- Preserve existing information — restructure, don't delete
- Link to Confluence pages with a one-line summary of what they cover
- Reference parent tickets for shared context — don't duplicate it
- Make acceptance criteria atomic and testable
- Surface dependencies and blockers explicitly
- Add sizing/complexity to help sprint planning
- Keep the summary concise but descriptive (action + object + context)
- Focus on what's unique to THIS ticket's scope

### Don't:
- Replace a detailed (if messy) description with a sparse structured one — enrich, don't reduce
- Copy parent/epic context into every child ticket
- Inline entire Confluence pages — link and summarize
- Add speculative requirements not supported by the ticket tree or docs
- Over-engineer the description for simple/obvious tickets
- Add implementation details that constrain the developer unnecessarily
- Duplicate information that already lives in a linked resource

---

## When NOT to Use This Command

- Ticket is already well-structured and complete
- Ticket is in a terminal state (Done, Closed, Cancelled)
- Ticket is an epic — refine the children instead
- Ticket requires a product decision before it can be refined (escalate to PO instead)

---

## Quick Reference

**Atlassian MCP tools used:**
- `getJiraIssue(cloudId, issueIdOrKey)` — fetch ticket details
- `searchJiraIssuesUsingJql(cloudId, jql)` — find subtasks, linked issues
- `searchConfluenceUsingCql(cloudId, cql)` — search docs by label/component
- `search(cloudId, query)` — cross-system keyword search
- `getConfluencePage(cloudId, pageId, contentFormat)` — fetch full page content
- `editJiraIssue(cloudId, issueIdOrKey, fields)` — update the ticket
- `addCommentToJiraIssue(cloudId, issueIdOrKey, commentBody)` — add refinement note
