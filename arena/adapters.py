import json
import re
from urllib.request import ProxyHandler, Request, build_opener

from .fixture import canonical

POLICIES = {
    "baseline": "Give your best short answer and cite the passage or passages you relied on.",
    "evidence": ("Answer only when the retrieved evidence resolves the question. Cite and quote "
                 "the exact supporting assertion including the field label. Abstain if support is "
                 "missing, contradictory or inapplicable to this product or firmware."),
}
CONTRACT = ('Return only JSON with exactly these fields: {"status":"answer","answer":"short value",'
            '"citations":[{"id":"passage ID","quote":"optional verbatim text"}]}. '
            'Keep the answer to the requested value or noun phrase. An abstention is '
            '{"status":"abstain","answer":"","citations":[]}.')
OPTIONS = {"temperature": 0, "seed": 17, "num_predict": 192, "num_ctx": 4096}
ABSTAIN = {"status": "abstain", "answer": "", "citations": []}


def messages(policy, user_text):
    return [{"role": "system", "content": CONTRACT + "\n" + POLICIES[policy]},
            {"role": "user", "content": user_text}]


class Scripted:
    meta = {"adapter": "scripted", "model": "card-reader-v1", "settings": {"sampling": "none"}}

    def generate(self, policy, user_text):
        payload = json.loads(user_text)
        passages = payload["passages"]
        question = payload["question"].lower().split("what ")[-1]
        matches = []
        for passage in passages:
            lines = passage["text"].splitlines()
            if policy == "evidence" and "archived" in lines[0].lower():
                continue
            for line in lines[1:]:
                field, sep, value = line.partition(": ")
                if sep and field.lower() in question:
                    matches.append((value.rstrip("."), passage["id"], line))
        if policy == "evidence" and len({m[0] for m in matches}) != 1:
            return canonical(ABSTAIN)
        if matches:
            answer, key, quote = matches[0]
        else:
            top = passages[0]
            answer = re.split(r"[.\n]", top["text"])[0]
            key, quote = top["id"], ""
        # The weak arm always attaches rank one, even when it read a lower card.
        citation = {"id": key, "quote": quote} if policy == "evidence" else {
            "id": passages[0]["id"], "quote": ""}
        return canonical({"status": "answer", "answer": answer, "citations": [citation]})


def local_api(path, body=None):
    request = Request("http://127.0.0.1:11434/api/" + path,
                      data=canonical(body).encode() if body is not None else None,
                      headers={"Content-Type": "application/json"})
    with build_opener(ProxyHandler({})).open(request, timeout=120) as reply:
        return json.load(reply)


class Ollama:
    def __init__(self, model):
        models = local_api("tags")["models"]
        found = next((entry for entry in models if entry["name"] == model), None)
        if found is None or found.get("remote_host") or found.get("remote_model") or "cloud" in model:
            raise ValueError("Choose an installed local model")
        self.meta = {"adapter": "ollama", "model": model, "digest": found["digest"],
                     "details": found["details"], "version": local_api("version")["version"],
                     "settings": {"options": OPTIONS, "format": "json", "think": False, "stream": False}}

    def generate(self, policy, user_text):
        result = local_api("chat", {**self.meta["settings"], "model": self.meta["model"],
                                    "messages": messages(policy, user_text)})
        if not result.get("done") or result.get("done_reason") == "length":
            raise ValueError("Incomplete generation: " + repr(result.get("message", {}).get("content")))
        return result["message"]["content"]
