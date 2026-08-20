---
name: arc0003-core-design-principles
description: Actionable architectural rules for designing, implementing, and reviewing services in the Svenska Spel SpelTech ecosystem — covering decoupling, resilience, zero trust, microservice segmentation, and multitenancy.
---

## When to Apply

Apply this skill whenever you are writing, reviewing, or designing software in the Svenska Spel SpelTech ecosystem, especially when:

- Defining service boundaries, modules, or bounded contexts
- Designing microservice interactions and communication patterns
- Handling persistence ownership, state recovery, and failure behavior
- Making security and identity/authorization decisions
- Choosing tenant isolation strategies
- Proposing infrastructure or configuration changes

If a decision affects coupling, failure domains, trust boundaries, tenant isolation, or operational resilience, this skill MUST be applied.

## Rules

1. **Start from domain boundaries first.**
   - Determine whether the problem belongs to one bounded context or multiple.
   - Split into multiple modules/services only when domain boundaries are clear and valuable.

2. **Design for decoupling by default.**
   - Prefer independent services with clear responsibilities.
   - Avoid designs that create large activation sets or tightly coupled runtime dependencies.

3. **Keep microservice state private and owned.**
   - Each microservice MUST have sole responsibility for its own state and persistence.
   - Never share internal state/storage across microservice boundaries.

4. **Expose behavior only through explicit interfaces.**
   - Internal functions/state may ONLY be exposed through distinct Ingress/Egress interfaces.
   - All inter-service interaction MUST go through approved interfaces (API products, commands/events/queries, or other defined communication patterns).

5. **Use loose messaging contracts.**
   - Prefer Commands, Events, and Queries over implicit coupling.
   - Contracts must be explicit, versionable, and owned by the service boundary.

6. **Avoid cross-service orchestration.**
   - Do not implement central orchestration that coordinates internal workflows across multiple microservices.
   - Favor choreography and local autonomy per service.

7. **Design for resilience and recoverability.**
   - Services MUST explicitly control their own data lifecycle.
   - Services MUST be able to recover to a known good state.

8. **Apply strict failure behavior for stream processing.**
   - Stream processing services MUST fail fast on unhandled exceptions or faulty data.
   - Stop processing and alert rather than silently degrading correctness.

9. **Use conventional client API validation handling.**
   - For client-facing APIs, handle invalid input with standard validation and error responses.
   - Do not crash service flows for expected client validation errors.

10. **Minimize failure domains via activation set control.**
    - Treat activation set size as a first-class design metric.
    - Reduce dependencies required for critical service operation.

11. **Enforce Zero Trust security principles everywhere.**
    - Always apply least privilege (minimal scope, minimal lifetime).
    - Always verify identity and authorization before access.
    - Always assume breach and design to constrain blast radius.

12. **Secure all service-to-service communication.**
    - Service-to-service traffic MUST be encrypted.
    - All actors (system and end user) MUST be identified and authenticated via central SpelTech IAM.
    - Authorization decisions SHOULD be evaluated by the local service/resource.
    - Consuming applications MUST be treated as external and never implicitly trusted.

13. **Cover the full security lifecycle (NIST functions).**
    - Design and operations MUST address: Identify, Protect, Detect, Respond, Recover.

14. **Prefer multitenancy over duplicated functionality.**
    - Do not clone services/features per tenant when multitenant design is feasible.
    - Ensure logical tenant isolation even in physically shared deployments.

15. **Choose tenant isolation strategy intentionally.**
    - Use logical separation in shared instances when state can safely coexist.
    - Use per-tenant deployment when isolation, compliance, or state coupling requires it.

16. **Treat infrastructure/configuration as code with governance.**
    - Infrastructure and config changes MUST be approved, verified, versioned, traceable, and repeatable.
    - Apply the same governance principles across on-prem and cloud environments.

## Examples

### 1) Service boundaries and state ownership

- **Do:** Keep `WalletService` balance ledger in its own datastore; expose balance updates via events and query APIs.
- **Don't:** Let `BetService` write directly into `WalletService` tables.

### 2) Microservice interaction style

- **Do:** `OrderService` sends a `ReserveFunds` command and reacts to `FundsReserved`/`FundsRejected` events.
- **Don't:** Build a cross-service transaction coordinator that tightly controls internal steps in multiple services.

### 3) Activation sets and resilience

- **Do:** Design a service so core read operations depend only on local storage and one stable ingress API.
- **Don't:** Require five downstream services to be healthy before any request can succeed.

### 4) Fail-fast stream processing

- **Do:** On malformed stream payload, emit alert, stop consumer, and require remediation/replay.
- **Don't:** Ignore parse errors and continue processing potentially corrupted state.

### 5) Client API error handling

- **Do:** Return `400 Bad Request` with validation details for invalid input.
- **Don't:** Treat user input mistakes as fatal service crashes.

### 6) Zero Trust and IAM

- **Do:** Require mutual TLS (or equivalent encryption), authenticate caller via SpelTech IAM, and authorize locally per resource.
- **Don't:** Trust internal network location as sufficient proof of identity.

### 7) Multitenancy decisions

- **Do:** Implement tenant-aware data partitioning and access controls in one shared service when requirements allow.
- **Don't:** Duplicate identical service codebases per tenant by default.

### 8) Infrastructure as code

- **Do:** Submit Terraform/Kubernetes config changes through reviewed pull requests with auditable history.
- **Don't:** Apply manual production config edits that are not versioned or reproducible.

## References

- [ARC0003 - Core Design Principles](https://svenskaspel.atlassian.net/wiki/spaces/SSS/pages/262847454/Published)
- Svenska Spel SpelTech Architecture RFCs (source of truth)
