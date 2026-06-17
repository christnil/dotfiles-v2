#!/usr/bin/env python3
"""
grafana-obs - CLI for querying Grafana observability stack (Loki, Mimir, Tempo).

Zero external dependencies - uses only Python stdlib.

Usage:
    grafana-obs.py <command> [options]

Commands:
    discover services <pattern>       List services matching regex pattern
    discover namespaces               List known namespaces
    discover pods                     List pods (from Loki, last 24h)
    rate <service_pattern> <env>      Request rate per service/span (RED - R)
    errors <service_pattern> <env>    Error rate % per service (RED - E)
    latency <service_pattern> <env>   p90 latency per service/span (RED - D)
    lag <consumer_group_pattern>      Redpanda/Kafka consumer group lag
    logs <service_pattern>            Fetch error logs from Loki
    trace <trace_id>                  Fetch a trace from Tempo by ID
    query <promql>                    Run arbitrary PromQL instant query
    query-range <promql>              Run arbitrary PromQL range query
    health                            Check endpoint availability

Options:
    --env ENV           Environment: prod, staging (default: prod)
    --hours HOURS       Lookback window in hours (default: 1)
    --limit LIMIT       Max results (default: 100)
    --severity SEV      Log severity: error, warning, all (default: error)
    --step STEP         Range query step in seconds (default: 60)
    --json              Output raw JSON response
    --help              Show this help

Environment variables:
    MIMIR_URL           Override Mimir base URL
    LOKI_URL            Override Loki base URL
    TEMPO_URL           Override Tempo base URL
    MIMIR_ORG_ID        Override Mimir org ID (default: anonymous)
    LOKI_ORG_ID         Override Loki org ID (default: default|podlogs)
    TEMPO_ORG_ID        Override Tempo org ID (default: default|podlogs)
    OBS_AUTH_TOKEN      Bearer token for all requests (optional)

Examples:
    # Discover caretech-realtime services
    grafana-obs.py discover services "caretech-realtime-.*"

    # Check error rates for all caretech-realtime services in prod
    grafana-obs.py errors "caretech-realtime-.*" prod

    # Fetch error logs for last 6 hours
    grafana-obs.py logs "caretech-realtime-.*" --hours 6

    # Check consumer group lag
    grafana-obs.py lag "caretech_soc-_streams_caretech-realtime-.*-prod"

    # Run custom PromQL
    grafana-obs.py query 'up{namespace="prod-observability"}'
"""

import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone


# --- Configuration ---

MIMIR_URL = os.environ.get("MIMIR_URL", "https://mimir.observability.svenskaspel.se")
LOKI_URL = os.environ.get("LOKI_URL", "https://loki.observability.svenskaspel.se")
TEMPO_URL = os.environ.get("TEMPO_URL", "https://tempo.observability.svenskaspel.se")

MIMIR_ORG_ID = os.environ.get("MIMIR_ORG_ID", "anonymous")
LOKI_ORG_ID = os.environ.get("LOKI_ORG_ID", "default|podlogs")
TEMPO_ORG_ID = os.environ.get("TEMPO_ORG_ID", "default|podlogs")

AUTH_TOKEN = os.environ.get("OBS_AUTH_TOKEN", "")

TIMEOUT_SECONDS = 30
MAX_RETRIES = 2
RETRY_BACKOFF_MS = 300


# --- HTTP Client ---

def make_request(url: str, headers: dict, retries: int = MAX_RETRIES) -> dict:
    """Make HTTP GET request with retry and backoff."""
    req = urllib.request.Request(url, headers=headers)
    last_error = None

    for attempt in range(retries + 1):
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT_SECONDS) as resp:
                body = resp.read().decode("utf-8")
                return json.loads(body)
        except urllib.error.HTTPError as e:
            if e.code < 500:
                error_body = e.read().decode("utf-8", errors="replace")
                die(f"HTTP {e.code}: {error_body[:200]}")
            last_error = f"HTTP {e.code}: {e.reason}"
        except urllib.error.URLError as e:
            last_error = f"Connection error: {e.reason}"
        except Exception as e:
            last_error = str(e)

        if attempt < retries:
            backoff = RETRY_BACKOFF_MS * (attempt + 1) / 1000
            time.sleep(backoff)

    die(f"Request failed after {retries + 1} attempts: {last_error}")


