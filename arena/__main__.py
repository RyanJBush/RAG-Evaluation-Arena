import argparse
import json
from pathlib import Path

from .adapters import Ollama, Scripted
from .runner import evaluate


def main():
    parser = argparse.ArgumentParser(description="Compare QA policies over identical support passages.")
    parser.add_argument("--out", type=Path, required=True, help="A new output directory")
    parser.add_argument("--split", choices=["dev", "heldout", "all"], default="all")
    parser.add_argument("--adapter", choices=["scripted", "ollama"], default="scripted")
    parser.add_argument("--model", default="qwen3:4b", help="An installed Ollama tag")
    args = parser.parse_args()
    try:
        adapter = Scripted() if args.adapter == "scripted" else Ollama(args.model)
        summary = evaluate(adapter, args.split, args.out)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"Run failed: {exc}\n")
    print(json.dumps({s: t["paired"] for s, t in summary["splits"].items()}, indent=2))
    print(args.out / "report.html")
    if any(g["arms"][p]["execution_error"]["count"] for g in summary["splits"].values() for p in g["arms"]):
        parser.exit(1, "Completed with per-response errors; inspect cases.jsonl\n")


if __name__ == "__main__":
    main()
