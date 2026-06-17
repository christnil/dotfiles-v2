---
name: caretech-uptime-gauge
description: Add the CareTech observability_info uptime gauge and OpenTelemetry/Prometheus infrastructure to a .NET microservice — static service class, OTel hosting extension, Prometheus endpoint, Helm env vars, and network policy.
---

## When to Apply

- Adding a new .NET microservice to a CareTech monorepo that needs standard observability.
- Adding the `observability_info` gauge to an existing service that lacks it.
- Setting up OpenTelemetry (tracing, metrics, logging) with Prometheus scraping in a CareTech service.
- Reviewing a service for missing uptime gauge or telemetry infrastructure.

## Rules

1. **Create a static service metadata class** named `<ServiceName>Service` (e.g., `WorkerService`). It must:
   - Define `public const string ActivitySourceName` using the pattern `"SvenskaSpel.<Product>.<ServicePascalCase>"`.
   - Define `public static readonly string Name` as the kebab-case service name (e.g., `"worker"`).
   - Resolve `Version` from env var `SVS_APPLICATION_VERSION`, falling back to the entry assembly version.
   - Resolve `Namespace` from env var `CLUSTER_NAMESPACE`, defaulting to `"none"`.
   - Resolve `Environment` from env var `DEPLOYMENT_ENVIRONMENT`, falling back to `DOTNET_ENVIRONMENT`, then `"production"`.
   - Create an `ActivitySource` using `ActivitySourceName` and the resolved version.
   - Create a `Meter` using `ActivitySourceName` and the resolved version.

2. **Register an `observability_info` observable gauge** on the `Meter` in the static constructor or factory method. It must:
   - Return `new Measurement<int>(1, attributes)` — always `1`.
   - Set `unit: "1"` and `description: "Instance information"`.
   - Include these attribute tags: `service.name`, `service.version`, `deployment.environment`, `namespace`, `microservice`.
   - The `microservice` tag must be the product-level name (e.g., `"informative-warnings"`), not the individual service name.

3. **Guard gauge creation on version availability.** If the resolved version is null or empty, skip `Meter` and gauge creation — do not throw.

4. **Create an OpenTelemetry hosting extension** class `SvsOpenTelemetryHostingExtensions` with a method `AddOpenTelemetryServices(this IServiceCollection)` that configures:
   - **Resource:** service name, version, `deployment.environment`, `namespace` attributes.
   - **Logging:** `IncludeScopes = true`, `IncludeFormattedMessage = true`, OTLP exporter.
   - **Tracing:** ASP.NET Core instrumentation (filter out `/health` paths), HTTP client instrumentation, the service's `ActivitySource`, OTLP exporter.
   - **Metrics:** process instrumentation, runtime instrumentation, ASP.NET Core instrumentation, the service's `Meter` (via `AddMeter(ActivitySourceName)`), Prometheus exporter (`AddPrometheusExporter()`), OTLP exporter.

5. **Register the OpenTelemetry services in `Program.cs`** by calling `builder.Services.AddOpenTelemetryServices()`.

6. **Map health and metrics endpoints in `Program.cs`:**
   - `app.MapHealthChecks("/health");`
   - `app.MapPrometheusScrapingEndpoint("/metrics");`

7. **Add the required NuGet packages** to the service `.csproj`:
   - `OpenTelemetry`
   - `OpenTelemetry.Api`
   - `OpenTelemetry.Exporter.OpenTelemetryProtocol`
   - `OpenTelemetry.Exporter.Prometheus.AspNetCore`
   - `OpenTelemetry.Extensions.Hosting`
   - `OpenTelemetry.Instrumentation.AspNetCore`
   - `OpenTelemetry.Instrumentation.Http`
   - `OpenTelemetry.Instrumentation.Process`
   - `OpenTelemetry.Instrumentation.Runtime`

8. **Set Helm chart deployment env vars** for the gauge's environment resolution:
   ```yaml
   env:
     - name: DEPLOYMENT_ENVIRONMENT
       value: {{ default .Values.global.env "" }}
     - name: CLUSTER_NAMESPACE
       value: {{ .Release.Namespace }}
     - name: OTEL_EXPORTER_OTLP_PROTOCOL
       value: "http/protobuf"
     - name: OTEL_METRIC_EXPORT_INTERVAL
       value: "10000"
     - name: DOTNET_SYSTEM_NET_HTTP_ENABLEACTIVITYPROPAGATION
       value: "true"
     - name: OTEL_EXPORTER_OTLP_ENDPOINT
       value: {{ coalesce .Values.observability.otlpEndpoint .Values.global.observability.otlpEndpoint .Values.observability.defaultOtlpEndpoint | quote }}
   ```

9. **Add a CiliumNetworkPolicy for Prometheus scraping** in the Helm chart (`network-policy-metrics.yaml`). It must allow:
   - **Ingress** from `app.kubernetes.io/name: collector-with-ta-collector` on ports `9115` and `8080`.
   - **Egress** to the OTLP endpoint (FQDN-resolved, TCP).
   - **Egress** to in-cluster `opentelemetry` namespace pods (`otel-collector` / `opentelemetry-collector`) on the OTLP port.
   - **DNS egress** to `kube-dns` and `node-local-dns` on port 53 (UDP+TCP).

