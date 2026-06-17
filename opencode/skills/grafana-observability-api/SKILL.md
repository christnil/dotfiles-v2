---
name: grafana-observability-api
description: Methods and CLI for querying the Grafana observability stack (Loki logs, Mimir metrics, Tempo traces) as HTTP APIs — service discovery, RED metrics, consumer group lag, and error logs. Includes a ready-to-run Python CLI.
---

## When to Apply

- Agent needs to investigate service health, errors, or performance
- Agent needs to discover available services, namespaces, or pods
- Agent needs to pull RED metrics (Rate, Errors, Duration) for a service
- Agent needs to check Kafka/Redpanda consumer group lag
- Agent needs to fetch error logs for a service
- Agent is correlating metrics with logs during incident analysis
- Agent is replicating what a Grafana dashboard shows, via API
- Agent needs observability data without access to the Grafana UI

## CLI Tool

This skill includes a zero-dependency Python CLI: [`grafana-obs.py`](./grafana-obs.py)

Run directly or use as a reference for constructing API calls:

```bash
python3 grafana-obs.py <command> [options]
```

### Quick Reference

```bash
# Discovery
grafana-obs.py discover services "caretech-realtime-.*"
grafana-obs.py discover namespaces
grafana-obs.py discover pods

# RED metrics
grafana-obs.py rate "caretech-realtime-.*" prod
grafana-obs.py errors "caretech-realtime-.*" prod
grafana-obs.py latency "caretech-realtime-.*" prod

# Consumer group lag
grafana-obs.py lag "caretech_soc-_streams_caretech-realtime-.*-prod"

# Logs
grafana-obs.py logs "caretech-realtime-webapi-lb" --hours 6 --severity error
grafana-obs.py logs "caretech-realtime-webapi-lb" --severity all --limit 20

# Traces (requires Tempo to be available)
grafana-obs.py trace <trace-id>

# Custom PromQL
grafana-obs.py query 'up{namespace="my-namespace"}'
grafana-obs.py query-range 'rate(http_requests_total[5m])' --hours 6 --step 300

# Health check
grafana-obs.py health

# Output raw JSON (for piping to jq or programmatic use)
grafana-obs.py errors "caretech-realtime-.*" prod --json
```

### Options

| Flag | Default | Description |
|------|---------|-------------|
| `--env` | `prod` | Environment filter (prod, staging) |
| `--hours` | `1` | Lookback window |
| `--limit` | `100` | Max log entries |
| `--severity` | `error` | Log severity: error, warning, all |
| `--step` | `60` | Range query step (seconds) |
| `--json` | off | Output raw JSON |

### Environment Variables

| Variable | Default | Purpose |
|----------|---------|---------|
| `MIMIR_URL` | `https://mimir.observability.svenskaspel.se` | Mimir base URL |
| `LOKI_URL` | `https://loki.observability.svenskaspel.se` | Loki base URL |
| `TEMPO_URL` | `https://tempo.observability.svenskaspel.se` | Tempo base URL |
| `MIMIR_ORG_ID` | `anonymous` | Mimir tenant header |
| `LOKI_ORG_ID` | `default\|podlogs` | Loki tenant header |
| `TEMPO_ORG_ID` | `default\|podlogs` | Tempo tenant header |
| `OBS_AUTH_TOKEN` | (none) | Bearer token for all requests |

---

## Endpoints and Authentication

| Signal  | Base URL | X-Scope-OrgID |
|---------|----------|---------------|
| Metrics | `https://mimir.observability.svenskaspel.se` | `anonymous` |
| Logs    | `https://loki.observability.svenskaspel.se` | `default\|podlogs` |
| Traces  | `https://tempo.observability.svenskaspel.se` | `default\|podlogs` |

> Tempo was unavailable (503) during verification (2025-06-02). Loki and Mimir are confirmed working.

---

## Rules

1. **Always include the correct `X-Scope-OrgID` header.** Mimir uses `anonymous`. Loki uses `default|podlogs`. Omitting this header will fail.

2. **Use one query per service scope.** Don't combine many services into a single OR query — it prevents noisy services from consuming the result limit.

3. **Timestamps differ by signal.** Mimir uses Unix seconds. Loki uses Unix nanoseconds (seconds × 1,000,000,000). Tempo uses Unix seconds.

4. **Set request timeout to 30 seconds.** Large queries can be slow.

5. **Retry 5xx errors up to 2 times** with 300ms incremental backoff. Never retry 4xx.

6. **Prefer specific service names over regex for Loki.** Regex patterns (`=~`) on Loki are significantly slower than exact matches. Use discovery first, then query individual services.

7. **Keep label discovery windows ≤24h for Loki.** Larger windows timeout on the label values API.

8. **Never log or output auth tokens.**

---

## Namespace Model

There are two deployment patterns affecting query strategy:

### Newer services (namespace = microservice boundary)

