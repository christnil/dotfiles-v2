using System.ComponentModel.DataAnnotations;
using Confluent.Kafka;
using Confluent.Kafka.SyncOverAsync;
using Confluent.SchemaRegistry;
using Confluent.SchemaRegistry.Serdes;
using Microsoft.Extensions.Options;
using SvenskaSpel.InformativeWarnings.IwShared;
using SvenskaSpel.InformativeWarnings.IwShared.Services;

namespace SvenskaSpel.InformativeWarnings.SessionOrchestrator.Hosting;

public static class SvsKafkaHostingExtensions
{
    public static void AddCertificateAwareKafkaConsumer(this IHostApplicationBuilder builder)
    {
        builder.Services.AddOptions<KafkaOptions>()
            .BindConfiguration(KafkaOptions.Position)
            .ValidateDataAnnotations()
            .ValidateOnStart();

        var consumerSection = builder.Configuration.GetSection(KafkaConsumerOptions.Position);
        var consumerConfig = new ConsumerConfig();
        consumerSection.Bind(consumerConfig);

        var schemaSection = builder.Configuration.GetSection(KafkaSchemaRegistryOptions.Position);
        var schemaRegistryConfig = new SchemaRegistryConfig();
        schemaSection.Bind(schemaRegistryConfig);

        // Register schema registry client
        var isSpiffeEnabled = Environment.GetEnvironmentVariable("SPIFFE_ENABLED") != null;
        if (isSpiffeEnabled)
        {
            var spiffeSection = builder.Configuration.GetSection(SpiffeOptions.Position);
            var spiffeConfig = new SpiffeOptions();
            spiffeSection.Bind(spiffeConfig);

            schemaRegistryConfig.SslKeystoreLocation = Path.Combine(spiffeConfig.Filepath, spiffeConfig.KeystoreFilename);
            schemaRegistryConfig.SslKeystorePassword = spiffeConfig.KeystorePassword;
        }

        builder.Services.AddSingleton<ISchemaRegistryClient>(sp =>
        {
            var service = sp.GetRequiredService<SpiffeIdentityService>();
            service.WaitForIdentityReadyAsync(CancellationToken.None).Wait(TimeSpan.FromSeconds(30));
            return new CachedSchemaRegistryClient(schemaRegistryConfig);
        });

        // Register deserializer (example uses Avro — adapt to your schema type)
        // builder.Services.AddSingleton<IDeserializer<YourType>>(sp =>
        // {
        //     var schemaClient = sp.GetRequiredService<ISchemaRegistryClient>();
        //     return new AvroDeserializer<YourType>(schemaClient).AsSyncOverAsync();
        // });

        // Add base consumer configuration
        builder.Services.AddSingleton<ConsumerConfig>(consumerConfig);

        // Register consumer factory and service
        // builder.Services.AddSingleton<IKafkaConsumerFactory<YourType>, KafkaConsumerFactory<YourType>>();
        // builder.Services.AddSingleton<IKafkaConsumerService<YourType>, KafkaConsumerService<YourType>>();
    }
}

public class KafkaOptions
{
    public const string Position = "Confluent:Kafka";

    [Required]
    public required string SessionTopic { get; init; }
}

public class KafkaConsumerOptions
{
    public const string Position = "Confluent:Kafka:Consumer";
}

public class KafkaSchemaRegistryOptions
{
    public const string Position = "Confluent:Kafka:Registry";
}