10. **Do not hardcode environment or version strings.** Always resolve from environment variables with sensible defaults.

## Examples

### Service Metadata Class (Recommended Pattern)

```csharp
using System.Diagnostics;
using System.Diagnostics.Metrics;

namespace SvenskaSpel.MyProduct.MyService;

public static class MyServiceService
{
    public const string ActivitySourceName = "SvenskaSpel.MyProduct.MyService";
    public static readonly string Name = "my-service";

    public static readonly string Namespace =
        System.Environment.GetEnvironmentVariable("CLUSTER_NAMESPACE") ?? "none";

    public static readonly string Environment = ResolveEnvironment();

    public static string? Version => ResolveVersion();

    public static ActivitySource ActivitySource { get; } = new(ActivitySourceName, Version);
    public static Meter? Meter { get; } = CreateMeter();

    private static string ResolveEnvironment()
    {
        var env = System.Environment.GetEnvironmentVariable("DEPLOYMENT_ENVIRONMENT");
        if (!string.IsNullOrEmpty(env)) return env;
        return System.Environment.GetEnvironmentVariable("DOTNET_ENVIRONMENT") ?? "production";
    }

    private static string? ResolveVersion()
    {
        var version = System.Environment.GetEnvironmentVariable("SVS_APPLICATION_VERSION");
        if (!string.IsNullOrEmpty(version)) return version;
        return System.Reflection.Assembly.GetEntryAssembly()?.GetName().Version?.ToString();
    }

    private static Meter? CreateMeter()
    {
        var version = Version;
        if (string.IsNullOrEmpty(version)) return null;

        var attributes = new Dictionary<string, object?>
        {
            { "service.name", Name },
            { "service.version", version },
            { "deployment.environment", Environment },
            { "namespace", Namespace },
            { "microservice", "my-product" }  // product-level name
        };

        var meter = new Meter(ActivitySourceName, version);
        meter.CreateObservableGauge("observability_info", () =>
                new Measurement<int>(1, attributes!),
            unit: "1",
            description: "Instance information"
        );
        return meter;
    }
}
```

### OpenTelemetry Hosting Extension

```csharp
using OpenTelemetry.Logs;
using OpenTelemetry.Metrics;
using OpenTelemetry.Resources;
using OpenTelemetry.Trace;

public static class SvsOpenTelemetryHostingExtensions
{
    public static void AddOpenTelemetryServices(this IServiceCollection services)
    {
        services.Configure<OpenTelemetryLoggerOptions>(opt =>
            {
                opt.IncludeScopes = true;
                opt.IncludeFormattedMessage = true;
            })
            .AddOpenTelemetry()
            .ConfigureResource(builder =>
                builder.AddService(
                    MyServiceService.Name,
                    serviceVersion: MyServiceService.Version)
                .AddAttributes(new Dictionary<string, object>
                {
                    { "deployment.environment", MyServiceService.Environment },
                    { "service.name", MyServiceService.Name },
                    { "service.version", MyServiceService.Version ?? "unknown" },
                    { "namespace", MyServiceService.Namespace }
                }))
            .WithTracing(builder =>
                builder
                    .AddAspNetCoreInstrumentation(options =>
                    {
                        options.Filter = httpContext =>
                        {
                            var path = httpContext.Request.Path.Value;
                            return path != null && !path.Contains("/health");
                        };
                    })
                    .AddHttpClientInstrumentation()
                    .AddSource(MyServiceService.ActivitySourceName)
                    .AddOtlpExporter())
            .WithMetrics(builder =>
                builder
                    .AddProcessInstrumentation()
                    .AddRuntimeInstrumentation()
                    .AddAspNetCoreInstrumentation()
                    .AddMeter(MyServiceService.ActivitySourceName)
                    .AddPrometheusExporter()
                    .AddOtlpExporter())
            .WithLogging(builder =>
                builder.AddOtlpExporter());
    }
}
```

### Program.cs Registration

```csharp
// In Program.cs — after builder setup:
builder.Services.AddOpenTelemetryServices();
builder.Services.AddHealthChecks();

// After app.Build():
app.MapHealthChecks("/health");
app.MapPrometheusScrapingEndpoint("/metrics");
```

## References

- Implementation examples in this monorepo:
  - `src/worker/WorkerService.cs` (cleanest factored example)
  - `src/notifier/NotifierService.cs`
  - `src/prompt-api/PromptApiService.cs`
  - `src/prompt-data-producer/PromptDataProducerService.cs`
  - `src/session-orchestrator/SessionOrchestratorService.cs`
- OpenTelemetry hosting extension: `src/*/Hosting/SvsOpenTelemetryHostingExtensions.cs`
- Helm network policy: `charts/*/templates/network-policy-metrics.yaml`
- Helm deployment env vars: `charts/*/templates/deployment.yaml`
