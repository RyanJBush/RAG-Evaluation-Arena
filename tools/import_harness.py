"""Extract a label-free snapshot from a read-only Git object database."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path

REV = "3191780e91f2468be81a3207618acc459370f95a"
SOURCE = "examples/demo/run.json"
SHA = "e992c3d32576f98626a81ba85528050002160a81cee196f4c82553c18393d150"
QUERIES = {"q01", "q02", "q03", "q07"}


def extract(checkout):
    blob = subprocess.check_output(["git", "-C", checkout, "show", f"{REV}:{SOURCE}"])
    if hashlib.sha256(blob).hexdigest() != SHA:
        raise ValueError("Unexpected source bytes")
    source = json.loads(blob)
    data = source["dataset"]
    queries = {q["query_id"]: q["text"] for q in data["queries"]}
    contexts = {}
    for row in source["results"]["bm25"]["queries"]:
        key = row["query_id"]
        if key in QUERIES:
            contexts[key] = {"query": queries[key], "ids": [
                doc["doc_id"] for doc in row["ranking"][:2]]}
    return {"revision": REV, "source_sha256": SHA, "contexts": contexts,
            "documents": {d["doc_id"]: d["text"] for d in data["documents"]}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(extract(args.checkout), f, indent=2)
        f.write("\n")
