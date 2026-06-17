// SvenskaSpelAB

using Confluent.Kafka;
using Confluent.SchemaRegistry;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection.Extensions;
using Microsoft.Extensions.Hosting;
using SvenskaSpel.InformativeWarnings.IwShared;

namespace SvenskaSpel.InformativeWarnings.PromptDataProducer.Hosting;

public static class SvsKafkaHostingExtensions
{
    public static void AddSvsKafkaProducer(this IHostApplicationBuilder builder)
    {
        builder.AddKafkaSchemaRegistryConfig();
        builder.AddKafkaProducerConfig();
    }

    public static void AddKafkaSchemaRegistryConfig(this IHostApplicationBuilder builder,
        Action<SchemaRegistryConfig>? configureSettings = null)
    {
        var section = builder.Configuration.GetSection(KafkaSchemaRegistryOptions.Position);
        var configuration = new SchemaRegistryConfig();
        section.Bind(configuration);
        configureSettings?.Invoke(configuration);

        var isSpiffeEnabled = Environment.GetEnvironmentVariable("SPIFFE_ENABLED") != null;
        if (isSpiffeEnabled && configuration.SslKeystoreLocation != null)
        {
            var spiffeSection = builder.Configuration.GetSection(SpiffeOptions.Position);
            var spiffeConfig = new SpiffeOptions();
            spiffeSection.Bind(spiffeConfig);

            configuration.SslKeystoreLocation = Path.Combine(spiffeConfig.Filepath, spiffeConfig.KeystoreFilename);
            configuration.SslKeystorePassword = spiffeConfig.KeystorePassword;
        }

        // Add base configuration
        builder.Services.TryAddSingleton(configuration);
    }

    public static void AddKafkaProducerConfig(this IHostApplicationBuilder builder,
        Action<ProducerConfig>? configureSettings = null)
    {
        var section = builder.Configuration.GetSection(KafkaProducerOptions.Position);
        var producerConfig = new ProducerConfig();
        section.Bind(producerConfig);
        configureSettings?.Invoke(producerConfig);

        // Add base configuration
        builder.Services.TryAddSingleton(producerConfig);
    }
}

public class KafkaProducerOptions
{
    public const string Position = "Confluent:Kafka:Producer";
}
