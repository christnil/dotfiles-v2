---
name: titan-gcp-migration
description: Rules for time-boxed migration of Titan Kafka producers and consumers from on-prem to GCP — MirrorMaker 2 consumer migration, at-least-once switchover, and the temporary on-prem Schema Registry.
---

## When to Apply

Apply this skill whenever you:

- Plan, implement, review, or roll back migration of a Titan producer or consumer between on-prem and Titan GCP.
- Move a consumer to Titan GCP while its producer remains on-prem and its records are mirrored through MirrorMaker 2 (MM2).
- Provision a new Titan Cloud data product during Phase 1.1 or move a producer during Phase 2.
- Configure Kafka or Schema Registry connectivity during the Titan GCP migration.

This is a time-boxed migration skill. Retire it after Phase 4, when no active workloads remain on-prem and Titan Cloud handles both data and schemas. Use `titan-platform-conventions` for topic naming, JulieOps, and baseline Titan client conventions; use `titan-avro-schema-contract` for Avro and schema-contract rules.

## Rules

1. **Treat the cloud mirror as the Phase 1 consumer path.** During Phase 1, consumers MAY move to Titan GCP and consume records mirrored from on-prem through MM2 while producers remain on-prem. Replication is on-prem → cloud only; data is NOT replicated cloud → on-prem. A new Phase 1.1 cloud-native data product is therefore NOT visible on-prem.

2. **Design consumer switchover for at-least-once delivery.** A migrating consumer MUST be idempotent and support at-least-once semantics within a 30–60 minute window. It MAY reprocess records already processed before switchover. Exactly-once processing across the independent clusters is not feasible, and MM2 offset translation is NOT exactly-once.

3. **Store consumer offsets in Kafka consumer groups.** A migrating consumer MUST use Kafka consumer groups for offset storage and MUST NOT rely on offsets stored in a database, file, or other third-party medium. Consumers that do not meet this requirement MUST expect downtime plus a manual investigation and configuration of the correct target-cluster starting offset.

4. **Do not use third-party resume offsets for producers.** A producer that uses offsets in a database, file, or other third-party medium to determine where to resume is problematic for migration and MUST be assessed before moving.

5. **Keep Schema Registry on-prem until Phase 3 completes.** Even when a client connects to Titan GCP brokers, it MUST use the on-prem Schema Registry until Phase 3 is complete: `kftitan01..07.vby.svenskaspel.se:8081` in prod and `tkftitan01..07.test.svenskaspel.se:8081` in test. A Phase 1 or Phase 2 configuration MUST combine the GCP Kafka bootstrap URL with these on-prem Schema Registry hosts.

6. **Meet the GCP client baseline before migrating.** Consumers and producers MUST meet all requirements to run on Termit, use `service-provisioner` to obtain a Workload Identity and GCP service account in Termit, use the Titan GCP Kafka bootstrap URL, and apply JulieOps data-product permissions using that GCP service account.

7. **Apply the GCP-specific connectivity model.** Titan GCP uses OAuth2 for Kafka and Schema Registry authentication, Workload Identity Federation through Termit for identity, and JulieOps Kafka ACLs for authorization. Titan on-prem uses mTLS for Kafka, TLS for Schema Registry, x509 certificates for identity, and JulieOps Kafka ACLs for authorization. All other guidelines are identical between Titan GCP and on-prem.

8. **Use the intended GCP platform services.** Titan Cloud is native Apache Kafka managed by Google in `europe-north2`, not Confluent or Redpanda. Use its separate dev, stage, and prod clusters. Use only the core `service-provisioner` functionality needed to create the Workload Identity for Titan. Use Kafbat to monitor topics, partitions, offsets, and consumer lag; on-prem uses Redpanda Console.

9. **Migrate consumers before producers.** Use the chosen rolling migration strategy: move consumers first and producers second. Do not use the rejected Big Bang approach of stopping everything, waiting for replication lag to reach zero, and restarting all workloads on the new cluster from the latest offset.

10. **Verify MM2 offset translation before consumer cutover.** For an eligible Phase 1 consumer, verify that MM2 consumer-offset synchronization is enabled with `sync.group.offsets.enabled=true`, monitor replication lag until it is near zero, stop the consumer on the origin cluster, and restart it on the target cluster. After successful migration, remove old JulieOps permissions for the old x509 identity.

