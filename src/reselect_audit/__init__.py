"""Audit a grader change with held-out selection and paired contrasts."""
from collections import defaultdict
from csv import DictReader
from math import fsum, isfinite
from pathlib import Path
import numpy as np
from scipy.stats import t
CELLS = ("old_old", "old_new", "new_old", "new_new")
def read_csv(path):
    """Read a table as records, preserving text IDs and leading zeroes."""
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        reader = DictReader(stream, strict=True)
        fields = reader.fieldnames or []
        if not fields or len(set(fields)) != len(fields) or any(not x.strip() for x in fields):
            raise ValueError("Expected a nonempty CSV with unique, named columns")
        for n, row in enumerate(reader, 2):
            if None in row or None in row.values():
                raise ValueError(f"Record {n} has the wrong number of fields")
            yield row
def _key(row, *fields):
    labels = []
    for field in fields:
        value = row.get(field)
        if value is None or not str(value).strip():
            raise ValueError(f"Missing {field}")
        labels.append(str(value).strip())
    return tuple(labels)
def _scores(row, fields, low):
    values = []
    for name in fields:
        try:
            x = float(row[name])
        except (TypeError, KeyError, ValueError, OverflowError) as error:
            raise ValueError(f"Expected a number in {name}") from error
        if not isfinite(x) or not low <= x <= 1:
            raise ValueError(f"{name} must be in [{low}, 1]")
        values.append(x)
    return values
def _stats(x):
    n = len(x)
    mean = float(np.mean(x))
    ci = None
    if n > 1:
        half = float(t.ppf(0.975, n - 1) * np.std(x, ddof=1) / np.sqrt(n))
        ci = [mean - half, mean + half]
    return {"mean_pp": mean, "ci95_pp": ci}
def replay(rows):
    """Summarize four paired per-item differences, with equal weight per item."""
    table = {}
    for row in rows:
        key = _key(row, "fold", "item")
        if key in table:
            raise ValueError(f"Duplicate item {key}")
        table[key] = _scores(row, CELLS, -1)
    if not table:
        raise ValueError("Expected at least one item")
    by_fold = defaultdict(list)
    for (fold, item), scores in sorted(table.items()):
        by_fold[fold].append(scores)
    folds = {}
    for f, values in by_fold.items():
        means = (100 * np.mean(values, axis=0)).tolist()
        folds[f] = {"n": len(values), "means_pp": dict(zip(CELLS, means))}
    a, b, c, d = 100 * np.vstack([row for values in by_fold.values() for row in values]).T
    return {
        "n": len(table),
        "folds": folds,
        "cells": {k: _stats(x) for k, x in zip(CELLS, (a, b, c, d))},
        "changes": {
            "rescore_only": _stats(b - a),
            "reselect_after_rescoring": _stats(d - b),
            "total": _stats(d - a),
            "selection": _stats(((c - a) + (d - b)) / 2),
            "scoring": _stats(((b - a) + (d - c)) / 2),
        },
    }
def compare(rows, baseline):
    """Select the strongest non-baseline model twice on each training split."""
    bank = defaultdict(dict)
    baseline = str(baseline).strip()
    models = set()
    for row in rows:
        fold, item, model = _key(row, "fold", "item", "model")
        if model in bank[fold, item]:
            raise ValueError(f"Duplicate score for {(fold, item, model)}")
        bank[fold, item][model] = _scores(row, ("old", "new"), 0)
        models.add(model)
    if baseline not in models or len(models) < 2:
        raise ValueError("Provide the named baseline and at least one challenger")
    groups = defaultdict(list)
    for key, record in sorted(bank.items()):
        if set(record) != models:
            raise ValueError(
                f"Incomplete model panel at {key}. Missing {sorted(models - set(record))}"
            )
        groups[key[0]].append((key[1], record))
    if len(groups) < 2:
        raise ValueError("Leave-one-fold-out selection requires at least two folds")
    names = sorted(models - {baseline})
    totals = {
        f: {m: tuple(fsum(r[m][j] for _, r in records) for j in range(2)) for m in names}
        for f, records in groups.items()
    }
    decisions = {}
    paired = []
    for test, records in groups.items():
        train = [f for f in groups if f != test]
        chosen = [max(names, key=lambda m: fsum(totals[f][m][j] for f in train)) for j in range(2)]
        decisions[test] = {
            "old": chosen[0],
            "new": chosen[1],
            "training_items": len(bank) - len(records),
        }
        for item, r in records:
            delta = [r[m][j] - r[baseline][j] for m in chosen for j in range(2)]
            paired.append({"fold": test, "item": item, **dict(zip(CELLS, delta))})
    result = replay(paired)
    result.update(baseline=baseline, choices=decisions)
    return result
