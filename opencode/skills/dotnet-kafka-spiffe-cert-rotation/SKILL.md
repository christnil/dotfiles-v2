---
name: dotnet-kafka-spiffe-cert-rotation
description: Pattern for building .NET Kafka consumers and producers that handle SPIFFE short-lived certificate rotation — file watching, SSL error recovery, consumer/producer recreation, and Schema Registry PFX keystore generation.
---

## When to Apply

- Setting up a Confluent Kafka .NET consumer or producer that uses SPIFFE-issued short-lived mTLS certificates
- Implementing certificate rotation handling for Kafka clients where cert files are written to disk by an external agent (SPIFFE sidecar)
- Adding Schema Registry mTLS support with PFX keystore derived from PEM cert/key
- Designing SSL error recovery logic for Kafka consumers or producers in .NET
- Reviewing or modifying existing `SpiffeIdentityService`, `KafkaConsumerService`, or `KafkaMtlsProducer` implementations

## Reference Implementations

Full reference files are in the `ref/` directory alongside this skill:

| File | Purpose |
|------|---------|
| `ref/SpiffeOptions.cs` | Options model for SPIFFE paths and keystore password |
| `ref/SpiffeIdentityService.cs` | FileSystemWatcher + PFX generation + identity ready gate |
| `ref/KafkaConsumerFactory.cs` | Consumer builder with SSL error detection and log filtering |
| `ref/KafkaConsumerService.cs` | Consumer wrapper with destroy-and-recreate on SSL error |
| `ref/KafkaHostingExtensions.cs` | DI registration, Schema Registry gating, consumer wiring |
| `ref/KafkaMtlsProducer.cs` | Transactional producer with SSL recovery and cooldown |
| `ref/ProducerHostingExtensions.cs` | Producer DI registration with SPIFFE keystore override |
| `ref/SessionEventHostedService.cs` | BackgroundService that gates on identity before consuming |

## Rules

### Identity Service (SpiffeIdentityService)

1. **Use FileSystemWatcher to detect cert file changes.** Watch the SPIFFE directory (`/run/spiffe` by default) for changes to `client_certificate.pem` and `private_key.pem`. Monitor `LastWrite`, `CreationTime`, `Size`, and `FileName` notify filters.

2. **Debounce file system events by 3 seconds.** SPIFFE sidecars write cert and key files in rapid succession. Use a `_requestReload` flag with a `Task.Delay(3s)` before processing to avoid partial reads.

3. **Generate PFX keystore from PEM files.** The Confluent .NET Schema Registry client requires PFX format (`SslKeystoreLocation`). Convert PEM cert+key to PFX using `X509Certificate2.CreateFromPemFile` + `Export(X509ContentType.Pfx, password)`. Use a random per-instance keystore password (`Guid.NewGuid().ToString("N")`).

4. **Exit the process if PFX creation fails.** Call `Environment.Exit(1)` — the service is unrecoverable without a valid keystore. Kubernetes will restart the pod.

5. **Expose an `IdentityUpdated` event and `IsReady` flag.** Other services gate their startup on `WaitForIdentityReadyAsync()` to ensure certs exist before connecting to Kafka or Schema Registry.

6. **Gate on identity before creating Schema Registry client.** Call `WaitForIdentityReadyAsync` (with timeout) before instantiating `CachedSchemaRegistryClient` so the PFX file is guaranteed to exist.

### Kafka Consumer (SSL Error Recovery)

7. **Detect SSL errors via librdkafka error handler.** In the `ConsumerBuilder.SetErrorHandler`, check for `ErrorCode.Local_Ssl` and `ErrorCode.Local_Transport`. Set a `HasSslError` flag on the factory.

8. **Suppress "alert certificate expired" log messages.** In `SetLogHandler`, filter out messages containing `"alert certificate expired"` — these are expected during rotation and should not pollute logs.

9. **On first SSL error: destroy and recreate the consumer.** The Confluent .NET client re-reads `SslCertificateLocation`/`SslKeyLocation` files from disk on each new connection. Disposing the old consumer and creating a new one picks up fresh certs automatically.