11. **Move a producer only after its consumers are in GCP.** Before a Phase 2 producer cutover, the producer MUST ensure that all consumers of its data product already run on Titan GCP. Shut down the on-prem producer, ensure MM2 lag is zero, then start it against Titan GCP. Internal consumers coupled to the producer MUST migrate with it in this phase.

12. **Restrict Phase 1.1 to cloud-ready consumers.** A new data product MAY be provisioned directly on Titan Cloud from 2026-04-20, provided its intended consumers run on Termit. On-prem remains the source of truth for schemas during this phase.

13. **Freeze schema evolution during Phase 3.** Phase 3 is time-boxed. Producers MUST NOT update schemas while the Titan Schema Registry migration is performed. Consumers and producers switch to the Titan GCP Schema Registry during this phase; producers MAY update schemas again only when it is complete.

14. **Keep migration ownership with producers and consumers.** Each consumer and producer is responsible for how and when it migrates and for verifying its functionality, performance, and other properties in Titan GCP. Teams MUST explicitly assess offset behaviour because decentralized migrations have limited central oversight and therefore increased risk.

15. **Roll back using the same at-least-once assumptions.** A rollback MUST follow the same rolling-migration principles. Data and consumer groups still exist on-prem, but duplicates MAY occur depending on how much the consumer processed in the cloud.

## Examples

### 1) Phase sequence and availability

| Phase | Workload location and required action |
| --- | --- |
| Start | Titan platform team replicates `itp1`, `test3`, `test0`, and `prod` from on-prem to Titan GCP. |
| 0 | Producers and consumers remain on-prem; data and schemas are local; no active cloud workloads exist. |
| 1 — 2026-09-01 | Move eligible consumers to cloud: MM2 mirrors data from on-prem; producers remain on-prem and are the source of truth; no producers or schemas run in GCP. |
| 1.1 — 2026-04-20 | Provision new cloud data products when intended consumers run on Termit; their data is not replicated back on-prem. |
| 2 | Move a producer only after all of its consumers are in GCP and MM2 lag is zero. |
| 3 | Freeze schema evolution while clients switch from the on-prem Schema Registry to the Titan GCP Schema Registry. |
| 4 | Retire this skill: no active workloads remain on-prem; cloud handles data and schemas; schema evolution is available. |

- **Do:** Follow the rolling sequence: consumers first, then producers, then Schema Registry migration.
- **Don't:** Stop all workloads for a Big Bang migration or assume offsets are shared between clusters.

### 2) Consumer cutover through MM2

- **Do:** Confirm `sync.group.offsets.enabled=true`, monitor MM2 lag until near zero, stop an idempotent consumer on-prem, and restart it in GCP using its Kafka consumer group.
- **Don't:** Expect exactly-once switchover, store the consumer offset in a database, or assume a cloud consumer can read a cloud-native Phase 1.1 data product from on-prem.

### 3) Phase 1/2 client configuration

- **Do:** Connect to the target Titan GCP Kafka bootstrap endpoint while keeping Schema Registry on `kftitan01..07.vby.svenskaspel.se:8081` for prod or `tkftitan01..07.test.svenskaspel.se:8081` for test until Phase 3 completes.
- **Don't:** Point a GCP-broker client at a GCP Schema Registry before Phase 3 or retain an on-prem x509 identity for GCP authorization.

### 4) Producer cutover and rollback

- **Do:** Verify every consumer is in GCP, stop the on-prem producer, wait for MM2 lag to reach zero, and start the producer in GCP. If rolling back, account for possible duplicates.
- **Don't:** Move a producer while any of its consumers remain on-prem or assume rollback preserves exactly-once processing.

## References

- [Titan — platform overview](https://svenskaspel.atlassian.net/wiki/spaces/SSS/pages/262889803/Titan)
- [Environments GCP — instances, bootstrap endpoints, and Schema Registry](https://svenskaspel.atlassian.net/wiki/spaces/DME/pages/1319502260/Environments+GCP)
- [Titan GCP FAQ — producer and topic defaults](https://svenskaspel.atlassian.net/wiki/spaces/DME/pages/1401487432/Titan+GCP+FAQ)
- [service-provisioner](https://github.com/svenskaspelab/service-provisioner)
