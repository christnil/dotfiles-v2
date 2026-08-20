---
name: arc0050-custom-user-type-claim
description: Rules for requesting, issuing, and enforcing the SpelTech user_type claim (urn:svsclaim:user_type) in end-user OAuth 2.0 access tokens — scope urn:svsauth:speltech and Envoy config examples.
---

## When to Apply

Apply this skill when building, reviewing, or designing authentication/authorization behavior for Svenska Spel SpelTech systems where a client calls SpelTech APIs **on behalf of an end user**.

Typical use cases:
- OAuth scope selection/configuration for SpelTech clients
- Access token claim design and validation
- API authorization policy (application code, gateway, Envoy, etc.) based on user type
- Security reviews of end-user token handling for SpelTech integrations

Do **not** apply this as-is for pure machine-to-machine flows without end-user context.

## Rules

1. **Request the SpelTech scope for end-user API calls.**
   - Any client interacting with SpelTech APIs on behalf of an end user MUST request `urn:svsauth:speltech`.

2. **Configure SpelTech clients with the scope by default.**
   - SpelTech application clients SHOULD have `urn:svsauth:speltech` configured as a default scope to avoid missing claim propagation.

3. **Issue the user type claim only when the scope is present.**
   - Authorization/token services MUST add `urn:svsclaim:user_type` to access tokens only when `urn:svsauth:speltech` is requested.

4. **Restrict claim usage to end-user scenarios.**
   - `urn:svsclaim:user_type` MUST be treated as an end-user context claim and MUST NOT be relied on for non-user (pure service) tokens.

5. **Allow only RFC-approved claim values.**
   - `urn:svsclaim:user_type` value MUST be exactly one of:
     - `player_tb` (Tur customers / TB players)
     - `player_lb` (S&C customers / LB players)
     - `retail` (Retail users)
     - `backoffice` (BackOffice users)
   - Unknown or missing values MUST be handled as unauthorized for protected paths requiring user type.

6. **Authorize by explicit claim allowlists.**
   - Authorization rules (code or gateway) MUST check `urn:svsclaim:user_type` against explicit allowed values per endpoint/action.
   - Default authorization posture SHOULD be deny unless a rule explicitly allows the required user type(s).

7. **Keep scope and claim checks consistent.**
   - Where scope checks exist, ensure `urn:svsauth:speltech` and `urn:svsclaim:user_type` expectations are aligned for end-user SpelTech access.

8. **Use exact claim key names.**
   - Implementations MUST use canonical names:
     - Scope: `urn:svsauth:speltech`
     - Claim: `urn:svsclaim:user_type`
   - Do not introduce aliases such as `user_type` without URN namespace in policy-critical logic.

## Examples

### OAuth Client Configuration

**Do**
- Configure a SpelTech end-user client with default scopes including `urn:svsauth:speltech`.
- Ensure token requests for user sessions include `urn:svsauth:speltech`.

**Don't**
- Omit `urn:svsauth:speltech` for end-user SpelTech calls and then expect `urn:svsclaim:user_type` to exist.

### Access Token Content

**Do**
```json
{
  "sub": "urn:asm-test3:player:{player_id}",
  "aud": "tbweb-test3",
  "urn:svsclaim:user_type": "player_tb",
  "scopes": ["urn:svsauth:all", "urn:svsauth:speltech"]
}
```

**Don't**
```json
{
  "sub": "urn:asm-test3:player:{player_id}",
  "aud": "tbweb-test3",
  "urn:svsclaim:user_type": "tb_player",
  "scopes": ["urn:svsauth:all", "urn:svsauth:speltech"]
}
```

(`tb_player` is invalid; must be `player_tb`.)

### Envoy Authorization Policy

**Do** (default deny + explicit claim allowlist)
```yaml
spec:
  authorization:
    defaultAction: Deny
    rules:
    - name: "require-backoffice"
      action: "Allow"
      principal:
        jwt:
          provider: speltech_as_prod
          scopes: ["urn:svsauth:all"]
          claims:
          - name: "urn:svsclaim:user_type"
            valueType: String
            values: ["backoffice"]
    - name: "require-tbplayer-or-backoffice"
      action: "Allow"
      principal:
        jwt:
          provider: speltech_as_prod
          scopes: ["urn:svsauth:all"]
          claims:
          - name: "urn:svsclaim:user_type"
            valueType: String
            values: ["player_tb", "backoffice"]
```

**Don't**
- Allow access based only on broad scopes when endpoint security depends on user category.
- Match on non-namespaced `user_type` instead of `urn:svsclaim:user_type`.

### Additional Valid Token Shapes

Retail user:
```json
{
  "sub": "urn:asm-prod:retailer:1235546456",
  "aud": "tbweb-prod",
  "urn:svsclaim:user_type": "retail",
  "scopes": ["urn:svsauth:all", "urn:svsauth:speltech"]
}
```

Backoffice user:
```json
{
  "sub": "urn:entra-prod:backoffice:mkaf",
  "aud": "tbweb-test3",
  "urn:svsclaim:user_type": "backoffice",
  "scopes": ["urn:svsauth:all", "urn:svsauth:speltech"]
}
```

## References

- [ARC0050 - Custom "User type" OAuth 2.0 Claim](https://svenskaspel.atlassian.net/wiki/spaces/SSS/pages/262847454/Published)
