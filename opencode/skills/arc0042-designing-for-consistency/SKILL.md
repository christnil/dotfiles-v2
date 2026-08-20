---
name: arc0042-designing-for-consistency
description: Rules for building consistent command and event flows with idempotency, cancellation, done-or-gone semantics, and outbox-based event publishing in Svenska Spel SpelTech.
---

## When to Apply

Apply this skill whenever you design, implement, review, or refactor:

- Command-handling APIs (`POST /<command_name>`, cancel, status, done-or-gone)
- Event producers or consumers in distributed services
- Kafka-based integrations where correctness depends on ordering and deduplication
- Reliability mechanisms for retries, broker downtime, and process restarts
- Any workflow that requires exactly-once *business effect* despite at-least-once delivery

If a feature crosses service boundaries or can be retried by clients/infrastructure, this skill is mandatory.

## Rules

1. **Every command MUST carry a unique `RequestID`.**
   - Require `X-Request-ID` on all command-related `POST` endpoints.
   - Reject or fail fast on missing/invalid IDs according to service standards.

2. **Command handlers MUST be idempotent within a defined time window.**
   - Persist enough metadata/result state to detect duplicates.
   - Duplicate requests must not create additional business effects.

3. **Implement the idempotency check order exactly in all handlers:**
   1) Check tombstone for `RequestID` and abort if present.
   2) Check existing command result and return it if present.
   3) Otherwise process the command and persist results transactionally.

4. **`POST /<command_name>` contract MUST be followed exactly.**
   - Header: `X-Request-ID: <RequestID>`
   - Body: command payload
   - If already processed: return `200 OK`.
   - If tombstoned: return `409 Conflict`.
   - If new: process + persist transactionally, return `201 Created`.

5. **`POST /<command_name>/cancel` MUST always create/persist tombstone and return `200 OK`.**
   - Header: `X-Request-ID: <RequestID>`
   - If command was already processed, execute compensating logic to undo effect where domain rules allow.

6. **`GET /<command_name>/status` MUST expose command state by `RequestID`.**
   - Query: `RequestID`
   - Return `200 OK` when processed.
   - Return `410 Gone` when tombstoned.
   - Return `404 Not Found` when unknown.

7. **`POST /<command_name>/done-or-gone` SHOULD be implemented and follow the contract.**
   - Header: `X-Request-ID: <RequestID>`
   - If tombstone exists: return `410 Gone`.
   - If command exists: return `200 OK`.
   - If not found: create tombstone and return `410 Gone`.

8. **Event producers MUST support idempotency and unique event identification.**
   - Emit an application-defined deduplication key (for example `eventID`).
   - Define and enforce deduplication window/retention.

9. **Delivery assumptions MUST be explicit: producers guarantee at-least-once; consumers assume at-least-once.**
   - Never rely on infrastructure for exactly-once business semantics.
   - Consumers must safely handle duplicates and replays.

10. **Use the outbox pattern for reliable publish-after-commit (recommended default).**
    - In one ACID transaction: update domain state + insert outbox event.
    - Separate publisher thread/process reads unpublished outbox rows, publishes, and marks published.
    - Design for broker downtime and process restarts without losing events.

11. **Do not use Kafka offsets or Kafka transactions as the primary consistency model.**
    - Offsets are internal mutable markers, not business IDs.
    - Kafka transactions are limited in scope (for example, single-cluster boundaries).
    - Build correctness on application-level IDs and idempotent handlers.

12. **Kafka ordering rules MUST be respected.**
    - Assume ordering only within a partition.
    - Partition related events by stable entity key (for example `betID`, `roundID`).
    - Do not change partition counts after deployment when ordering guarantees are required.
    - Account for consumer rebalancing behavior in design and operations.

## Examples

### 1) Command submission idempotency

**Do**
- Receive `POST /place-bet` with `X-Request-ID: abc-123`.
- Tombstone missing, prior result missing -> process bet, persist state/result atomically, return `201 Created`.
- Retry with same `RequestID` -> return stored result with `200 OK`, no second bet created.

**Don't**
- Process command before checking tombstone/result.
- Treat retries as new commands.

### 2) Cancellation and tombstones

**Do**
- `POST /place-bet/cancel` with `X-Request-ID: abc-123` always persists tombstone and returns `200 OK`.
- If command was already applied, run compensating action (for example reverse reservation) per domain rules.

**Don't**
- Return `404` for unknown request on cancel.
- Skip tombstone creation because command was unseen.

### 3) Done-or-gone safety check

**Do**
- `POST /place-bet/done-or-gone` for unknown `RequestID` creates tombstone and returns `410 Gone`.

**Don't**
- Return `404` for done-or-gone unknown state.

### 4) Outbox publishing

**Do**
- In one transaction: write `bet_placed` domain update + outbox row `{eventID, betID, payload}`.
- Async publisher retries until broker accepts event, then marks outbox row as published.

**Don't**
- Publish to broker first and write DB later.
- Assume a successful DB commit implies successful broker publish.

### 5) Kafka partitioning and ordering

**Do**
- Use `betID` as partition key so all events for one bet remain ordered within one partition.

**Don't**
- Use random partition keys for related events.
- Increase partition count without assessing ordering impact.

## References

- [ARC0042 - Designing for Consistency](https://svenskaspel.atlassian.net/wiki/spaces/SSS/pages/262847454/Published)
