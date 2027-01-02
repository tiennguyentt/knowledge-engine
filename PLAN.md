# Code phase plan

Build the approved prototype into this Streamlit app. The reference is prototype build 3, sha256 `2ae4910b7ffe1b653cc27b523a7f40e48b74c799ccb9eda850ec66d46d3113d7`. Do not ship the React canvas. Keep the prototype screens, flows, copy, and theme.

This stack bases on pull request 37 at `563f7c35`. GitHub `main` is `3e60947`. Live model calls stay on the owner box. This VM uses mocked tests only.

UI checks run at 1440 px and 390 px. Prefer a pytest or script check. A screenshot is extra evidence, not the Done-when test.

## Size rule

`scripts/check_pr_size.py` fails when a PR changes more than 400 lines of code against its base. Fixture types `.json`, `.md`, `.txt`, `.yaml`, and images under prefixes in `config/size-exempt-prefixes.txt` are exempt. Suffix checks are lowercase. `.sh` and `.sql` are code. Code is never prefix-exempt. `config/size-legacy-allowlist.txt` lists imported v2 files as path plus reason. New files are never listed.

## Closed unit rule

Each head in this stack must import only `engine` modules that exist at or below it. `scripts/check_engine_imports.py` imports every `engine/*.py` file on the head. `pytest tests/ -q` must pass on that head. A new module lands with a test that fails if the module is removed or always returns a dummy value.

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

Files: `PLAN.md`, `scripts/check_pr_size.py`, `scripts/check_engine_imports.py`, `config/size-exempt-prefixes.txt`, `config/size-legacy-allowlist.txt`, `tests/test_pr_size.py`, `.github/workflows/ci.yml`.

Done when: `pytest tests/test_pr_size.py tests/test_session_key.py -q` passes, `python scripts/check_engine_imports.py` imports every `engine/*.py` file, and a code file is never size-exempt.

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

## PR43. Writer schema and pipeline guards

Depends on: PR42.

Wire `validate_writer_output` into the writer path. Call `signoff_allowed` before sign-off. Route `stages.py` through `delimit_source`. A source name that contains the closer must not write two closers. A plain arbiter amendment with empty `before` still applies. CI runs `python -m engine.prompt_hash`, which calls `check_manifest` on `data/evals/recording-manifest.json` and fails on drift. Origin commit `3660b74` is the typed Given, When, Then writer schema source.

Done when: the insurance draft fixture is rejected, a copy with the validator disabled fails `tests/test_writer_gate_wiring.py`, and `tests/test_prompt_hash.py` fails if the CI step is removed.

## PR44. Slice1 loader

Depends on: PR43.

`bundled_run_list` returns the six sample ids whose run files exist. `quote_in_source` matches after whitespace normalization and after stripping list markers (`-`, `*`, `1.`) and table pipes. `approval_blockers` may import `engine.gates` and `engine.trust` only after those modules exist. Until then, keep those imports lazy and documented.

Done when: `pytest tests/test_slice1.py -q` loads all six samples and a loader that returns `{}` fails.

## PR45. Quality gates

Depends on: PR44.

`gate_numbers_agree` catches 5 vs 2 days, 80% vs 50%, 48 hours vs 48 days, and assumption-labelled statements. Accept locator `CEO, line 22` when the quote is on line 22.

Done when: `pytest tests/test_gates.py -q` fails if `run_gates` returns nothing.

## PR46. Providers

Depends on: PR45.

Classify billing stops by HTTP status and error fields, not the word billing in an HTTP 200 body. `null` or a list body raises `ProviderError`. `chat` is an alias of `complete`. The opener does not follow redirects. URLs must be https. `_load_dotenv` has one implementation and closes its handle. Requests use limits from `config/models.json`.

Done when: `pytest tests/test_providers.py -q` fails if the 429 or missing-key guards are bypassed.

## PR47. Eval runner

Depends on: PR46 and the modules `eval_runner` imports, including `engine.story` or a lazy import that only runs when that module exists.

Copy recorded run files from the v2 bundle. Do not invent runs. Tests fail on a planted crash in `engine.eval_runner`.

Done when: `python -m engine.eval_runner --approval gated` exits 0 on this head, or exits with a missing-file list that names only runs absent from the bundle.

## PR48. Trust

Depends on: PR47.

An empty spec fails `gate_score`. `verdict_label` does not return Approved while bars fail or blockers exist. `pipeline_steps` does not mark approval done while checks are blocked. Check the restate card in the doc set.

Done when: `pytest tests/test_trust.py -q` fails if `gate_score` is forced to pass.

## PR49. Document checks

Depends on: PR48.

Keep one implementation in `engine/doc_checks.py`. `scripts/check_docs.py` is a thin CLI. `source_text` stays inside the pack dir. Reject blank and duplicate decision IDs. Accept a Draft decision marked "Open question for engineer" with no quote, and still check any quote on that line. A missing pack dir or doc key raises a clear error. Check the restate card.

Done when: `pytest tests/test_doc_checks.py -q` fails on blank or duplicate decision IDs.

## PR50. Docs and restate

Depends on: PR49.

Wire `engine.docs` and `engine.restate` into the app. Show the restate card. Validate `sample_id` against `PACKS` and `file_name` against the pack dir. `write_docs` waits for a confirm step. `write_docs` must load northwind, rebalance, graduation, and support without a KeyError. `decision_rows` parses ID, Decision, Rationale, and Source, and never returns a blank ID or a blank source. `check_sample_docs({})` does not load recorded docs and report 0 failures. `docs_ready([])` is false.

Done when: `pytest tests/test_restate_card.py tests/test_docs.py -q` fails if those modules are removed or if `write_docs` skips confirm.

## PR51. Dashboard

Depends on: PR50.

Done when: `pytest tests/test_dashboard.py -q` fails if score tiles are empty for a recorded sample.

## PR52. Story and chat

Depends on: PR51.

Keep every case separate. Gate 4 rejects text copied from another case. A missing chat sample raises. An unknown requirement id raises. A quote that wraps lines 16-17 cites line 16. Wire `engine.stories` and `engine.chat` into the app. Add `tests/test_chat_screen.py`. Add a test that fails when the improve gate is skipped.

Done when: `pytest tests/test_chat_screen.py tests/test_ai_fix_gate.py -q` rejects a northwind sentence written into insurance R1.

## PR53. Export, evals, model card

Depends on: PR52.

Gate the export download on `signoff_allowed` and approval. Sanitize task ids before writing `tasks/{id}.md`. Include the restate card, deferred questions, and reviewer answers. Evals view does not crash on missing run files. A failing gate reads Fail, not "Below bar". A missing writer family does not count as independent.

Done when: `pytest tests/test_export_bundle.py tests/test_evals_screen.py -q` fails if export returns empty bytes before approval.

## Gate 3

When owner human labels are missing, gate 3 reports Not proven. It never invents a label or an agreement number.

## Gate 7

Live runs, at least 3 trials per case, with per-gate spread. Mocked providers do not meet gate 7.
