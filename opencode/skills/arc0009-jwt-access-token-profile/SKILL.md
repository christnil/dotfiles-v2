---
name: arc0009-jwt-access-token-profile
description: Enforce the Svenska Spel SpelTech JWT access token profile — ES256/P-256, mandatory/optional claims, URN conventions for issuing and validating OAuth2 access tokens.
---

## When to Apply

Apply this skill whenever you design, implement, review, or test code that issues, signs, validates, parses, or relies on SvS access tokens in the Svenska Spel SpelTech ecosystem. This includes Authorization Server logic, API gateway/resource server validation, token exchange/on-behalf-of flows, and contract tests for JWT structure and claims.

## Rules

1. **Use the required JOSE algorithm and type.**
   - `alg` **MUST** be `ES256` (ECDSA over SHA-256) using curve **NIST P-256**.
   - `typ` **MUST** be `JWT`.
   - Reject tokens that use other algorithms, missing/incorrect `typ`, or non-P-256 keys.

2. **Always include and validate `kid`.**
   - `kid` **MUST** uniquely identify the signing key (public key ID).
   - Token verifiers **MUST** resolve signature verification keys by `kid`.

3. **Enforce safe signing key rotation.**
   - Rotate signing key pairs at least every 12 months.
   - Publish new public keys before using the new private key for signing.
   - Never start signing with a key that verifiers cannot fetch yet.

4. **Issue only RFC 7519-compliant signed JWT format.**
   - Access tokens **MUST** be signed JWTs in the form:
     `<Base64URL JOSE header>.<Base64URL payload>.<Base64URL signature>`.
   - Ensure Base64URL encoding and exactly three dot-separated parts.

5. **Always include all mandatory claims.**
   - `jti`, `exp`, `iss`, `aud`, `iat`, and `scope` are mandatory.
   - Missing any mandatory claim is invalid.

6. **Generate `jti` as a globally unique, case-sensitive token identifier.**
   - `jti` **MUST** be a unique v4 UUID value (hex or Base64 encoded string).
   - Uniqueness **MUST** prevent collisions across issuers.

7. **Use NumericDate for time claims.**
   - `exp` and `iat` **MUST** be RFC 7519 NumericDate values (seconds since Unix epoch).
   - Do not use milliseconds or string-formatted timestamps.

8. **Use required issuer URN format in `iss`.**
   - `iss` **MUST** be: `urn:svsiam<env>:client:<AS identifier>`.
   - Example: `urn:svsiam:client:as-prod`.

9. **Use requesting client principal URN in `aud`.**
   - `aud` **MUST** be: `urn:svsiam<env>:client:<client identifier>`.
   - Set audience to the requesting client principal, not a generic API name.

10. **Encode `scope` using Svenska Spel URN scopes.**
    - `scope` values **MUST** follow the Svenska Spel scope directory naming.
    - Example: `urn:svsauth:tpproxy-test3:wager.read`.

11. **Use `sub` only for on-behalf-of (delegated end-user) tokens.**
    - `sub` is non-mandatory and **MUST ONLY** be present for delegated user access.
    - `sub` **MUST NOT** be present in client credentials flow tokens.
    - `sub` format: `urn:<User Store>:<Principal Type>:<Principal Id>`.

12. **Constrain principal types and user stores to approved combinations.**
    - Supported combinations:
      - `player` / `asm` (TB Tur)
      - `player` / `ops` (LB Sport & Casino)
      - `retailer` / `asm`
      - `internal` / `asm`
      - SpelTech OIDC Provider / `sam`
    - Reject unknown or non-approved principal type/user store mappings.

## Examples

### JOSE header

**Do**

```json
{
  "alg": "ES256",
  "kid": "p256-key-2026-01",
  "typ": "JWT"
}
```

**Don't**

```json
{
  "alg": "RS256",
  "typ": "at+jwt"
}
```

### Payload: mandatory claims

**Do**

```json
{
  "jti": "32116f3c-9093-4813-8397-f10e6b704b68",
  "exp": 1655279109,
  "iss": "urn:svsiam:client:as-prod",
  "aud": "urn:svsiam:client:client1",
  "iat": 1655278809,
  "scope": "urn:svsauth:tpproxy-test3:wager.read"
}
```

**Don't**

```json
{
  "jti": "not-uuid",
  "exp": 1655279109000,
  "iss": "as-prod",
  "aud": "client1",
  "scope": "wager.read"
}
```

### `sub` usage rules

**Do** (on-behalf-of token)

```json
{
  "sub": "urn:asm:player:123456789"
}
```

**Don't** (client credentials token)

```json
{
  "grant_type": "client_credentials",
  "sub": "urn:asm:player:123456789"
}
```

### Full payload example from RFC

```json
{
  "jti": "32116f3c-9093-4813-8397-f10e6b704b68",
  "exp": 1655279109,
  "iss": "urn:svsiam:client:as-prod",
  "sub": "urn:asm1:player:123456789",
  "aud": "urn:svsiam:client:client1",
  "iat": 1655278809,
  "scope": "urn:svsauth:tpproxy-test3:wager.read"
}
```

## References

- [ARC0009 - SvS Access Token JWT Profile](https://svenskaspel.atlassian.net/wiki/spaces/SSS/pages/262847454/Published)
- RFC 7519 (JSON Web Token - JWT)
- RFC 7515 (JSON Web Signature - JWS)
- RFC 7518 (JSON Web Algorithms - JWA)
