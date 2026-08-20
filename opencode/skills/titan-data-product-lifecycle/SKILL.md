---
name: titan-data-product-lifecycle
description: Rules for versioning, deprecating, and exposing Titan data products to downstream analytics at Svenska Spel — coordinated topic, JulieOps, schema, CMDB, and Titan Lake lifecycle management.
---

## When to Apply

Apply this skill whenever you:

- Introduce a breaking or otherwise significant new version of a Titan data product.
- Plan consumer migration, deprecation, or a cold start (`kallstart`) for a Titan data product.
- Create the CMDB port for a new data-product version.
- Expose a streaming Titan data product through Titan Lake and BigQuery BigLake external tables.
- Review producer or consumer responsibilities during a data-product version transition.

Use `titan-platform-conventions` for topic naming and JulieOps mechanics, `titan-avro-schema-contract` for Avro authoring and compatibility rules, `titan-gcp-migration` for cloud migration, and `arc0032-data-mesh-data-products` for conceptual data-product design rules.

## Rules

1. **Create a new version for significant changes.** A new version is typically required for breaking schema-contract changes, including `FULL_TRANSITIVE` compatibility violations; data corruption or significant structural changes; or an increase or decrease in partition count. Historically, a cold start deleted the topic and schema before data was re-produced. It MAY work in test or where there are no significant consumers, but versioning SHOULD be used where dependent production consumers make a cold start complex.

2. **Change all four versioned artifacts together.** A version bump MUST change the topic, the JulieOps declaration, the schema namespace, and the CMDB data-product port consistently. A partial version bump is a failure: do not create a new topic without its schema namespace and port, or update a schema or port while continuing to use the old topic.

3. **Append the topic version for every iteration.** The topic MUST use the optional version element permitted by the Titan topic naming policy. For example, `vegas-customer_session_end-test3` becomes `vegas-customer_session_end-v2-test3`. Follow `titan-platform-conventions` for the complete topic name and provisioning workflow.

4. **Add the versioned topic to the existing JulieOps project.** JulieOps MUST declare the new topic as an additional topic in the topics list of the same project as the original version. This preserves the existing producer and consumer permissions and applies them to the new topic.

5. **Use a letters-only versioned schema namespace.** The new schema namespace MUST change to prevent future collisions. Namespace segments SHOULD use only `a`–`z`: `avro-gen` has problems with digits and other libraries may have similar limits. Therefore, use a spelled-out namespace version such as `_vtwo`, not `_v2`; use a corresponding letters-only record name such as `CustomerAccountStatusVtwo`. Follow `titan-avro-schema-contract` for all other Avro requirements.

6. **Create a distinct CMDB port for every version.** Each version MUST have a new data-product PORT, identified distinctly by `Name` and `TechnicalName`. The new port MUST be connected to the existing data product: it is a new version of the product, not a new product.

7. **Notify consumers proactively and completely.** The producer MUST inform every relevant consumer when a new version is available. The communication MUST explain the purpose of the new version, the improvements it introduces, and the planned deprecation timeline for the previous version.

8. **Allow migration time and require acknowledgement.** Producers SHOULD allow consumers approximately three months to migrate before deprecating the old version, balancing transition safety with the cost of maintaining multiple versions. Consumers MUST acknowledge the change, assess its impact on their integration or use case, and confirm their understanding of the deprecation timeline.

9. **Use documented lifecycle operations only.** Titan also provides lifecycle operations for schema field tags and terms, schema deletion, schema-compatibility updates, topic deletion, consumer-group offset reset, retention and sizing, heartbeats, data-product lineage, and v0 topics. Each is governed by its own Confluence page; do not infer its procedure from this skill. Optional fields MUST NOT be removed as of 2025-06-02. Topic deletion in test has been allowed since 2024-03-01, while JulieOps itself cannot delete topics and can only delete ACLs. Heartbeats, available since 2025-06-16, use optional Kafka record headers `heartbeatTombstone` and `heartbeatMetadata`.

10. **Validate personal-data classification before Titan Lake exposure.** Before adding a data product to Titan Lake, producers MUST verify its PI (personuppgift) classification. Titan Cloud Schema Service accepts only valid `personuppgiftsklassning` tags; if tags are invalid, the BigQuery external table WILL NOT be created.