def mimir_headers() -> dict:
    h = {"X-Scope-OrgID": MIMIR_ORG_ID}
    if AUTH_TOKEN:
        h["Authorization"] = f"Bearer {AUTH_TOKEN}"
    return h


def loki_headers() -> dict:
    h = {"X-Scope-OrgID": LOKI_ORG_ID}
    if AUTH_TOKEN:
        h["Authorization"] = f"Bearer {AUTH_TOKEN}"
    return h


def tempo_headers() -> dict:
    h = {"X-Scope-OrgID": TEMPO_ORG_ID}
    if AUTH_TOKEN:
        h["Authorization"] = f"Bearer {AUTH_TOKEN}"
    return h


# --- Time helpers ---

def now_epoch() -> int:
    return int(time.time())


def hours_ago_epoch(hours: int) -> int:
    return now_epoch() - (hours * 3600)


def nanos(epoch_seconds: int) -> str:
    return f"{epoch_seconds}000000000"


def nanos_to_iso(nanos_str: str) -> str:
    ms = int(nanos_str) // 1_000_000
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# --- Mimir (Prometheus) queries ---

def mimir_query(promql: str) -> dict:
    """Run instant PromQL query."""
    params = urllib.parse.urlencode({"query": promql, "time": str(now_epoch())})
    url = f"{MIMIR_URL}/prometheus/api/v1/query?{params}"
    return make_request(url, mimir_headers())


def mimir_query_range(promql: str, hours: int = 1, step: int = 60) -> dict:
    """Run range PromQL query."""
    params = urllib.parse.urlencode({
        "query": promql,
        "start": str(hours_ago_epoch(hours)),
        "end": str(now_epoch()),
        "step": str(step),
    })
    url = f"{MIMIR_URL}/prometheus/api/v1/query_range?{params}"
    return make_request(url, mimir_headers())


def mimir_label_values(label: str, match: str = None) -> list:
    """Get label values, optionally filtered by series matcher."""
    params = {}
    if match:
        params["match[]"] = match
    qs = urllib.parse.urlencode(params) if params else ""
    url = f"{MIMIR_URL}/prometheus/api/v1/label/{label}/values"
    if qs:
        url += f"?{qs}"
    data = make_request(url, mimir_headers())
    return data.get("data", [])


# --- Loki queries ---

def loki_query_range(logql: str, hours: int = 1, limit: int = 100) -> dict:
    """Run LogQL range query."""
    params = urllib.parse.urlencode({
        "query": logql,
        "start": nanos(hours_ago_epoch(hours)),
        "end": nanos(now_epoch()),
        "limit": str(limit),
        "direction": "backward",
    })
    url = f"{LOKI_URL}/loki/api/v1/query_range?{params}"
    return make_request(url, loki_headers())


def loki_label_values(label: str, hours: int = 24) -> list:
    """Get Loki label values within time window."""
    params = urllib.parse.urlencode({
        "start": nanos(hours_ago_epoch(hours)),
        "end": nanos(now_epoch()),
    })
    url = f"{LOKI_URL}/loki/api/v1/label/{label}/values?{params}"
    data = make_request(url, loki_headers())
    return data.get("data", [])


# --- Tempo queries ---

def tempo_search(query: str, hours: int = 1, limit: int = 20) -> dict:
    """Search traces with TraceQL."""
    params = urllib.parse.urlencode({
        "q": query,
        "start": str(hours_ago_epoch(hours)),
        "end": str(now_epoch()),
        "limit": str(limit),
    })
    url = f"{TEMPO_URL}/api/search?{params}"
    return make_request(url, tempo_headers())


