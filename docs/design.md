# Design notes

## One probe implementation

Every supported runtime executes the same `probe.mjs`. Maintaining separate
runtime-specific test suites would make it too easy for adapter differences to
be mistaken for platform differences.

## Behavioral evidence

A global being defined is not always enough. The probe suite prefers small,
network-free known-answer tests:

- SHA-256 is checked against a fixed digest.
- streams are written, read, transformed, and closed;
- clones are mutated to verify identity separation;
- repeated headers and form entries are checked for preservation.

`fetch` is the deliberate exception: executing it would require a network or
host-specific server. v0.1.0 checks callability and labels that limitation in
the result.

## Failure isolation

Each behavior is wrapped independently. A missing optional constructor yields
`skip`; an unexpected result yields `fail`; and later probes continue.

The Python process treats runtime launch failures separately from Web API
failures. If one selected runtime cannot start, successful runtime reports can
still be rendered.

## Reproducibility

- probe IDs are stable;
- JSON has an explicit schema version;
- comparison is status-based rather than timing-based;
- no external endpoint or live compatibility database is consulted.
