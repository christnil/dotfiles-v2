---
name: titan-avro-schema-contract
description: Rules for authoring and evolving Titan Avro data-product schemas on on-prem and GCP — mandatory headers, metadata, compatibility, timestamps, and personal-data classification.
---

## When to Apply

Apply this skill whenever you:

- Create, review, validate, or evolve an Avro schema for a Titan data product.
- Add data-product fields, enums, timestamps, personal-data classifications, or schema metadata.
- Configure or assess Avro Schema Registry subjects and compatibility.
- Produce or consume the Avro header or Kafka record headers for a Titan data product.

Apply these rules identically to Titan on-prem and GCP clusters. Use `titan-platform-conventions` for topic naming and JulieOps, `titan-gcp-migration` for migration, `titan-data-product-lifecycle` for versioning and deprecation workflow, and `arc0032-data-mesh-data-products` for conceptual data-product design rules.

## Rules

1. **Use Avro for every Titan data-product schema.** Avro is the mandated schema type for Titan data products under ADR 0006. A topic MUST have one schema only; single-schema topics are simpler for consumers.

2. **Use the default Schema Registry strategy and compatibility.** Subjects MUST use `TopicNameStrategy` by default and Schema Registry compatibility MUST remain `FULL_TRANSITIVE` by default.

3. **Evolve schemas additively.** New attributes added to an existing schema MUST be optional. Fields MUST NOT be removed, including optional fields, even though `FULL_TRANSITIVE` technically permits removing optional fields. Changing existing header fields MUST NOT be done ad hoc because it is an incompatible schema change.

4. **Model optional fields for compatibility.** A field without a `default` value cannot be absent in the future; a field outside a union with `null` cannot contain `null`. Optional fields MUST use a union with `null` and a default value. Unions MUST be used only with `null`, never with other datatypes.

5. **Use clear Avro names and namespaces.** The top-level name MUST be `<data product name without underscores>` in PascalCase, for example `CustomerAccountStatus`, `AssociationRaffleDraw`, or `Rake`. The recommended namespace is `se.svenskaspel.<area>.<data product lowercase without underscore>` to avoid collisions. `se.svenskaspel.se.<area>` and `se.svenskaspel.<ao>.<area>` MAY be used. Namespaces SHOULD contain only `a`–`z`, because `avro-gen` has problems with digits.

6. **Include the common Avro header first.** Every record MUST begin with a field named `header`, using record `se.svenskaspel.common.metadata.Header`. It MUST contain `tenantId` (`int`), lowercase `traceparent` (`string`), `ingestionTimestamp` (`timestamp-millis`), and `eventTimestamp` (`timestamp-millis`). `traceparent` MUST be spelled exactly in lowercase for OpenTelemetry compatibility. Additional header data MUST use a separate custom header object, not an extension of the common header.

7. **Set event time truthfully.** `eventTimestamp` MUST be the time when the event actually occurred at the source, not when the message was sent to Kafka; the latter is `ingestionTimestamp`. For an event representing multiple source events, choose the time that best represents the event as a whole. If Svenska Spel cannot obtain an external source's true event time, its ingestion timestamp MAY exceptionally be used, but the data-product description MUST clearly document that exception.

8. **Set the Kafka record timestamp to real event time.** The Kafka record timestamp MUST also represent real event time, as a UTC `Long`, so Kafka windowing and retention metadata work correctly. C++ technical-limit exceptions MAY exist only when documented in CMDB important usage information.

9. **Represent time consistently.** String timestamps MUST use ISO 8601 and SHOULD use UTC, for example `2021-09-09T01:01:29Z`; offsets such as `2021-09-09T03:01:29+02:00` are also valid. Avro timestamps MAY use `timestamp-millis` or `timestamp-micros`, physically stored as `Long` in UTC. All Avro date/times MUST be after `1970-01-01`.

