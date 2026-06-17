---
name: cilium-titan-network-policy
description: Rules for configuring CiliumNetworkPolicy egress to on-prem Titan Kafka/Redpanda clusters (FQDN-based, per-port, with DNS resolution) in SpelTech Helm charts.
---

## When to Apply

- Creating or modifying Helm chart network policies for services that connect to Titan on-prem Kafka/Redpanda brokers.
- Adding a new service that needs egress to `tkftitan*.test.svenskaspel.se` (test) or `kftitan*.vby.svenskaspel.se` (production).
- Reviewing CiliumNetworkPolicy templates that use `toFQDNs` for on-prem hosts.
- Troubleshooting connectivity issues between Kubernetes pods and Titan brokers or Schema Registry.

## Rules

1. **Use CiliumNetworkPolicy, not standard NetworkPolicy.** All network policies must use `apiVersion: cilium.io/v2`, `kind: CiliumNetworkPolicy`. Standard Kubernetes `NetworkPolicy` is not used in this environment.

2. **Scope each policy to the app's pods.** Use `endpointSelector.matchLabels` with the chart's selector labels (e.g., `{{ include "<chart>.selectorLabels" . | nindent 6 }}`) so the policy only applies to the service's own pods.

3. **Always include DNS resolution egress.** FQDN-based rules (`toFQDNs`) require DNS lookups to succeed first. Every policy that uses `toFQDNs` must include a DNS egress rule targeting both `kube-dns` and `node-local-dns` in `kube-system`:
   ```yaml
   - toEndpoints:
       - matchLabels:
           "k8s:io.kubernetes.pod.namespace": kube-system
           "k8s:k8s-app": kube-dns
       - matchLabels:
           "k8s:io.kubernetes.pod.namespace": kube-system
           "k8s:k8s-app": node-local-dns
     toPorts:
       - ports:
           - port: "53"
             protocol: ANY
         rules:
           dns:
             - matchPattern: "*"
   ```
   This DNS rule **must appear before** the `toFQDNs` rules in the egress list.

4. **Use `toFQDNs` with `matchPattern` for on-prem hosts.** Do not use IP-based CIDR rules for Titan nodes. Use FQDN matching so the policy resolves correctly even if IPs change:
   ```yaml
   - toFQDNs:
       - matchPattern: "tkftitan01.test.svenskaspel.se"
     toPorts:
       - ports:
           - port: "9093"
   ```

5. **Open only the ports each FQDN actually needs.** Titan nodes serve two roles on different ports:
   - **Kafka bootstrap**: port `9093`
   - **Schema Registry**: port `8081`

   If a host appears in both `kafka.bootstrapServers` and `kafka.schemaRegistry.urls`, open both ports. If it appears in only one, open only that port. Do not blanket-open both ports for all hosts.

6. **Extract FQDNs dynamically from values.** Do not hardcode FQDNs in the policy template. Parse them from `kafka.bootstrapServers` (strip the `:port` suffix) and `kafka.schemaRegistry.urls` (strip `https://` prefix and `:port` suffix). Deduplicate the merged set before generating rules.

7. **Generate one egress rule per unique FQDN.** Each FQDN gets its own `toFQDNs` block with only the ports it needs. Do not combine multiple FQDNs into a single rule.

8. **Separate concerns into distinct CiliumNetworkPolicy resources.** Use separate policy files for:
   - **Titan on-prem egress** — FQDN-based rules for Kafka brokers and Schema Registry.
   - **Intra-namespace communication** — open ingress/egress between pods in the same namespace.
   - **Metrics / OpenTelemetry egress** — egress to OTel collector, DNS, and mTLS egress gateway.

   Do not combine unrelated egress destinations into a single policy.

9. **Include a description field.** Every CiliumNetworkPolicy must have a `spec.description` string explaining what traffic it allows and on which ports (e.g., `"Open traffic to red-panda OnPrem. 9093=redpanda,8081=SchemaRegistry"`).

10. **Use standard Helm metadata.** Include `namespace: {{ .Release.Namespace }}` and the chart's standard labels (`{{ include "<chart>.labels" . | nindent 4 }}`).

## Titan Host Naming

| Environment | Kafka FQDN pattern | Schema Registry URL pattern |
|-------------|--------------------|-----------------------------|
| Test | `tkftitan01-07.test.svenskaspel.se:9093` | `https://tkftitan01-07.test.svenskaspel.se:8081` |
| Production | `kftitan01-07.vby.svenskaspel.se:9093` | `https://kftitan01-07.vby.svenskaspel.se:8081` |

## Examples

### Titan FQDN egress — dynamic template pattern

```yaml
apiVersion: cilium.io/v2
kind: CiliumNetworkPolicy
metadata:
  name: {{ include "my-service.fullname" . }}-titan-fqdn-egress
  namespace: {{ .Release.Namespace }}
  labels:
    {{- include "my-service.labels" . | nindent 4 }}
spec:
  description: "Egress to Titan on-prem. 9093=Kafka, 8081=SchemaRegistry"
  endpointSelector:
    matchLabels:
      {{- include "my-service.selectorLabels" . | nindent 6 }}
  egress:
    # 1. DNS resolution (must come first)
    - toEndpoints:
        - matchLabels:
            "k8s:io.kubernetes.pod.namespace": kube-system
            "k8s:k8s-app": kube-dns
        - matchLabels:
            "k8s:io.kubernetes.pod.namespace": kube-system
            "k8s:k8s-app": node-local-dns
      toPorts:
        - ports:
            - port: "53"
              protocol: ANY
          rules:
            dns:
              - matchPattern: "*"
    # 2. Per-FQDN egress rules (dynamically generated)
    {{- range $fqdn, $_ := $allFQDNs }}
    - toFQDNs:
        - matchPattern: {{ $fqdn | quote }}
      toPorts:
        - ports:
            # only include ports this FQDN actually serves
            - port: "9093"   # if bootstrap server
            - port: "8081"   # if schema registry
    {{- end }}
```

### Don't: hardcode FQDNs in the template

```yaml
# BAD — hardcoded hosts break when nodes are added/removed
- toFQDNs:
    - matchPattern: "tkftitan01.test.svenskaspel.se"
    - matchPattern: "tkftitan02.test.svenskaspel.se"
```

### Don't: use IP-based CIDR rules

```yaml
# BAD — IPs can change; use FQDN matching instead
- toCIDR:
    - 10.0.1.50/32
```

### Don't: combine Titan egress with metrics egress

```yaml
# BAD — mixing concerns makes policies hard to reason about
spec:
  egress:
    - toFQDNs: [...]        # Titan
    - toEndpoints: [...]     # OTel collector
    - toEndpoints: [...]     # mTLS gateway
```

## References

- Reference implementation: `charts/argon-mapper/templates/network-policy-titan-onprem.yaml` in `caretech-spendlimitsystem`
- Companion policies: `network-policy-namespace.yaml`, `network-policy-metrics.yaml`
- Titan node configuration: `charts/argon-mapper/values.yaml` (`kafka.bootstrapServers`, `kafka.schemaRegistry.urls`)
- [Cilium CiliumNetworkPolicy docs](https://docs.cilium.io/en/stable/network/kubernetes/policy/#ciliumnetworkpolicy)
- [Cilium DNS-based policies](https://docs.cilium.io/en/stable/security/policy/language/#dns-based)
