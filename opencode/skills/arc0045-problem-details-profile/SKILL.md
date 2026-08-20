---
name: arc0045-problem-details-profile
description: Enforce Svenska Spel SpelTech Problem Details response rules (RFC 9457 profile) for ELZA APIs on TERMIT — mandatory fields, extensions (errorCode, traceId, errors), URN format, and layer-specific error codes.
---

## When to Apply

Apply this skill whenever an API in the Svenska Spel SpelTech ecosystem:

- Is based on **ELZA architecture** and runs on the **TERMIT platform**.
- Returns an error response where the requested content type is **`application/json`**.
- Is being designed, implemented, reviewed, or refactored for HTTP error handling.

Do not apply this profile to non-JSON response formats.

## Rules

1. **Use the correct HTTP status code for every error response.**
   - The response status MUST reflect the actual failure category (authorization, validation, throttling, server fault, etc.).

2. **Always include `type` and `title` in JSON problem responses.**
   - `type` MUST be a string.
   - `title` MUST be a short, human-readable summary string.

3. **Set `type` using one of two allowed formats only.**
   - General status reference: `https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Status/XXX`
   - Service-specific URN: `urn:svs:{scope}:{errorType}`

4. **When using URN `type`, follow the exact structure.**
   - Pattern MUST be: `urn:svs:{scope}:{errorType}`
   - `scope` MUST identify a logical system area (typically microservice/API name), e.g. `tur-pam`, `soc-roomservice`.
   - `errorType` MUST be readable and specific, e.g. `request-validation-failed`, `email-busy`.

5. **Include `errorCode` whenever applicable (SHOULD).**
   - `errorCode` SHOULD be present for errors that map to known codes, including standard platform-layer errors and legacy Jupiter-compatible responses.

6. **Use standard layer errorCode mappings where applicable.**
   - `401 Unauthorized` -> `100005`
   - `403 Forbidden` -> `100010`
   - `404 Not Found` -> `100007`
   - `400 Bad Request` -> `100000` (general), `100002` (missing parameter)
   - `429 Too Many Requests` -> `100003`
   - `500 Internal Server Error` -> `100004`

7. **Include `traceId` whenever available (SHOULD), and keep it consistent.**
   - `traceId` SHOULD be included as the OpenTelemetry traceparent identifier.
   - It MUST match the `traceId` in the incoming `traceParent` request header when that header is present.

8. **Use `detail` only to help client correction, never for internals.**
   - `detail` is optional.
   - If present, it SHOULD guide the client toward a fix.
   - It MUST NOT reveal implementation details, stack traces, internal topology, secrets, or other sensitive internals.

9. **Do not expose underlying implementation details in any problem member.**
   - Security takes precedence over debug convenience.
   - Keep messages safe for external consumers.

10. **Use optional members only when they add client value.**
    - `instance` (string) may be used per RFC 9457 semantics.
    - `errors` (object array) may be used for field-level issues; each item should carry `severity`, `errorCode`, and `errorMessage` when applicable.

11. **Keep response bodies consistent and machine-friendly.**
    - Use stable keys and string values for standardized members.
    - Avoid ad-hoc error schema variants when `application/json` Problem Details is expected.

## Examples

### 1) Rate limiting (Do)

```json
{
  "type": "https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Status/429",
  "title": "Too Many Requests",
  "errorCode": "100003",
  "traceId": "00-4bf92f3577b34da6a3ce929d0e0e4733-00f067aa0ba902b7-01"
}
```

Why: correct status-class type URI, mandatory fields present, recommended extensions included.

### 2) Service-specific business error (Do)

```json
{
  "type": "urn:svs:tur-pam:email-busy",
  "title": "Email already in use",
  "detail": "The provided email address is already associated with another account",
  "errorCode": "17013",
  "traceId": "00-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa-bbbbbbbbbbbbbbbb-01"
}
```

Why: URN format follows profile, detail is client-corrective, no implementation leakage.

### 3) Missing mandatory fields (Don't)

```json
{
  "message": "Validation failed"
}
```

Why not: `type` and `title` are mandatory and missing.

### 4) Leaking internals (Don't)

```json
{
  "type": "urn:svs:example:db-error",
  "title": "Internal error",
  "detail": "NullPointerException in UserRepository at line 284, jdbc:postgresql://db-internal:5432/users"
}
```

Why not: exposes implementation and infrastructure details.

## References

- [ARC0045 - Problem Details Profile v1.0](https://svenskaspel.atlassian.net/wiki/spaces/SSS/pages/262847454/Published)
- RFC 9457 - Problem Details for HTTP APIs
