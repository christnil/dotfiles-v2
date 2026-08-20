---
name: arc0005-microservices
description: Actionable microservice architecture rules for building, reviewing, and designing services in the Svenska Spel SpelTech ecosystem — bounded contexts, CQRS, reader/writer/store/collector pattern, and team responsibilities.
---

## When to Apply

Apply this skill whenever you are:
- Designing a new service or splitting an existing system into services
- Reviewing service boundaries, ownership, APIs, events, or persistence responsibilities
- Implementing integrations between services
- Designing runtime components such as Reader/Writer/Store/Collector
- Adapting external or sourced software to SpelTech architecture

Use it for both greenfield and legacy modernization work where service boundaries and responsibilities matter.

## Rules

1. **Design around business capabilities, not technical layers.**
   Define each microservice as a bounded context that solves a distinct business need. Do not split by horizontal concerns (for example, "UI service", "DB service", "auth utility service") unless that concern itself is a business capability.

2. **Keep each microservice cohesive and purpose-driven.**
   A microservice MUST have a single, well-defined purpose. If a service has unrelated responsibilities, split it.

3. **Enforce loose coupling across microservices.**
   A change in one service MUST NOT require coordinated code changes in other services except for explicit, versioned interface evolution.

4. **Encapsulate internals; expose only contracts.**
   Inter-service communication MUST use well-defined interfaces (APIs/events). Internal implementation and data structures MUST remain hidden.

5. **Treat the gateway as the trust boundary.**
   Ingress/Egress gateways MUST establish trust and protect the service with authorization, rate limiting, and circuit breaking where relevant.

6. **Apply trust model correctly.**
   Components inside one microservice may implicitly trust each other. Components across microservices MUST NOT implicitly trust each other.

7. **Own your data persistence.**
   Each microservice MUST persist all data it needs. Do not rely on another microservice's private data store.

8. **Publish relevant state changes as events.**
   When state changes are meaningful to other domains, emit events so downstream consumers can react asynchronously.

9. **Allow technology autonomy between services.**
   Do not force all microservices to use the same language, framework, libraries, or stack. Choose technology per service needs and constraints.

10. **Separate Reader and Writer responsibilities at runtime.**
    Reader components MUST expose non-mutating (Query) APIs only. Writer components MUST expose mutating (Command) APIs only.

11. **Use dedicated Collector and Store roles for event flow when applicable.**
    Collector components produce events for downstream services. Store components consume upstream events.

12. **Share code if useful, but keep runtime roles separate.**
    Reader/Writer/Store/Collector may share business logic libraries, but MUST run as separate runtime components.

13. **Optimize scale behavior with CQRS-style separation when beneficial.**
    Prefer Reader/Writer separation for stateless services that need independent scaling and clear command/query isolation.

14. **Implement business components with security and observability by default.**
    Business components MUST perform granular access permission checks and emit observability signals (logs/metrics/traces/events) needed for operations.

15. **Respect team ownership boundaries.**
    One team MUST own and maintain each microservice. A team may own multiple microservices, but shared ownership of one service should be avoided.

16. **Ship required service and product documentation.**
    Each microservice MUST have documented SLOs. If the service exposes APIs, provide API product documentation. If it publishes or manages data products, provide data product documentation.

17. **Use Encapsulated Sourced System pattern for external software.**
    When integrating sourced/external systems, wrap them to conform to SpelTech architecture and expose/consume API and Data Products via explicit contracts.

## Examples

### Service boundary
- **Do:** Create a `BetPlacement` microservice that owns bet validation, bet acceptance, and bet state persistence.
- **Don't:** Split into `ValidationService`, `PersistenceService`, and `NotificationService` purely by technical layer if they belong to the same bounded context.

### Data ownership
- **Do:** Keep customer risk data needed by `RiskAssessment` inside that service's own storage and expose required views through APIs/events.
- **Don't:** Read `RiskAssessment` tables directly from another microservice.

### Reader/Writer runtime separation
- **Do:** Run `OddsReader` (GET/query only, cache-enabled, horizontally scalable) and `OddsWriter` (POST/PUT/PATCH commands only) as separate deployables.
- **Don't:** Deploy one process handling both heavy read traffic and mutating writes when independent scaling or race control is needed.

### Eventing
- **Do:** Publish `BetAccepted` and `BetSettled` events after durable state transitions that downstream services depend on.
- **Don't:** Require downstream services to poll internal databases for state changes.

### Trust boundary
- **Do:** Enforce authN/authZ, rate limiting, and circuit breaking at ingress/egress gateways.
- **Don't:** Assume calls from another microservice are trusted without explicit verification.

### External/sourced systems
- **Do:** Wrap a third-party betting engine with an encapsulating service exposing SpelTech-aligned API Products and Data Products.
- **Don't:** Let internal consumers couple directly to vendor-specific endpoints and payloads.

## References

- [ARC0005 - Microservices](https://svenskaspel.atlassian.net/wiki/spaces/SSS/pages/262847454/Published)
