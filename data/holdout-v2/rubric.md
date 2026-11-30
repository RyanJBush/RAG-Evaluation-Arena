# Paired holdout v2

Six new synthetic questions and their ordered two-passage contexts. Codex authored
the passages, questions, accepted aliases, and labels before running either arm.
F01–F02 are supported paraphrases; F03–F04 have equally current contradictory
bulletins with no precedence rule; F05–F06 lack evidence. The supplied context is
curated and fixed, so the result measures generation conditional on those passages.

Primary outcomes: factual correctness and source support on the two answerable cases
(each denominator includes abstentions and errors), and explicit appropriate
abstention on the four unanswerable cases. Facts match frozen aliases under the
original normalizer. Source support requires a correct answer and at least one
citation, all pointing to retrieved passages annotated for the correct claim.
This source-level measure inspects the cited document. Its rule does not inspect quote text.
Report verbatim quotation compliance separately over issued answers using the
existing literal matching rule; primary joint success does not depend on quoting.
Bucket each question as both policies succeed, one succeeds, or neither succeeds.
Both receive the same ordered passages. Review paired failures with the raw answers.
