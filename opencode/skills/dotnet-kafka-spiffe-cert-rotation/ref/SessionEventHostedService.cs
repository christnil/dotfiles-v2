using SvenskaSpel.InformativeWarnings.IwShared.Services;

namespace SvenskaSpel.InformativeWarnings.SessionOrchestrator.Services;

public sealed class SessionEventHostedService(
    ISessionOrchestrationService sessionOrchestrationService,
    SpiffeIdentityService identityService,
    ILogger<SessionEventHostedService> logger) : BackgroundService
{
    protected override async Task ExecuteAsync(CancellationToken stoppingToken)
    {
        // Gate: block until SPIFFE certificates are available
        await identityService.WaitForIdentityReadyAsync(stoppingToken).ConfigureAwait(false);
        logger.LogInformation("Starting session orchestration service");
        await sessionOrchestrationService.RunAsync(stoppingToken).ConfigureAwait(false);
    }
}