def tempo_trace(trace_id: str) -> dict:
    """Fetch a trace by ID."""
    url = f"{TEMPO_URL}/api/traces/{trace_id}"
    return make_request(url, tempo_headers())


# --- Commands ---

def cmd_discover_services(pattern: str, raw_json: bool = False):
    """Discover services matching a pattern from Mimir."""
    match_expr = f'{{service=~"{pattern}"}}'
    services = mimir_label_values("service", match=match_expr)

    if raw_json:
        print(json.dumps(services, indent=2))
        return

    print(f"Services matching '{pattern}': {len(services)}")
    for svc in services:
        print(f"  - {svc}")


def cmd_discover_namespaces(raw_json: bool = False):
    """Discover namespaces from Mimir."""
    namespaces = mimir_label_values("namespace")

    if raw_json:
        print(json.dumps(namespaces, indent=2))
        return

    print(f"Namespaces: {len(namespaces)}")
    for ns in namespaces:
        print(f"  - {ns}")


def cmd_discover_pods(raw_json: bool = False):
    """Discover pods from Loki (last 24h)."""
    pods = loki_label_values("pod", hours=24)

    if raw_json:
        print(json.dumps(pods, indent=2))
        return

    print(f"Pods (last 24h): {len(pods)}")
    for pod in pods:
        print(f"  - {pod}")


def cmd_rate(service_pattern: str, env: str, hours: int = 1, step: int = 60, raw_json: bool = False):
    """Request rate per service/span (RED - R)."""
    promql = (
        f'sum by(service, span_name) '
        f'(rate(traces_spanmetrics_calls_total{{'
        f'service=~"{service_pattern}", deployment_environment="{env}"'
        f'}}[5m]))'
    )
    data = mimir_query_range(promql, hours=hours, step=step)

    if raw_json:
        print(json.dumps(data, indent=2))
        return

    results = data.get("data", {}).get("result", [])
    print(f"Request rate - {len(results)} series (last {hours}h, env={env})")
    print(f"{'SERVICE':<45} {'SPAN':<50} {'CURRENT RATE':>12}")
    print("-" * 110)
    for r in sorted(results, key=lambda x: float(x["values"][-1][1]) if x["values"] else 0, reverse=True):
        svc = r["metric"].get("service", "?")
        span = r["metric"].get("span_name", "?")[:50]
        val = float(r["values"][-1][1]) if r["values"] else 0
        print(f"  {svc:<43} {span:<50} {val:>10.2f}/s")


def cmd_errors(service_pattern: str, env: str, raw_json: bool = False):
    """Error rate % per service (RED - E)."""
    promql = (
        f'100 * ('
        f'(sum by (service) (rate(traces_spanmetrics_calls_total{{'
        f'service=~"{service_pattern}", deployment_environment="{env}", '
        f'status_code="STATUS_CODE_ERROR"}}[5m])))'
        f' or on(service) '
        f'(0 * sum by (service) (rate(traces_spanmetrics_calls_total{{'
        f'service=~"{service_pattern}", deployment_environment="{env}"}}[5m])))'
        f') / '
        f'sum by (service) (rate(traces_spanmetrics_calls_total{{'
        f'service=~"{service_pattern}", deployment_environment="{env}"}}[5m]))'
    )
    data = mimir_query(promql)

    if raw_json:
        print(json.dumps(data, indent=2))
        return

    results = data.get("data", {}).get("result", [])
    print(f"Error rate - {len(results)} services (env={env})")
    print(f"{'SERVICE':<50} {'ERROR %':>10}")
    print("-" * 62)
    for r in sorted(results, key=lambda x: float(x["value"][1]), reverse=True):
        svc = r["metric"].get("service", "?")
        val = float(r["value"][1])
        indicator = " !!!" if val > 5 else " !" if val > 1 else ""
        print(f"  {svc:<48} {val:>8.2f}%{indicator}")