Each microservice owns its entire Kubernetes namespace. Filtering by namespace gives you everything for that service.

```
namespace="caretech-realtime-prod" → contains only caretech-realtime-* pods
```

```bash
# Loki: all logs for a namespace-scoped service
{namespace="caretech-realtime-prod"}

# Mimir: metrics scoped by namespace
sum(rate(some_metric{namespace="caretech-realtime-prod"}[5m]))
```

### Legacy services (shared "common" namespace)

Multiple microservices share a single namespace (e.g. `common-prod-caretech`). You must filter by `service_name` to isolate a specific service.

```
namespace="common-prod-caretech" → contains SpendLimitSystem*, Caretech*, and many others
```

```bash
# Loki: specific service within shared namespace
{service_name="SpendLimitSystemAggregator-lb"}

# Mimir: use service label, not namespace
sum(rate(traces_spanmetrics_calls_total{service="SpendLimitSystemAggregator-lb"}[5m]))
```

### How to tell which model applies

- If many distinct `service_name` values exist within one namespace → **legacy model**, filter by `service_name`
- If the namespace name closely matches the service name → **newer model**, can filter by namespace

### Discovery: find services within a shared namespace

```bash
# Mimir
grafana-obs.py query 'count by (service) (traces_spanmetrics_calls_total{namespace="common-prod-caretech"})' --json

# Or using curl directly
curl -sS -G "https://mimir.observability.svenskaspel.se/prometheus/api/v1/label/service/values" \
  -H "X-Scope-OrgID: anonymous" \
  --data-urlencode 'match[]={namespace="common-prod-caretech"}' | jq '.data[]'
```

---

## Methods (curl reference)

### Discover services

```bash
curl -sS -G "https://mimir.observability.svenskaspel.se/prometheus/api/v1/label/service/values" \
  -H "X-Scope-OrgID: anonymous" \
  --data-urlencode 'match[]={service=~"<PATTERN>"}' | jq '.data[]'
```

### Request Rate (RED - R)

```bash
curl -sS -G "https://mimir.observability.svenskaspel.se/prometheus/api/v1/query_range" \
  -H "X-Scope-OrgID: anonymous" \
  --data-urlencode 'query=sum by(service, span_name) (rate(traces_spanmetrics_calls_total{service=~"<PATTERN>", deployment_environment="<ENV>"}[5m]))' \
  --data-urlencode "start=$(( $(date +%s) - 3600 ))" \
  --data-urlencode "end=$(date +%s)" \
  --data-urlencode "step=60" | jq
```

### Error Rate % (RED - E)

```bash
curl -sS -G "https://mimir.observability.svenskaspel.se/prometheus/api/v1/query" \
  -H "X-Scope-OrgID: anonymous" \
  --data-urlencode 'query=100 * (sum by (service) (rate(traces_spanmetrics_calls_total{service=~"<PATTERN>", deployment_environment="<ENV>", status_code="STATUS_CODE_ERROR"}[5m])) or on(service) (0 * sum by (service) (rate(traces_spanmetrics_calls_total{service=~"<PATTERN>", deployment_environment="<ENV>"}[5m])))) / sum by (service) (rate(traces_spanmetrics_calls_total{service=~"<PATTERN>", deployment_environment="<ENV>"}[5m]))' | jq '.data.result[] | {service: .metric.service, error_pct: .value[1]}'
```

### Latency p90 (RED - D)

```bash
curl -sS -G "https://mimir.observability.svenskaspel.se/prometheus/api/v1/query_range" \
  -H "X-Scope-OrgID: anonymous" \
  --data-urlencode 'query=histogram_quantile(0.9, sum by(service, span_name, le) (rate(traces_spanmetrics_latency_bucket{service=~"<PATTERN>", deployment_environment="<ENV>"}[5m])))' \
  --data-urlencode "start=$(( $(date +%s) - 3600 ))" \
  --data-urlencode "end=$(date +%s)" \
  --data-urlencode "step=60" | jq
```

### Consumer Group Lag

```bash
curl -sS -G "https://mimir.observability.svenskaspel.se/prometheus/api/v1/query" \
  -H "X-Scope-OrgID: anonymous" \
  --data-urlencode 'query=sum by (redpanda_topic) (clamp_min(max by (redpanda_topic, redpanda_partition) (redpanda_kafka_max_offset{redpanda_namespace="kafka"} offset 30s) - on (redpanda_topic, redpanda_partition) max by (redpanda_topic, redpanda_partition) (redpanda_kafka_consumer_group_committed_offset{redpanda_group=~"<GROUP_PATTERN>"}), 0))' | jq '.data.result[] | {topic: .metric.redpanda_topic, lag: .value[1]}'
```

### Fetch Error Logs