10. **On consecutive SSL errors: throw SslException to trigger pod restart.** Track `_consecutiveSslErrors`. If > 1 consecutive SSL failure occurs without a successful consume in between, throw a dedicated `SslException`. This propagates up to the hosted service and causes a pod restart.

11. **Reset error counter on successful consume.** After any successful `Consume()` call, reset `_consecutiveSslErrors = 0`.

12. **Check `HasSslError` before every Consume and Commit operation.** This catches SSL errors that were detected asynchronously by the error handler between consume calls.

### Kafka Producer (SSL Error Recovery)

13. **Detect SSL errors via both error codes and string matching.** Check `ErrorCode.Local_Ssl`, `ErrorCode.Local_KeySerialization`, `ErrorCode.Local_Transport`, AND scan `error.Reason` for indicators: `"ssl"`, `"tls"`, `"certificate"`, `"expired"`, `"verify"`, `"handshake"`, `"unknown ca"` (case-insensitive).

14. **Schedule producer recreation with cooldown on SSL error.** Use `Task.Delay` + `ContinueWith` to avoid blocking the error handler callback. Enforce a 10-second cooldown between producer recreations to prevent thrashing.

15. **Recreate the entire transactional producer on cert rotation.** Build a new `ProducerBuilder`, call `InitTransactions`, swap the instance, then flush and dispose the old producer. Also dispose and recreate the `CachedSchemaRegistryClient`.

16. **Use double-checked locking with timestamp for cooldown.** Check `DateTimeOffset.UtcNow - _lastRestart < _restartCooldown` both outside and inside the lock to prevent concurrent recreations.

### Configuration (Helm/Deployment)

17. **Set `SecurityProtocol: Ssl` in production Kafka config.** Consumer/producer config must use SSL protocol (not SASL_SSL) for SPIFFE mTLS.

18. **Point consumer `SslCertificateLocation` and `SslKeyLocation` to PEM files.** These are the raw SPIFFE-written PEM files — librdkafka reads them directly from disk on each new connection.

19. **Point Schema Registry `SslKeystoreLocation` to PFX file.** The Schema Registry HTTP client uses the PFX keystore generated by `SpiffeIdentityService`.

20. **Use system CA store for `SslCaLocation`.** Set to `/etc/ssl/certs/ca-certificates.crt` — the SPIFFE CA is added to the system trust store by the sidecar or init container.

21. **Disable SPIFFE/mTLS for non-production environments.** Use `SPIFFE_ENABLED` environment variable to conditionally enable the identity service. Review/dev environments using Redpanda without mTLS should skip all cert-related logic.

## Architecture Diagram

```
SPIFFE Sidecar → writes PEM files → /run/spiffe/
                                        │
                     ┌──────────────────┤
                     ▼                  ▼
         client_certificate.pem    private_key.pem
                     │
                     ▼
         SpiffeIdentityService (FileSystemWatcher)
           - debounce 3s
           - generate client_certificate.pfx
           - fire IdentityUpdated event
                     │
         ┌───────────┼───────────┐
         ▼           ▼           ▼
   Consumer     Producer    Schema Registry
   (PEM direct) (PEM direct) (PFX keystore)
         │           │
         ▼           ▼
   On SSL error:  On SSL error:
   recreate       recreate with
   consumer       10s cooldown
```

## Key Design Decisions

- **librdkafka reads PEM files on each new connection** — no need to pass cert bytes in-memory. Consumer/producer recreation is sufficient to pick up rotated certs.
- **Schema Registry requires PFX** — the Confluent .NET `CachedSchemaRegistryClient` does not support PEM paths directly for client auth; PFX conversion is mandatory.
- **Single recreation attempt before escalation** — consumers get one chance to recover; if the second attempt also fails, it means certs are fundamentally broken and a pod restart is the correct escalation.
- **Producers use string-matching heuristics** — librdkafka error reasons are not structured; defensive string matching catches cert issues that may not map cleanly to `ErrorCode.Local_Ssl`.
- **`SPIFFE_ENABLED` env var as feature toggle** — allows the same codebase to run in local/review environments (Redpanda without mTLS) and production (Kafka with SPIFFE mTLS).

