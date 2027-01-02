# Code phase plan

Build the approved prototype into this Streamlit app. The reference is prototype build 3, sha256 `2ae4910b7ffe1b653cc27b523a7f40e48b74c799ccb9eda850ec66d46d3113d7`. Do not ship the React canvas. Keep the prototype screens, flows, copy, and theme.

This stack bases on pull request 37 at `563f7c35`. GitHub `main` is `3e60947`. Live model calls stay on the owner box. This VM uses mocked tests only.

UI checks run at 1440 px and 390 px. Prefer a pytest or script check. A screenshot is extra evidence, not the Done-when test.

## Size rule

`scripts/check_pr_size.py` fails when a PR changes more than 400 lines of code against its base. Fixture types `.json`, `.md`, `.txt`, `.yaml`, and images under prefixes in `config/size-exempt-prefixes.txt` are exempt. Suffix checks are lowercase. `.sh` and `.sql` are code. Code is never prefix-exempt. `config/size-legacy-allowlist.txt` lists imported v2 files as path plus reason. New files are never listed.

## Closed unit rule

Each head in this stack must import only `engine` modules that exist at or below it. `scripts/check_engine_imports.py` fails when `engine/` is missing. `scripts/check_mutants.py` fails if a planted gate stub still passes tests. `pytest tests/ -q` must pass on that head.

## Answer keys

Product eval fixtures named `answer-key.json` come from the v2 prototype bundle `refs/bundle/cursor/writer-schema-gates-b6b4`. They are not independent QA keys. Do not read independent QA answer keys. Do not invent labels. After the data pull request drops exact copies, four remain: `data/evals/andigi-answer-key.json` and `data/northwind{,-rebalance,-graduation}/answer-key.json`.

## Landing order

Each item is one GitHub pull request in this stack. Base is PR 37.

1. This plan, the size check, and the engine import check.
2. Data fixtures, provenance, the moved doc checker, and `list_runs` junk skip.
3. Contract, models, injection, and llm default.
4. Eval split, held-out loader, stage model, and review panel.
5. Writer schema, prompt hash, pipeline guards, and stages routed through `delimit_source`.
6. Slice1 sample loader and the recorded `data/runs` files it lists.
7. Quality gates.
8. Provider adapters.
9. Eval runner.
10. Trust helpers.
11. Document checks.
12. Docs helpers and the restate card.
13. Dashboard helpers.
14. Story, stories, and chat helpers.
15. Export bundle, evals view, and model card.
16. README rewrite and UI screenshots at 1440 px and 390 px.

App wiring for export, evals, the model card, the sign-off guard, the writer schema, stories, and chat lands in the pull request that adds that module.

## PR38. Plan and CI guards

Depends on: PR 37.

Files: `PLAN.md`, `scripts/check_pr_size.py`, `scripts/check_engine_imports.py`, `scripts/check_mutants.py`, `config/size-exempt-prefixes.txt`, `config/size-legacy-allowlist.txt`, `tests/test_pr_size.py`, `.github/workflows/ci.yml`.

Done when: `pytest tests/test_pr_size.py tests/test_session_key.py -q` passes, imports fail without `engine/`, a 900-line new file counts, and `python scripts/check_mutants.py` exits 0 on this head.

## PR40. Data fixtures

Depends on: PR38.

Fixtures under `data/` are size-exempt when they are not code. Product `answer-key.json` files come from the v2 bundle packs. `data/evals/andigi-answer-key.json` is the insurance eval key (`run_path`, expected requirements). The three pack keys under `data/northwind{,-rebalance,-graduation}/` are planted-defect keys from the same bundle. Exact copies under `data/docset/` are removed.

Move `check_docs.py` to `scripts/` and `test_check_docs.py` to `tests/` so CI runs them. Remove exact duplicate source files. Keep one copy per pack. Add `data/PROVENANCE.md`. Parse every remaining fixture, including `*.yaml` templates. `PACK_DIRS` maps payments and operations to their own dirs. Check every `data/evals/index.json` path.

Recorded run files from the v2 bundle land here, including `northwind-*.json`, `support-*.json`, `operations-*.json`, and `payments-*.json`. `list_runs` skips files that lack `stages.grade_round1`, non-UTF-8 files, `*.json` directories, and unreadable files.

Generated docs stay Draft until Finalize. Each pack has Restate card, PRD, SAD, HLD, and LLD fixtures. Status in those files is Draft.

Done when: `pytest tests/test_fixtures.py tests/test_check_docs.py tests/test_list_runs.py -q` parses every fixture and every index path, and v1 AppTest still passes.

## PR41. Contract, models, injection, llm

Depends on: PR40.

Strict pydantic models. The string `"false"` is not True. Reject a numeric `case_id`, a missing pack, a `run_path` that leaves the repo, and unknown fields. Writer and judge families compare case-insensitively. `"false"` is not paid approval. Negative limits fail. Escape a source name or body that contains the closer or `<<<SOURCE_DATA`. A list `models.json` raises `ModelConfigError`. The same model id cannot carry two family strings. Provider is required. `engine.llm` imports when `config/models.json` is missing. `config/vague_words.json` lands here. `clarify_question_precision` is in `DIMENSIONS` and `PASS_BARS`. Given, When, Then uses `engine.standards.is_gwt`. The v2 bundle has no spec-page upload, so this stack does not cite that path.

Done when: `pytest tests/test_contract.py tests/test_models.py tests/test_injection.py -q` fails on those invalid inputs.

## PR42. Eval split

Depends on: PR41.

`judge_detection` errors when `false_ready` is missing. Held-out `case_id` paths stay inside the held-out dir. Cover eval split, held-out, stage model, and review panel. Include `tests/test_slice0.py` for the spec state walk.

Done when: a broken `judge_detection` that treats missing `false_ready` as 0 fails a test.

## PR43–PR53

43 writer schema, prompt hash, `signoff_allowed`. 44 slice1 loader and quote matching. 45 quality gates. 46 providers, no-redirect https, dotenv, limits. 47 eval runner. 48 trust. 49 one `doc_checks` implementation and a thin CLI. 50 docs/restate path containment. 51 dashboard. 52 story and chat. 53 export gated on sign-off, evals view, model card.

Done when each head's tests fail if its module is removed or its gate is stubbed, and `scripts/check_mutants.py` kills the planted stubs.

## Gate 3

When owner human labels are missing, gate 3 reports Not proven. It never invents a label or an agreement number. `clarify_question_precision` uses bar 0.80.

## Gate 7

Live runs, at least 3 trials per case, with per-gate spread. Mocked providers do not meet gate 7.
