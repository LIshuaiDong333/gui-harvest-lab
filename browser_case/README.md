# Chromium evidence case

The case runs a real browser against the bundled archive form. Every trial uses a fresh browser context. An accessibility-based policy selects a collection and clicks Save. The candidate can additionally confirm the visible dialog. The evaluator reloads the page and reads the persisted selection. The optional rule is selected only if the same unresolved confirmation occurs in two distinct Search records. The promotion mechanism requires the upstream utility gate and a local, predeclared behavior check to pass.

## Replay

Use Python 3.11 or later in a virtual environment, with Git available. The requirements pin the authors’ GUI-HARVEST source to the revision used for the published replay.

```sh
python -m pip install -r browser_case/requirements.txt
python -m playwright install chromium
python browser_case/replay.py --out replays/browser
python browser_case/check_replay.py replays/browser/evidence.json
```

An installed Chromium-family browser can also be supplied via `--browser /path/to/chrome`. The output directory must be empty. The case starts its own loopback-only server and records raw actions, screen-change fractions, splits, scores, gate decisions, and a representative before/after frame sequence. Browser version, font rasterization and operating system can affect pixel fractions. The published frames use an 820 × 510 viewport. The held-out tasks comprise nine executions across three records; each policy has the same three-step cap and sees the same per-record sequence of conditions.

## Upstream integration

The runner calls upstream `load_trajectory`, `change_fractions`, `select_keyframes`, `build_sample` and `utility_gate` on locally produced JSONL, PNGs, manifests and result files. The archive form and the accessibility-based proposer are project fixtures. Promotion and test scores are scoped to these records. The local example has one possible edit; experiments comparing different second-round proposers are implemented separately in `harvest_lab/`. [GUI-HARVEST source](https://github.com/GaryYang12345/GUI-HARVEST/tree/8e64847c1b76fcd32355b64518e269f9780840ec)
