# Device log triage

A 1,800 KB backup is routine. A 40 KB transfer to an unknown destination deserves a closer look. How much does a detector miss when it only considers file size?

This small Python project compares two alert rules on **16 synthetic events grouped into eight scenarios**. Run it locally to inspect every decision, including the mistakes.

## Run in a minute

Use Python 3.10 or later. No packages, credentials or network access are needed after downloading the project.

```sh
git clone https://github.com/azeefafrie/device-log-triage.git
cd device-log-triage
python triage.py
python -m unittest -v
```

On systems where Python 3 is installed as `python3`, use that command instead.

## What changes when a rule considers context?

The **size rule** alerts on any transfer of at least 1,500 KB.

The **context rule** exempts the designated backup destination from that threshold. It also flags transfers outside the two recognised destinations and four failed logins without an intervening successful login in the same scenario.

On the included examples, five scenarios are suspicious and three are normal.

- **Size rule** caught 2 of 5 suspicious scenarios and flagged 1 of 3 normal scenarios. Precision was 66.7%, recall was 40.0% and F1 was 50.0%.
- **Context rule** caught 4 of 5 suspicious scenarios and flagged 0 of 3 normal scenarios. Precision was 100%, recall was 80.0% and F1 was 88.9%.

These are hand-built examples for explaining trade-offs. They do not estimate performance in a hospital.

## Inspect the mistakes

- **backup** shows why the size rule produces a false positive. The destination is expected, despite the large file.
- **unknown** shows why a small transfer can still matter. The context rule checks its destination.
- **export** triggers two reasons but counts once. Metrics use scenarios as the unit of analysis.
- **split** is missed by both rules. Two 800 KB transfers to the ward total 1,600 KB, but neither crosses the threshold individually.

Try `python triage.py --threshold 800`. The split case now triggers an alert. Before lowering the threshold in practice, test how many ordinary transfers would also trigger it. The tiny sample cannot answer that question.

## Read the code

1. [events.csv](events.csv) contains ordered input rows. Each scenario represents a single simulated device session. Login events have a blank destination and zero KB.
2. [triage.py](triage.py) groups the input and returns a set of reasons for each scenario. The rules never see the labels.
3. [truth.csv](truth.csv) supplies one label per scenario for scoring. The program checks for missing or duplicate labels.
4. [test_triage.py](test_triage.py) covers thresholds, login resets, scenario scoring and known limitations.

For custom synthetic inputs, run `python triage.py --events events.csv --truth truth.csv` with your own paths. The output distinguishes true positives (TP), false positives (FP), true negatives (TN) and false negatives (FN). FPR is the proportion of normal scenarios that triggered alerts.

## Limitations and next experiment

This demo assumes ordered events and preassigned scenario IDs. It has no timestamps, so the login counter cannot distinguish four attempts in a minute from four in a day. It also trusts the backup destination. A useful next experiment would add timestamps, group transfers by device and destination over a rolling window, and test both busy legitimate sessions and unexpected backups.

## Scope

An AI-assisted portfolio demonstration inspired by my healthcare security project at UEA. The code and examples were created separately for this repository. No patient records, university submissions or team source files are included.
