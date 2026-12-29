# Security policy

## Reporting a concern

If the repository's Security tab offers **Report a vulnerability**, use it to send the maintainer a private report. Otherwise, open a [new issue](https://github.com/laduketim-stack/QuantumReady/issues/new) asking for a private contact method. Keep the public request generic and wait for a private channel before sharing details.

In private, include the affected release or commit, your operating system, what you expected, what happened and the potential impact. Use the local demo for examples. Remove tokens, private keys, real hostnames, scan exports and personal information from attachments.

If a credential has already been published, revoke or rotate it immediately with the issuing provider. Do not post it in an issue or pull request.

## Local use

QuantumReady is a single-user tool. Keep both servers on loopback. The API has no user accounts. Anyone with access to the local service may be able to read saved history and approved hostnames.

Only assess domains you have permission to check. The dashboard enforces an exact hostname list configured through `QUANTUMREADY_DOMAINS`. The standalone CLI relies on the operator to choose authorized targets.

Keep database backups, reports and credentials outside the repository. Inspect staged changes before committing. Ignore rules do not protect already tracked files or reports saved under other names.
