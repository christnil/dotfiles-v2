---
name: arc0041-microservice-best-practices
description: Actionable engineering rules for building resilient, idempotent, and operationally safe microservices in Svenska Spel SpelTech — idempotency, requestID, tombstones, done-or-gone, stateless design, journaling, and infrastructure separation.
---

## When to Apply

Apply this skill when you are designing, implementing, reviewing, or troubleshooting a microservice in Svenska Spel SpelTech, especially when work involves:

- Command handling (e.g., bet placement, deposits, account actions)
- Event production/consumption and delivery guarantees
- Idempotency and duplicate handling
- Stateful vs stateless service design decisions
- Recovery, backup, journaling, RPO/RTO, and PITR considerations
- Infrastructure setup and separation requirements for database, journal, and event service

## Rules

1. **Design operations to be idempotent by default.**
   Every command/event handler MUST produce the same business result whether executed once or multiple times.

2. **Use globally unique IDs for deduplication.**
   Every command MUST carry a `RequestID` from the client, and every event MUST carry an `EventID` from the producer (typically UUID).

3. **Track processed IDs in a rolling window.**
   Services MUST persist and check recent `RequestID`/`EventID` values over a bounded time window and ignore duplicates safely.

4. **Only skip idempotency where mutation risk does not exist.**
   You MAY omit deduplication only when an operation creates or fully replaces state without modifying existing state.

5. **Assume at-least-once delivery unless proven otherwise end-to-end.**
   Consumers MUST be implemented for duplicate tolerance. Never rely on infrastructure alone to prevent redelivery.

6. **Treat exactly-once as an end-to-end property, not a broker checkbox.**
   If exactly-once is required, implementation MUST verify producer, transport, consumer, storage, and retries together.

7. **Guarantee ordering when business semantics depend on order.**
   For order-dependent events, you MUST enforce in-order processing through both infrastructure configuration and application logic.

8. **Prefer stateless service instances.**
   Instances MUST NOT keep request-to-request in-memory state. Persist durable state in a database and transient shared state in a shared cache.

9. **Allow stateful services only as explicit exceptions.**
   Stateful design MUST include a documented recovery strategy that restores a consistent state quickly enough to satisfy service RTO.

10. **Handle critical commands with explicit acknowledgement checks.**
    For critical state-building commands (e.g., bet placements, deposits), the sender MUST verify acknowledgement and final processing outcome.

11. **Compensate when acknowledgement is missing.**
    If a critical command lacks acknowledgement, the system MUST trigger rollback/compensation via cancellation flow or tombstone signaling.

12. **Use tombstones to mark cancellation decisively.**
    A `Tombstone` MUST be persisted as a cancellation marker for a `RequestID` and respected by all relevant processing paths.

13. **Implement done-or-gone checks for ambiguous outcomes.**
    For uncertain command state, services MUST support a `done-or-gone` query (with side effects on `RequestID`) to resolve status deterministically.

14. **Use asynchronous best-effort only where business impact allows.**
    Non-critical commands MAY be fire-and-forget; critical commands MUST NOT be treated as best-effort.

15. **Journal commands and consumed events when RPO must be zero.**
    If zero data-loss tolerance is required, maintain a durable journal of inbound commands and consumed events.

16. **Record complete journal entries.**
    Command journals MUST include full payload, timestamp, ID, source, and schema version. Event journals MUST include content and processing outcome.

17. **Separate journal from primary database in every dimension.**
    Journal storage MUST be logically, operationally, and physically separate from the primary database.

18. **Use PITR capability to simplify recovery architecture when appropriate.**
    A PITR-capable database MAY replace dedicated journaling in most scenarios, provided it satisfies recovery requirements.

19. **Meet minimum database durability and backup guarantees.**
    Databases MUST be durable and consistent, with backups at least every 24 hours and a guaranteed recent backup within 72 hours.

20. **Enforce journal durability and retention.**
    Journals MUST be durable, immutable, consistent, and retain at least 72 hours of history.

21. **Use an event service with required delivery and retention characteristics.**
    Event infrastructure MUST be durable, immutable, consistent, support at-least-once delivery, be Kafka-like in behavior, and retain events for at least 7 days.

22. **Do not assume durability of in-flight messaging.**
    Messaging services MUST be treated as unreliable for in-flight messages unless explicitly guaranteed by architecture.

23. **Enforce infrastructure blast-radius separation.**
    Database, journal, and event service MUST NOT share admin procedures, accounts, hardware, or managed infrastructure.

24. **Document and validate recovery targets explicitly.**
    For each service, implementation and operations MUST define and verify `RPO`, `RTO`, and applicable `PITR` strategy.

## Examples

### Idempotent command handling

**Do**

- Receive `PlaceBet(requestId=UUID)`.
- Check dedupe store for `requestId`.
- If not seen: process once, persist outcome, store `requestId`.
- If seen: return previously stored outcome without reapplying balance changes.

**Don't**

- Process `PlaceBet` directly on each retry and subtract balance multiple times.

### Event consumer under at-least-once delivery

**Do**

- For each incoming event, check `eventId` in processed-event store.
- If duplicate, acknowledge and skip side effects.
- If new, process and atomically record completion.

**Don't**

- Assume broker redelivery never happens and mutate state blindly.

### Critical command acknowledgement and compensation

**Do**

- Send deposit command with `requestId`.
- Wait for acknowledgement/result within timeout.
- On timeout, run done-or-gone check.
- If unresolved/failed, emit cancellation and persist tombstone for `requestId`.

**Don't**

- Treat deposit as fire-and-forget with no reconciliation path.

### Stateless service design

**Do**

- Keep instances ephemeral.
- Store durable state in DB, shared transient state in distributed cache.
- Allow replacement/scaling of instances with no lost session state.

**Don't**

- Keep authoritative business state only in process memory.

### Infrastructure separation

**Do**

- Use separate accounts, operational runbooks, and infrastructure boundaries for DB, journal, and event platform.

**Don't**

- Place DB and journal on the same managed cluster with shared admin credentials.

## References

- [ARC0041 - Microservice Best Practices](https://svenskaspel.atlassian.net/wiki/spaces/SSS/pages/262847454/Published)
