# Contributing

Contributions should keep the atlas deterministic, local, and evidence-based.

## Before changing a probe

1. Identify the observable behavior and the relevant public specification.
2. Avoid network access, host filesystem assumptions, and runtime-specific
   branches inside `probe.mjs`.
3. Give every new behavior a stable, descriptive probe ID.
4. Add validation or report tests when the schema changes.
5. Run `./scripts/check.sh`.

## Compatibility changes

Probe IDs and status semantics are automation interfaces. Removing or
reinterpreting one requires a changelog entry and a schema/versioning decision.

Generated compatibility snapshots should not be committed as universal truth:
they describe one runtime version at one point in time.