def cmd_latency(service_pattern: str, env: str, hours: int = 1, step: int = 60, raw_json: bool = False):
    """p90 latency per service/span (RED - D)."""
    promql = (
        f'histogram_quantile(0.9, sum by(service, span_name, le) '
        f'(rate(traces_spanmetrics_latency_bucket{{'
        f'service=~"{service_pattern}", deployment_environment="{env}"'
        f'}}[5m])))'
    )
    data = mimir_query_range(promql, hours=hours, step=step)

    if raw_json:
        print(json.dumps(data, indent=2))
        return

    results = data.get("data", {}).get("result", [])
    print(f"p90 Latency - {len(results)} series (last {hours}h, env={env})")
    print(f"{'SERVICE':<45} {'SPAN':<40} {'p90 (ms)':>10}")
    print("-" * 100)
    for r in sorted(results, key=lambda x: float(x["values"][-1][1]) if x["values"] else 0, reverse=True)[:20]:
        svc = r["metric"].get("service", "?")
        span = r["metric"].get("span_name", "?")[:40]
        val = float(r["values"][-1][1]) if r["values"] else 0
        print(f"  {svc:<43} {span:<40} {val:>8.1f}")


def cmd_lag(consumer_group_pattern: str, raw_json: bool = False):
    """Consumer group lag (Redpanda/Kafka)."""
    promql = (
        f'sum by (redpanda_topic) ('
        f'clamp_min('
        f'max by (redpanda_topic, redpanda_partition) ('
        f'redpanda_kafka_max_offset{{redpanda_namespace="kafka"}} offset 30s'
        f') - on (redpanda_topic, redpanda_partition) '
        f'max by (redpanda_topic, redpanda_partition) ('
        f'redpanda_kafka_consumer_group_committed_offset{{'
        f'redpanda_group=~"{consumer_group_pattern}"}}'
        f'), 0))'
    )
    data = mimir_query(promql)

    if raw_json:
        print(json.dumps(data, indent=2))
        return

    results = data.get("data", {}).get("result", [])
    print(f"Consumer group lag - {len(results)} topics")
    print(f"{'TOPIC':<80} {'LAG':>8}")
    print("-" * 90)
    for r in sorted(results, key=lambda x: float(x["value"][1]), reverse=True):
        topic = r["metric"].get("redpanda_topic", "?")
        lag = int(float(r["value"][1]))
        indicator = " !!!" if lag > 200 else " !" if lag > 100 else ""
        print(f"  {topic:<78} {lag:>6}{indicator}")


def cmd_logs(service_pattern: str, hours: int = 1, limit: int = 100, severity: str = "error", raw_json: bool = False):
    """Fetch logs from Loki."""
    base_selector = f'{{service_name=~"{service_pattern}"}}'

    if severity == "error":
        logql = f'{base_selector} | json | severity_number >= 17'
    elif severity == "warning":
        logql = f'{base_selector} | json | severity_number >= 13'
    else:
        logql = base_selector

    data = loki_query_range(logql, hours=hours, limit=limit)

    if raw_json:
        print(json.dumps(data, indent=2))
        return

    results = data.get("data", {}).get("result", [])
    total_lines = sum(len(s["values"]) for s in results)
    print(f"Logs ({severity}) - {total_lines} lines from {len(results)} streams (last {hours}h)")
    print("-" * 120)

    # Flatten and sort by timestamp
    all_lines = []
    for stream in results:
        svc = stream["stream"].get("service_name", stream["stream"].get("container", "?"))
        for ts_nanos, line in stream["values"]:
            all_lines.append((ts_nanos, svc, line))

    all_lines.sort(key=lambda x: x[0], reverse=True)

    for ts_nanos, svc, line in all_lines[:limit]:
        ts = nanos_to_iso(ts_nanos)
        # Try to extract severity from JSON line
        sev = "?"
        msg = line[:200]
        try:
            parsed = json.loads(line)
            sev = parsed.get("severity", parsed.get("level", "?"))[:5]
            msg = parsed.get("body", parsed.get("message", parsed.get("msg", line)))[:200]
        except (json.JSONDecodeError, AttributeError):
            pass
        print(f"  {ts}  [{sev:<5}] {svc:<35} {msg}")


