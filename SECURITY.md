# Security policy

## Reporting a vulnerability

Open a [private security advisory](https://github.com/brianpelow/mcp-incident-intel/security/advisories/new) rather than a public issue. Expect a first response within seven days.

## Scope

Reads PagerDuty, Dynatrace and local runbooks for the calling agent. Use read-only tokens. Alert and runbook text is returned to a model, so treat it as untrusted input there.

## Supported versions

Fixes go to the `main` branch. There are no maintained release branches.
