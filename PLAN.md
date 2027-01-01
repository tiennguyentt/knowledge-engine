# Code phase plan

Build the approved prototype behavior into this Streamlit app. The reference is prototype build 3, sha256 `2ae4910b7ffe1b653cc27b523a7f40e48b74c799ccb9eda850ec66d46d3113d7`. Do not ship the React canvas. Keep the prototype screens, flows, copy, and theme.

GitHub `main` is `3e60947`, the merge of pull request 36. That is the base of this import. It is not an initial commit. PR1 therefore lands on that history. Later PRs stay under 400 changed lines. Each PR has its own Done-when check. Live model calls stay on the owner box. This VM uses mocked tests only. Do not read QA answer keys.

UI screenshots and browser checks are at 1440 px and 390 px, including the README demo.

## Landing order

1. PR1 run 14 writer schema and retry fixes
2. PR2 sidebar and theme
3. PR3 restate card
4. PR4 five documents
5. PR5 review, push back, and Finalize
6. PR6 chat
7. PR7 evals
8. PR8 export
9. PR9 gate 3, independent writer and judge
10. PR10 gate 4, AI fix cannot break a passing spec
11. PR11 gate 7, repeated live runs and spread

## Dependencies

PR1 branches from GitHub `main` at `3e60947`. PR2 waits for PR1. PR3 waits for PR2. PR4 waits for PR3. PR5 waits for PR4. PR6 waits for PR5. PR7 waits for PR2. PR8 waits for PR5. PR9 waits for PR1 and PR7. PR10 waits for PR6. PR11 waits for PR9.

PR2 through PR8 may touch `app.py`, `theme.py`, and the matching tests. PR9 and PR11 may touch `scripts/live_proof.py`, `engine/models.py`, `config/models.json`, and live-proof tests. PR10 may touch `engine/chat.py` and chat tests.

## PR1. Run 14 writer schema and retry fixes

Depends on: GitHub `main` at `3e60947` (merge of pull request 36).

Files: the existing app, plus `engine/writer_schema.py`, `scripts/live_proof.py`, and the run 14 tests.

Change: rebase commit `3660b74` onto `3e60947`. The writer schema carries case requirement ids and Given, When, Then parts. A 500, 502, 503, or 504 retries one call up to 2 times inside the call cap. `--resume` keeps completed trials.

Done when: `pytest tests/test_writer_gate_wiring.py tests/test_live_proof.py -q` passes, and the real insurance-draft fixture is rejected until those gate fields are present.

## PR2. Sidebar and theme

Depends on: PR1.

Files: `app.py`, `theme.py`, `tests/test_sidebar_theme.py`.

Change: match the prototype sidebar. Nav is Eval, Documents, Flow, Review, Chat, and Run history. The sidebar collapses. Theme tokens follow the prototype.

Done when: a browser check at 1440 and 390 shows those six nav items, and collapse still leaves the current screen reachable.

## PR3. Restate card

Depends on: PR2.

Files: `app.py`, `engine/restate.py`, `tests/test_restate_card.py`.

Change: show the restate card with Goal, Success measure, and Decision rules, each with the source quote. Docs stay unwritten until the card is confirmed.

Done when: confirming the card opens Documents, and Back to samples returns home. Screenshots at 1440 and 390.

## PR4. Five documents

Depends on: PR3.

Files: `app.py`, `engine/docs.py`, `tests/test_five_docs.py`.

Change: Documents shows the five prototype docs: Restate card, PRD, SAD, HLD, and LLD. Status stays Draft until Finalize.

Done when: each of the five tabs opens its document, and the Documents count reads 5. Screenshots at 1440 and 390.

## PR5. Review, push back, and Finalize

Depends on: PR4.

Files: `app.py`, `engine/stage_model.py`, `tests/test_review_finalize.py`.

Change: Review lists rows, questions, and conflicts. Each row has Accept and Push back. Push back stays after bulk accept. Finalize stays blocked until review is complete, then asks for the confirmation checkbox. Finalize marks the five documents Final and locks review. Reopen returns them to Draft.

Done when: a pushed-back row is still pushed back after Accept pending rows, and Finalize stays disabled until that review is complete. Screenshots at 1440 and 390.

## PR6. Chat

Depends on: PR5.

Files: `app.py`, `engine/chat.py`, `tests/test_chat_screen.py`.

Change: Chat starts empty. A new thread can be opened. Scope covers the five documents. A proposed fix writes only after Accept.

Done when: a new chat has no starter messages, and Accept is required before the spec changes. Screenshots at 1440 and 390.

## PR7. Evals

Depends on: PR2.

Files: `app.py`, `engine/evals_view.py`, `tests/test_evals_screen.py`.

Change: Eval shows the verdict, citation coverage, questions resolved, blocking items, conflicts, and the three live gates: Independent writer and judge, AI fixes cannot break the spec, and Live runs give the same result.

Done when: Eval shows those three live-gate labels, and a failing gate reads Fail. Screenshots at 1440 and 390.

## PR8. Export

Depends on: PR5.

Files: `app.py`, `engine/export_github.py`, `tests/test_export_bundle.py`.

Change: Export stays blocked until Finalize. After Finalize, export downloads the spec-kit bundle with the restate card, PRD, SAD, HLD, LLD, deferred questions, and reviewer answers.

Done when: Export is unavailable before Finalize, and after Finalize the download contains those five documents. Screenshots at 1440 and 390.

## PR9. Gate 3, independent writer and judge

Depends on: PR1 and PR7.

Files: `config/models.json`, `engine/models.py`, `scripts/live_proof.py`, `tests/test_live_proof.py`.

Change: Gemini writes. The judge is a separate agent step from a different model family. The writer model does not judge its own output. A same-family pair does not count. Add a small calibration set of cases with human verdicts. Run the judge on that set. Report judge-human agreement as matching verdicts divided by labelled cases. The stated bar is 0.80. Do not invent labels. The owner supplies the human verdicts.

Done when: a mocked run records writer family `google` and a different judge family, a same-family pair is rejected before any call, and a mocked test checks that agreement is scored against the 0.80 bar when labels exist.

Not proven: the owner-labelled calibration set, and the judge-human agreement number on that set. Those do not exist yet. Do not invent labels.

## PR10. Gate 4, AI fix cannot break a passing spec

Depends on: PR6.

Files: `engine/chat.py`, `tests/test_ai_fix_gate.py`.

Change: before an AI fix is applied, rerun the gates on the proposed spec. If the current spec passes and the proposal fails any gate, reject the fix and keep the passing spec.

Done when: a mocked fix that breaks a gate is rejected, and the spec hash stays the same.

## PR11. Gate 7, repeated live runs and spread

Depends on: PR9.

Files: `scripts/live_proof.py`, `tests/test_live_proof.py`.

Change: gate 7 is repeated live runs, at least 3 trials per case, with the per-gate spread reported as the highest score minus the lowest score. Mocked providers do not meet gate 7. This PR ships the runner and a mocked test that checks the results shape. Live trials run on the owner box.

Done when: the mocked test writes at least 3 trial slots per case, and the results file contains the per-gate spread.

Not proven: live trials on the owner box. Those must use real providers, at least 3 trials per case, and the per-gate spread. Mocked providers do not meet gate 7.
