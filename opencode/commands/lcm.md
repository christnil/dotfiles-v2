---
description: Run life-cycle management checks — dependency updates, framework upgrades, Docker base image freshness, and general service hygiene
---

Perform a life-cycle management (LCM) review of the current project. Identify outdated dependencies, framework versions, Docker base images, and other maintenance concerns that affect security, supportability, and quality.

**Input:** $ARGUMENTS

---

## Step 1: Orient Yourself in the Project

Before checking anything, understand what you are working with:

1. **Identify the language, framework, and build system** — look at project files (`package.json`, `*.csproj`, `build.gradle`, `build.sbt`, `pom.xml`, `pyproject.toml`, `go.mod`, etc.).
2. **Identify the package manager** — npm/bun/pnpm/yarn, NuGet, Gradle/Maven, pip/poetry, Go modules, etc.
3. **Find Dockerfiles** — check for `Dockerfile`, `Dockerfile.*`, `docker-compose.yml`, or container build configs.
4. **Find CI/CD config** — look for `.github/workflows/`, `Jenkinsfile`, `.gitlab-ci.yml`, `azure-pipelines.yml`, Helm charts, etc.
5. **Check for tooling config** — `.nvmrc`, `.node-version`, `.tool-versions`, `global.json`, `Directory.Build.props`, `project/build.properties`, etc.
6. **Find AI agent instructions and skills** — look for `AGENTS.md`, `.github/copilot-instructions.md`, `.cursorrules`, `.cursor/rules/`, `CLAUDE.md`, `opencode.md`, `opencode/` directories, custom skills, or similar AI configuration.

Create a todo list of all the areas to check based on what you find.

---

## Step 2: Check Dependency Updates

Run the appropriate commands for the project's package manager to list outdated dependencies:

**Node.js (npm/bun/pnpm/yarn):**
- Run `npm outdated` or the equivalent for the detected package manager.
- Look for major version bumps that may contain breaking changes.
- Pay special attention to security-related packages (auth libraries, crypto, HTTP clients).

**.NET (NuGet):**
- Run `dotnet list package --outdated` (add `--include-prerelease` only if the project already uses prerelease packages).
- Check `Directory.Build.props` or `Directory.Packages.props` for centrally managed versions.

**Scala (sbt):**
- Check `build.sbt` and `project/*.sbt` for library dependency versions. Compare against latest releases on Maven Central or the library's GitHub releases.
- Check `project/build.properties` for the sbt version — compare against the latest stable sbt release.
- Check `project/plugins.sbt` for sbt plugin versions (e.g., `sbt-native-packager`, `sbt-scoverage`, `sbt-assembly`, `sbt-scalafmt`). Compare each against its latest published version.
- If the project uses `sbt-updates` plugin, run `sbt dependencyUpdates` to get a full report.
- If the project uses Scala Steward config (`.scala-steward.conf`), review its inclusion/exclusion rules for staleness.
- Pay attention to cross-version compatibility — Scala libraries are published per Scala major version (e.g., `_2.13`, `_3`). Ensure recommended updates are available for the project's Scala version.

**JVM (Gradle/Maven):**
- For Gradle: run `./gradlew dependencyUpdates` if the plugin is available, otherwise check the build file against current versions.
- For Maven: run `mvn versions:display-dependency-updates` if available.

**Python (pip/poetry):**
- Run `pip list --outdated` or `poetry show --outdated`.

**Go:**
- Run `go list -m -u all` to find available updates.

If the project's tooling does not support an automated outdated check, manually compare key dependency versions against their latest releases using web searches or documentation lookups.

Categorize findings:
- **Security patches** — update immediately recommended
- **Minor/patch updates** — low risk, recommend updating
- **Major updates** — may contain breaking changes, flag for evaluation

---

## Step 3: Check Framework and Runtime Versions

Check whether the core framework and language runtime are current:

