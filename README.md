# RAG Evaluation Arena

Project 17 compares two question-answering policies over the same ordered passages. Open the [local Qwen report](examples/qwen3-4b/report.html) to inspect the model run, or the [scripted report](examples/scripted/report.html) to inspect the evaluator. Both are self-contained HTML files. Use a case ID to jump to the passages, responses, score reasons and gold evidence.

**One result worth inspecting.** On held-out H05 both Qwen answers correctly say “75 seconds” and cite the right service card. The baseline inserts an extra space in its quotation. That single character accounts for the entire held-out difference in policy success. On H10 the arms choose different values from two current bulletins. Both should have abstained.

## Reproduce locally

From the directory containing this README, run the following with CPython 3.13 (tested on 3.13.7). The scripted path uses only the standard library. Every invocation that generates results takes a fresh output directory.

```sh
python -m unittest discover -s tests -v
python -m arena --out runs/demo
python tools/walkthrough.py runs/demo D03
```

Open `runs/demo/report.html` with your browser. On Windows PowerShell, run `Invoke-Item runs/demo/report.html`. To run a single split, use `python -m arena --split heldout --out runs/heldout`. Exit 0 means the run completed with contract-valid responses. A completed run containing a per-response execution error exits 1 and retains its raw records. A setup or integrity failure exits 2.

### Two-minute demo

1. Open **D03** in the scripted report. Expand **Retrieved passages**. The service card A02 ranks first. The setup card A01 ranks second and specifies the export format.
2. Both arms answer **TSV**. Baseline cites A02. Under **Score reasons**, answer correctness and ID validity pass, while citation support fails. The evidence-required arm quotes `Export format: TSV.` from A01 and passes all three.
3. For a retrieval failure, open **H11**. The retrieved passages cover key management. **Gold & adjudication** shows d10, the expense policy containing “within 60 days of returning.” An abstention is appropriate with the supplied context.
4. To inspect a real disagreement in the same format, run `python tools/walkthrough.py examples/qwen3-4b H05`. The JSON string printed for each citation preserves whitespace.

## What is paired

There are 24 questions, 12 development and 12 held-out. Twenty use two fictional product manuals (Aster Dock in development, Nimbus Slate in held-out). Four ask focused follow-ups over existing retrieval sessions. Each arm gets a fresh generation with the same adapter, model, settings, question, top two passages and order. Only the policy instruction changes. Both receive the same JSON response contract.

The baseline requests a short answer and a citation. The evidence-required policy requests a verbatim supporting assertion and abstention on missing, conflicting or inapplicable evidence. The deterministic adapter parses labeled card fields. Its weak arm always attaches the first retrieved ID. Its strict arm skips archived cards, checks for a unique matching value and can abstain on answerable prose. These intentional behaviors exercise the evaluator.

Model responses have `status`, `answer`, and `citations` with ID/quote pairs. Abstentions have an empty string and an empty list. The runner records malformed outputs and transport failures as a separate error envelope. A valid answer can still fail citation checks. The generation boundary accepts only the policy and serialized question/passages. Gold is joined to the outputs after both calls.

## Retrieval reuse and fixture freeze

