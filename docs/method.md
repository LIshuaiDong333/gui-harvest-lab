# Experiment protocol

Can experience with one repair help an optimizer choose its *next* repair? This small experiment holds the starting harness, desktop episodes, edit library and evaluation budget constant and changes one thing at the fork: how the optimizer orders two candidate recovery strategies.

## What the two papers contribute

GUI-HARVEST aligns actions with before/after screenshots, compares repeated executions, clusters failures across tasks and tests the predicted effect of a bounded edit. Here the same sequence operates on structured screen observations in a generated desktop. A fixed controller issues the next intended action. The writable harness is a dictionary of recovery rules. Each edit adds one signal-to-action mapping. The experiment uses authored candidate actions and a rule-based proposer. The measured endpoint is reaching a receipt screen within 12 actions. [GUI-HARVEST project and paper](https://garyyang12345.github.io/projects/gui-harvest/)

MetaRSI evaluates an updated improver by returning to the same first-generation system and letting the original and updated improvers use the same budget. This experiment adopts that fork from §5.4. Its learned change is small enough to inspect directly: it reorders two edit families using measured first-generation validation gains. The original MetaRSI paper also studies data, model-weight and scaffold updates. Here all changes affect the harness or its edit ordering. [MetaRSI §5.4](https://arxiv.org/html/2609.06396v2#S5.SS4)

The fixtures use English screen titles, status text and control labels. The held-out apps share the same two-stage task grammar and interruption vocabulary. Results measure transfer across generated fixtures of this family. OSWorld, model-generated code edits, screenshot interpretation by a vision model and the original papers’ benchmark scores are outside the measured setting.

## Desktop and splits

| Split | Applications | Episodes per seed |
|---|---|---:|
| Diagnosis | Ledger, Parcel, Library | 90 |
| Validation | Calendar, Studio | 60 |
| Held-out evaluation | Gallery, Notebook, Archive | 90 |

Every application has ten workflows. Each workflow has two named goals and three executions with reproducible variations in interruptions, controls and wait times. The four observable interruption types are busy, collapsed controls, a modal dialog and an incomplete form. The fixed controller receives the public screen and the intent. Each rule dispatches either a conventional shortcut or an explicit recovery action. Both actions can fail. The probability of each control working varies with the seed, app and interruption, and the two branches see exactly the same outcomes for the same case.

The seed list is 17, 31, 47, 61 and 79. A local SHA-256-derived random stream makes each workflow independent of iteration order. The generator's internal interruption schedule and action-effect flags are hidden from the optimizer. Its evidence consists of the visible terminal status and the repeated-task grouping. The scorer can additionally see whether the terminal receipt was reached.

## How a version is promoted

1. Run the current harness on the diagnosis applications. A failure signature qualifies when it ends at least two executions of one workflow and satisfies this recurrence criterion on at least two distinct workflows. Rank qualifying signals by affected workflows, then by affected executions and finally by signal name.
2. During calibration, generate one shortcut edit and one explicit-control edit for the most frequent qualifying signal. Before evaluating either edit, predict fewer validation episodes ending on that signal and more completed workflows.
3. Validate each candidate on the same episodes as its parent. Promotion requires an increase in completed episodes, a reduction in terminal failures of the targeted type and zero lost parent successes. Choose the eligible edit with the most newly completed episodes. Ties retain the initial family order. This produces the shared first-generation harness.
4. Fork that harness. The original improver keeps the shortcut-first order. The updated improver ranks the two families by the gains measured during calibration. The ordering is frozen for the two proposal slots in each branch. Both branches use identical recurrence extraction, validation gates, edit vocabulary and rules for skipping tried or already-installed repairs.
5. Run both improvers for two candidate slots each. For each slot, reserve 90 diagnosis episodes and two blocks of 60 validation episodes (incumbent and candidate), each capped at 12 actions. An exhausted slot is evaluated as a no-op under the same cap. Actual action counts can differ because successes terminate early. A no-update baseline and the shared first-generation harness are reference checkpoints.
6. Freeze the branches and evaluate every checkpoint on the three held-out apps. Each checkpoint sees 450 episodes. Test outcomes appear only after optimization. The updated and original episode outcomes are paired by seed, application, workflow and repeat.

## Reading the report

The primary comparison is **updated minus original** on the held-out episodes. The new edit order wins 19 episodes the original misses; the original wins 21 the updated misses; both give the same binary result in 410. This gives −2/450, or **−0.44 percentage points**. By seed the updated branch leads once, ties twice and trails twice. The fixture demonstrates successful harness edits and an inconclusive or slightly adverse aggregate effect of this specific meta-update. Shared templates and repeated workflows create correlated episodes; avoid interpreting all 450 as independent replications.

| Checkpoint | Completed | Total actions | Repeated visually unchanged actions |
|---|---:|---:|---:|
| Frozen baseline | 73 / 450 | 4,670 | 3,946 |
| Shared first generation | 138 / 450 | 4,136 | 3,252 |
| Original improver | 271 / 450 | 3,005 | 1,842 |
| Updated improver | 269 / 450 | 3,029 | 1,858 |

A repeated visually unchanged action is the second or later consecutive identical action on the same visible screen and status, where the frame appears unchanged before and after. This descriptive measure includes legitimate waiting when a progress indicator has no visible change. The cost measure is desktop actions and capped episode budgets. The local optimizer makes no model calls.

The full JSON includes all 450 matched cases under `runs[].test_cases`, actual branch interaction costs, source evidence, candidate benefits and regression counts. The trace viewer samples the first available case of each outcome type per seed. These examples illustrate the loop; aggregate scores use every case, including those omitted from the viewer. The short identifiers in candidate logs are the first 16 hexadecimal characters of SHA-256 over canonical JSON.

## Reproduction

From the repository root, use Python 3.10 or newer. The experiment uses only the standard library.

```sh
python -m harvest_lab --check
python -m unittest discover -s tests -v
python -m harvest_lab --seeds 101 103 107 --output alternate-report.json
```

The first command recomputes the published experiment and checks its complete serialized report byte-for-byte. The final command runs an independent seed set and writes a separate report. [Experiment report](data/report.json)
