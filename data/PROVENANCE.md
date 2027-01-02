# Fixture provenance

These files are product fixtures copied from the v2 Origin bundle
(`refs/bundle/cursor/writer-schema-gates-b6b4`, Origin commit `3660b74`).
They are not independent QA answer keys.

| Path | Origin |
| --- | --- |
| `data/evals/andigi-answer-key.json` | recorded AnDigi eval case (`run_path`, expected requirements) |
| `data/evals/cases/*.json` | eval-runner cases (`run_path`, pack, expected requirements) |
| `data/northwind/answer-key.json` | northwind-ops pack key (claims, conflicts, planted defects) |
| `data/northwind-rebalance/answer-key.json` | northwind-ops-rebalance pack key |
| `data/northwind-graduation/answer-key.json` | northwind-ops-graduation pack key |

Exact byte-identical copies under `data/docset/sources/` and
`data/docset/ke-sample-ops/pack/` were removed. Canonical sources stay in
`data/{andigi,northwind,northwind-rebalance,northwind-graduation,support}`.
`data/docset/ke-sample-ops/pack/` keeps `expected-output/`, `draft-spec.json`,
and `corrected-spec.json` (not duplicates). Generated docs stay Draft.
A Restate card fixture lives at `data/docset/generated/<pack>/restate.md`.
