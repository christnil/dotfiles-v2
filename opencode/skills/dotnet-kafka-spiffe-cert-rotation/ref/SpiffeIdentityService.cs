// SvenskaSpelAB

using System.Security.Cryptography.X509Certificates;
using Microsoft.Extensions.Logging;

namespace SvenskaSpel.InformativeWarnings.IwShared.Services;

public class SpiffeIdentityService
{
    private readonly ILogger<SpiffeIdentityService> _logger;
    private readonly string _path;
    private readonly string _privateKeyFilename;
    private readonly string _clientCertificateFilename;
    private readonly string _keystoreFilename;
    private readonly string _keystorePassword;
    private FileSystemWatcher? _watcher;
    private readonly Lock _monitorLock = new();
    private readonly Lock _reloadLock = new();
    private bool _requestReload;

    public SpiffeIdentityService(SpiffeOptions options, ILogger<SpiffeIdentityService> logger)
    {
        _path = options.Filepath;
        _privateKeyFilename = options.PrivateKeyFilename;
        _clientCertificateFilename = options.ClientCertificateFilename;
        _keystoreFilename = options.KeystoreFilename;
        _keystorePassword = options.KeystorePassword;
        _logger = logger;

        if (!IsSpiffeEnabled)
        {
            return;
        }

        MonitorIdentity();
    }

    public EventHandler? IdentityUpdated { get; set; }
    public bool IsReady { get; set; }
    public string GetPrivateKeyFilepath() => Path.Combine(_path, _privateKeyFilename);
    public string GetClientCertificateFilepath() => Path.Combine(_path, _clientCertificateFilename);
    public string GetKeystoreFilepath() => Path.Combine(_path, _keystoreFilename);
    public string GetKeystorePassword() => _keystorePassword;

    public X509Certificate2 GetIdentity() =>
        X509Certificate2.CreateFromPemFile(GetClientCertificateFilepath(), GetPrivateKeyFilepath());

    private static bool IsSpiffeEnabled => Environment.GetEnvironmentVariable("SPIFFE_ENABLED") != null;

    public Task WaitForIdentityReadyAsync(CancellationToken cancellationToken)
    {
        if (!IsSpiffeEnabled)
        {
            return Task.CompletedTask;
        }

        if (IsReady)
        {
            _logger.LogInformation("Spiffe identity already available; skipping wait");
            return Task.CompletedTask;
        }

        TaskCompletionSource tcs = new();
        EventHandler? call = null;
        call = (_, _) =>
        {
            if (cancellationToken.IsCancellationRequested)
            {
                tcs.TrySetCanceled();
                return;
            }

            tcs.SetResult();
            IdentityUpdated -= call;
        };

        IdentityUpdated += call;
        if (!IsReady)
        {
            cancellationToken.Register(() => tcs.TrySetCanceled());
            return tcs.Task;
        }

        return Task.CompletedTask;
    }

    public void MonitorIdentity()
    {
        if (!Directory.Exists(_path))
        {
            _logger.LogWarning("Identity path {Path} does not exist", _path);
            return;
        }

        _logger.LogInformation("Monitoring Spiffe directory {FullPath}", Path.GetFullPath(_path));
        lock (_monitorLock)
        {
            _watcher?.Dispose();
            var watcher = new FileSystemWatcher(_path, "*")
            {
                NotifyFilter = NotifyFilters.LastWrite | NotifyFilters.CreationTime | NotifyFilters.Size |
                               NotifyFilters.FileName
            };
            watcher.Changed += HandleFileSystemUpdate;
            watcher.Created += HandleFileSystemUpdate;
            watcher.Renamed += HandleFileSystemUpdate;
            watcher.Error += (_, args) => { _logger.LogError(args.GetException(), "File watcher failed"); };
            watcher.IncludeSubdirectories = false;
            watcher.EnableRaisingEvents = true;

            _watcher = watcher;
        }

        string[] targets =
        [
            Path.Combine(_path, _clientCertificateFilename),
            Path.Combine(_path, _privateKeyFilename)
        ];

        if (targets.Any(File.Exists))
        {
            HandleFileSystemUpdate(this,
                new FileSystemEventArgs(WatcherChangeTypes.Changed, _path, _clientCertificateFilename));
        }
    }

    public void HandleFileSystemUpdate(object sender, FileSystemEventArgs e)
    {
        _logger.LogInformation("File update: path: {FullPath}, ChangeType: {ChangeType}", e.FullPath, e.ChangeType);
        var targets = new HashSet<string>(StringComparer.OrdinalIgnoreCase)
        {
            Path.Combine(_path, _clientCertificateFilename), Path.Combine(_path, _privateKeyFilename)
        };

        if (targets.Contains(e.FullPath))
        {
            lock (_reloadLock)
            {
                if (_requestReload)
                {
                    return;
                }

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
        lock (_reloadLock)
        {
            _requestReload = false;
        }
    }

    private void CreatePfxCertificate()
    {
        string? target = null;
        try
        {
            var sslCertificateLocation = Path.Combine(_path, _clientCertificateFilename);
            var sslKeyLocation = Path.Combine(_path, _privateKeyFilename);
            var password = _keystorePassword;
            target = Path.Combine(_path, _keystoreFilename);

            _logger.LogInformation("Creating PFX certificate from {CertLocation} and {KeyLocation}",
                sslCertificateLocation, sslKeyLocation);

            using var cert = X509Certificate2.CreateFromPemFile(
                certPemFilePath: sslCertificateLocation,
                keyPemFilePath: sslKeyLocation
            );

            var pfxBytes = cert.Export(X509ContentType.Pfx, password);
            var outputDir = Path.GetDirectoryName(target);
            if (!string.IsNullOrEmpty(outputDir))
            {
                Directory.CreateDirectory(outputDir);
            }

            File.WriteAllBytes(target, pfxBytes);
        }
        catch (Exception e)
        {
            _logger.LogError(e, "Failed to write PFX certificate to {OutputLocation}", target);
            // service is no longer recoverable, update configurations and mounts
            Environment.Exit(1);
        }

        _logger.LogInformation("PFX certificate created at {OutputLocation}", target);
    }
}
