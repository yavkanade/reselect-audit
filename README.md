# reselect-audit

**You fixed the grader. Would you still choose the same model?**

A grader can change which models reach the final comparison. If you only rescore the finalists, you miss every candidate that the old grader screened out.

In a replay of 118 math problems, a four-model team led a single model by **5.60 percentage points**. Regrading the same choices left a **4.20-point** lead. Repeating selection as well moved the estimate to **−0.77 points**. The final interval crosses zero, so these results leave the winner open.

| Selected with | Evaluated with | Team minus single | 95% item interval |
|---|---|---:|---:|
| Original grader | Original grader | +5.60 pp | [+2.52, +8.68] |
| Original grader | Corrected grader | +4.20 pp | [+1.04, +7.35] |
| Corrected grader | Original grader | +1.89 pp | [−1.21, +4.98] |
| Corrected grader | Corrected grader | −0.77 pp | [−3.15, +1.60] |

[Walk through the example](examples/walkthrough.ipynb) · [Data and methods](examples/README.md)

## Run it

Use Python 3.11 or later. Both examples run locally from the repository root. No API keys or model downloads are needed.

~~~sh
git clone https://github.com/yavkanade/reselect-audit.git
cd reselect-audit
python -m pip install .
reselect-audit replay examples/scorio_contrasts.csv
reselect-audit compare examples/quick.csv --baseline anchor
~~~

Append `--json` to either command to get all four cells by fold, paired changes and intervals.

## Audit your own models

Save a row per model and item. Scores are fractions from 0 to 1, with higher scores better. Give related items the same fold so they stay together when held out.

~~~csv
fold,item,model,old,new
A,01,anchor,0.60,0.60
A,01,blue,0.80,0.75
A,01,green,0.25,0.35
B,01,anchor,0.60,0.60
B,01,blue,0.70,0.55
B,01,green,0.35,0.85
~~~

~~~python
from reselect_audit import compare, read_csv
audit = compare(read_csv("examples/quick.csv"), baseline="anchor")
print(audit["choices"]["A"])
print(audit["changes"]["reselect_after_rescoring"])
~~~

`compare` holds one fold out at a time. It chooses the challenger with the highest mean training score under each grader, breaking exact ties by model name. It evaluates both choices under both graders on the held-out items and subtracts the matching baseline score. The baseline model stays fixed and its scores can change. Each item receives equal weight. Provide at least two folds and the same model list for every item.

## Bring your own selection rule

If you select ensembles, tune prompts or match inference budgets, run your selection rule on the training folds under each grader. Record the four held-out differences as fractions in [−1, 1]. Use `replay` to summarize them.

~~~text
fold,item,old_old,old_new,new_old,new_new
~~~

The first word identifies the selection grader. The second identifies the evaluation grader. `replay` assumes that you kept held-out scores out of selection. The [Scorio example](examples/README.md) starts with these derived differences.

## Read the change

The extra change after rescoring is `new_new − old_new`. In the example it is **−4.97 pp**. To give equal weight to changing selection first and changing scoring first, the tool also reports

~~~text
selection = ((new_old − old_old) + (new_new − old_new)) / 2
scoring   = ((old_new − old_old) + (new_new − new_old)) / 2
total     = selection + scoring = new_new − old_old
~~~

Here the split is **−4.34 pp** from selection and **−2.03 pp** from scoring. This is an accounting identity. The intervals use a paired Student t calculation over items, conditional on the selected policies. Shared training folds and correlated items can make these intervals too narrow. They omit uncertainty from fitting new policies or generating fresh responses.

## Before you rerun selection

For a changed answer key, [Benchmark Key Audit](https://github.com/yavkanade/benchmark-key-audit) separates label changes from reordered options. For a changed panel of human readers, [Panel Sensitivity](https://github.com/yavkanade/panel-sensitivity) checks which studies could affect the lead. For a fixed energy budget, [Evaluation Controls](https://github.com/yavkanade/eval-controls#energy-at-a-checkpoint) checks which checkpoints can be compared at the same measured spend.

## Development

~~~sh
python -m unittest discover -s tests -v
python -m pip install ".[notebook]"
jupyter lab examples/walkthrough.ipynb
~~~

[MIT license](LICENSE). AI was heavily used in the development of this software.
