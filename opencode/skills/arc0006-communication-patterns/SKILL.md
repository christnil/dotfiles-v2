---
name: arc0006-communication-patterns
description: Rules for selecting and implementing command, event, and query communication patterns in SpelTech microservices.
---

## When to Apply

Apply this skill when designing, implementing, or reviewing service-to-service communication in the Svenska Spel SpelTech ecosystem, especially when choosing between asynchronous messaging and synchronous data requests.

Use it for:
- new integrations between microservices
- refactoring communication flows
- reviewing message contracts and processing guarantees
- deciding whether a use case should be command-, event-, or query-driven

## Rules

1. Classify every inter-service message as exactly one construct: **Command**, **Event**, or **Query**.
2. Use a **Command** when the sender requests execution of an operation that may succeed, fail, or be rejected.
3. Design every **Command** payload as a complete instruction set required to perform the operation.
4. Ensure every **Command** is processed **exactly once** from a business perspective by prioritizing idempotent command handlers.
5. Provide a dedicated queue per command receiver and allow competing consumers for horizontal scale where appropriate.
6. Prefer **Commands** when you need one or more of: ordered processing, end-to-end at-least-once delivery, or an explicit result back to the sender.
7. Use an **Event** only to represent something that has already happened.
8. Treat **Events** as immutable facts; never alter the meaning or state of an event after publication.
9. Do not require a response to an **Event**; producers must not assume any subscriber action will occur.
10. Design event-driven flows so business correctness does not depend on a subscriber always existing.
11. Publish events whenever a microservice performs relevant state changes that other services may need.
12. Use **Events** to broadcast changes to multiple consumers with loose coupling.
13. Use a **Query** when the caller needs data not locally available and a direct response is required.
14. Treat cross-microservice **Queries** as a coupling risk; challenge them by default.
15. Prefer building local read models from relevant event streams over repeated cross-service queries.
16. Inside a single microservice boundary, choose patterns more freely; between microservices, optimize for decoupling and autonomy.

## Examples

### Command

- **Do:** Send `PlaceBetCommand` with all required betting details, process idempotently, and return accepted/rejected outcome.
- **Don't:** Send a partial command that requires the receiver to fetch missing data from multiple services before it can act.

### Event

- **Do:** Publish `BetSettledEvent` after settlement is completed; allow many subscribers (wallet, analytics, notifications).
- **Don't:** Publish an event expecting exactly one consumer to handle a critical side effect before the flow can continue.

### Query

- **Do:** Let a web application query account balance from an account service when immediate data is required.
- **Don't:** Build microservice-to-microservice orchestration that repeatedly queries other services for state that could be derived from subscribed events.

## References

- [ARC0006 - Microservice Communication Patterns](https://svenskaspel.atlassian.net/wiki/spaces/SSS/pages/262847454/Published)
