# Changelog

## [Unreleased]

## 2026-12-30

### Fixed
- Failures in PagerDuty or Dynatrace returned sample incidents as if they were real.
- Text was placed into Dynatrace selectors without escaping.
- The README listed tools under the wrong names.

### Added
- First architecture decision record: sample data is labelled, and failure is an error.
- Security policy.

### Security
- GitHub Actions are pinned to commit hashes, and workflows run with read-only tokens unless a job needs more.
- The dependency lock file is committed, checked in CI and refreshed.

## [0.2.0] - 2026-12-13

### Changed
- Requires `fastmcp>=4.0,<5` (was `>=0.4.0`). FastMCP 4 targets the MCP 2026-07-28 specification and still serves older clients. Verified with a client round-trip: list tools and call one.

### Added
- Trust boundary section in the README: stdio, no authentication, what the server can reach, and OWASP MCP07.

## [0.1.0] - 2026-04-12

### Added
- MCP server with 6 incident intelligence tools
- PagerDuty client — active incidents, on-call routing
- Dynatrace client — problem cards, SLO status, service topology
- Runbook client — context retrieval by alert name
- Incident correlation across PagerDuty and Dynatrace
- Nightly agent workflow