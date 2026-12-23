# Security Policy

English | [中文](SECURITY.zh.md)

## Reporting a vulnerability

Please report privately via [GitHub security advisories](https://github.com/jerrylitech/RTLCodingAgent/security/advisories/new).
Do not open a public issue for an unfixed vulnerability. We aim to acknowledge
within 7 days.

## Scope notes

- The sandbox executes untrusted generated code by design. Always run it
  containerized with the provided compose limits; never on a host with secrets.
- Supported version: the `main` branch (plan-only repository, no released tags yet).
