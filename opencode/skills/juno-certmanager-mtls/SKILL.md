---
name: juno-certmanager-mtls
description: Implement mTLS in Juno services by moving client certificate/key issuance to cert-manager, while keeping CA bundle injection separate.
---

## When to Apply

Apply this skill when a Juno service currently reads mTLS client cert/key from injected platform secrets and should instead use Kubernetes cert-manager.

Typical signals:

- `certificate` / `private` files are injected through `svs.secrets.inject`
- Service code expects cert/key under `/run/secrets/svs`
- Helm chart does not define a `cert-manager.io/v1` `Certificate` resource

## Extracted Change Pattern (caretech-realtime-notificationplatformproxy)

This pattern was isolated from commit `948ccea` (`Use certmanager for principal`).
Framework upgrades in nearby commits (`.csproj`, target framework, package pinning) are not required for this mTLS migration.

## Rules

1. Split trust material from identity material.
   - Keep CA bundle in existing injected secret (`/run/secrets/svs/ca-bundle.crt`).
   - Move client certificate and private key to cert-manager-generated secret.

2. Add a cert-manager `Certificate` manifest.
   - `apiVersion: cert-manager.io/v1`, `kind: Certificate`.
   - Use service FQDN as `commonName` and `dnsNames`.
   - Set `privateKey.encoding: PKCS8`.
   - Use issuer:
     - `group: cm.cdi.svenskaspel.se`
     - `kind: ClusterIssuer`
     - `name: svsca`
   - Include usages: `client auth` and `server auth`.
   - Write to `secretName: <app>-certificate`.

3. Mount the certificate secret as a separate volume.
   - Add a deployment volume for `<app>-certificate`.
   - Mount to `certificate.mountPath` (default `/var/run/certificate`).
   - Keep mounted read-only.

4. Keep secret injection template CA-only.
   - Remove injected `certificate` and `private` entries.
   - Keep only `ca-bundle.crt` in the injected opaque secret.

5. Update application secret path settings.
   - Introduce `SecretSettings_CertificateLocation` (default `/var/run/certificate`).
   - Resolve cert/key from `tls.crt` and `tls.key` in certificate location.
   - Continue resolving CA bundle from secret location.

6. Update tests to lock the new paths.
   - Assert certificate path points to `<CertificateLocation>/tls.crt`.
   - Assert private key path points to `<CertificateLocation>/tls.key`.
   - Assert CA bundle still points to `<SecretLocation>/ca-bundle.crt`.

## Implementation Checklist

- Add `_meta/chart/templates/certificate.yaml`.
- Update `_meta/chart/templates/deployment.yaml` with cert volume + mount.
- Update `_meta/chart/templates/secrets.yaml` to CA-only injection.
- Add `certificate.mountPath` in `_meta/chart/values.yaml`.
- Update `Common/Settings/SecretSettings.cs` for split locations + `tls.crt`/`tls.key`.
- Update secret settings tests in test project.

## Minimal Example

```yaml
certificate:
  mountPath: /var/run/certificate
```

```csharp
private string SecretLocation => settings.GetSetting("SecretSettings_SecretLocation", () => "/run/secrets/svs".Replace('/', Path.DirectorySeparatorChar));
private string CertificateLocation => settings.GetSetting("SecretSettings_CertificateLocation", () => "/var/run/certificate".Replace('/', Path.DirectorySeparatorChar));

public string TitanCaBundleLocation => $@"{SecretLocation}{Path.DirectorySeparatorChar}ca-bundle.crt";
public string TitanSslCertificate => $@"{CertificateLocation}{Path.DirectorySeparatorChar}tls.crt";
public string TitanSslPrivateCertificate => $@"{CertificateLocation}{Path.DirectorySeparatorChar}tls.key";
```

## Validation

- Helm render includes one `Certificate` object and deployment mounts `<app>-certificate`.
- Running pod contains:
  - `/run/secrets/svs/ca-bundle.crt`
  - `/var/run/certificate/tls.crt`
  - `/var/run/certificate/tls.key`
- Service starts and mTLS handshake succeeds with principal cert from cert-manager secret.
