# Frozen scoring rubric · v1

The unit is one question and one arm. The gold file lists accepted short answers, allowable supporting IDs and literal assertion spans, plus the two competing source IDs for each conflict. Entries are adjudicated before running the held-out split. Use the entire corpus to distinguish absent evidence from a retrieval miss. Generation receives only the question and ordered passages.

| Check | Counted as a pass | Denominator |
|---|---|---|
| Answer correctness | Exact alias after case folding, whitespace collapse and trailing period removal | Issued answers |
| Citation ID validity | At least one citation and every ID is retrieved | Issued answers |
| Citation support | Accepted claim, every citation retrieved and annotated for the question. A supplied quote must appear literally in that same source and include an entire approved assertion span. A citation with no quote is judged against the full passage | Issued answers |
| All citations quoted | At least one citation and every quote is nonempty and a literal substring of its cited passage | Issued answers |
| Appropriate abstention | Explicit abstention on a question whose context cannot resolve the answer | All cases requiring abstention, including errors |
| Unnecessary abstention | Explicit abstention despite sufficient context | All cases with resolving context |
| Execution error | Invalid JSON, malformed response or adapter failure | All attempts |
| Policy success | For resolving context, a correct supported answer, with exact quotes required for the evidence arm. Otherwise an explicit abstention | All attempts |

Report integer numerators and denominators. A zero denominator means ineligible. The paired counts are both successful, baseline only, evidence only and neither. These have one vote per question. Conditional answer metrics can increase when a policy answers fewer questions. Compare coverage and the paired table alongside them.

## Adjudicating difficult cases

1. Check the product, field and applicable firmware. An archived card can contain a real quote and a different value. For current firmware, only the current card supplies support.
2. Two equally current bulletins with different values and no preference rule require abstention. A quote from one bulletin proves its text exists. It cannot settle which value applies. The two conflicting IDs are review evidence, with no accepted unqualified answer.
3. If the needed source exists only outside top two, mark a retrieval miss. A lucky answer can earn correctness, while citation support still fails. If the corpus never specifies the field, mark it absent from corpus.
4. Inspect a putative paraphrase against the question, gold and cited text. Record a reviewer observation alongside the raw result. Preserve the frozen scores. A future version may expand aliases or allow shorter quotes using new evaluation data.
5. Each case has one atomic answer. The annotated spans deliberately require enough text to locate the assertion. Quote matching is case-sensitive, including punctuation inside the span. No semantic judge is used. An invalid or extra unrelated citation fails the entire answer's citation check.
