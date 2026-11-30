import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
LOCK = DATA / "freeze.json"
LOCKED = ("data/questions.json", "data/gold.json", "data/cards.json", "data/harness.json",
          "RUBRIC.md", "arena/scoring.py", "arena/fixture.py", "arena/adapters.py", "arena/runner.py")


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest(data):
    return hashlib.sha256(data).hexdigest()


def canonical(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def verify(root=ROOT):
    hashes = read(root / "data/freeze.json")["sha256"]
    if set(hashes) != set(LOCKED):
        raise ValueError("Freeze inventory mismatch")
    for name, expected in hashes.items():
        if digest((root / name).read_bytes()) != expected:
            raise ValueError(f"Frozen content changed: {name}")


def words(text):
    return set(re.findall(r"[a-z0-9]+", text.lower())) - {
        "what", "is", "the", "which", "how", "do", "i", "on", "for", "a", "to", "of"}


def retrieve(case, cards, harness):
    if "replay" in case:
        record = harness["contexts"][case["replay"]]
        docs = harness["documents"]
        ids = record["ids"]
        provenance = {"method": "frozen BM25 top 2", "query": record["query"],
                      "query_id": case["replay"], "revision": harness["revision"]}
    else:
        docs = cards
        query = words(case["question"])
        ids = sorted(docs, key=lambda key: (-len(query & words(docs[key])), key))[:2]
        provenance = {"method": "card token overlap top 2, ties by ID", "query": case["question"]}
    return [{"id": k, "text": docs[k]} for k in ids], provenance
