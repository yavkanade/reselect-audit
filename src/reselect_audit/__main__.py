import argparse
import csv
import json
from . import compare, read_csv, replay
def render(result):
    lines = [
        f"{result['n']} items in {len(result['folds'])} folds | differences in percentage points",
        "Selection / grading       Mean        95% item interval",
    ]
    for label, v in result["cells"].items():
        bounds = v["ci95_pp"]
        interval = "n/a" if bounds is None else f"[{bounds[0]:+.2f}, {bounds[1]:+.2f}]"
        lines.append(f"{label.replace('_', ' / '):22} {v['mean_pp']:+7.2f}       {interval}")
    lines.append("Change from original to corrected")
    for label in ("total", "selection", "scoring"):
        lines.append(f"  {label:20} {result['changes'][label]['mean_pp']:+7.2f}")
    if "choices" in result:
        lines.append(f"Held-out fold | old -> new | baseline = {result['baseline']}")
        for fold, d in result["choices"].items():
            lines.append(f"  {fold} | {d['old']} -> {d['new']}")
    lines.append("Intervals condition on the fitted choices and treat items as independent.")
    return "\n".join(lines)
def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Audit a change in grading with held-out paired differences."
    )
    modes = parser.add_subparsers(dest="mode", required=True)
    for key, message in (
        ("compare", "Reselect challengers from a complete score table"),
        ("replay", "Summarize four precomputed contrasts per item"),
    ):
        sub = modes.add_parser(key, help=message)
        sub.add_argument("csv", help="UTF-8 CSV input")
        if key == "compare":
            sub.add_argument("--baseline", required=True, help="Model to hold fixed")
        sub.add_argument(
            "--json",
            action="store_true",
            help="Include folds, paired changes and intervals as JSON",
        )
    args = parser.parse_args(argv)
    try:
        data = read_csv(args.csv)
        result = compare(data, args.baseline) if args.mode == "compare" else replay(data)
    except (ValueError, OSError, csv.Error) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2, allow_nan=False) if args.json else render(result))
if __name__ == "__main__":
    main()
