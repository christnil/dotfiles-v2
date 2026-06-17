// SvenskaSpelAB

namespace SvenskaSpel.InformativeWarnings.IwShared;

public class SpiffeOptions
{
    public const string Position = "InformativeWarnings:Identity";

    public string Filepath { get; init; } = "/run/spiffe";
    public string PrivateKeyFilename { get; init; } = "private_key.pem";
    public string ClientCertificateFilename { get; init; } = "client_certificate.pem";
    public string KeystoreFilename { get; init; } = "client_certificate.pfx";
    public string KeystorePassword { get; init; } = Guid.NewGuid().ToString("N");
}
