# Two ways to use the audit

## Run selection from scores

[quick.csv](quick.csv) is synthetic. Two challengers compete against a fixed baseline on two folds. On fold B, blue has the higher original mean (0.75 vs 0.425). Green has the higher corrected mean (0.90 vs 0.60). Holding out A therefore switches the chosen model from blue to green. The corrected mean on A drops from 0.70 to 0.40. The baseline scores 0.60.

Use `compare` when the same candidates have both scores for every item. A fold and item ID together identify an observation. Model labels are case sensitive. Empty IDs, duplicate records, incomplete panels and out-of-range scores fail validation.

## Replay a budget-matched comparison

[scorio_contrasts.csv](scorio_contrasts.csv) contains derived question-level differences from a reanalysis of [Scorio Trace](https://huggingface.co/datasets/harimo/scorio-trace) by Hariri and colleagues ([paper](https://arxiv.org/abs/2603.10960)). The four contrasts and the regrading analysis are our calculations. The upstream authors did not report the estimates shown here.

The source bank has 80 responses per configuration, 20 configurations and 120 problems. This analysis retained 118 problems across AIME 2024 (29), AIME 2025 (30), BrUMO 2025 (29) and HMMT February 2025 (30). It follows the original preview cohort, which omitted AIME 2024 index 0, and excludes the set-valued BrUMO 2025 problem at index 22. Item indices are zero-based within each contest.

1. Hold out a tournament. Rank configurations on the other three using the mean of their tournament accuracies. Each question contributes ten contiguous eight-response plurality votes per configuration. Failed extractions abstain. The first contributing draw breaks a voting tie.
2. Take the top four configurations, breaking ties by name. Give each two calls. Match each single model to the team's expected generated-token cost within each tournament, interpolating between adjacent integer call counts. Require the training budgets to lie between 1 and 80 calls. Select the single model with the highest mean training tournament accuracy.
3. Repeat selection using corrected answer equivalence for vote grouping and credit. The chosen single model changed on three folds. The team changed on one.
4. Score both selections under both graders on the held-out tournament. For each item, subtract the single model's expected credited-answer probability from the team's under sampling without replacement from the saved responses. Average the resulting differences over items.

The bundled table starts after step 4. It reproduces the four means, paired changes and intervals without distributing response text, prompts or answer keys. It cannot reconstruct the upstream parser or refit the budget-matched rosters. Token matching leaves latency, memory and monetary cost unconstrained.

Each of `old_old`, `old_new`, `new_old` and `new_new` is a difference in [−1, 1]. A positive sign favors the team. The command line multiplies by 100 to display percentage points. A single observation has no interval, shown as `null` in JSON.
