# Security policy

Report suspected vulnerabilities privately to the repository owner; do not include credentials or exploit payloads in public issues. Supported baseline is master.

## Trust boundary
Public calendar HTML is untrusted data. Generation runs read-only, with a fixed HTTPS origin, no redirects, bounded input, validation and no third-party Python packages. Publication is a separate job with repository-scoped write permission. Only a single same-run SVG artifact is accepted; it is revalidated before staging. Actions are SHA-pinned. No force pushes or personal tokens.

## Remaining controls
Review branch protection, secret scanning, push protection, account MFA/passkeys and installed application access in GitHub settings. Full historical secret scanning and independent action source audits are not established by this policy. GitHub calendar markup can change. Review action pins and runner updates regularly.