## Inline Examples

### SpiffeOptions (options model)

```csharp
public class SpiffeOptions
{
    public const string Position = "InformativeWarnings:Identity";

    public string Filepath { get; init; } = "/run/spiffe";
    public string PrivateKeyFilename { get; init; } = "private_key.pem";
    public string ClientCertificateFilename { get; init; } = "client_certificate.pem";
    public string KeystoreFilename { get; init; } = "client_certificate.pfx";
    public string KeystorePassword { get; init; } = Guid.NewGuid().ToString("N");
}
```

### FileSystemWatcher setup (from SpiffeIdentityService)

```csharp
public void MonitorIdentity()
{
    if (!Directory.Exists(_path)) return;

    _watcher?.Dispose();
    var watcher = new FileSystemWatcher(_path, "*")
    {
        NotifyFilter = NotifyFilters.LastWrite | NotifyFilters.CreationTime
                       | NotifyFilters.Size | NotifyFilters.FileName
    };
    watcher.Changed += HandleFileSystemUpdate;
    watcher.Created += HandleFileSystemUpdate;
    watcher.Renamed += HandleFileSystemUpdate;
    watcher.Error += (_, args) => _logger.LogError(args.GetException(), "File watcher failed");
    watcher.IncludeSubdirectories = false;
    watcher.EnableRaisingEvents = true;
    _watcher = watcher;

    // If files already exist, trigger initial load
    string[] targets = [
        Path.Combine(_path, _clientCertificateFilename),
        Path.Combine(_path, _privateKeyFilename)
    ];
    if (targets.Any(File.Exists))
    {
        HandleFileSystemUpdate(this,
            new FileSystemEventArgs(WatcherChangeTypes.Changed, _path, _clientCertificateFilename));
    }
}
```

### Debounced reload with PFX generation

```csharp
public void HandleFileSystemUpdate(object sender, FileSystemEventArgs e)
{
    var targets = new HashSet<string>(StringComparer.OrdinalIgnoreCase)
    {
        Path.Combine(_path, _clientCertificateFilename),
        Path.Combine(_path, _privateKeyFilename)
    };

    if (targets.Contains(e.FullPath))
    {
        lock (_reloadLock)
        {
            if (_requestReload) return;
            _requestReload = true;
            _ = RequestIdentityReloadAsync();
        }
    }
}

private async Task RequestIdentityReloadAsync()
{
    await Task.Delay(TimeSpan.FromSeconds(3)).ConfigureAwait(false);
    CreatePfxCertificate();
    IsReady = true;
    IdentityUpdated?.Invoke(this, EventArgs.Empty);
    lock (_reloadLock) { _requestReload = false; }
}

private void CreatePfxCertificate()
{
    try
    {
        using var cert = X509Certificate2.CreateFromPemFile(
            certPemFilePath: Path.Combine(_path, _clientCertificateFilename),
            keyPemFilePath: Path.Combine(_path, _privateKeyFilename));

        var pfxBytes = cert.Export(X509ContentType.Pfx, _keystorePassword);
        File.WriteAllBytes(Path.Combine(_path, _keystoreFilename), pfxBytes);
    }
    catch (Exception e)
    {
        _logger.LogError(e, "Failed to write PFX certificate");
        Environment.Exit(1); // Unrecoverable — let Kubernetes restart
    }
}
```

### Consumer factory with SSL error detection