def cmd_trace(trace_id: str, raw_json: bool = False):
    """Fetch a trace from Tempo."""
    data = tempo_trace(trace_id)

    if raw_json:
        print(json.dumps(data, indent=2))
        return

    # Basic trace summary
    batches = data.get("batches", data.get("resourceSpans", []))
    print(f"Trace {trace_id} - {len(batches)} resource span(s)")
    for batch in batches[:10]:
        resource = batch.get("resource", {})
        attrs = {a["key"]: a.get("value", {}).get("stringValue", "?")
                 for a in resource.get("attributes", [])}
        svc = attrs.get("service.name", "?")
        spans = []
        for scope_spans in batch.get("scopeSpans", batch.get("instrumentationLibrarySpans", [])):
            spans.extend(scope_spans.get("spans", []))
        print(f"  service={svc} spans={len(spans)}")
        for span in spans[:5]:
            name = span.get("name", "?")
            status = span.get("status", {}).get("code", "OK")
            dur_ns = int(span.get("endTimeUnixNano", "0")) - int(span.get("startTimeUnixNano", "0"))
            dur_ms = dur_ns / 1_000_000
            print(f"    {name} [{status}] {dur_ms:.1f}ms")


def cmd_query(promql: str, raw_json: bool = False):
    """Run arbitrary instant PromQL query."""
    data = mimir_query(promql)

    if raw_json:
        print(json.dumps(data, indent=2))
        return

    results = data.get("data", {}).get("result", [])
    print(f"Query results: {len(results)}")
    for r in results[:50]:
        metric = r.get("metric", {})
        value = r.get("value", [None, "?"])[1]
        labels = ", ".join(f'{k}="{v}"' for k, v in metric.items() if k != "__name__")
        name = metric.get("__name__", "")
        print(f"  {name}{{{labels}}}: {value}")


def cmd_query_range(promql: str, hours: int = 1, step: int = 60, raw_json: bool = False):
    """Run arbitrary range PromQL query."""
    data = mimir_query_range(promql, hours=hours, step=step)

    if raw_json:
        print(json.dumps(data, indent=2))
        return

    results = data.get("data", {}).get("result", [])
    print(f"Range query results: {len(results)} series, step={step}s, window={hours}h")
    for r in results[:20]:
        metric = r.get("metric", {})
        values = r.get("values", [])
        labels = ", ".join(f'{k}="{v}"' for k, v in metric.items() if k != "__name__")
        name = metric.get("__name__", "")
        last_val = values[-1][1] if values else "?"
        print(f"  {name}{{{labels}}}: {len(values)} points, latest={last_val}")


def cmd_health():
    """Check endpoint availability."""
    endpoints = [
        ("Mimir", f"{MIMIR_URL}/ready", mimir_headers()),
        ("Loki", f"{LOKI_URL}/ready", loki_headers()),
        ("Tempo", f"{TEMPO_URL}/ready", tempo_headers()),
    ]

    for name, url, headers in endpoints:
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=5) as resp:
                status = resp.status
                print(f"  {name:<8} {url:<70} {status} OK")
        except urllib.error.HTTPError as e:
            print(f"  {name:<8} {url:<70} {e.code} {e.reason}")
        except Exception as e:
            print(f"  {name:<8} {url:<70} FAIL ({e})")


# --- CLI parsing ---

def die(msg: str):
    print(f"ERROR: {msg}", file=sys.stderr)
    sys.exit(1)


