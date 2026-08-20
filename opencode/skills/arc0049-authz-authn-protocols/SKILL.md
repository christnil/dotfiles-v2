---
name: arc0049-authz-authn-protocols
description: Mandatory authorization and authentication protocol rules for SpelTech services — OAuth 2.0 for on-behalf, SPIFFE JWT-SVID for M2M, OIDC for end-user auth, SAMLv2 fallback, and mTLS.
---

## When to Apply

Apply this skill whenever you design, implement, review, or troubleshoot:

- Authentication flows with an Identity Provider (IdP)
- Authorization for microservice APIs
- Service-to-service communication in Termit platform
- Access to managed platform services (storage, event streaming, observability, etc.)
- Federation with external identity providers/partners

Use this skill for both new implementations and changes to existing auth/authz behavior.

## Rules

1. **Choose authorization model by caller identity context.**
   - Use **OAuth 2.0 access token** when a component acts **on behalf of an end user**.
   - Use **SPIFFE JWT-SVID** when a component acts **as itself** (machine-to-machine), including anonymous-user scenarios.

2. **For on-behalf API authorization, validate all required OAuth token dimensions.**
   - MUST validate token validity and issuer.
   - MUST evaluate end-user subject (`sub`).
   - MUST evaluate scopes.
   - MUST evaluate relevant custom claims.
   - MUST evaluate audience (`aud`) for target API.

3. **For on-behalf flows, only use approved OAuth/OIDC flows.**
   - Allowed: **Authorization Code Flow** (with or without PKCE) and **Hybrid Flow**.

4. **For machine-to-machine API authorization, validate JWT-SVID strictly.**
   - MUST validate token validity and issuer.
   - MUST evaluate machine subject (client/workload identity).
   - MUST evaluate audience (`aud`).

5. **Reject audience-less or wrong-audience machine tokens.**
   - Microservice APIs MUST reject JWT-SVID tokens if `aud` claim is missing.
   - Microservice APIs MUST reject JWT-SVID tokens if expected `aud` value is absent.

6. **For machine-to-managed-service access, use SPIFFE identities.**
   - MUST use **SPIFFE JWT-SVID** (token) or **SPIFFE x.509-SVID** (certificate) when accessing managed services.

7. **Prefer OIDC for authentication with IdP.**
   - OIDC is the preferred protocol.
   - Preferred flows: **Hybrid Flow Authorization Code** and **Authorization Code with PKCE**.
   - Use OIDC for identity federation with external parties when possible.

8. **Use SAMLv2 only as a confirmed fallback.**
   - Use SAMLv2 only when OIDC is confirmed not possible.
   - MUST follow **Kantara SAML V2.0 Deployment Profile for Federation Interoperability**.
   - Do not model authorization decisions around scopes in SAMLv2; use claims/attributes.

9. **Use mTLS where required for platform-scale machine authentication.**
   - mTLS authentication trust MUST be based on trusted CA chain, certificate status checks, and certificate attributes.
   - mTLS is required for large-scale machine-to-machine authentication within Termit platform.

10. **Follow protocol selection defaults.**
    - On-behalf microservice API access -> OAuth 2.0 access tokens.
    - Service-as-itself microservice API access -> SPIFFE JWT-SVID (only when on-behalf is not applicable).
    - Platform service access -> workload identity + IAM policy (mTLS or SPIFFE/SPIRE OIDC discovery).
    - End-user authentication -> OIDC (mandatory default) or SAMLv2 fallback.

11. **Enforce transport and handling security requirements.**
    - All OAuth 2.0 and OIDC interactions MUST use TLS with approved parameters and certificates.
    - MUST NOT forward tokens to unauthorized systems.
    - MUST implement secure key distribution and lifecycle management.
    - MUST design for Zero Trust; perimeter defense alone is not sufficient.

## Examples

### Example 1: Calling a betting-history API from a frontend backend

- **Do:** Use OAuth 2.0 access token representing the signed-in end user; validate issuer, `sub`, scopes, custom claims, and `aud`.
- **Don't:** Use SPIFFE JWT-SVID if the call is made on behalf of a specific end user.

### Example 2: Service A calls Service B on a cron job

- **Do:** Use SPIFFE JWT-SVID for Service A identity; Service B enforces token validity, issuer, subject, and `aud`.
- **Don't:** Accept JWT-SVID tokens without `aud` or with mismatched `aud`.

### Example 3: Accessing managed event streaming

- **Do:** Authenticate workload with SPIFFE JWT-SVID or SPIFFE x.509-SVID and enforce IAM policy.
- **Don't:** Reuse end-user OAuth tokens for machine-managed-service access patterns.

### Example 4: New federation integration with an external IdP

- **Do:** Implement OIDC first (Authorization Code + PKCE or Hybrid Flow).
- **Don't:** Start with SAMLv2 unless OIDC feasibility has been evaluated and ruled out.

### Example 5: Token transport and trust

- **Do:** Use approved TLS configuration and certificate validation for OAuth/OIDC exchanges.
- **Don't:** Send tokens to logging systems, third-party endpoints, or services not authorized to process them.

## References

- [ARC0049 - AuthZ & AuthN Protocols](https://svenskaspel.atlassian.net/wiki/spaces/SSS/pages/262847454/Published)
