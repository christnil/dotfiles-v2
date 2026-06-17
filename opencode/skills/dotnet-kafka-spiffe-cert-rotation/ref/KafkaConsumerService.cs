using Confluent.Kafka;
using Confluent.Kafka.Extensions.Diagnostics;
using Microsoft.Extensions.Options;

namespace SvenskaSpel.InformativeWarnings.SessionOrchestrator.Infrastructure.Streams.Kafka;

public interface IKafkaConsumerService<TValue> : IDisposable
{
    ConsumeResult<string, TValue>? Consume(TimeSpan timeout, CancellationToken cancellationToken);

    IReadOnlyList<TopicPartition> Assignment { get; }

    void Commit(IReadOnlyCollection<TopicPartitionOffset> offsets);
}

public sealed class KafkaConsumerService<TValue>(
    IKafkaConsumerFactory<TValue> consumerFactory,
    IOptions<KafkaOptions> kafkaOptions,
    ILogger<KafkaConsumerService<TValue>> logger) : IKafkaConsumerService<TValue>
{
    private readonly Lock _gate = new();
    private readonly string _topic = kafkaOptions.Value.SessionTopic;
    private IConsumer<string, TValue>? _consumer;
    private bool _disposed;
    private int _consecutiveSslErrors;

    public IReadOnlyList<TopicPartition> Assignment
    {
        get
        {
            lock (_gate)
            {
                ThrowIfDisposed();
                return GetOrCreateConsumer().Assignment;
            }
        }
    }

    public ConsumeResult<string, TValue>? Consume(TimeSpan timeout, CancellationToken cancellationToken)
    {
        cancellationToken.ThrowIfCancellationRequested();

        lock (_gate)
        {
            ThrowIfDisposed();
            RefreshConsumerOnSslError();

            try
            {
                ConsumeResult<string, TValue>? result = null;

                GetOrCreateConsumer().ConsumeWithInstrumentation(
                    consumeResult => result = consumeResult,
                    ToTimeoutMilliseconds(timeout));

                _consecutiveSslErrors = 0;
                return result;
            }
            catch (ConsumeException ex) when (IsSslError(ex.Error.Code))
            {
                HandleSslFailure(ex);
                return null;
            }
            catch (KafkaException ex) when (IsSslError(ex.Error.Code))
            {
                HandleSslFailure(ex);
                return null;
            }
        }
    }

    public void Commit(IReadOnlyCollection<TopicPartitionOffset> offsets)
    {
        if (offsets.Count == 0)
        {
            return;
        }

        lock (_gate)
        {
            ThrowIfDisposed();
            RefreshConsumerOnSslError();

            var consumer = GetOrCreateConsumer();
            var assignments = consumer.Assignment;
            var assignedOffsets = offsets
                .Where(offset => assignments.Contains(offset.TopicPartition))
                .ToArray();

            if (assignedOffsets.Length == 0)
            {
                return;
            }

            try
            {
                consumer.Commit(assignedOffsets);
            }
            catch (KafkaException ex) when (IsSslError(ex.Error.Code))
            {
                HandleSslFailure(ex);
            }
        }
    }

    public void Dispose()
    {
        lock (_gate)
        {
            if (_disposed)
            {
                return;
            }

            _disposed = true;
            DisposeConsumer(_consumer);
            _consumer = null;
        }
    }

    private void RefreshConsumerOnSslError()
    {
        if (!consumerFactory.HasSslError)
        {
            return;
        }

        HandleSslFailure();
    }

    private void HandleSslFailure(Exception? ex = null)
    {
        _consecutiveSslErrors++;

        if (_consecutiveSslErrors > 1)
        {
            throw new SslException(
                "Kafka consumer hit repeated SSL failures while refreshing certificates.",
                ex);
        }

        logger.LogWarning(
            ex,
            "SSL error detected for Kafka consumer. Recreating consumer for topic {Topic}.",
            _topic);

        DisposeConsumer(_consumer);
        _consumer = null;
    }

    private IConsumer<string, TValue> GetOrCreateConsumer()
    {
        if (_consumer is not null)
        {
            return _consumer;
        }

        _consumer = consumerFactory.CreateConsumer();
        _consumer.Subscribe(_topic);
        logger.LogInformation(
            "Created Kafka consumer for type {ValueType} and subscribed to {Topic}",
            typeof(TValue).Name,
            _topic);
        return _consumer;
    }

    private void DisposeConsumer(IConsumer<string, TValue>? consumer)
    {
        if (consumer is null)
        {
            return;
        }

        try
        {
            consumer.Close();
        }
        catch (Exception ex)
        {
            logger.LogWarning(ex, "Failed to close Kafka consumer cleanly.");
        }
        finally
        {
            consumer.Dispose();
        }
    }

    private static bool IsSslError(ErrorCode errorCode) => errorCode is ErrorCode.Local_Ssl or ErrorCode.Local_Transport;

    private static int ToTimeoutMilliseconds(TimeSpan timeout)
    {
        if (timeout == Timeout.InfiniteTimeSpan)
        {
            return Timeout.Infinite;
        }

        var milliseconds = timeout.TotalMilliseconds;
        if (milliseconds < 0)
        {
            throw new ArgumentOutOfRangeException(nameof(timeout), "Timeout must be non-negative or infinite.");
        }

        return milliseconds > int.MaxValue
            ? int.MaxValue
            : (int)milliseconds;
    }

    private void ThrowIfDisposed()
    {
        ObjectDisposedException.ThrowIf(_disposed, this);
    }
}

internal sealed class SslException(string message, Exception? innerException = null)
    : Exception(message, innerException);
