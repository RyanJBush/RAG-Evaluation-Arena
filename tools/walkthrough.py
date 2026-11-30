"""Print a disagreement directly from a saved run."""
import argparse
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path, nargs="?", default=Path("examples/scripted"))
    parser.add_argument("case", nargs="?", default="D03")
    args = parser.parse_args()
    with (args.run / "cases.jsonl").open(encoding="utf-8") as stream:
        row = next((case for case in map(json.loads, stream) if case["id"] == args.case), None)
    if row is None:
        parser.error(f"Unknown case {args.case}")
    print(f'{row["id"]} | {row["question"]}')
    for p in row["passages"]:
        print(f'\n{p["id"]}\n{p["text"]}')
    for name in ("baseline", "evidence"):
        arm = row["arms"][name]
        print(f'\n{name}: {json.dumps(arm["response"], ensure_ascii=False)}')
        for key in ("answer_correct", "citation_ids_valid", "citation_support", "appropriate_abstention"):
            check = arm["score"]["checks"][key]
            print(f'  {key}: {check["value"]} | {check["reason"]}')
    print("\nReviewer note:", row["gold"]["review"])


if __name__ == "__main__":
    main()
