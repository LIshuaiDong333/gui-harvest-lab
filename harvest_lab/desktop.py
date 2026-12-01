"""Small partially observable desktop workflows used for a mechanism-level experiment."""

from dataclasses import dataclass
import hashlib
import random


# Each application supplies a real two-step goal vocabulary. Its layout and
# interruption parameters are sampled independently of the vocabulary.
APPS = {
    "diagnosis": {
        "Ledger": ("Review entry", "Post entry"),
        "Parcel": ("Inspect parcel", "Book pickup"),
        "Library": ("Check title", "Reserve title"),
    },
    "validation": {
        "Calendar": ("Inspect slot", "Book slot"),
        "Studio": ("Preview clip", "Export clip"),
    },
    "test": {
        "Gallery": ("Preview image", "Publish image"),
        "Notebook": ("Review note", "Pin note"),
        "Archive": ("Inspect record", "File record"),
    },
}
REPEATS = 3
STEP_CAP = 12
TASKS_PER_APP = 10
SIGNALS = ("busy", "collapsed", "dialog", "incomplete")
STYLES = ("shortcut", "inspect")
STATUS = {
    "busy": "Saving…", "collapsed": "More actions available",
    "dialog": "Confirmation required", "incomplete": "Required value missing",
    "ready": "Ready", "done": "Completed",
}
PRIMARY = {
    "busy": "Wait for update", "collapsed": "Open actions menu",
    "dialog": "Confirm dialog", "incomplete": "Supply required value",
}
QUICK = {
    "busy": "Refresh view", "collapsed": "Keyboard shortcut",
    "dialog": "Press Escape", "incomplete": "Accept default",
}


def rng_for(*parts):
    key = "|".join(map(str, parts)).encode("utf-8")
    return random.Random(int.from_bytes(hashlib.sha256(key).digest()[:12], "big"))


@dataclass(frozen=True)
class Stage:
    problem: str
    primary_supported: bool
    shortcut_supported: bool
    latency: int


@dataclass(frozen=True)
class Episode:
    app: str
    task: str
    targets: tuple
    stages: tuple
    seed: int
    repeat: int


def episodes(split, seed):
    items = []
    for app, targets in APPS[split].items():
        for task in range(TASKS_PER_APP):
            layout = rng_for(seed, app, task, "layout")
            # Keep one easy case, some single-fault cases and composite workflows.
            faults = [layout.choice(SIGNALS) for _ in targets]
            if task < 6:
                faults[layout.randrange(2)] = "ready"
            if task == 0:
                faults = ["ready", "ready"]
            for repeat in range(REPEATS):
                variation = rng_for(seed, app, task, repeat, "execution")
                stages = []
                for fault in faults:
                    # A transient interruption can disappear on a repeated run.
                    visible = fault if variation.random() > 0.12 else "ready"
                    # Shortcut and explicit-control reliability vary by app and fault.
                    channel = rng_for(seed, app, fault, "affordances")
                    inspect_rate = channel.uniform(0.35, 1.0)
                    shortcut_rate = channel.uniform(0.35, 1.0)
                    stages.append(Stage(visible, variation.random() < inspect_rate,
                                        variation.random() < shortcut_rate,
                                        variation.randint(1, 3)))
                items.append(Episode(app, f"workflow-{task + 1:02}", targets,
                                     tuple(stages), seed, repeat))
    return items


class Desktop:
    def __init__(self, episode):
        self.episode = episode
        self.index = 0
        self.mode = "ready"
        self.remaining = 0
        self._enter()

    def _enter(self):
        if self.index == len(self.episode.targets):
            self.mode = "done"
            return
        stage = self.episode.stages[self.index]
        # Busy is revealed only after an initial attempt to submit.
        self.mode = "ready" if stage.problem == "busy" else stage.problem
        self.remaining = stage.latency if stage.problem == "busy" else 0

    def observe(self):
        if self.mode == "done":
            return {"screen": "Receipt", "status": STATUS["done"], "controls": []}
        target = self.episode.targets[self.index]
        controls = {
            "ready": [target], "busy": ["Progress indicator"],
            "collapsed": ["Open actions menu"],
            "dialog": ["Confirm dialog", "Dialog body"],
            "incomplete": ["Supply required value", target],
        }[self.mode]
        return {"screen": f"{self.episode.app} · {target}",
                "status": STATUS[self.mode], "controls": controls}

    def act(self, action):
        stage = self.episode.stages[self.index]
        target = self.episode.targets[self.index]
        if self.mode == "ready" and action == target:
            if self.remaining:
                self.mode = "busy"
            else:
                self.index += 1
                self._enter()
        elif self.mode in SIGNALS:
            if action == PRIMARY[self.mode] and stage.primary_supported:
                if self.mode == "busy":
                    self.remaining -= 1
                    if self.remaining == 0:
                        self.index += 1
                        self._enter()
                else:
                    self.mode = "ready"
            elif action == QUICK[self.mode] and stage.shortcut_supported:
                if self.mode == "busy":
                    self.remaining = 0
                    self.index += 1
                    self._enter()
                else:
                    self.mode = "ready"


def visible_signal(frame):
    return next((name for name in SIGNALS if STATUS[name] == frame["status"]), None)


def run_episode(item, rules, capture=False):
    env = Desktop(item)
    # The fixed policy follows the next intent shown by the workflow title.
    # Rule dispatch sees only its public observation and current intent.
    steps = []
    repeated = 0
    previous_noop = None
    for action_count in range(1, STEP_CAP + 1):
        before = env.observe()
        intent = before["screen"].split(" · ", 1)[1]
        signature = visible_signal(before)
        style = rules.get(signature)
        if style == "inspect":
            action = PRIMARY[signature]
        elif style == "shortcut":
            action = QUICK[signature]
        else:
            action = intent
        env.act(action)
        after = env.observe()
        no_effect = after == before
        noop = (before["screen"], before["status"], action) if no_effect else None
        repeated += int(noop is not None and noop == previous_noop)
        previous_noop = noop
        if capture:
            steps.append({"action": action, "intent": intent, "before": before,
                          "after": after, "signal": signature})
        if env.mode == "done":
            break
    success = env.mode == "done"
    # Only terminal failure signatures can motivate a patch. Internal layout
    # labels and the generator's supported-shortcut flags never reach the proposer.
    terminal = visible_signal(env.observe()) if not success else None
    return {"app": item.app, "task": item.task, "seed": item.seed,
            "repeat": item.repeat, "success": success, "actions": action_count,
            "repeated_noops": repeated, "terminal": terminal,
            "steps": steps}
