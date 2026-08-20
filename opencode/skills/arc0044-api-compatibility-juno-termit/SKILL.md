---
name: arc0044-api-compatibility-juno-termit
description: Migration rules to preserve API compatibility when moving from Juno/Jupiter to Termit/Envoy in Svenska Spel SpelTech — Jupiter envelope removal, PII handling, and scope constraints.
---

## When to Apply

Apply this skill whenever an API is being migrated from **Juno/Jupiter** runtime behavior to **Termit/Envoy** (including design, implementation, review, testing, and rollout planning).

Use it for:
- Replatforming existing endpoints without functional changes
- Validating compatibility claims between old and new gateway/runtime setups
- Reviewing OpenAPI contracts and consumer impact during migration

Do **not** use this skill as justification to redesign APIs or add features during migration.

## Rules

1. **Preserve HTTP verb unless explicitly agreed otherwise.**
   Keep the method unchanged during migration. Method changes are only allowed when both producer and consumer agree and the change aligns with RFC 9110.

2. **Preserve Content-Type unless explicitly agreed otherwise.**
   Request/response media types must remain the same unless both sides agree to an RFC 9110-aligned change.

3. **Treat path changes as configuration, not contract breakage.**
   Path is expected to change in migration and must be managed as client configuration.

4. **Keep API versioning policy unchanged and path-based.**
   Continue current versioning approach; version is expressed in the path.

5. **Keep path parameters unchanged (except SAM session removal adjustments).**
   Do not rename, retype, or repurpose path parameters outside explicit SAM-session-related migration work.

6. **Keep query parameters unchanged (except SAM session removal).**
   Preserve names, semantics, and required/optional behavior. Do not depend on gateway-level query filtering in Termit/Envoy.

7. **Keep request object contract unchanged (except SAM session removal).**
   Request payload fields, structure, and semantics must match prior behavior.

8. **Keep HTTP status codes unchanged by default.**
   Return the same status codes as before unless an explicitly agreed RFC 9110-aligned change is made.

9. **Preserve service response payload; remove Jupiter-added envelope attributes.**
   Consumer-visible business payload must stay the same. Remove Jupiter-injected metadata/session wrapper fields. If `"error": null` existed previously, preserve it.

10. **Constrain error object to `code` and `message`.**
    Remove additional error attributes introduced outside the core contract. If Jupiter-specific error codes were relied on, implement equivalent codes in the microservice when applicable.

11. **Never put PII in path or query parameters.**
    PII is strictly prohibited in path/query because these values are logged in access logs.

12. **Avoid PI in path/query wherever possible.**
    Personal information should generally be excluded from URL path/query even when not directly identifying.

13. **If sensitive identity data must be sent, move to POST body.**
    Example: if SSN-like data is currently in query, redesign the call to POST with request body (by agreement and migration planning).

14. **Do not rely on undocumented Jupiter/gateway behavior.**
    Consumers and producers must depend only on documented API contracts (OpenAPI and agreed behavior).

15. **Only allow migration-time changes when explicitly bilateral and contract-safe.**
    Acceptable by agreement:
    - HTTP verb alignment with RFC 9110
    - Content-Type alignment with RFC 9110
    - HTTP status code alignment with RFC 9110
    - RFC 9457 Problem Details adoption
    - API split, if combined outputs preserve same information in same format
    - API merge, if resulting API is a superset of previous APIs

16. **Explicitly reject non-migration changes during migration.**
    Not accepted in this phase:
    - Bug/defect fixes in existing API behavior
    - "Standards cleanup" unrelated to agreed compatibility changes
    - New features

17. **Producer MUST responsibilities.**
    Producers must:
    - Maintain backward compatibility per this skill
    - Communicate changes and migration timelines early
    - Follow standards and security/validation requirements
    - Provide deprecation path when changes are agreed
    - Publish accurate, up-to-date OpenAPI specifications

18. **Consumer MUST responsibilities.**
    Consumers must:
    - Use APIs as documented
    - Not depend on undocumented fields or gateway behavior
    - Migrate within agreed schedule
    - Handle errors exactly per documented contract
    - Avoid PI/PII in prohibited URL locations

## Examples

### 1) Jupiter envelope removal

**Do**
- Return only the service-defined payload after migration.
- Keep payload fields identical to the existing contract.

**Don't**
- Preserve Jupiter metadata/session wrapper attributes in Termit responses.
- Remove `"error": null` if consumers previously received it.

### 2) Query and PII handling

**Do**
- Keep existing non-sensitive query parameters unchanged.
- Move sensitive identity data to POST body when needed.

**Don't**
- Put SSN/PII in `GET /resource?ssn=...`.
- Assume Envoy will perform legacy gateway filtering.

### 3) Error model compatibility

**Do**
- Return `{ "code": "...", "message": "..." }` for error object shape.
- Recreate required Jupiter-era error codes in the microservice if consumers depend on them.

**Don't**
- Add undocumented extra error fields during migration.
- Change error semantics without producer-consumer agreement.

### 4) Acceptable change by agreement

**Do**
- Change `200` to a more correct `4xx/5xx` only with explicit producer-consumer agreement and rollout plan.
- Adopt RFC 9457 Problem Details in a coordinated migration.

**Don't**
- Unilaterally "fix" status codes or content types because they are non-standard.

### 5) Prohibited migration scope creep

**Do**
- Keep migration focused on compatibility and runtime transition.

**Don't**
- Bundle feature work or behavioral bug fixes into the migration release.

## References

- [ARC0044 - API Compatibility between Juno and Termit Architecture](https://svenskaspel.atlassian.net/wiki/spaces/SSS/pages/262847454/Published)