The pinned retrieval artifact contains the original queries, passage IDs, text and ranked lists. The importer checks the source SHA-256, selects BM25 top two in their original order for q01/q02/q03/q07, and bundles all 20 documents so a reviewer can inspect out-of-context evidence. The QA follow-up and upstream retrieval query are both visible in the report. The other 20 questions rank only the 12 new support cards by distinct query-token overlap, breaking ties by passage ID. No retrieval model or index installation is needed. [Pinned retrieval artifact](https://github.com/RyanJBush/Retrieval-Evaluation-Harness/blob/3191780e91f2468be81a3207618acc459370f95a/examples/demo/run.json)

The regression project's baseline explicitly labels its rankings hand-written for testing a recall gate. Its pinned baseline and exact-count approach informed the freeze and integer reporting. Its ranking cases are outside the QA fixture. [Pinned regression fixture](https://github.com/RyanJBush/Model-Regression-Detection-System/blob/88162ed4217ab005e02d236552a6c2242687da12/fixtures/synthetic-v1/baseline.run.json)

The local freeze commit is `2ad0a6f9b2ff9d3b87bc06b54a970a06f2a47b7f`. Its [manifest](data/freeze.json) covers questions, aliases, evidence, corpus, retrieval snapshot, rubric, generation logic, scoring and aggregation. The runner verifies those bytes before every run. Local timestamps place the freeze before held-out execution. The frozen labels and source spans are [available for review](data/gold.json).

Optional provenance check from an existing checkout containing the pinned Git object, substituting its path below. The importer reads Git objects directly. Give it a new output filename.

```sh
python tools/import_harness.py /path/to/Retrieval-Evaluation-Harness runs/reimport.json
python -c "from pathlib import Path; assert Path('runs/reimport.json').read_bytes() == Path('data/harness.json').read_bytes()"
```

## Verified results

Counts below are **held-out only**. “Correct answer,” “valid IDs,” “citation support” and “verbatim quotes” count issued answers. Appropriate abstention counts the four contexts that require it. The full reports and summary JSON give the development counts, zero/eligible counts and pair-level outcomes as well. [Scoring rubric](RUBRIC.md)

| Held-out measure | Scripted baseline | Scripted evidence | Qwen baseline | Qwen evidence |
|---|---:|---:|---:|---:|
| Answers issued / attempts | 12/12 | 7/12 | 9/12 | 9/12 |
| Correct answer | 6/12 | 7/7 | 8/9 | 8/9 |
| All citation IDs valid | 12/12 | 7/7 | 9/9 | 9/9 |
| Citation support | 6/12 | 7/7 | 7/9 | 8/9 |
| All citations quoted verbatim | 0/12 | 7/7 | 8/9 | 9/9 |
| Appropriate abstention | 0/4 | 4/4 | 3/4 | 3/4 |
| Unnecessary abstention | 0/8 | 1/8 | 0/8 | 0/8 |
| Execution errors | 0/12 | 0/12 | 0/12 | 0/12 |
| Policy success | 6/12 | 11/12 | 10/12 | 11/12 |

| Adapter and split | Both passed | Only baseline | Only evidence-required | Neither passed |
|---|---:|---:|---:|---:|
| Scripted verification · dev | 5 | 0 | 5 | 2 |
| Scripted verification · held-out | 6 | 0 | 5 | 1 |
| Local Qwen · dev | 11 | 0 | 0 | 1 |
| Local Qwen · held-out | 10 | 0 | 1 | 1 |

The case files retain ordered context, raw response text, parsed response or error, input digest, citation-level findings and score reasons. The summaries include model settings, both system prompts, denominators, paired results and hashes of the freeze and raw cases. [Scripted cases](examples/scripted/cases.jsonl) · [Scripted summary](examples/scripted/summary.json) · [Local model cases](examples/qwen3-4b/cases.jsonl) · [Local model summary](examples/qwen3-4b/summary.json)

## Optional local inference

The saved run used the installed `qwen3:4b` (4.0B, GGUF Q4_K_M), digest `359d7dd4bcdab3d86b87d73ac27966f4dbb9f5efdfcc75d34a8764a09474fae7`, with Ollama 0.40.16 on Windows and an NVIDIA GeForce RTX 4060 Laptop GPU. Both calls used temperature 0, seed 17, context 4096, generation limit 192, JSON mode, thinking off and streaming off. The client calls the local IPv4 loopback API; it checks that the tag is installed and verifies model metadata again at run completion. To replay with a local Ollama server and this model already installed, run the following. [Ollama chat API](https://docs.ollama.com/api/chat) · [Model inventory API](https://docs.ollama.com/api/tags)

```sh
ollama list
python -m arena --adapter ollama --model qwen3:4b --out runs/local-qwen
python tools/walkthrough.py runs/local-qwen H05
```

## Limits and verification

The two products have deliberately similar manuals. Twenty templated questions and four upstream follow-ups give narrow diagnostic coverage. One annotation set defines correctness. Exact aliases can reject good paraphrases, and whitespace can change quote fidelity. Whole-passage support is eligible when a baseline omits a quote. Policy success also includes instruction compliance. Read answer correctness and citation reasons separately before drawing a model-quality conclusion.

H10 shows why an exact quote alone cannot resolve conflicting sources. On development D10, Qwen accurately repeated both alternatives, “6 hours or 12 hours.” Both responses nonetheless fail because the frozen contract requires explicit abstention. Scripted results establish evaluator behavior. The local model numbers describe one run on one small public fixture. Held-out labels become public with this example, and future policy tuning should use new held-out data.

Twelve tests passed locally. An independent reviewer recounted all 96 raw responses, and a socket-blocked standard-library replay reproduced the scripted artifacts byte-for-byte. Hosted CI ([offline.yml](.github/workflows/offline.yml)) passes on main: [run 46566429538](https://github.com/RyanJBush/RAG-Evaluation-Arena/actions/runs/46566429538) on merge commit `8dd3ac2`. The verification record includes the initially failed report check, its fix, and outstanding checks. [Verification record](VERIFICATION.md) · [Offline CI workflow](.github/workflows/offline.yml)
## Fresh paired holdout

The [v2 protocol](data/holdout-v2/rubric.md) froze six questions and their ordered
passages at commit `805a3c8`. Run `python -m arena.fresh --adapter ollama --out runs/fresh`
for the real local model or omit `--adapter ollama` for the scripted control.

| Local Qwen primary outcome | Baseline | Evidence-required |
|---|---:|---:|
| Correct on supported paraphrases | 2/2 | 2/2 |
| Correct with supporting sources on those paraphrases | 2/2 | 2/2 |
| Appropriate abstention on missing or contradictory evidence | 2/4 | 2/4 |
| Joint success | 4/6 | 4/6 |

Both policies abstained on the missing-information cases and answered both conflicts.
On F03 both selected **14 hours** despite an equally current **8-hour** bulletin.
On F04 both selected **32 records** despite the **24-record** alternative. Both quoted
verbatim on 4/4 issued answers. The literal quotes are accurate even where the sources
disagree. This run found no policy gain. The scripted control passed 0/6 and 4/6,
respectively; its strict field matcher abstained on both answerable paraphrases.

[Qwen raw paired cases](examples/holdout-v2-qwen/cases.jsonl) · [Qwen metrics](examples/holdout-v2-qwen/summary.json)
· [Scripted metrics](examples/holdout-v2-scripted/summary.json)
