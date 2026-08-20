---
name: arc0010-client-integration
description: Rules for treating all SpelTech clients as external security principals and enforcing centralized IAM-based authentication, authorization, and token handling.
---

## When to Apply

Apply this skill whenever you design, implement, review, or troubleshoot any integration where a system consumes or provides user access to SpelTech resources, including:

- Customer-facing web and mobile clients
- POS terminals and partner gaming systems
- Internal backoffice tools and operational services
- SSO integrations that consume SpelTech identity
- Service-to-service API integrations without end-user interaction

If a system touches SpelTech resources or identity in any way, treat it as a **Client** and apply these rules.

## Rules

1. **Classify correctly:** Treat any system that consumes or provides user access to SpelTech resources as a **Client**.
2. **Assume external trust level:** Treat **all** clients as external and untrusted by default, including internally developed systems.
3. **Enforce security principal model:** Model each client as a security principal that must be both **Authenticated (AuthN)** and **Authorized (AuthZ)**.
4. **Use central IAM only:** Establish AuthN and AuthZ through central SpelTech IAM infrastructure; do not implement ad-hoc trust mechanisms.
5. **Apply Zero Trust consistently:** Enforce least privilege and always verify for every client and request path.
6. **Choose the correct interaction purpose:** Explicitly classify the client flow as one of:
   1. **Service Provider (SP):** accesses SpelTech resources on behalf of an end user.
   2. **Relying Party (RP):** consumes end-user identity/metadata via SSO.
   3. **Service-to-service:** accesses resources on its own behalf, without end-user interaction.
7. **Evaluate permissions with both policy sources:** Authorize access using **local resource ACLs** and **token claims** (scope, audience, user attributes).
8. **Protect tokens as sensitive credentials:** Store and handle access/identity tokens securely (for example, server-side state mapped to user session), and never expose them unnecessarily.
9. **Send access token on API access:** Require clients to provide access tokens when calling SpelTech resource APIs.
10. **Validate on every request:** Require SpelTech resources to validate tokens and evaluate permissions for each unique request; never rely on one-time validation.
11. **Do not infer authorization from network position:** Internal network location, ownership, or deployment environment must not grant implicit access.
12. **Keep privileges minimal and purpose-bound:** Request and grant only the scopes/audiences needed for the specific client purpose and operation.

## Examples

### Client classification

- **Do:** Classify an internal CMS used by employees as a Client and require full IAM AuthN/AuthZ.
- **Don't:** Bypass IAM because the CMS is developed in-house.

### Interaction purpose

- **Do:** Model a mobile app calling game APIs for signed-in users as **SP**.
- **Don't:** Model the same flow as service-to-service when actions are user-driven.

- **Do:** Model a learning platform that only uses SpelTech login identity as **RP**.
- **Don't:** Treat RP as authorized for resource API access unless proper API tokens/claims are present.

- **Do:** Model a nightly batch sync job as **service-to-service** with narrowly scoped machine credentials.
- **Don't:** Reuse end-user tokens for unattended backend jobs.

### Authorization decisions

- **Do:** Check both local ACL and token claims (`scope`, `aud`, user attributes) for each API call.
- **Don't:** Authorize based only on a valid signature while ignoring audience/scope.

### Token handling

- **Do:** Keep tokens in secure server-side session state and rotate/expire according to IAM policy.
- **Don't:** Store long-lived tokens in insecure client-side storage or logs.

- **Do:** Validate token and permission on every request.
- **Don't:** Cache an initial authorization decision and skip re-validation later.

### Typical Service Provider clients

- Customer web sites (for example, Spelbutiken Tur)
- Customer rich clients (mobile apps)
- Point of Sale terminals
- Internal backoffices (Speladmin, Slussen, CMS)
- Gaming systems from external partners
- Test data management tools

### Typical Relying Party clients

- Stand-alone services using SpelTech credentials for sign-on (for example, Retail LMS)
- Infrastructure and DevOps services

## References

- [ARC0010 - Client Integration](https://svenskaspel.atlassian.net/wiki/spaces/SSS/pages/262847454/Published)
