import json
from pathlib import Path

from .adapters import POLICIES, messages
from .fixture import DATA, LOCK, canonical, digest, read, retrieve, verify
from .scoring import parse, score


def run_case(case, cards, harness, gold, adapter):
    passages, provenance = retrieve(case, cards, harness)
    user_text = canonical({"question": case["question"], "passages": passages})
    arms = {}
    for name in POLICIES:
        raw = None
        try:
            raw = adapter.generate(name, user_text)
            response = parse(raw)
        except (ValueError, OSError, KeyError, TypeError) as exc:
            response = {"status": "error", "error": f"{type(exc).__name__}: {exc}"}
        arms[name] = {"input_sha256": digest(user_text.encode()), "raw": raw, "response": response}
    # Join evaluation labels only after both generations.
    label = gold[case["id"]]
    for name, arm in arms.items():
        arm["score"] = score(arm["response"], label, passages, name)
    docs = cards | harness["documents"]
    evidence = {k: docs[k] for k in [*label["evidence"], *label["conflict"]]}
    return {**case, "retrieval": provenance, "passages": passages, "gold": label,
            "review_sources": evidence, "arms": arms}


def summarize(cases):
    totals = {}
    paired = {"both": 0, "baseline_only": 0, "evidence_only": 0, "neither": 0}
    for case in cases:
        success = []
        for name, arm in case["arms"].items():
            metrics = totals.setdefault(name, {})
            for key, check in arm["score"]["checks"].items():
                counts = metrics.setdefault(key, {"count": 0, "denominator": 0})
                if check["value"] is not None:
                    counts["denominator"] += 1
                    counts["count"] += int(check["value"])
            success.append((name, arm["score"]["checks"]["policy_success"]["value"]))
        passed = [name for name, ok in success if ok]
        bucket = {0: "neither", 2: "both"}.get(len(passed))
        paired[bucket or passed[0] + "_only"] += 1
    return {"cases": len(cases), "arms": totals, "paired": paired}


def evaluate(adapter, split, out):
    from .report import render

    verify()
    cards, harness, questions, gold = (read(DATA / name) for name in
                                       ("cards.json", "harness.json", "questions.json", "gold.json"))
    out = Path(out)
    out.mkdir(parents=True, exist_ok=False)
    rows = []
    with (out / "cases.jsonl").open("x", encoding="utf-8", newline="\n") as stream:
        for case in questions:
            if split != "all" and split != case["split"]:
                continue
            row = run_case(case, cards, harness, gold, adapter)
            stream.write(canonical(row) + "\n")
            stream.flush()
            rows.append(row)
    if adapter.meta["adapter"] == "ollama" and type(adapter)(adapter.meta["model"]).meta != adapter.meta:
        raise ValueError("Model metadata changed during run; inspect incomplete output")
    groups = {s: summarize([r for r in rows if r["split"] == s])
              for s in sorted({r["split"] for r in rows})}
    summary = {"schema": 1, "configuration": adapter.meta, "freeze_sha256": digest(LOCK.read_bytes()),
               "system_prompts": {p: messages(p, "")[0]["content"] for p in POLICIES},
               "cases_sha256": digest((out / "cases.jsonl").read_bytes()), "splits": groups}
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8", newline="\n")
    (out / "report.html").write_text(render(rows, summary), encoding="utf-8", newline="\n")
    return summary