1. **Language runtime** — Is the project using a current, supported version? Check against the official support/EOL schedule:
   - .NET: [dotnet.microsoft.com/platform/support/policy](https://dotnet.microsoft.com/platform/support/policy)
   - Node.js: [nodejs.org/en/about/releases](https://nodejs.org/en/about/releases/)
   - Java/JDK: check the vendor's support calendar (Temurin, Oracle, etc.)
   - Scala: check [scala-lang.org/download/all.html](https://scala-lang.org/download/all.html) — Scala 2.13.x is the final 2.x line; Scala 3.x is the current mainline. Flag if on an unmaintained Scala version (e.g., 2.11, 2.12 without active patches).
   - Python: [devguide.python.org/versions](https://devguide.python.org/versions/)
   - Go: [go.dev/doc/devel/release](https://go.dev/doc/devel/release)

2. **Framework version** — Is the framework (ASP.NET Core, Spring Boot, Next.js, Django, Play Framework, Akka/Pekko, http4s, ZIO, etc.) on a supported release line?

3. **LTS vs Current** — prefer LTS releases for services in production. Flag if the project is on a non-LTS or end-of-life version.

4. **Tooling versions** — check `.nvmrc`, `global.json`, `.tool-versions`, `project/build.properties` (sbt version), or equivalent for stale pinned versions.

---

## Step 4: Check Docker Base Images

For each Dockerfile in the project:

1. **Identify the base image(s)** — read all `FROM` directives, including multi-stage builds.
2. **Check the tag** — is it pinned to a specific version or using `latest`/`slim`/vague tags?
   - Using `latest` or an unversioned tag is a finding — recommend pinning.
   - Using an old major/minor version is a finding — recommend upgrading.
3. **Check for known image deprecations** — e.g., `node:14`, `dotnet/core` (replaced by `dotnet/`), `openjdk` (replaced by Eclipse Temurin), `python:3.8`, `hseeberger/scala-sbt` (unmaintained — prefer `sbtscala/scala-sbt` or custom multi-stage builds).
4. **Multi-stage hygiene** — verify build stages use appropriate images (SDK for build, runtime for final).
5. **Security baseline** — prefer distroless, Alpine, or `-slim` variants for production stages where appropriate.

---

## Step 5: Check CI/CD and Build Pipeline Health

Review CI/CD configuration for maintenance concerns:

1. **Pinned action versions** — in GitHub Actions, are actions pinned to a SHA or major version? (e.g., `actions/checkout@v4` is fine, `actions/checkout@master` is not).
2. **Deprecated features** — look for usage of deprecated CI features, runners, or syntax.
3. **Build tools** — are CI-installed tools (e.g., `setup-node`, `setup-dotnet`) requesting current versions?
4. **Helm chart dependencies** — if Helm charts exist, check `Chart.yaml` for outdated dependency versions.

---

## Step 6: Check General Service Hygiene

Look for common maintenance debt:

1. **Security** — are there known vulnerable dependencies? Check for lock file audit capabilities:
   - `npm audit` / `yarn audit` / `pnpm audit`
   - `dotnet list package --vulnerable`
   - `pip audit` / `safety check`
   - `govulncheck ./...`
2. **Deprecated API usage** — look for compiler/linter warnings about deprecated APIs in the build output.
3. **Configuration drift** — are there `.env.example` vs `.env` mismatches, or config files with TODO/FIXME comments?
4. **Test coverage signals** — is the test suite healthy? Are there skipped/ignored tests that should be re-evaluated?
5. **License compliance** — are all dependencies using compatible licenses?

---

## Step 7: Check Documentation and AI Agent Instructions

Review project documentation and any AI agent configuration for accuracy and freshness:

### Project Documentation

1. **README** — is it accurate? Do setup instructions, build commands, and architecture descriptions still match reality? Are referenced tools, endpoints, or environments current?
2. **ADRs / design docs** — if the project has architectural decision records or design documents, check that they reflect the current state (not a planned or superseded state).
3. **API documentation** — if there are OpenAPI specs, Swagger docs, or similar, verify they match the actual implementation. Check for undocumented endpoints or stale schemas.
4. **Runbooks / operational docs** — are on-call procedures, alert handling guides, and deployment instructions current?

### AI Agent Instructions

Check for AI agent configuration files and evaluate whether they are accurate and useful:

1. **Locate agent config** — look for `AGENTS.md`, `.github/copilot-instructions.md`, `copilot-instructions.md`, `.cursorrules`, `.cursor/rules/`, `CLAUDE.md`, `opencode.md`, `opencode/` directory, or similar files that provide instructions to AI coding agents.
2. **Prefer generic over tool-specific** — if the project uses tool-specific files (`.github/copilot-instructions.md`, `.cursorrules`, `CLAUDE.md`) but lacks a generic `AGENTS.md`, recommend consolidating into `AGENTS.md` (or equivalent tool-agnostic file) as the single source of truth. Tool-specific files should ideally only contain overrides or additions, not duplicate the full instruction set. This reduces maintenance burden and prevents drift between files.
3. **Accuracy check** — do the instructions reference correct file paths, module names, build commands, and architectural patterns that still exist in the codebase?
3. **Completeness** — are there key aspects of the project (testing strategy, deployment process, domain conventions, error handling patterns) that are NOT covered but should be?
4. **Staleness signals** — look for references to:
   - Renamed or deleted files/directories
   - Deprecated libraries or APIs
   - Old framework versions or patterns that have been migrated away from
   - Team members or roles that no longer apply
5. **Quality of instructions** — are the instructions specific and actionable, or vague and generic? Good agent instructions reduce errors; bad ones cause confusion.

### Skills and Custom Tooling

If the project includes custom skills, plugins, or workflow definitions (e.g., OpenCode skills, custom slash commands, GitHub Actions reusable workflows):

1. **Relevance** — are all defined skills still relevant to the project's current technology stack and architecture?
2. **Accuracy** — do skill rules reference correct patterns, libraries, and conventions that are still in use?
3. **Coverage gaps** — has the project adopted new patterns, frameworks, or conventions that should have a skill but do not?
4. **Deprecation** — are there skills that reference deprecated approaches and should be updated or removed?
5. **Consistency** — do skills align with the current agent instructions and project documentation, or do they contradict each other?

Findings in this step should note:
- Specific inaccuracies with file references
- Missing documentation that would improve developer or AI agent effectiveness
- Stale instructions that could cause incorrect code generation

---

## Step 8: Produce the LCM Report

Compile all findings into a structured report. Group by severity:

### Critical (act now)
- End-of-life runtimes or frameworks
- Known security vulnerabilities
- Unpinned or deprecated Docker base images

### Recommended (plan soon)
- Major dependency updates available
- Framework upgrades to next LTS
- CI/CD action version bumps
- Docker image tag improvements
- Stale or inaccurate agent instructions and skills

### Informational (nice to have)
- Minor/patch dependency updates
- Test hygiene improvements
- Documentation gaps
- Agent instruction improvements and skill updates

For each finding, include:
- **What**: the specific package, image, or config
- **Current version**: what the project uses today
- **Available version**: what is recommended
- **Risk/Impact**: why it matters
- **Action**: what to do (update, pin, replace, evaluate)

---

## Step 9: Propose Next Steps

Based on the report:

1. **Quick wins** — offer to apply safe, non-breaking updates right now (patch/minor dependency bumps, action version pins, Docker tag pins).
2. **Planned work** — list items that need evaluation or testing before applying (major upgrades, framework migrations).
3. **Follow-up tickets** — suggest creating issues/tickets for larger migration work.

Ask the user which updates, if any, they want to apply immediately.

---

## Ground Rules

- **Do not apply updates without asking.** This command is primarily a diagnostic/reporting tool. Only make changes when the user explicitly approves.
- **Be specific.** Do not say "some dependencies are outdated" — list exactly which ones, their current version, and the target version.
- **Prioritize security.** Vulnerabilities and EOL runtimes always come first.
- **Respect project conventions.** If the project pins exact versions, do not suggest switching to ranges. If it uses lock files, note that lock files must be regenerated after updates.
- **Check before you recommend.** Verify that a recommended version actually exists and is stable. Do not recommend pre-release versions unless the project already uses them.
- **Be honest about unknowns.** If you cannot determine the latest version of something, say so rather than guessing.