```bash
# Structured severity (OTel severity_number >= 17 = ERROR)
curl -sS -G "https://loki.observability.svenskaspel.se/loki/api/v1/query_range" \
  -H "X-Scope-OrgID: default|podlogs" \
  --data-urlencode 'query={service_name="<SERVICE>"} | json | severity_number >= 17' \
  --data-urlencode "start=$(( $(date +%s) - 6*3600 ))000000000" \
  --data-urlencode "end=$(date +%s)000000000" \
  --data-urlencode "limit=100" \
  --data-urlencode "direction=backward" | jq

# Keyword-based (when structured severity is unavailable)
curl -sS -G "https://loki.observability.svenskaspel.se/loki/api/v1/query_range" \
  -H "X-Scope-OrgID: default|podlogs" \
  --data-urlencode 'query={service_name="<SERVICE>"} |~ "(?i)error|exception|fatal|panic"' \
  --data-urlencode "start=$(( $(date +%s) - 3600 ))000000000" \
  --data-urlencode "end=$(date +%s)000000000" \
  --data-urlencode "limit=100" \
  --data-urlencode "direction=backward" | jq
```

### Search Traces (Tempo)

```bash
curl -sS -G "https://tempo.observability.svenskaspel.se/api/search" \
  -H "X-Scope-OrgID: default|podlogs" \
  --data-urlencode 'q={ resource.service.name = "<SERVICE>" && status = error }' \
  --data-urlencode "start=$(( $(date +%s) - 3600 ))" \
  --data-urlencode "end=$(date +%s)" \
  --data-urlencode "limit=20" | jq
```

### Get Trace by ID

```bash
curl -sS "https://tempo.observability.svenskaspel.se/api/traces/<TRACE_ID>" \
  -H "X-Scope-OrgID: default|podlogs" | jq
```

---

## Response Structures

### Mimir instant query

```json
{"status": "success", "data": {"resultType": "vector", "result": [
  {"metric": {"service": "..."}, "value": [1717286400, "0.042"]}
]}}
```

### Mimir range query

```json
{"status": "success", "data": {"resultType": "matrix", "result": [
  {"metric": {"service": "..."}, "values": [[1717200000, "0.01"], [1717200060, "0.02"]]}
]}}
```

### Loki query_range

```json
{"status": "success", "data": {"resultType": "streams", "result": [
  {"stream": {"service_name": "...", "level": "..."}, "values": [["<nanos>", "<line>"]]}
]}}
```

Convert nanos to ISO: `new Date(Math.floor(Number(nanos) / 1_000_000)).toISOString()`

---

## Incident Investigation Workflow

1. **Discover services** → find what matches the service pattern
2. **Check error rate** → which services have elevated errors?
3. **Check latency** → any p90 spikes correlating with errors?
4. **Check consumer lag** → is message processing falling behind?
5. **Fetch error logs** → what are the actual error messages?
6. **Correlate traces** → if logs contain trace_id, fetch from Tempo

```bash
# Full incident investigation in one go:
grafana-obs.py errors "caretech-realtime-.*" prod
grafana-obs.py lag "caretech_soc-_streams_caretech-realtime-.*-prod"
grafana-obs.py logs "caretech-realtime-webapi-lb" --hours 1 --severity error
```

---

## Key Metrics Reference

| Metric | Source | Description |
|--------|--------|-------------|
| `traces_spanmetrics_calls_total` | Span metrics | Total span calls (counter) |
| `traces_spanmetrics_latency_bucket` | Span metrics | Latency histogram |
| `redpanda_kafka_max_offset` | Redpanda | Latest offset per partition |
| `redpanda_kafka_consumer_group_committed_offset` | Redpanda | Committed offset per group |

### Label filters

| Label | Values | Used for |
|-------|--------|----------|
| `deployment_environment` | `prod`, `staging` | Environment selection |
| `service` | service name | Mimir service filter |
| `service_name` | service name | Loki service filter |
| `status_code` | `STATUS_CODE_ERROR`, `STATUS_CODE_OK` | Error filtering |
| `redpanda_namespace` | `kafka` | Topic metrics |
| `redpanda_group` | consumer group name | Lag calculation |

---

## Performance Notes

- **Loki regex patterns are slow.** `service_name=~"pattern-.*"` can timeout. Prefer discovering services first, then querying each individually.
- **Loki label value queries timeout >24h.** Keep the time window short for discovery.
- **Mimir handles regex well.** No timeout issues observed with `service=~"pattern-.*"`.
- **Rate windows:** Use `[5m]` for dashboards. Use `[1m]` for more reactive alerting queries.

## References

- Verified against live infrastructure: 2025-06-02
- Loki HTTP API: https://grafana.com/docs/loki/latest/reference/loki-http-api/
- Mimir HTTP API: https://grafana.com/docs/mimir/latest/references/http-api/
- Tempo HTTP API: https://grafana.com/docs/tempo/latest/api_docs/
- Source dashboard: Caretech realtime LB (uid: cabmj4d)
