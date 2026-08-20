---
name: arc0048-api-versioning-guidelines
description: Enforce SpelTech API versioning rules — path-based semantic versioning, OpenAPI info.version alignment, deprecation/sunset headers, and pre-release conventions.
---

## When to Apply

Apply this skill when you design, implement, review, document, or evolve any SpelTech HTTP API, including OpenAPI updates, endpoint changes, release planning, and deprecation communication.

Use it especially when:
- introducing or reviewing API contract changes
- deciding version increments (major/minor/patch)
- updating API base paths and routing
- preparing deprecation/migration plans
- handling pre-release API versions

## Rules

1. **Use path-based semantic versioning for every API.**
   - Base path format MUST be `/v{MAJOR}/{Name}`.
   - Major version MUST be in the API base path.
   - Base path MUST match regex: `^\/v[1-9]+\/[\w\W]+$`.

2. **Do not encode minor or patch in the path.**
   - Minor and patch versions MUST NOT appear in the URL path.
   - Minor and patch MUST be tracked in OpenAPI `info.version` using SemVer (for example `1.3.0`).

3. **Keep OpenAPI version aligned with semantic version and path major.**
   - `info.version` MUST be valid SemVer.
   - The `MAJOR` in `info.version` MUST match the path major (`/v1/...` <-> `1.x.x`).

4. **Increment MAJOR for any breaking change.**
   Increment major version when any of the following occurs:
   - changing an existing request field or header field
   - removing a request field or header field
   - adding a required request field
   - changing HTTP verb, path, or response status of an existing endpoint
   - changing response structure

5. **Treat breaking change scope as API-wide.**
   - If one endpoint in an API has a breaking change, you MUST increment major for the entire API and all endpoints under that API version.
   - If a microservice exposes multiple APIs, you SHOULD NOT increment unrelated APIs in the same microservice.

6. **Increment MINOR only for backward-compatible additions.**
   Allowed minor increments include:
   - adding a new optional request field
   - adding a new response field
   - adding a new optional header field

7. **Increment PATCH for non-contract changes only.**
   - Use patch for bug fixes and other minor improvements that do not change the API contract.

8. **Preserve backward compatibility for MINOR and PATCH updates.**
   - Minor and patch releases MUST be backward compatible.

9. **Manage coexistence of multiple active major versions responsibly.**
   - Consumers MUST be given reasonable migration time before old version removal.
   - Keep multi-version support periods as short as possible.
   - When multiple versions are active, producers MUST keep all active versions stable and maintained.

10. **Plan and communicate deprecation before major changes.**
    - Every consumer MUST be informed in advance about upcoming major versions.
    - APIs MAY publish an explicit deprecation policy (minimum support duration).
    - External community APIs MUST publish a deprecation policy.
    - External APIs SHOULD expose `Deprecation` (RFC 9745) and `Sunset` (RFC 8594) HTTP headers.

11. **Use SemVer pre-release identifiers for pre-release APIs.**
    - Allowed style examples: `1.0.0-alpha`, `1.0.0-beta`, `1.0.0-rc1`.
    - If multiple pre-release tracks coexist for the same upcoming major, reflect that in base path (for example `/v2alpha/users`, `/v2beta/users`).

## Examples

### 1) Path and OpenAPI alignment

**Do**
```yaml
servers:
  - url: https://ops-pam.svc.speltech.???/v1/profiles
info:
  version: 1.3.0
```

**Don't**
```yaml
servers:
  - url: https://ops-pam.svc.speltech.???/v1.3/profiles
info:
  version: 1.3
```

### 2) Breaking change requires major bump

**Before**
```yaml
servers:
  - url: https://ops-pam.svc.speltech.???/v1/profiles
info:
  version: 1.3.0
```

**After changing response structure (breaking)**
```yaml
servers:
  - url: https://ops-pam.svc.speltech.???/v2/profiles
info:
  version: 2.0.0
```

### 3) Minor bump for additive optional change

**Do**
- Add optional query parameter `locale`.
- Keep path `/v1/profiles`.
- Change `info.version` from `1.3.0` to `1.4.0`.

**Don't**
- Move to `/v2/profiles` for an optional additive field.

### 4) Patch bump for bug fix

**Do**
- Correct validation bug without changing request/response contract.
- Keep `/v1/profiles`.
- Change `info.version` from `1.4.0` to `1.4.1`.

**Don't**
- Add required request field in a patch release.

### 5) API-wide major scope

**Do**
- If one endpoint under `/v1/profiles` breaks compatibility, release all endpoints in that API under `/v2/profiles`.

**Don't**
- Keep mixed majors inside the same API surface (for example some endpoints still versioned as v1 while others are v2 under the same API release).

### 6) Pre-release track paths

**Do**
- Use `info.version: 2.0.0-alpha` with `/v2alpha/users`.
- Use `info.version: 2.0.0-beta` with `/v2beta/users` when both tracks coexist.

## References

- [ARC0048 - API Versioning Guidelines](https://svenskaspel.atlassian.net/wiki/spaces/SSS/pages/262847454/Published)
- Semantic Versioning — https://semver.org/
- RFC 9745 — Deprecation HTTP Header Field
- RFC 8594 — Sunset HTTP Header Field