```csharp
public class KafkaConsumerFactory<TValue>(
    ConsumerConfig consumerConfig,
    ILogger<KafkaConsumerFactory<TValue>> logger,
    IDeserializer<TValue>? valueDeserializer = null)
    : IKafkaConsumerFactory<TValue>
{
    private volatile bool _hasSslError;
    public bool HasSslError => _hasSslError;

    public IConsumer<string, TValue> CreateConsumer()
    {
        _hasSslError = false;
        var builder = new ConsumerBuilder<string, TValue>(consumerConfig);

        if (valueDeserializer != null)
            builder.SetValueDeserializer(valueDeserializer);

        builder
            .SetLogHandler((_, message) =>
            {
                // Suppress expected cert-expired alerts during rotation
                if (message.Message.Contains("alert certificate expired"))
                    return;
                // ... normal log mapping ...
            })
            .SetErrorHandler((_, error) =>
            {
                if (error.Code is ErrorCode.Local_Ssl or ErrorCode.Local_Transport)
                {
                    _hasSslError = true;
                    return;
                }
                logger.LogError("Kafka error: {Reason} (Code: {Code})", error.Reason, error.Code);
            });

        return builder.Build();
    }
}
```

### Consumer service with destroy-and-recreate

```csharp
public ConsumeResult<string, TValue>? Consume(TimeSpan timeout, CancellationToken ct)
{
    ct.ThrowIfCancellationRequested();
    lock (_gate)
    {
        ThrowIfDisposed();
        RefreshConsumerOnSslError();  // Check async SSL flag

        try
        {
            ConsumeResult<string, TValue>? result = null;
            GetOrCreateConsumer().ConsumeWithInstrumentation(
                consumeResult => result = consumeResult,
                ToTimeoutMilliseconds(timeout));
            _consecutiveSslErrors = 0;  // Reset on success
            return result;
        }
        catch (ConsumeException ex) when (IsSslError(ex.Error.Code))
        {
            HandleSslFailure(ex);
            return null;
        }
    }
}

private void HandleSslFailure(Exception? ex = null)
{
    _consecutiveSslErrors++;
    if (_consecutiveSslErrors > 1)
    {
        throw new SslException(
            "Kafka consumer hit repeated SSL failures while refreshing certificates.", ex);
    }
    // First failure: destroy consumer, next call will create a fresh one
    DisposeConsumer(_consumer);
    _consumer = null;
}

private static bool IsSslError(ErrorCode code) =>
    code is ErrorCode.Local_Ssl or ErrorCode.Local_Transport;
```

### Producer SSL error handler with cooldown recreation

```csharp
private static readonly string[] SslIndicators =
    ["ssl", "tls", "certificate", "expired", "verify", "handshake", "unknown ca"];

private void HandleErrorFromLibKafka(IProducer<TKey, TValue> producer, Error error)
{
    bool isSsl =
        error.Code == ErrorCode.Local_Ssl ||
        error.Code == ErrorCode.Local_KeySerialization ||
        error.Code == ErrorCode.Local_Transport ||
        SslIndicators.Any(ind =>
            error.Reason?.IndexOf(ind, StringComparison.OrdinalIgnoreCase) >= 0);

    if (isSsl)
    {
        // Non-blocking: schedule recreation with cooldown
        _ = Task.Delay(TimeSpan.FromMilliseconds(1))
            .ContinueWith(_ => TryCreateProducer());
    }
}

private void TryCreateProducer()
{
    var now = DateTimeOffset.UtcNow;
    if (now - _lastRestart < _restartCooldown) return; // 10s cooldown

    lock (_lock)
    {
        now = DateTimeOffset.UtcNow;
        if (now - _lastRestart < _restartCooldown) return;
        _lastRestart = now;
    }

    var registryClient = new CachedSchemaRegistryClient(_registryConfig);
    var producer = new ProducerBuilder<TKey, TValue>(_baseConfig)
        .SetValueSerializer(new AvroSerializer<TValue>(registryClient))
        .SetLogHandler(LogFromLibKafka)
        .SetErrorHandler(HandleErrorFromLibKafka)
        .Build();

    producer.InitTransactions(TimeSpan.FromSeconds(30));

    var old = _instance;
    var oldRegistry = _registryClient;
    _instance = producer;
    _registryClient = registryClient;

    old?.Flush(TimeSpan.FromSeconds(10));
    old?.Dispose();
    oldRegistry?.Dispose();
}
```

