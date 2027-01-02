# Knowledge Engine

[![ci](https://github.com/tiennguyentt/knowledge-engine/actions/workflows/ci.yml/badge.svg)](https://github.com/tiennguyentt/knowledge-engine/actions/workflows/ci.yml)
[![license: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Evidence-backed spec red team. It scores a draft spec against transcripts, policy, code, and schema, then returns a corrected spec for human sign-off.

This repository is the v2 import. Live model calls stay on the owner box. CI runs mocked tests only. All demo data is synthetic.

![Overview at 1440 px](docs/img/overview-1440.png)

## Run

```sh
pip install -r requirements.txt -r requirements-dev.txt
streamlit run app.py
```

The first screen needs no API key. It opens a recorded sample from `list_runs()`. The case picker lists every recorded run in `data/runs/` that has `stages.grade_round1`, including insurance, support, zone rebalance, and automation graduation when those files exist.

Workspaces are Overview, Debate, Verify, and Sign-off.

Set `STREAMLIT_SERVER_COOKIE_SECRET` before launch, or set `[auth].cookie_secret` in `.streamlit/secrets.toml`. Do not copy a value from git history. `.sesskey` was a FastHTML session file. Streamlit does not read it.

## Test

```sh
pytest tests/ -q
python -m engine.prompt_hash
python -m engine.eval_runner --approval gated
```

UI checks run at 1440 px and 390 px. A screenshot is extra evidence, not the Done-when test.

![Overview at 390 px](docs/img/overview-390.png)

## Design notes

- Claims without sources do not exist. Every statement traces to a quote, a document, code, or a tagged assumption.
- Writer output is validated against a typed schema. Sign-off is blocked while gates fail.
- Prompt, schema, and model-setting drift fails `python -m engine.prompt_hash`.
- Recorded replays are labelled recorded. Nothing pretends to be live inference in CI.

Built by [Tiên Nguyễn](https://tiennguyentt.github.io/).
