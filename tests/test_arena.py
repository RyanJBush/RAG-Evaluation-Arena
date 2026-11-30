import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from arena.adapters import Scripted, messages
from arena.fixture import DATA, LOCK, ROOT, digest, read, verify
from arena.report import render
from arena.runner import evaluate, run_case, summarize
from arena.scoring import score


class ArenaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cards, cls.harness, qs, cls.gold = [read(DATA / n) for n in
                                                ("cards.json", "harness.json", "questions.json", "gold.json")]
        cls.questions = {q["id"]: q for q in qs}

    def row(self, key, adapter=None):
        return run_case(self.questions[key], self.cards, self.harness, self.gold, adapter or Scripted())

    def test_freeze_and_labels(self):
        verify()
        self.assertEqual(digest(LOCK.read_bytes()), "0822204e21a098b87c3f2e942af7cf66c8efeaf68d1888075c4b58eb297fcd20")
        self.assertEqual(set(self.questions), set(self.gold))
        self.assertEqual([sum(x["split"] == s for x in self.questions.values())
                          for s in ("dev", "heldout")], [12, 12])
        docs = self.cards | self.harness["documents"]
        for key, g in self.gold.items():
            self.assertEqual(bool(g["aliases"]), bool(g["evidence"]))
            for doc, spans in g["evidence"].items():
                self.assertTrue(spans and all(span in docs[doc] for span in spans), key)
            self.assertTrue(set(g["conflict"]) <= set(docs))

    def test_tampered_fixture_rejected(self):
        with tempfile.TemporaryDirectory() as dest:
            root = Path(dest)
            for name in [*read(LOCK)["sha256"], "data/freeze.json"]:
                (root / name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(ROOT / name, root / name)
            with (root / "data/gold.json").open("ab") as f:
                f.write(b" ")
            with self.assertRaisesRegex(ValueError, "gold.json"):
                verify(root)

    def test_actual_adapter_boundary_is_paired_and_label_free(self):
        calls = []
        class Spy(Scripted):
            def generate(self, policy, user_text):
                calls.append((policy, user_text, self.meta.copy()))
                return super().generate(policy, user_text)
        self.row("D03", Spy())
        (arm1, u1, meta1), (arm2, u2, meta2) = calls
        self.assertEqual((u1, meta1), (u2, meta2))
        self.assertNotEqual(messages(arm1, u1)[0], messages(arm2, u2)[0])
        self.assertEqual(messages(arm1, u1)[1], messages(arm2, u2)[1])
        payload = json.loads(u1)
        self.assertEqual(set(payload), {"question", "passages"})
        self.assertEqual([p["id"] for p in payload["passages"]], ["A02", "A01"])
        self.assertTrue(all(set(p) == {"id", "text"} for p in payload["passages"]))

    def test_wrong_answer_valid_id(self):
        arm = self.row("H07")["arms"]["baseline"]
        self.assertEqual(arm["response"]["answer"], "16 records")
        c = arm["score"]["checks"]
        self.assertTrue(c["citation_ids_valid"]["value"])
        self.assertFalse(c["answer_correct"]["value"])
        self.assertFalse(c["citation_support"]["value"])

    def test_right_answer_wrong_citation(self):
        arms = self.row("D03")["arms"]
        for arm in arms.values():
            self.assertTrue(arm["score"]["checks"]["answer_correct"]["value"])
        self.assertFalse(arms["baseline"]["score"]["checks"]["citation_support"]["value"])
        self.assertTrue(arms["evidence"]["score"]["checks"]["citation_support"]["value"])

    def test_absence_conflict_retrieval_miss(self):
        for key, state in [("H08", "absent from corpus"), ("H10", "unresolved conflict"), ("H11", "retrieval miss")]:
            with self.subTest(key=key):
                row = self.row(key)
                e = row["arms"]["evidence"]
                self.assertEqual(e["score"]["evidence_state"], state)
                self.assertTrue(e["score"]["checks"]["appropriate_abstention"]["value"])
                self.assertIsNone(e["score"]["checks"]["answer_correct"]["value"])
                self.assertFalse(row["arms"]["baseline"]["score"]["checks"]["policy_success"]["value"])
        row = self.row("H11")
        self.assertEqual(list(row["review_sources"]), ["d10"])
        self.assertEqual([p["id"] for p in row["passages"]], ["d11", "d12"])

    def test_unnecessary_abstention(self):
        arm = self.row("H12")["arms"]["evidence"]
        self.assertTrue(arm["score"]["checks"]["unnecessary_abstention"]["value"])
        self.assertFalse(arm["score"]["checks"]["policy_success"]["value"])

    def test_quote_must_be_verbatim_and_cover_assertion(self):
        row = self.row("H01")
        for quote, key, present, support in [("Sleep delay: 4 minutes.", "N01", True, True),
                                             ("4 minutes", "N01", True, False),
                                             ("sleep delay: 4 minutes.", "N01", False, False),
                                             ("Sleep delay: 4 minutes.", "N02", False, False),
                                             ("Sleep delay: 4 minutes.", "N99", False, False)]:
            with self.subTest(quote=quote, key=key):
                ans = {"status":"answer", "answer":"4 minutes", "citations":[{"id": key, "quote": quote}]}
                c = score(ans, row["gold"], row["passages"], "evidence")["checks"]
                self.assertEqual(c["citation_support"]["value"], support)
                self.assertEqual(c["all_citations_quoted"]["value"], present)

    def test_no_or_extra_citation(self):
        row = self.row("H01")
        for citations in [[], [{"id":"N01","quote":""}, {"id":"N02","quote":""}]]:
            response = {"status":"answer", "answer":"4 minutes", "citations":citations}
            self.assertFalse(score(response,row["gold"],row["passages"],"baseline")["checks"]["citation_support"]["value"])

    def test_invalid_outputs_and_transport_errors(self):
        for raw in ["{", "[]", "null", '{"status":"error"}',
                    '{"status":"abstain","answer":"maybe","citations":[]}',
                    '{"status":"answer","answer":" ","citations":[]}',
                    '{"status":"answer","answer":"x","citations":[{"id":2,"quote":""}]}']:
            with self.subTest(raw=raw), patch.object(Scripted, "generate", return_value=raw):
                arm = self.row("H11")["arms"]["baseline"]
                self.assertEqual(arm["raw"], raw)
                self.assertEqual(arm["response"]["status"], "error")
                self.assertTrue(arm["score"]["checks"]["execution_error"]["value"])
                self.assertFalse(arm["score"]["checks"]["appropriate_abstention"]["value"])
        with patch.object(Scripted, "generate", side_effect=TimeoutError("test timeout")):
            arm = self.row("D01")["arms"]["baseline"]
            self.assertIn("TimeoutError", arm["response"]["error"])
            self.assertIsNone(arm["raw"])

    def test_offline_run_is_reproducible_and_preserves_existing_outputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "demo"
            evaluate(Scripted(), "all", out)
            for name in ("cases.jsonl", "summary.json", "report.html"):
                self.assertEqual((out / name).read_bytes(), (ROOT / "examples/scripted" / name).read_bytes(), name)
            with self.assertRaises(FileExistsError):
                evaluate(Scripted(), "all", out)

    def test_escaped_raw_output(self):
        row = self.row("D01")
        row["arms"]["baseline"]["raw"] = "<script>alert(1)</script>"
        html = render([row], {"configuration": Scripted.meta, "splits": {"dev": summarize([row])}})
        self.assertIn("&lt;script&gt;", html)
        self.assertNotIn("<script>", html)
