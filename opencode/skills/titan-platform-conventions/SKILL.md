---
name: titan-platform-conventions
description: Rules for naming, provisioning, and configuring Titan Kafka data products and clients on both on-prem and GCP clusters — topic and consumer-group conventions, JulieOps GitOps, and cluster-specific identities.
---

## When to Apply

Apply this skill whenever you:

- Name a Titan data-product topic, internal topic, consumer group, area, or instance.
- Create or change a JulieOps topology YAML file in `data-mesh-tooling-titan-julie`.
- Onboard a producer or consumer, configure Kafka client connectivity, or request Titan access.
- Review Titan topic configuration, ACL provisioning, or data-product governance metadata.

Apply these conventions identically to Titan on-prem and GCP clusters. Use `titan-avro-schema-contract` for schema, header, and Avro rules; `titan-gcp-migration` for migration and the MirrorMaker mirror; `titan-data-product-lifecycle` for versioning and deprecation; and `arc0032-data-mesh-data-products` for conceptual data-product design rules.

## Rules

1. **Name each data-product topic after its data product.** A data-product topic MUST have a 1:1 relationship with its data-product name and follow `<area>-<data_product_name>-<optional version>-<instance>`, for example `aras-association_raffle_draw-itp1`, `aras-association_raffle_draw-v2-test3`, or `aras-association_raffle_draw-prod`.

2. **Use lowercase separators consistently.** Words within a name segment MUST be separated with `_`; segments MUST be separated with `-`; all names MUST be lowercase. The full governance convention is `<area>-<data_product_name>-<environment>`.

3. **Mark internal topics explicitly.** Non-data-product topics MUST prefix the name part with `_`, for example `aras-_health_check-itp1` or `poker-_day_change-test3`. Do not present an internal topic as a data product.

4. **Use the owning area as the namespace.** An area is the Data Mesh/DDD domain concept, also called a JulieOps namespace. It is tied to distributed ownership and access rights; the data-product owner MUST order its area from the platform team.

5. **Give every consumer application its own group.** A consumer group MUST belong to one application and MUST be unique between test and production. Use `<area>-<appname>-<instance>` when area-bound, for example `aras-arasgen-itp1`; use `<appname>-<instance>` when standalone, for example `foobar-prod`.

6. **Use the consumer's area in consumer-group names.** When an area prefix is used, it MUST be the area that owns the consumer, not the producing data product. Consumers MAY be standalone: since 2024-11-14, a consumer does not have to belong to an area.

7. **Use a prefix group only for multi-instance consumers.** A consumer that must consume with multiple independently named instances MAY use `<area>-<appname>-<instance>-*`. Declare the prefix without the wildcard in JulieOps, for example `contoso-foobar-itp1-`, which permits groups such as `contoso-foobar-itp1-a` and `contoso-foobar-itp1-1337`.

8. **Select environments and instances deliberately.** An environment is a Kafka cluster with a purpose; an instance is a specific instance within it and is the topic suffix. On GCP, use `prod`/`prod`, `stage`/`test0`, or `dev` with `itp1`, `itp2`, `test2`, or `test3`.

9. **Use the GCP bootstrap endpoint for the selected environment.** Configure port `9092`: `bootstrap.titan-kafka-prod.europe-north2.managedkafka.st-gp-titan-0.cloud.goog:9092` for prod, `bootstrap.titan-kafka-stage.europe-north2.managedkafka.st-gs-titan-0.cloud.goog:9092` for stage, and `bootstrap.titan-kafka-dev.europe-north2.managedkafka.st-gd-titan-0.cloud.goog:9092` for dev. Schema Registry remains on-prem until GCP migration phase 3: use `kftitan01..07.vby.svenskaspel.se:8081` for prod and `tkftitan01..07.test.svenskaspel.se:8081` for test.

