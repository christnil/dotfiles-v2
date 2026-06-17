using Confluent.Kafka;

namespace SvenskaSpel.InformativeWarnings.SessionOrchestrator.Infrastructure.Streams.Kafka;

public interface IKafkaConsumerFactory<TValue>
{
    IConsumer<string, TValue> CreateConsumer();

    bool HasSslError { get; }
}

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
        var config = consumerConfig;
        logger.LogInformation("Creating fresh consumer with config: {@Config}", config);

        var builder = new ConsumerBuilder<string, TValue>(config);

        if (valueDeserializer != null)
        {
            builder.SetValueDeserializer(valueDeserializer);
        }
        else
        {
            logger.LogWarning("No value deserializer provided for Kafka consumer of type {ValueType}. Using default deserializer.", typeof(TValue).Name);
        }

        builder
            .SetLogHandler((_, message) =>
            {
                if (message.Message.Contains("alert certificate expired"))
                {
                    return;
                }

                var logLevel = message.Level switch
                {
                    SyslogLevel.Emergency or SyslogLevel.Alert or SyslogLevel.Critical or SyslogLevel.Error => LogLevel.Error,
                    SyslogLevel.Warning => LogLevel.Warning,
                    SyslogLevel.Notice or SyslogLevel.Info => LogLevel.Information,
                    _ => LogLevel.Debug
                };

                logger.Log(logLevel, "Kafka: {Message}", message.Message);
            })
            .SetErrorHandler((_, error) =>
            {
                if (error.Code is ErrorCode.Local_Ssl or ErrorCode.Local_Transport)
                {
                    _hasSslError = true;
                    return;
                }

                logger.LogError("Kafka error: {Reason} (Code: {Code}, IsBrokerError: {IsBrokerError})",
                    error.Reason, error.Code, error.IsBrokerError);
            });

        return builder.Build();
    }
}
