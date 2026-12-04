# Linux reproduction record

The release-candidate experiments were rerun on Linux with Python 3.12.3, Playwright 1.65.2 and an existing Chromium headless shell (153.0.8010.12). The experiment and comparison code is pinned to [0376db5](https://github.com/LIshuaiDong333/gui-harvest-lab/tree/0376db5de3e05a12e0a0ca8d9134901a5ad694c8). The run used the five published seeds and the bundled browser fixture.

| Check | Observed result |
| --- | --- |
| Unit tests | 10 passed |
| Equal-budget experiment | 271/450 original, 269/450 updated. The recomputed report matched the published bytes. |
| Minimum validation repairs of 1, 4, 8 and 12 | 269, 238, 159 and 144 successes out of 450. The recomputed report matched the published bytes. |
| Appendix B | Maximum absolute difference across 12 weighted scores was 0.00695 percentage points. |
| Chromium replay | All 42 trial traces and outcomes matched the published behavioral fields. On the nine held-out executions, the seed passed 3 and the candidate passed 7. |

## Repeat the checks

Run from the repository root, with a Python environment containing the [pinned browser dependencies](../browser_case/requirements.txt).

```sh
python -m unittest discover -s tests -v
python -m harvest_lab --check
python -m harvest_lab.promotion_floor --check
python paper_tables/check.py
python browser_case/replay.py --out replays/linux-check --browser /path/to/chromium
python browser_case/check_replay.py replays/linux-check/evidence.json
```

Supply an empty output directory. To use Playwright's managed Chromium, install it with `python -m playwright install --with-deps chromium` and omit `--browser`. The browser comparison checks the series of actions and persisted outcomes. Screenshot pixels can vary with the renderer.

| Published report | SHA-256 |
| --- | --- |
| [Paired experiment](data/report.json) | `80dfb310f326ba68a5894ec35dd282c09b01fbd5d8d03ff13f680395cf1776ef` |
| [Promotion thresholds](data/promotion-floor.json) | `ca2af48c5a1b2d6655a6cb068e35c937e91314b56cc84aa2ad42d9b2bcc4e930` |