def parse_flag(args: list, flag: str, default=None):
    """Extract --flag value from args list, return (value, remaining_args)."""
    try:
        idx = args.index(flag)
        if idx + 1 >= len(args):
            die(f"Missing value for {flag}")
        value = args[idx + 1]
        remaining = args[:idx] + args[idx + 2:]
        return value, remaining
    except ValueError:
        return default, args


def has_flag(args: list, flag: str):
    """Check if flag exists, return (bool, remaining_args)."""
    if flag in args:
        return True, [a for a in args if a != flag]
    return False, args


def main():
    args = sys.argv[1:]

    if not args or args[0] in ("--help", "-h", "help"):
        print(__doc__)
        sys.exit(0)

    # Extract common flags
    env, args = parse_flag(args, "--env", "prod")
    hours, args = parse_flag(args, "--hours", "1")
    hours = int(hours)
    limit, args = parse_flag(args, "--limit", "100")
    limit = int(limit)
    severity, args = parse_flag(args, "--severity", "error")
    step, args = parse_flag(args, "--step", "60")
    step = int(step)
    raw_json, args = has_flag(args, "--json")

    if not args:
        die("No command specified. Use --help for usage.")

    cmd = args[0]

    # --- Discover commands ---
    if cmd == "discover":
        if len(args) < 2:
            die("Usage: discover <services|namespaces|pods> [pattern]")
        subcmd = args[1]
        if subcmd == "services":
            if len(args) < 3:
                die("Usage: discover services <pattern>")
            cmd_discover_services(args[2], raw_json=raw_json)
        elif subcmd == "namespaces":
            cmd_discover_namespaces(raw_json=raw_json)
        elif subcmd == "pods":
            cmd_discover_pods(raw_json=raw_json)
        else:
            die(f"Unknown discover subcommand: {subcmd}")

    # --- RED commands ---
    elif cmd == "rate":
        if len(args) < 2:
            die("Usage: rate <service_pattern> [env]")
        svc_pattern = args[1]
        cmd_env = args[2] if len(args) > 2 else env
        cmd_rate(svc_pattern, cmd_env, hours=hours, step=step, raw_json=raw_json)

    elif cmd == "errors":
        if len(args) < 2:
            die("Usage: errors <service_pattern> [env]")
        svc_pattern = args[1]
        cmd_env = args[2] if len(args) > 2 else env
        cmd_errors(svc_pattern, cmd_env, raw_json=raw_json)

    elif cmd == "latency":
        if len(args) < 2:
            die("Usage: latency <service_pattern> [env]")
        svc_pattern = args[1]
        cmd_env = args[2] if len(args) > 2 else env
        cmd_latency(svc_pattern, cmd_env, hours=hours, step=step, raw_json=raw_json)

    # --- Lag ---
    elif cmd == "lag":
        if len(args) < 2:
            die("Usage: lag <consumer_group_pattern>")
        cmd_lag(args[1], raw_json=raw_json)

    # --- Logs ---
    elif cmd == "logs":
        if len(args) < 2:
            die("Usage: logs <service_pattern>")
        cmd_logs(args[1], hours=hours, limit=limit, severity=severity, raw_json=raw_json)

    # --- Traces ---
    elif cmd == "trace":
        if len(args) < 2:
            die("Usage: trace <trace_id>")
        cmd_trace(args[1], raw_json=raw_json)

    # --- Raw queries ---
    elif cmd == "query":
        if len(args) < 2:
            die("Usage: query <promql>")
        cmd_query(args[1], raw_json=raw_json)

    elif cmd == "query-range":
        if len(args) < 2:
            die("Usage: query-range <promql>")
        cmd_query_range(args[1], hours=hours, step=step, raw_json=raw_json)

    # --- Health ---
    elif cmd == "health":
        cmd_health()

    else:
        die(f"Unknown command: {cmd}. Use --help for usage.")


if __name__ == "__main__":
    main()
