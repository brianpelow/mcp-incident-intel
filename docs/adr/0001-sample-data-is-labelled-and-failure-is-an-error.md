# ADR 0001: Sample data is labelled, and failure is an error

**Status:** Accepted
**Date:** 2026-12-30

## Context

During an incident the server returned sample incidents if PagerDuty or Dynatrace did not answer. That is the worst time to be wrong quietly.

## Decision

1. With a token set, a failed call is returned as an error naming the source.
2. Without one, every response carries `source: sample`.
3. User input is escaped before it reaches a Dynatrace selector.

## Consequences

The agent sees gaps during an outage and can say so.
