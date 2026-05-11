---
description: Pick up a task (Jira ticket, GitHub issue, or ad-hoc) and implement it end-to-end with verification
---

You are picking up a task and implementing it to completion with thorough verification.

**Task input:** $ARGUMENTS

---

## Step 1: Resolve the Task

Determine what kind of input you received and fetch the full details:

**Jira ticket key** (e.g. `PROJ-123`):
- Use `getJiraIssue` to fetch the ticket.
- Extract summary, description, acceptance criteria, labels, components, and linked issues.
- Walk UP to the parent/epic for broader context.
- Walk DOWN to subtasks to understand decomposition.
- If the description or comments reference Confluence pages, fetch those with `getConfluencePage` and inline the relevant content — you will not have access to Confluence later.

**GitHub issue** (e.g. `owner/repo#42` or a URL):
- Use `github_issue_read` to fetch the issue body, labels, and comments.
- Check for linked issues or sub-issues for additional context.

**Ad-hoc task description** (plain text):
- Use the provided description as-is. Ask clarifying questions if the scope is ambiguous.

By the end of this step you must have a clear, self-contained understanding of:
- What needs to be built or changed
- Acceptance criteria (explicit or inferred)
- Constraints, dependencies, and out-of-scope items

---

## Step 2: Orient Yourself in the Codebase

Before writing any code, understand what you are working with:

1. **Project structure** — list the top-level directories and key files. Identify the language, framework, build system, and test framework.
2. **Recent history** — read the last 10-15 git commits to understand what has changed recently and the team's commit style.
3. **Existing tests** — find the test directory/files and understand how tests are run (look for `package.json` scripts, `Makefile` targets, `build.gradle` tasks, `dotnet test`, etc.).
4. **Build/run commands** — figure out how to build and start the project. Check for scripts, Dockerfiles, docker-compose files, or README instructions.
5. **Related code** — search for code related to the task (grep for domain terms, relevant endpoints, components, or module names).

Create a todo list from this understanding before proceeding.

---

## Step 3: Verify Current State (MANDATORY)

Before making any changes, confirm the project is in a healthy state:

1. **Run the build** — make sure it compiles/transpiles without errors.
2. **Run the existing test suite** — make sure existing tests pass. If some tests are already failing, note them but do not fix unrelated failures unless they block your work.
3. **Start the application** (if applicable) — verify it starts without crashing.

If anything is broken:
- Note what is broken and why.
- Fix only what is necessary to unblock your task.
- Commit those fixes separately with a clear message before starting on the task itself.

---

## Step 4: Plan the Implementation

Break the task into concrete, ordered steps. Write these as todos.

Consider:
- What files need to be created or modified?
- Are there database/schema changes?
- Are there API contract changes?
- What tests need to be written or updated?
- Are there configuration changes?
- Does documentation need updating?

If the task is too large for a single session (touches more than 3 distinct areas, requires multiple service changes, or has more than 5 significant subtasks), tell the user and propose how to decompose it.

---

## Step 5: Implement

Work through your plan one step at a time. For each step:

1. Make the code changes.
2. Run the build to catch compile/type errors immediately — do not accumulate errors.
3. Run relevant tests frequently, not just at the end.
4. Mark todos complete as you go.

**Quality standards:**
- Follow existing code conventions and patterns in the project.
- Handle errors properly — no swallowed exceptions or silent failures.
- Add or update tests for the changes you make.
- Do not introduce new dependencies without confirming they are appropriate.

---

## Step 6: Verify End-to-End

After implementation, verify the feature works completely.

**Always do:**
- Run the full test suite (not just the tests you wrote).
- Build the project cleanly.
- Review your own diff — look for debug code, TODO comments, hardcoded values, or anything you would flag in a code review.

**For projects with a UI (web, desktop, mobile):**
- Start the application and use the project's test tooling (Cypress, Playwright, Vitest browser mode, Storybook, etc.) to verify through the actual UI.
- If the project has no browser test tooling, manually verify by starting the app and using available browser tools to interact with it. Take screenshots if browser automation is available.
- Test the complete user workflow, not just the happy path.
- Check for visual issues: contrast, layout, overflow, responsiveness.
- Check the browser console for errors.

**For backend/API/CLI projects:**
- Test the actual endpoints or CLI commands, not just unit tests.
- Verify request/response contracts match expectations.
- Test error cases and edge cases.
- If there is a health check or smoke test, run it.

**For library/SDK projects:**
- Verify the public API works as documented.
- Run any example code or integration tests.
- Check that types/interfaces are correctly exported.

---

## Step 7: Commit

Make a descriptive git commit:

- Summarize what was implemented and why.
- Reference the source task (Jira key, GitHub issue number, or task description).
- Mention what was tested and how.

If the changes are large, consider splitting into logical commits (e.g., one for the feature, one for tests, one for config changes). Each commit must leave the project in a buildable, passing state.

---

## Step 8: Report Back

After committing, provide a summary:

- What was implemented (with file references).
- What was tested and how.
- Any decisions made or assumptions noted.
- Any remaining work, known limitations, or follow-up items.
- Whether the task is fully complete or partially done.

If the input was a **Jira ticket**: offer to add a comment on the Jira ticket with the implementation summary using `addCommentToJiraIssue`.

If the input was a **GitHub issue**: offer to add a comment on the issue with the implementation summary using `github_add_issue_comment`.

---

## Ground Rules

- **Fix before you build.** If existing tests are failing and relevant to your work, fix them before adding new code.
- **Test as you go.** Do not write 500 lines and then test. Build incrementally.
- **No partial states.** Every commit must leave the project buildable and with tests passing. Never commit broken code.
- **Be honest about scope.** If you cannot finish the task, say so. Commit what works, document what remains, and leave the codebase clean.
- **Ask when uncertain.** If acceptance criteria are ambiguous or you face a design decision with multiple valid approaches, ask the user rather than guessing.
