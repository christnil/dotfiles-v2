---
name: arc0043-designing-for-recoverability
description: Recoverability rules for SpelTech services — PITR, idempotent event consumption (7 days), event republishing, and recovery sequencing.
---

## When to Apply

Apply this skill when you design, implement, or review any SpelTech service that:

- Stores business state
- Consumes or publishes events
- Uses databases or object storage
- Depends on event infrastructure for cross-service communication
- Needs operational recovery plans for failures and disaster scenarios

Use it in both new development and changes to existing services, especially when introducing persistence, outbox/event flows, replay/reprocessing, or data platform choices.

## Rules

1. **Design for full state restoration after crashes or primary storage failure.**
   - Every service MUST be recoverable to a correct state using durable storage and restoration procedures.

2. **Keep services stateless at the application layer.**
   - Persist all business state in durable storage.
   - Do not rely on in-memory state beyond a single transaction/request scope.

3. **Use managed storage with recovery guarantees, preferably PITR-capable.**
   - Prefer CloudSQL/Postgres, AlloyDB/Postgres, MongoDB Atlas, and Cloud Storage (with versioning).
   - Configure PITR/versioning correctly; defaults are not enough.

4. **Treat non-PITR storage as a special-risk design.**
   - If using wide-column stores (e.g., ScyllaDB, BigTable), explicitly design and document compensating recovery mechanisms and RPO/RTO impact.

5. **Implement idempotent event consumption for at least 7 days.**
   - Consumers MUST safely handle duplicate delivery and replays during normal operations and recovery.

6. **Keep deduplication evidence long enough to support safe replay.**
   - Store event IDs (or equivalent dedupe keys) for a retention period that supports replay windows (up to 31 days recommended when needed).
   - Use relational constraints/indexes plus collision-aware error handling where applicable.

7. **Never forward stale external events older than 7 days.**
   - When reprocessing or replaying, apply age checks before forwarding events across external boundaries.

8. **Support republishing already-published event history for at least 7 days.**
   - Services MUST provide an operational mode/procedure to republish historical events for a requested time span within this window.

9. **Use the Outbox Pattern for published events.**
   - Outbox (per ARC0042) MUST be the source for republishing and delivery guarantees inside retention limits.

10. **Do not treat event infrastructure as long-term storage.**
    - Assume event infra retention is limited (7-day practical recovery window).
    - Service correctness MUST NOT depend on event history older than this window.

11. **Follow the standard recovery sequence when event infrastructure is lost.**
    - Stop HTTP/messaging ingress to prevent new commands.
    - Restore event infrastructure if possible.
    - Determine lost-event time span.
    - Trigger service republish for the required span.
    - Rely on idempotent consumers to absorb duplicates.
    - Reopen traffic only after recovery verification.

12. **Prefer standard, proven cloud capabilities over custom durability mechanisms.**
    - Prioritize long-term consistency and platform standardization over short-term convenience.
    - Trust cloud-provider durability/replication guarantees unless explicit requirements dictate otherwise.

13. **Do not add cross-region or cross-cloud replication solely for baseline durability.**
    - Google Cloud managed storage already provides very high durability and multi-zone synchronous replication in-region.
    - Add multi-region only when driven by explicit business continuity, latency, legal, or sovereignty requirements.

14. **Plan for unlikely but high-impact scenarios.**
    - Define and test recovery runbooks, trigger points, and observability signals for restore/replay workflows.

## Examples

### 1) State handling

- **Do:** Store aggregate state in Postgres with PITR enabled; recover by restoring DB to target timestamp and restarting stateless services.
- **Don't:** Cache business-critical state in process memory and require manual reconstruction after restart.

### 2) Idempotent consumption

- **Do:** Persist `event_id` with a unique constraint; if insert conflicts, treat as already processed and continue safely.
- **Don't:** Assume "at-most-once" delivery and execute side effects repeatedly on duplicate events.

### 3) External event forwarding

- **Do:** During replay, forward only events newer than 7 days and log skipped stale events.
- **Don't:** Blindly forward all historical external events, including very old ones.

### 4) Event republishing

- **Do:** Republish from outbox records for `T-72h..now` after broker restoration.
- **Don't:** Depend on broker/event-bus history older than retention as the only replay source.

### 5) Data platform choice

- **Do:** Pick PITR-capable managed storage by default for microservice state.
- **Don't:** Select non-PITR databases without a documented recovery strategy and accepted risk.

## References

- [ARC0043 - Designing for Recoverability](https://svenskaspel.atlassian.net/wiki/spaces/SSS/pages/262847454/Published)
- [ARC0042 - Designing for Consistency (Outbox Pattern)](https://svenskaspel.atlassian.net/wiki/spaces/SSS/pages/262847454/Published)
