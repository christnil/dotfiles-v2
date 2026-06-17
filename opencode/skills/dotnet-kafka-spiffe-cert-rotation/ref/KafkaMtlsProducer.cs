// SvenskaSpelAB

using Confluent.Kafka;
using Confluent.SchemaRegistry;
using Confluent.SchemaRegistry.Serdes;
using Microsoft.Extensions.Logging;

namespace SvenskaSpel.InformativeWarnings.PromptDataProducer.Service.Kafka;

public class KafkaMtlsProducer<TKey, TValue> : IDisposable
{
    private readonly ILogger<KafkaMtlsProducer<TKey, TValue>> _logger;
    private readonly string _name;
    private readonly int _partition;
    private readonly string _topic;
    private readonly ProducerConfig _baseConfig;
    private readonly SchemaRegistryConfig _registryConfig;
    private ISchemaRegistryClient? _registryClient = null;
    private IProducer<TKey, TValue>? _instance = null;
    private readonly Lock _lock = new();
    private DateTimeOffset _lastRestart = DateTimeOffset.MinValue;
    private TimeSpan _restartCooldown = TimeSpan.FromSeconds(10);


    private static readonly string[] SslIndicators = new[]
    {
        "ssl", "tls", "certificate", "expired", "verify", "handshake", "unknown ca"
    };


    public KafkaMtlsProducer(
        string name,
        int partition,
        string topic,
        ProducerConfig baseConfig,
        SchemaRegistryConfig registryConfig,
        ILogger<KafkaMtlsProducer<TKey, TValue>> logger)
    {
        _name = name;
        _partition = partition;
        _topic = topic;
        _baseConfig = baseConfig;
        _registryConfig = registryConfig;
        _logger = logger;
    }

    public IProducer<TKey, TValue> Producer =>
        _instance ?? throw new InvalidOperationException("Producer is not initialized.");

    public void Initialize()
    {
        TryCreateProducer();
    }

    private void TryCreateProducer()
    {
        var now = DateTimeOffset.UtcNow;
        _logger.LogInformation("Try create new Producer at {UtcNow}, last restart was at {Restart}", now, _lastRestart);
        if (now - _lastRestart < _restartCooldown)
        {
            _logger.LogWarning("[1]Suppressing creation of new producer. {Cooldown} s", _restartCooldown.TotalSeconds);
            return;
        }

        lock (_lock)
        {
            now = DateTimeOffset.UtcNow;
            if (now - _lastRestart < _restartCooldown)
            {
                _logger.LogWarning("[2]Suppressing creation of new producer. {Cooldown} s",
                    _restartCooldown.TotalSeconds);
                return;
            }

            _lastRestart = now;
        }

        try
        {
            _logger.LogInformation("Creating new Producer at {Time}", _lastRestart);
            var registryClient = new CachedSchemaRegistryClient(_registryConfig);
            var serializer = new AvroSerializer<TValue>(registryClient);
            var producer = new ProducerBuilder<TKey, TValue>(_baseConfig)
                .SetValueSerializer(serializer)
                .SetLogHandler(LogFromLibKafka)
                .SetErrorHandler(HandleErrorFromLibKafka)
                .Build();

            _logger.LogDebug("Init transactions for partition {0} - {1}", _baseConfig.TransactionalId, _topic);
            producer.InitTransactions(TimeSpan.FromSeconds(30));
            _logger.LogDebug("Transactions are initialized for partition {0} - {1}", _partition, _topic);

            var old = _instance;
            var oldRegistryClient = _registryClient;
            _instance = producer;
            _registryClient = registryClient;

            old?.Flush(TimeSpan.FromSeconds(10));
            old?.Dispose();

            oldRegistryClient?.Dispose();

            _logger.LogInformation("Successfully disposed old Producer.");
        }
        catch (Exception e)
        {
            _logger.LogWarning(e, "Error creating producer");
        }

        _logger.LogInformation("Producer {Name} has been refreshed", _name);
    }

    private void HandleErrorFromLibKafka(IProducer<TKey, TValue> producer, Error error)
    {
        _logger.LogWarning("Error from libkafka: code:{Code}, reason:{Reason}", error.Code, error.Reason);
        bool isSsl =
            error.Code == ErrorCode.Local_Ssl ||
            error.Code == ErrorCode.Local_KeySerialization ||
            error.Code == ErrorCode.Local_Transport ||
            SslIndicators.Any(ind =>
                error.Reason?.IndexOf(ind, StringComparison.OrdinalIgnoreCase) >= 0);
        if (isSsl)
        {
            _ = Task.Delay(TimeSpan.FromMilliseconds(1)).ContinueWith(_ => TryCreateProducer());
        }
    }

    private void LogFromLibKafka(IProducer<TKey, TValue> producer, LogMessage? message)
    {
        if (message == null)
        {
            return;
        }

        switch (message.Level)
        {
            case SyslogLevel.Emergency:
            case SyslogLevel.Alert:
            case SyslogLevel.Critical:
            case SyslogLevel.Error:
                _logger.LogError("[{Client}]: ({Facility}) {Message}", message.Name, message.Facility,
                    message.Message);
                break;
            case SyslogLevel.Warning:
                _logger.LogWarning("[{Client}]: ({Facility}) {Message}", message.Name, message.Facility,
                    message.Message);
                break;
            case SyslogLevel.Notice:
            case SyslogLevel.Info:
                _logger.LogInformation("[{Client}]: ({Facility}) {Message}", message.Name, message.Facility,
                    message.Message);
                break;
            case SyslogLevel.Debug:
            default:
                _logger.LogDebug("[{Client}]: ({Facility}) {Message}", message.Name, message.Facility,
                    message.Message);
                break;
        }
    }

    public void Dispose()
    {
        lock (_lock)
        {
            var old = _instance;
            _instance = null;
            old?.Flush(TimeSpan.FromSeconds(10));
            old?.Dispose();
        }
    }
}
