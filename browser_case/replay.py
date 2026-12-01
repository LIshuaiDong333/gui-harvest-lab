"""Run the archive-form case in Chromium and score it with the upstream release."""
import argparse
from contextlib import contextmanager
from functools import partial
import hashlib
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import shutil
import tempfile
from threading import Thread
from urllib.parse import urlencode

from gui_harvest.campaign.samples import build_sample
from gui_harvest.evidence.bundle import select_keyframes
from gui_harvest.evidence.render import change_fractions
from gui_harvest.evidence.trajectory import load_trajectory
from gui_harvest.roles.validator import utility_gate
from playwright.sync_api import sync_playwright


PIN = "8e64847c1b76fcd32355b64518e269f9780840ec"
VIEWPORT = {"width": 820, "height": 510}
REPEATS = 3
# Variation is paired by task and repeat across harnesses. Browser modes
# are fixtures controlled by the evaluator; the policy sees rendered controls.
SPLITS = {
    "search": {"Field notes": ("direct", "review", "review"),
               "Plate register": ("review", "direct", "review")},
    "validation": {"Atlas index": ("review", "locked", "direct"),
                   "Map folio": ("direct", "review", "locked")},
    "test": {"Reading list": ("review", "direct", "locked"),
             "Print inventory": ("direct", "review", "review"),
             "Weather journal": ("locked", "review", "direct")},
}
HERE = Path(__file__).resolve().parent


def dump(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def digest(data):
    return hashlib.sha256(data).hexdigest()


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


@contextmanager
def fixture_server():
    handler = partial(QuietHandler, directory=str(HERE))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}/catalog.html"
        finally:
            server.shutdown()
            thread.join()


def trial(browser, url, directory, record, mode, handle_dialog):
    directory.mkdir(parents=True)
    with browser.new_context(viewport=VIEWPORT, locale="en-US", reduced_motion="reduce") as context:
        page = context.new_page()
        page.goto(url + "?" + urlencode({"record": record, "mode": mode}))
        page.screenshot(path=directory / "step_0.png")
        steps = []

        def act(intent, control, operation):
            operation()
            image = f"step_{len(steps) + 1}.png"
            page.screenshot(path=directory / image)
            steps.append({"step_num": len(steps) + 1, "action": control, "plan": intent,
                          "screenshot_file": image, "dialog_visible": page.get_by_role("dialog").is_visible(),
                          "status": page.get_by_role("status").inner_text()})

        act("Choose the requested collection.", "select(Reference)",
            lambda: page.get_by_label("Collection", exact=True).select_option(label="Reference"))
        act("Commit the change.", "click(Save changes)",
            lambda: page.get_by_role("button", name="Save changes").click())
        if handle_dialog and page.get_by_role("dialog").is_visible():
            act("Acknowledge the visible collection change request.", "click(Confirm)",
                lambda: page.get_by_role("dialog").get_by_role("button", name="Confirm", exact=True).click())
        # End-state evaluator: reload, then read the public UI's persisted value.
        page.reload()
        passed = page.get_by_label("Collection", exact=True).input_value() == "Reference"
    (directory / "result.txt").write_text(str(int(passed)), encoding="ascii")
    (directory / "traj.jsonl").write_text("".join(json.dumps(s) + "\n" for s in steps), encoding="utf-8")
    trajectory = load_trajectory(str(directory), "chromium", 3, "archive-form")
    delta = change_fractions(trajectory)
    if any(value is None for value in delta[1:]):
        raise ValueError("An expected before/after screenshot could not be read.")
    return {"record": record, "passed": passed, "steps": steps, "frames": select_keyframes(trajectory, delta),
            "screen_change": delta[1:]}


def run_browser(executable, destination):
    fixture_hash = digest((HERE / "catalog.html").read_bytes())
    suite = digest(json.dumps([SPLITS, fixture_hash], sort_keys=True).encode())
    labels = {False: "seed", True: "candidate"}
    samples, rows = {}, []
    with tempfile.TemporaryDirectory() as tmp, fixture_server() as url, sync_playwright() as pw:
        tmp = Path(tmp)
        browser = pw.chromium.launch(executable_path=executable, headless=True)

        def evaluate(split, variant):
            harness = labels[variant]
            runs = {}
            for i in range(REPEATS):
                root = tmp / split / harness / f"r{i + 1}"
                root.mkdir(parents=True)
                runs[f"r{i + 1}"] = str(root)
                behavior = digest((HERE / "replay.py").read_bytes() + bytes([variant]))
                dump(root / "run_manifest.json", {
                    "code": {"behavior_sha256": behavior},
                    "model": {"name": "archive-form/accessibility-policy", "temperature": 0, "seed": 0},
                    "run": {"suite_meta_sha256": suite, "max_steps": 3, "screen_size": list(VIEWPORT.values()),
                            "action_space": "browser accessibility controls", "observation_type": "DOM and screenshot"},
                })
                for record, modes in SPLITS[split].items():
                    folder = root / "archive" / record
                    data = trial(browser, url, folder, record, modes[i], variant)
                    data.update(split=split, harness=harness, repeat=i + 1, fixture=modes[i])
                    rows.append(data)
                    if split == "test" and record == "Reading list" and i == 0:
                        for frame in data["frames"]:
                            shutil.copyfile(folder / f"step_{frame}.png", destination / f"{harness}-{frame}.png")
            samples[(split, variant)] = build_sample(runs, expected_k=REPEATS)

        evaluate("search", False)
        sources = {r["record"] for r in rows if not r["passed"] and r["steps"][-1]["dialog_visible"]}
        # Only one possible edit in this case. Require recurrence on distinct search tasks.
        if len(sources) < 2:
            raise RuntimeError("Insufficient search evidence to propose confirmation handling.")
        prediction = "Resolve a visible confirmation dialog after Save and persist the requested collection."
        evaluate("search", True)
        for variant in labels:
            evaluate("validation", variant)
        gate = utility_gate(samples["search", False], samples["search", True],
                            samples["validation", False], samples["validation", True])
        evidence_rows = [r for r in rows if r["split"] == "search" and r["harness"] == "candidate"
                         and r["steps"][1]["dialog_visible"]]
        behavior_passed = bool(evidence_rows) and all(r["passed"] and len(r["steps"]) == 3
                                                       and not r["steps"][-1]["dialog_visible"] for r in evidence_rows)
        promoted = gate["passed"] and behavior_passed
        # Both versions are frozen before test evaluation; neither selects a new policy here.
        for variant in labels:
            evaluate("test", variant)
        version = browser.version
        browser.close()
    summary = {}
    for split in SPLITS:
        summary[split] = {}
        for harness in labels.values():
            selected = [r for r in rows if r["split"] == split and r["harness"] == harness]
            summary[split][harness] = {"passed": sum(r["passed"] for r in selected), "runs": len(selected)}
    dump(destination / "evidence.json", dict(upstream_commit=PIN, browser_version=version, viewport=VIEWPORT,
         suite_sha256=suite, evidence_tasks=sorted(sources), prediction=prediction, utility_gate=gate["passed"],
         behavior_gate=behavior_passed, promoted=promoted, delta_search=gate["delta_search"],
         delta_validation=gate["delta_validation"], summary=summary, trials=rows))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, required=True, help="New or empty output directory")
    cli.add_argument("--browser", default=None, help="Optional path to an installed Chromium or Chrome")
    args = cli.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    if any(args.out.iterdir()):
        cli.error("--out must be empty")
    run_browser(args.browser, args.out)