11. **Plan Titan Lake onboarding and access separately.** Titan Lake exposes streaming Titan data products as BigQuery BigLake external tables. Adding data products is performed once a week, semi-automatically. Service-account access is granted manually on demand. Under normal circumstances, all data products are accessible in TEST; an access request is necessary only for PRODUCTION workloads. Production access MUST be requested through the access-inquiry form in Jira project PFAN.

12. **Protect personal data in analytics and downstream use.** Personal data is masked by default for all BigQuery users through column data masking. Access to unmasked personal data is granted through GCP Taxonomy / BQ Policy Tags. Consumers MUST protect personal data downstream under the Personal Data Security Obligations in GCP Förhållningsregler.

13. **Use the documented Titan Lake cold-start operation when applicable.** `Kallstart` is also a documented lifecycle operation for Titan Lake data products. Use its dedicated Confluence guidance rather than treating it as an undocumented shortcut.

## Examples

### 1) Create v2 of a data product end to end

- **Do:** Create all four coordinated artifacts for `CustomerSessionEnd` v2: a versioned topic, an additional topic in the same JulieOps project, a letters-only schema namespace and record name, and a new CMDB port connected to the existing data product.

```yaml
projects:
  - name: "customer_session_end"
    topics:
      - name: "customer_session_end"
        config:
          num.partitions: "1"
          replication.factor: "3"
          cleanup.policy: "compact"
      - name: "customer_session_end-v2"
        config:
          num.partitions: "1"
          replication.factor: "12"
          cleanup.policy: "compact"
```

```json
{
  "type": "record",
  "name": "CustomerAccountStatusVtwo",
  "namespace": "se.svenskaspel.sport_casino_pam.customeraccountstatus_vtwo"
}
```

```yaml
cmdbPort:
  Name: "CustomerSessionEnd (v2)"
  TechnicalName: "vegas-customer_session_end-v2"
  connectedDataProduct: "CustomerSessionEnd"
```

This produces the versioned topic `vegas-customer_session_end-v2-test3` when the configured instance is `test3`.

- **Don't:** Add only `customer_session_end-v2` to JulieOps, retain the original schema namespace, or register the new port as a separate data product.

```yaml
projects:
  - name: "customer_session_end_v2"
    topics:
      - name: "customer_session_end-v2"
```

### 2) Namespace version spelling

- **Do:** Spell the schema version with letters in both namespace and record name.

```json
{
  "name": "CustomerAccountStatusVtwo",
  "namespace": "se.svenskaspel.sport_casino_pam.customeraccountstatus_vtwo"
}
```

- **Don't:** Put a digit in the versioned namespace, even though the topic itself uses `v2`.

```json
{
  "name": "CustomerAccountStatusV2",
  "namespace": "se.svenskaspel.sport_casino_pam.customeraccountstatus_v2"
}
```

### 3) Consumer transition communication

- **Do:** Notify each relevant consumer that v2 is available, explain why it exists and what improves, state the old-version deprecation timeline, and request acknowledgement and impact assessment.

```text
CustomerSessionEnd v2 is available. It introduces [improvements].
The previous version is planned for deprecation in approximately three months.
Please acknowledge this change, assess the impact on your use case, and confirm the timeline.
```

- **Don't:** Publish a new version without informing consumers or state only that the old topic will be removed.

### 4) Titan Lake readiness and production access

- **Do:** Verify valid `personuppgiftsklassning` tags before the weekly semi-automated Titan Lake onboarding. For a production workload, submit the PFAN access-inquiry form and protect any downstream personal data; expect BigQuery personal-data columns to be masked by default.

```text
PI classification verified: all personuppgiftsklassning tags are valid.
Production BigQuery access requested through PFAN access inquiry.
```

- **Don't:** Expect an external table to be created with invalid classification tags, or assume TEST access grants production access or unmasked personal data.

## References

- `titan-platform-conventions` — topic naming and JulieOps provisioning.
- `titan-avro-schema-contract` — Avro schema authoring, compatibility, and classification tags.
- `titan-gcp-migration` — GCP migration and MirrorMaker.
- Titan Confluence — data-product versioning, deprecation, Titan Lake, and lifecycle-operation pages.
