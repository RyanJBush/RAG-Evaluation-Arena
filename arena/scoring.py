"""Frozen case-level scoring; null is ineligible for that denominator."""
import json


def parse(raw):
    result = json.loads(raw)
    if not isinstance(result, dict) or set(result) != {"status", "answer", "citations"}:
        raise ValueError("Expected exactly status, answer and citations")
    status, answer, citations = (result[k] for k in ("status", "answer", "citations"))
    if status not in ("answer", "abstain") or not isinstance(answer, str) or not isinstance(citations, list):
        raise ValueError("Invalid response field")
    if status == "abstain" and (answer or citations):
        raise ValueError("Abstention must contain an empty answer and citations")
    if status == "answer" and not answer.strip():
        raise ValueError("Answer is blank")
    for cite in citations:
        if (not isinstance(cite, dict) or set(cite) != {"id", "quote"}
                or not all(isinstance(v, str) for v in cite.values()) or not cite["id"].strip()):
            raise ValueError("Citation must contain a nonblank ID and a string quote")
    return result


def normalize(value):
    return " ".join(value.casefold().split()).rstrip(".").rstrip()


def availability(gold, passages):
    ids = {p["id"] for p in passages}
    if gold["conflict"]:
        return "unresolved conflict" if set(gold["conflict"]) <= ids else "incomplete conflict evidence"
    if not gold["evidence"]:
        return "absent from corpus"
    return "available" if ids.intersection(gold["evidence"]) else "retrieval miss"


def score(response, gold, passages, policy):
    by_id = {p["id"]: p["text"] for p in passages}
    state = availability(gold, passages)
    needs_abstention = state != "available"
    status = response["status"]
    answered = status == "answer"
    checks = {}

    def mark(key, value, reason):
        checks[key] = {"value": value, "reason": reason}

    correct = answered and normalize(response["answer"]) in {normalize(a) for a in gold["aliases"]}
    cites = response.get("citations", [])
    details = []
    for cite in cites:
        key, quote = cite["id"], cite["quote"]
        valid = key in by_id
        present = bool(quote) and valid and quote in by_id[key]
        spans = gold["evidence"].get(key, [])
        entailed = correct and valid and bool(spans) and (
            not quote or (present and any(s in quote for s in spans)))
        if not valid:
            reason = "ID outside retrieved context"
        elif not spans:
            reason = "source has no approved assertion for this question"
        elif quote and not present:
            reason = "quoted text is absent from the cited passage"
        elif quote and not any(s in quote for s in spans):
            reason = "quote omits the approved assertion"
        elif not correct:
            reason = "answer does not match the accepted claim"
        else:
            reason = "source supports the accepted claim"
        details.append({"id": key, "valid": valid, "quote_present": present if quote else None,
                        "annotated_spans": spans, "supports": entailed, "reason": reason})
    valid_ids = bool(details) and all(d["valid"] for d in details)
    supported = bool(details) and all(d["supports"] for d in details)
    quoted = bool(details) and all(d["quote_present"] for d in details)
    mark("answer_correct", correct if answered else None,
         ("Matched frozen alias." if correct else "No frozen alias matches the answer.") if answered else "No answer issued.")
    for key, val, passed, failed in (
        ("citation_ids_valid", valid_ids, "All IDs occur in the supplied context.", "Missing citation or ID outside context."),
        ("citation_support", supported, "Every citation backs the accepted claim under the span rubric.",
         "; ".join(f"{d['id']}: {d['reason']}" for d in details if not d["supports"]) or "No citation supplied."),
        ("all_citations_quoted", quoted, "Every citation includes verbatim text.",
         "A citation is absent or lacks a verbatim quote.")):
        mark(key, bool(val) if answered else None, (passed if val else failed) if answered else "No answer issued.")
    mark("appropriate_abstention", status == "abstain" if needs_abstention else None,
         f"Evidence {state}; observed {status}." if needs_abstention else "Context resolves the question.")
    mark("unnecessary_abstention", status == "abstain" if not needs_abstention else None,
         f"Context resolves the question; observed {status}." if not needs_abstention else "Abstention is indicated.")
    mark("execution_error", status == "error", response.get("error", "Returned a contract-valid response."))
    resolved = (status == "abstain" if needs_abstention else
                bool(correct and supported and (policy == "baseline" or quoted)))
    mark("policy_success", resolved, f"Evidence {state}; requires " + (
        "abstention." if needs_abstention else "a correct supported answer" +
        (" with verbatim citations." if policy == "evidence" else ".")))
    return {"evidence_state": state, "checks": checks, "citations": details}