10. **Keep Kafka record headers separate from the Avro header.** Kafka record headers are platform headers and do not require Avro deserialization, but they do not follow the message into data lakes. Their values MUST be String-to-ByteArray values: `tenantId`, `traceparent`, `ingestionTimestamp`, and `eventTimestamp`; `heartbeatTombstone` and `heartbeatMetadata` MAY be included.

11. **Document and classify every attribute.** Schema metadata MUST describe the data product and every attribute, ideally with examples. Every field MUST carry personal-data classification in a `terms` array of DataHub glossary-term URNs. Data-product metadata MUST state availability classification as `gold`, `silver`, or `bronze`. Documentation MUST be English.

12. **Use glossary terms, not free-form tags, for personal-data classification.** Tags support searchability; Glossary Terms are centrally defined, describe personal data, and automate flows. The Titan Cloud Schema Service accepts only valid personuppgiftsklassning tags; invalid tags prevent Titan Lake from creating the BigQuery external table. Attributes MUST be unambiguous: do not use flexible key/value models that put different information into the same attribute.

13. **Make enums compatible in both directions.** Every enum MUST declare `UNKNOWN` as an existing symbol from the start, a symbol-level default for forward compatibility, and a field-level default for backward compatibility. If a producer must not show a default enum value, it MAY union the whole enum type with `null` and use a field default of `null`.

14. **Follow shared value conventions.** Attribute names MUST be camelCase. Monetary amounts MUST be `long` values in öre. For brand-new schemas, attributes SHOULD be optional only when they genuinely are optional.

15. **Validate before publishing.** Schemas MUST be validated with Titan Schema Validator locally or in GitHub Actions. TSV checks the header exists; header name is lowercase and type uppercase; header namespace is correct; header fields are allowed; namespaces are allowed; top record names contain only alpha characters `a-z`; enum forward and backward defaults exist and are valid symbols; and unions use only `null`.

## Examples

### 1) Complete data-product schema

- **Do:** Define a single, self-describing schema with the mandatory first header field, classifications, an optional field, and a compatible enum:

```json
{
  "type": "record",
  "name": "CustomerAccountStatus",
  "namespace": "se.svenskaspel.aras.customeraccountstatus",
  "doc": "Current account status for a customer account.",
  "availability": "gold",
  "fields": [
    {
      "name": "header",
      "doc": "Common metadata for this data-product event.",
      "terms": ["urn:li:glossaryTerm:Classification.Personal Data Classification.IKP"],
      "type": {
        "type": "record",
        "name": "Header",
        "namespace": "se.svenskaspel.common.metadata",
        "fields": [
          {"name": "tenantId", "type": "int", "doc": "Current company, ie Tenant 1 = Tur, 2 = Sport", "terms": ["urn:li:glossaryTerm:Classification.Personal Data Classification.IKP"]},
          {"name": "traceparent", "type": "string", "doc": "W3C trace context composite key {version}-{trace_id}-{span_id}-{trace_flags}, created by first module in chain", "terms": ["urn:li:glossaryTerm:Classification.Personal Data Classification.IKP"]},
          {"name": "ingestionTimestamp", "type": {"type": "long", "logicalType": "timestamp-millis"}, "doc": "Time in UTC when data was written to Kafka", "terms": ["urn:li:glossaryTerm:Classification.Personal Data Classification.IKP"]},
          {"name": "eventTimestamp", "type": {"type": "long", "logicalType": "timestamp-millis"}, "doc": "Time in UTC when the event occurred at the source", "terms": ["urn:li:glossaryTerm:Classification.Personal Data Classification.IKP"]}
        ]
      }
    },
    {"name": "customerId", "type": "long", "doc": "Customer identifier from KM or OPS. Example: 123456.", "terms": ["urn:li:glossaryTerm:Classification.Customer Personal Data.PII Customer", "urn:li:glossaryTerm:Key Concepts.Kund"]},
    {"name": "ssn", "type": ["null", "string"], "doc": "Social security number. Example: 19900101-1234.", "default": null, "terms": ["urn:li:glossaryTerm:Classification.Personal Data Classification.IKP"]},
    {"name": "accountStatus", "doc": "Account status. One of [ACTIVE, SUSPENDED, UNKNOWN].", "type": {"type": "enum", "name": "AccountStatus", "symbols": ["ACTIVE", "SUSPENDED", "UNKNOWN"], "default": "UNKNOWN"}, "default": "UNKNOWN", "terms": ["urn:li:glossaryTerm:Classification.Personal Data Classification.IKP"]}
  ]
}
```