10. **Provision Titan entities through JulieOps GitOps.** Topics, consumer groups, ACLs, and transaction IDs MUST be managed in [data-mesh-tooling-titan-julie](https://github.com/svenskaspelab/data-mesh-tooling-titan-julie), the JulieOps wrapper. Do not create them outside the repository workflow.

11. **Keep one topology file per area, instance, and environment.** Store the topology at `chart/config/<namespace>.<instance>.<environment>.yaml`, for example `chart/config/aras.itp1.test.yaml`. It MUST contain `context` (`namespace.instance.environment`), `namespace`, `instance`, `environment`, and one `projects` entry per data product.

12. **Declare the complete project topology.** Each project MUST declare its `topics` with `name` and `config` (`num.partitions`, `replication.factor`, `retention.ms`, and `cleanup.policy`), producers, and consumers. `role.redpanda.console` MAY be supplied when needed. JulieOps derives the topic as `{{namespace}}-{{topics.name}}-{{instance}}`.

13. **Keep approval ownership with the affected data-product owner.** Submit provisioning changes through a merge request. The affected data-product owner MUST approve changes to their YAML file; nobody else approves them, except infrastructure-as-a-platform MAY self-approve in rare cases. Keep data-product access MRs separate from other internal changes.

14. **Account for JulieOps deletion limits.** The tool currently cannot delete topics, but it can delete ACLs. Do not assume that removing a topic declaration deletes the topic.

15. **Use the principal format for the target cluster.** On-prem principals MUST use the x509-derived form `User:foobar.test.titan.svenskaspel.se`. GCP principals MUST use the Termit GCP service-account form `User:resourceaccount@<microservice-namespace>-xyz12345.iam.gserviceaccount.com`, provisioned through Workload Identity Federation with [service-provisioner](https://github.com/svenskaspelab/service-provisioner). Authorization is JulieOps Kafka ACLs on both clusters.

16. **Onboard consumers through the data-product owner.** A consumer MUST provide its principal and area name to the data-product owner, who adds the consumer to JulieOps. Typical on-prem consumer principals are `User:arasgen.test.svenskaspel.se` in test and `User:arasgen.svenskaspel.se` in prod.

17. **Apply governed data-product attributes.** Attribute names MUST be camelCase, such as `customerId`; `tenantId` MUST be present on every data product (`1` for TUR/VEGAS and `2` for S&C). Use `customerId` (`long`) for a KM/OPS customer, `retailerId` (`int`) for a PDB agent, and `partnerId` (`int`) for a non-agent partner. Monetary amounts MUST be `long` öre values.

18. **Document data products in English.** Data-product documentation MUST be English and MUST be recorded in CMDB/Asset. A topic MUST use one schema only; use `titan-avro-schema-contract` for the schema and header contract.

19. **Use resilient client defaults unless documented otherwise.** Producers SHOULD use `acks=2` and Snappy compression. Clients SHOULD use Kafka default timeouts unless a documented need requires different values. A single partition MAY be used, but it limits each consumer group to one processing instance.

20. **Keep cluster networking and migration concerns separate.** Use `cilium-titan-network-policy` for Titan network egress. Use `titan-gcp-migration` for all cloud migration and MirrorMaker decisions; do not encode migration mechanics in topology naming or client configuration changes.

## Examples

### 1) Data-product and internal topic names

- **Do:** Name the versioned data product `aras-association_raffle_draw-v2-test3` and the internal health topic `aras-_health_check-test3`.
- **Don't:** Use `Aras-association-raffle-draw-test3` or expose `aras-health_check-test3` as a data product.

### 2) Consumer groups

- **Do:** Use `aras-arasgen-test3` for an area-bound Aras consumer, or declare `contoso-foobar-itp1-` for multi-instance groups.
- **Don't:** Prefix a consumer group with the producer's area, reuse its test group in production, or declare `contoso-foobar-itp1-*` in JulieOps.

### 3) JulieOps topology

- **Do:** Add the data product to `chart/config/aras.itp1.test.yaml` with the area, instance, environment, topic configuration, and principals together:

```yaml
---
context: "aras.itp1.test"
namespace: "aras"
instance: "itp1"
environment: "test"
projects:
  - name: "association_raffle_draw"
    topics:
      - name: "association_raffle_draw"
        config:
          num.partitions: "4"
          replication.factor: "3"
          retention.ms: "46656000000"
          cleanup.policy: "delete"
    producers:
      - principal: "User:arasgen.test.svenskaspel.se"
    consumers:
      - principal: "User:arasgen.test.svenskaspel.se"
        group: "aras-arasgen-itp1"
    role.redpanda.console:
      - principal: "User:aras.cnsl.svc.titan.test.svenskaspel.se"
        topic: "aras-"
        group: "arasgen"
```

  This provisions `aras-association_raffle_draw-itp1`.

- **Don't:** Create a second topology file for the same `aras`/`itp1`/`test` combination, omit the topic configuration, or manually create the topic and ACLs outside JulieOps.

### 4) Client configuration

- **Do:** Configure a GCP dev client with `bootstrap.titan-kafka-dev.europe-north2.managedkafka.st-gd-titan-0.cloud.goog:9092`, `acks=2`, Snappy compression, and default timeouts unless a documented exception applies.
- **Don't:** Point a dev client at the prod bootstrap endpoint, use leader-only acknowledgements by default, or change timeouts without a documented need.

### 5) Cluster identity

- **Do:** Use `User:foobar.test.titan.svenskaspel.se` on-prem and `User:resourceaccount@payments-gke-dev-xyz12345.iam.gserviceaccount.com` on GCP, then grant their ACLs through JulieOps.
- **Don't:** Reuse an on-prem x509-derived principal as a GCP principal or bypass JulieOps ACLs.

## References

- [Titan — platform overview](https://svenskaspel.atlassian.net/wiki/spaces/SSS/pages/262889803/Titan)
- [Create topic (Data Product) — JulieOps provisioning](https://svenskaspel.atlassian.net/wiki/spaces/DME/pages/266310074/Skapa+topic+Dataprodukt)
- [Environments GCP — instances, bootstrap endpoints, and Schema Registry](https://svenskaspel.atlassian.net/wiki/spaces/DME/pages/1319502260/Environments+GCP)
- [Titan GCP FAQ — producer and topic defaults](https://svenskaspel.atlassian.net/wiki/spaces/DME/pages/1401487432/Titan+GCP+FAQ)
- [RFC ARC0034: Event as a Data Product in Titan](https://svenskaspel.atlassian.net/wiki/spaces/SSS/pages/262887259/RFC+ARC0034+Event+as+a+Data+Product+in+Titan+WIP)
