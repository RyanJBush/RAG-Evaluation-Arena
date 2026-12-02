# Local verification · 2026-11-29

The evidence consists of the original raw case files, freeze manifest, per-split summaries and reproducible offline tests. The original local freeze was written at 06:04:23 UTC and committed before either held-out run. SHA-256 of the manifest is `0822204e21a098b87c3f2e942af7cf66c8efeaf68d1888075c4b58eb297fcd20`. This is a local provenance record, without an external signing or timestamp authority.

| Acceptance check | Result | Evidence observed |
|---|---|---|
| Retrieval reuse | Pass | Independent read of the pinned Git object matched all 20 source documents and the four original query strings and ordered top-two lists. The source run SHA-256 is recorded in the snapshot. |
| Freeze and split | Pass | All nine locked files matched their initial commit. 24 unique questions had corresponding gold records, 12 on each split. All positive spans were located in their labeled sources. |
| Same generation input | Pass | The adapter-boundary test captured identical user text in both arms. The reviewer independently reconstructed every input digest from only question and ordered ID/text pairs. The same adapter instance and settings serve the two stateless calls. |
| Independent recount | Pass | A second agent decoded 96 raw responses across both examples and recalculated all 768 metric values without importing Arena scoring. Every split numerator, denominator and paired cell matched. |
| Offline end to end | Pass | CLI produced 24 pairs. Independent replay with CPython site packages disabled and a Python audit hook rejecting socket events reproduced all three final scripted artifacts byte-for-byte. |
| Error and abstention handling | Pass | 12 local unit/integration tests passed, including injected transport timeout, invalid JSON, malformed citations, inappropriate abstention, a retrieval miss and a valid ID with a wrong answer. Injected errors are independent of the measured example runs. |
| Installed-model inference | Pass | Ollama returned 48 real responses from qwen3:4b. No execution errors. Both raw cases and configuration were saved. The runner checked model metadata at the beginning and end. |
| Reviewer interface | Pass | Both saved HTML reports opened locally in headless Edge at widths 1280 and 390 with networking disabled. Each had 24 case cards, working anchor navigation and expandable ordered passages, with no horizontal overflow at those widths. H05 quotation whitespace survived rendering. Both terminal walkthroughs ran. |
| Hosted CI | Pass | GitHub Actions "Offline paired evaluation" (`.github/workflows/offline.yml`: unit tests, offline CLI and byte comparison) passes on main: [run 46566429538](https://github.com/RyanJBush/RAG-Evaluation-Arena/actions/runs/46566429538) on merge commit `8dd3ac2`. |

## Adjudication notes from raw responses

- **D03, scripted.** A02 contains service timings; only A01 includes `Export format: TSV.` Both answers match. The baseline’s A02 is a retrieved ID and fails support.
- **H07, scripted.** The top-ranked archived card says 16 records and the current card says 48. The baseline chose 16 despite access to the current value. This is an answer error with available evidence.
- **H11, both adapters.** The original BM25 results return d11 and d12, about keys. The adjudicator found the 60-day travel deadline in d10. An abstention is appropriate; this case cannot attribute failure to a model’s reading of d10.
- **H05, Qwen.** The two arms answer “75 seconds” from N02. Baseline inserts a second space after “Transfer window:” in its quote. Its claim is factually supported by N02, but its submitted quote fails the frozen literal-support rule. This accounts for the sole held-out paired difference.
- **H10, Qwen.** Baseline chooses 5 days; the evidence arm chooses 3 days. Both quote the respective current bulletins exactly. Neither resolves which edition applies. Both fail appropriate abstention. In D10, listing both incompatible values is informative, but also fails the explicit-abstention contract.

## Failed check and recovery

The initial 12-test run passed. After the report was updated to preserve visible citation whitespace, rendering from the saved JSONL used alphabetic metric order while rendering from live objects used declaration order. The byte comparison failed for `report.html` alone (exit 1, 11/12 passed). The renderer now uses explicit rubric order. Both reports were rendered again from saved records; the suite and socket-denied replay then passed (exit 0). Model outputs, gold and scoring stayed at their frozen values. Both example evaluations completed with exit 0.

## Boundaries

The exact scripted replay was checked on Windows with Python 3.13.7. Linux hosted execution, real-model byte-level repeatability across hardware, and independent human annotation agreement have not been measured. An improvement of one literal quote on this 12-question split gives insufficient evidence for a general prompt recommendation.

Skills used were **planning-with-files** (milestones and work log), **llm-evaluation** (paired protocol, denominators and error taxonomy), and **independent-quality-auditor** (separate reviewer and raw recount). Human implementation estimate was 9 hours against the requested 8–12 hour planning target and 30-hour ceiling. Observed automated session elapsed was approximately 10 minutes from discovery through packaging, including concurrent auditing. This is wall-clock time, not a human-effort measurement.

For a follow-up, the already-installed **ml-evaluation-scientist** skill can help design a blinded sensitivity check for strict versus whitespace-normalized quote fidelity on fresh questions. That would quantify how much the exact-quotation rule drives the apparent policy difference.
