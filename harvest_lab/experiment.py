"""Evidence-driven bounded harness search and a matched second-generation fork."""

from collections import Counter, defaultdict
import hashlib
import json
from statistics import mean

from .desktop import APPS, REPEATS, STEP_CAP, STYLES, episodes, run_episode

SEEDS = (17, 31, 47, 61, 79)
PROPOSAL_BUDGET = 2
ARMS = ("baseline", "first_generation", "original", "updated")


def fingerprint(value):
    content = json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(content).hexdigest()[:16]


def evaluate(items, rules):
    return [run_episode(item, rules) for item in items]


def metrics(rows):
    wins = sum(row["success"] for row in rows)
    return {"successes": wins, "episodes": len(rows), "success_rate": wins / len(rows),
            "actions": sum(row["actions"] for row in rows),
            "repeated_noops": sum(row["repeated_noops"] for row in rows)}


def evidence(rows):
    # Count the same symptom on independent executions of the same task,
    # then retain patterns shared by at least two distinct tasks.
    task_counts = defaultdict(Counter)
    for row in rows:
        if row["terminal"]:
            task_counts[row["terminal"]][(row["app"], row["task"])] += 1
    eligible = []
    for signal, counts in task_counts.items():
        recurrent = {key: n for key, n in counts.items() if n >= 2}
        if len(recurrent) >= 2:
            eligible.append({"signal": signal, "tasks": len(recurrent),
                             "runs": sum(recurrent.values()),
                             "examples": sorted("/".join(k) for k in recurrent)[:3]})
    return sorted(eligible, key=lambda row: (-row["tasks"], -row["runs"], row["signal"]))


def score_edit(signal, style, parent, items, prior):
    candidate = {**parent, signal: style}
    prediction = f"Fewer validation episodes end on {signal}; more reach the receipt."
    measured = evaluate(items, candidate)
    repaired = sum(not old["success"] and new["success"] for old, new in zip(prior, measured))
    broken = sum(old["success"] and not new["success"] for old, new in zip(prior, measured))
    change = sum(r["terminal"] == signal for r in prior) - sum(r["terminal"] == signal for r in measured)
    accepted = repaired > broken and change > 0 and broken == 0
    trial = {"signal": signal, "style": style, "prediction": prediction,
             "gain": repaired - broken, "repaired": repaired, "regressed": broken,
             "targeted_failures_removed": change, "passed_gates": accepted,
             "parent_id": fingerprint(parent), "candidate_id": fingerprint(candidate),
             "validation_episodes": len(items), "validation_actions": metrics(measured)["actions"]}
    return trial, candidate, measured


def calibrate(train, valid):
    parent = {}
    diagnose = evaluate(train, parent)
    ranked = evidence(diagnose)
    if not ranked:
        raise ValueError("Calibration requires a recurring failure on two or more tasks")
    source = ranked[0]
    previous = evaluate(valid, parent)
    trials = []
    children = []
    for style in STYLES:
        trial, candidate, _ = score_edit(source["signal"], style, parent, valid, previous)
        trials.append(trial)
        children.append(candidate)
    # The first term is shared. The meta-update prioritizes the action family
    # with higher paired validation gain; stable ties keep the original policy.
    order = sorted(range(len(trials)), key=lambda i: -trials[i]["gain"])
    selected = next((i for i in order if trials[i]["passed_gates"]), None)
    first = children[selected] if selected is not None else parent
    learned_order = [trials[i]["style"] for i in order]
    return first, learned_order, {"evidence": source, "candidates": trials, "selected": selected,
                                 "rules": first, "id": fingerprint(first),
                                 "style_order_before": list(STYLES), "style_order_after": learned_order,
                                 "diagnosis_episodes": len(diagnose),
                                 "validation_episodes": len(previous) * (len(STYLES) + 1)}