- **Don't:** Place `header` after business fields, omit field descriptions or `terms`, use a second schema for the topic, or use `traceParent` instead of `traceparent`.

### 2) Optional fields and evolution

- **Do:** Add a new nullable field with a default:

```json
{"name":"ssn","type":["null","string"],"doc":"Social security number","default":null,"terms":["urn:li:glossaryTerm:Classification.Personal Data Classification.IKP"]}
```

- **Don't:** Add a required field to an existing schema, remove an optional field, or define a union of unrelated types:

```json
{"name":"status","type":["string","int"],"doc":"Invalid union","terms":["urn:li:glossaryTerm:Classification.Personal Data Classification.IKP"]}
```

### 3) Enums

- **Do:** Supply both enum defaults and declare `UNKNOWN`:

```json
{"name":"gender","doc":"Gender. One of [MALE, FEMALE, UNKNOWN]","type":{"type":"enum","name":"Gender","symbols":["MALE","FEMALE","UNKNOWN"],"default":"UNKNOWN"},"default":"UNKNOWN"}
```

- **Don't:** Add an enum without `UNKNOWN`, omit either default, or set a default that is not an existing symbol.

### 4) Event and Kafka record timestamps

- **Do:** Set both `eventTimestamp` and the Kafka record timestamp to the real UTC source-event time; set `ingestionTimestamp` when Kafka receives the data.
- **Don't:** Set `eventTimestamp` or the Kafka record timestamp to publish time merely because the producer does not have source-event time. For an external-source exception, document use of the external ingestion time in the data-product description.

### 5) Kafka record headers

- **Do:** Publish platform headers separately from the Avro payload:

```json
{
  "tenantId": "2",
  "traceparent": "00-82c5500f40667e5500e9ae8e9711553c-992631f881f78c3b-01",
  "ingestionTimestamp": "2022-02-09T14:18:49.511Z",
  "eventTimestamp": "2022-02-09T14:18:49.511Z",
  "heartbeatTombstone": "true"
}
```

- **Don't:** Treat Kafka record headers as part of the Avro `Header` record or rely on record headers being available in data lakes.

### 6) Schema validation in GitHub Actions

- **Do:** Run TSV and fail the workflow when validation fails:

```yaml
jobs:
  validate-avro-schemas-against-svs-data-mesh-governance:
    runs-on: ${{ vars.RUNNER }}
    steps:
      - name: Checkout Repository
        uses: actions/checkout@v4
      - name: Titan Schema Validator
        uses: SvenskaSpelAB/data-mesh-tooling-titan-schema-validator-action@v1
        with:
          schema-glob-path: "schemas/foobar.avsc"
          svs_app_id: ${{ secrets.SVS_CI_APP_ID }}
          svs_private_key: ${{ secrets.SVS_CI_APP_PRIVATE_KEY }}
        continue-on-error: false
```

- **Don't:** Bypass TSV or allow schema-validation failures to continue.

## References

- ADR 0006 — Avro vs Protobuf.
- [Titan Schema Validator](https://github.com/svenskaspelab/data-mesh-tooling-titan-schema-validator)
- [Titan Schema Validator GitHub Action](https://github.com/svenskaspelab/data-mesh-tooling-titan-schema-validator-action)
- `titan-platform-conventions` — topic naming and JulieOps.
- `titan-gcp-migration` — GCP migration and MirrorMaker.
- `titan-data-product-lifecycle` — versioning and deprecation workflow.