### DI registration with identity gate

```csharp
public static void AddCertificateAwareKafkaConsumer(this IHostApplicationBuilder builder)
{
    // Bind consumer config from appsettings/Helm
    var consumerConfig = new ConsumerConfig();
    builder.Configuration.GetSection("Confluent:Kafka:Consumer").Bind(consumerConfig);

    // Schema Registry with SPIFFE PFX override
    var schemaRegistryConfig = new SchemaRegistryConfig();
    builder.Configuration.GetSection("Confluent:Kafka:Registry").Bind(schemaRegistryConfig);

    if (Environment.GetEnvironmentVariable("SPIFFE_ENABLED") != null)
    {
        var spiffeConfig = new SpiffeOptions();
        builder.Configuration.GetSection(SpiffeOptions.Position).Bind(spiffeConfig);
        schemaRegistryConfig.SslKeystoreLocation =
            Path.Combine(spiffeConfig.Filepath, spiffeConfig.KeystoreFilename);
        schemaRegistryConfig.SslKeystorePassword = spiffeConfig.KeystorePassword;
    }

    // Gate Schema Registry client creation on identity readiness
    builder.Services.AddSingleton<ISchemaRegistryClient>(sp =>
    {
        var service = sp.GetRequiredService<SpiffeIdentityService>();
        service.WaitForIdentityReadyAsync(CancellationToken.None).Wait(TimeSpan.FromSeconds(30));
        return new CachedSchemaRegistryClient(schemaRegistryConfig);
    });

    builder.Services.AddSingleton(consumerConfig);
    builder.Services.AddSingleton<IKafkaConsumerFactory<T>, KafkaConsumerFactory<T>>();
    builder.Services.AddSingleton<IKafkaConsumerService<T>, KafkaConsumerService<T>>();
}
```

### BackgroundService startup gate

```csharp
public sealed class SessionEventHostedService(
    ISessionOrchestrationService orchestrationService,
    SpiffeIdentityService identityService,
    ILogger<SessionEventHostedService> logger) : BackgroundService
{
    protected override async Task ExecuteAsync(CancellationToken stoppingToken)
    {
        // Block until SPIFFE certs are ready
        await identityService.WaitForIdentityReadyAsync(stoppingToken).ConfigureAwait(false);
        logger.LogInformation("Starting session orchestration service");
        await orchestrationService.RunAsync(stoppingToken).ConfigureAwait(false);
    }
}
```

### Helm configuration (appsettings via _helpers.tpl)

```json
{
  "Confluent": {
    "Kafka": {
      "Consumer": {
        "BootstrapServers": "broker1:9093,broker2:9093",
        "GroupId": "my-group-prod",
        "SecurityProtocol": "Ssl",
        "SslCaLocation": "/etc/ssl/certs/ca-certificates.crt",
        "SslCertificateLocation": "/run/spiffe/client_certificate.pem",
        "SslKeyLocation": "/run/spiffe/private_key.pem",
        "AutoOffsetReset": "Earliest",
        "EnableAutoCommit": false
      },
      "Registry": {
        "Url": "https://schema-registry:8081",
        "SslCaLocation": "/etc/ssl/certs/ca-certificates.crt",
        "SslKeystoreLocation": "/run/spiffe/client_certificate.pfx",
        "SslKeystorePassword": "overridden-at-runtime"
      }
    }
  },
  "InformativeWarnings": {
    "Identity": {
      "Filepath": "/run/spiffe",
      "PrivateKeyFilename": "private_key.pem",
      "ClientCertificateFilename": "client_certificate.pem",
      "KeystoreFilename": "client_certificate.pfx"
    }
  }
}
```

## References

- Source implementation: `informative-warnings` monorepo (Svenska Spel CareTech)
- Confluent .NET client docs: https://docs.confluent.io/platform/current/clients/confluent-kafka-dotnet/
- SPIFFE specification: https://spiffe.io/docs/latest/spiffe-about/overview/