def improve(start, priorities, train, valid, *, min_repairs=1):
    if min_repairs < 1:
        raise ValueError("The promotion floor must be positive")
    current = dict(start)
    tried = set()
    log = []
    calls = Counter()
    for _ in range(PROPOSAL_BUDGET):
        diagnostic = evaluate(train, current)
        prior = evaluate(valid, current)
        ranked = evidence(diagnostic)
        options = [(row, style) for row in ranked if row["signal"] not in current
                   for style in priorities if (row["signal"], style) not in tried]
        calls["diagnosis_episodes"] += len(train)
        calls["validation_episodes"] += 2 * len(valid)
        calls["actions"] += metrics(diagnostic)["actions"] + metrics(prior)["actions"]
        if options:
            row, style = options[0]
            signal = row["signal"]
            trial, child, measured = score_edit(signal, style, current, valid, prior)
            trial["passed_gates"] = trial["passed_gates"] and trial["repaired"] >= min_repairs
            tried.add((signal, style))
            if trial["passed_gates"]:
                current = child
            trial["evidence"] = row
        else:
            # Even an exhausted proposal slot receives the same validation budget.
            measured = evaluate(valid, current)
            trial = {"style": None, "signal": None, "passed_gates": False,
                     "reason": "No untried edit supported by repeated evidence."}
        calls["actions"] += metrics(measured)["actions"]
        log.append(trial)
    return current, {"start_id": fingerprint(start), "end_id": fingerprint(current),
                     "priority": list(priorities), "rules": current, "trials": log,
                     "cost": dict(calls)}


def trace_samples(items, arms, rows):
    selected = set()
    groups = []
    # Show the first discordant pair in either direction, common repair and residual
    # failure, when available. Summary metrics always use the full evaluation.
    predicates = [
        ("updated-only", lambda o, u, b: u and not o),
        ("original-only", lambda o, u, b: o and not u),
        ("shared-repair", lambda o, u, b: u and o and not b),
        ("residual-failure", lambda o, u, b: not u and not o),
    ]
    for category, predicate in predicates:
        for i, item in enumerate(items):
            if i in selected:
                continue
            if predicate(rows["original"][i]["success"], rows["updated"][i]["success"],
                         rows["baseline"][i]["success"]):
                selected.add(i)
                for arm in ARMS:
                    trace = run_episode(item, arms[arm], capture=True)
                    trace.update({"id": f"{item.seed}/{item.app}/{item.task}/{item.repeat}/{arm}",
                                  "arm": arm, "selection": category})
                    groups.append(trace)
                break
    return groups


def run(seeds=SEEDS):
    if not seeds or len(set(seeds)) != len(seeds):
        raise ValueError("Use one or more distinct seeds")
    joined = {arm: [] for arm in ARMS}
    runs, paired, traces = [], [], []
    for seed in seeds:
        train, valid = episodes("diagnosis", seed), episodes("validation", seed)
        first, learned, history = calibrate(train, valid)
        original, o_log = improve(first, STYLES, train, valid)
        updated, u_log = improve(first, learned, train, valid)
        # The test split is generated only after both branches are frozen.
        test = episodes("test", seed)
        arms = dict(zip(ARMS, ({}, first, original, updated)))
        rows = {arm: evaluate(test, rules) for arm, rules in arms.items()}
        for arm in ARMS:
            joined[arm].extend(rows[arm])
        per_arm = {arm: metrics(rows[arm]) for arm in ARMS}
        ow, uw = per_arm["original"]["success_rate"], per_arm["updated"]["success_rate"]
        signed = Counter(int(u["success"]) - int(o["success"])
                         for o, u in zip(rows["original"], rows["updated"]))
        paired.append({"seed": seed, "original_rate": ow, "updated_rate": uw, "delta": uw - ow,
                       "updated_only": signed[1], "original_only": signed[-1], "ties": signed[0]})
        cases = [
            {"app": item.app, "task": item.task, "repeat": item.repeat,
             "outcomes": {arm: {k: rows[arm][i][k] for k in
                          ("success", "terminal", "actions", "repeated_noops")} for arm in ARMS}}
            for i, item in enumerate(test)
        ]
        runs.append({"seed": seed, "first_generation": history, "test_cases": cases, "original": o_log, "updated": u_log,
                     "heldout": per_arm, "test_episode_ids_sha256": fingerprint([
                         [item.app, item.task, item.seed, item.repeat] for item in test])})
        traces.extend(trace_samples(test, arms, rows))
    summary = [{"arm": arm, **metrics(joined[arm])} for arm in ARMS]
    return {"schema_version": 1, "seeds": list(seeds), "budget": {
                "proposals_per_branch": PROPOSAL_BUDGET, "step_cap": STEP_CAP,
                "repeats": REPEATS, "unit": "candidate slots and episode step caps",
                "diagnosis_episodes_per_branch": runs[0]["original"]["cost"]["diagnosis_episodes"],
                "validation_episodes_per_branch": runs[0]["original"]["cost"]["validation_episodes"]},
            "splits": {name: list(apps) for name, apps in APPS.items()},
            "summary": summary, "paired": paired, "mean_paired_delta": mean(p["delta"] for p in paired),
            "runs": runs, "traces": traces}
