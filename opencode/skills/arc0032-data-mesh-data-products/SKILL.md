---
name: arc0032-data-mesh-data-products
description: Rules for designing, producing, and consuming tenant-separated, self-descriptive data products in Svenska Spel SpelTech — fact vs delta events, deduplication keys, and tenant separation.
---

## When to Apply

Apply this skill whenever you design, implement, review, or evolve:

- Event payloads exposed outside a microservice
- Streaming contracts between producer and consumer domains
- Data products for analytics, integration, or cross-domain consumption
- Schema changes, metadata definitions, and data classification for shared events
- Multi-tenant event production in SpelTech systems

If the event is only used for internal reactive behavior inside one microservice, use these rules selectively and prioritize internal simplicity.

For Titan implementation rules, use `titan-platform-conventions`, `titan-avro-schema-contract`, `titan-gcp-migration`, and `titan-data-product-lifecycle`.

## Rules

1. **Use Data Products for external event exposure.**
   Any event exposed outside the producing microservice MUST be modeled as a Data Product, not as a direct leak of internal domain or storage structures.

2. **Keep internal and consumable models separate.**
   Data Product schemas MUST abstract internal complexity and expose consumer-friendly fields and concepts.

3. **Design for broad reuse, not one-off questions.**
   A Data Product MUST represent stable business facts that can serve current and future consumers, rather than answering a single narrow query.

4. **Make every Data Product self-descriptive.**
   Codes, keys, enums, and identifiers MUST have clear descriptions in metadata. Consumers must be able to interpret payloads without hidden producer knowledge.

5. **Use explicit, unambiguous attributes.**
   Avoid arbitrary key/value buckets (for example `attributes`, `properties`, `metadata` as free-form maps) for business-critical data. Define named fields with clear semantics.

6. **Enforce tenant separation at runtime.**
   Data Products MUST be separated by tenant during production and publication. A single runtime data product stream MUST NOT mix business areas.

7. **Split multi-tenant outputs by business area.**
   In multi-tenant systems, produce separate Data Products per business area/tenant instead of a combined product.

8. **Prefer Fact Events for Data Products.**
   Data Products SHOULD use Fact Events (complete post-change entity state). Do not require consumers to reconstruct state from event history.

9. **Use Delta Events only for internal reactive logic.**
   Delta Events MAY be used inside a microservice for triggers/workflows, but SHOULD NOT be the primary contract for externally consumed Data Products.

10. **Define a deterministic deduplication key.**
    Every Data Product event MUST include a deduplication key that is stable, deterministic, and unique per logical event.

11. **Choose deduplication keys by strongest available identifier.**
    Use a natural unique identifier first (for example `eventId`, `transactionId`). If absent, derive from deterministic field combinations (for example `eventTimestamp + customerId + eventType`).

12. **Document deduplication strategy in metadata.**
    Deduplication key fields and generation logic MUST be documented as part of Data Product metadata.

13. **Use reserved business concept keys consistently.**
    When applicable, use these canonical keys and meanings:
    - `tenant` = `tenantId` (`1` for TUR/VEGAS, `2` for S&C)
    - `kund` = `customerId` (integer; customer in KM or OPS)
    - `partner` = `partnerId` (integer; partners other than agents)
    - `ombud` = `retailerId` (integer; agents in PDB)

14. **Treat schema as a contract.**
    Producer-owned schema is a producer/consumer contract. Producers MUST maintain compatibility expectations and coordinate with consumers before breaking changes.

15. **Annotate all attributes with personal data classification.**
    Every field MUST carry personal-data classification metadata to support legal and security handling.

16. **Provide complete general metadata.**
    Data Products MUST include platform-agnostic metadata for information classification and lifecycle status.

17. **Provide port/interface metadata.**
    Technical interface metadata MUST include sample payloads and consumer-oriented usage insights.

18. **Producer responsibilities are mandatory.**
    Producers MUST follow these guidelines and proactively reach out to impacted consumers before introducing breaking schema changes.

19. **Consumer responsibilities are mandatory.**
    Consumers MUST determine legal basis for data usage, apply required protective measures for PII, and persist data in their own bounded context.

20. **Do not use Data Products as an operational dependency.**
    Consumers MUST NOT rely on external Data Products as if they were synchronous operational stores. Ingest and own required data locally.

## Examples

### 1) External event modeling

- **Do:** Publish `CustomerRegisteredFact` with explicit fields (`customerId`, `tenantId`, `registrationTime`, `customerStatus`).
- **Don't:** Publish internal table row shape with opaque fields and internal flags (`tbl_customer.raw_blob`, `internal_state_code`).

### 2) Fact vs Delta for consumers

- **Do:** Emit full `OrderFact` after each change so consumers can process one event independently.
- **Don't:** Emit only `OrderDelta` (`statusChangedFrom`, `statusChangedTo`) as the external contract, forcing consumers to replay full history.

### 3) Tenant separation

- **Do:** Produce separate streams/topics per tenant/business area (for example one for TUR/VEGAS, one for S&C).
- **Don't:** Publish mixed-tenant records into one shared stream and ask consumers to separate later.

### 4) Deduplication keys

- **Do:** Use `transactionId` as dedup key when globally unique.
- **Do:** If no natural ID exists, define deterministic composite key such as `eventTimestamp + customerId + eventType`.
- **Don't:** Use random UUID generated at publish time when replaying the same logical event would produce a different key.

### 5) Self-descriptive payload design

- **Do:** Provide explicit field `customerType` with documented enum values and meanings.
- **Don't:** Send `attributes: { "k1": "7", "k2": "A" }` without governed semantics.

### 6) Consumer data handling

- **Do:** Persist consumed data into your own service data store and enforce PII protections.
- **Don't:** Query another domain's Data Product stream/store as your operational source of truth.

## References

- [ARC0032 - Data Mesh and Data Product Pattern](https://svenskaspel.atlassian.net/wiki/spaces/SSS/pages/262847454/Published)
