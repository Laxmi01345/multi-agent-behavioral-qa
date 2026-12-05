# Step 5: the Judge (revision notes, 5 Dec 2026)

## What we built
A separate Judge that reads each Worker's step log and decides which rules were really broken.
The Worker now only *flags* things (suspicions); the Judge makes the final call.

## How it works, step by step
1. While working, the Worker saves a **step log**: what it did at each step + the page text right after it.
2. After all Workers finish, one Judge per run log gets: the numbered rules, the test case, the Worker's
   suspicions and the step log.
3. The Judge replies with bugs: rule **number**, what is wrong, the step numbers, and a quote copied from the page.
4. **Code checks every bug** (`check_evidence`): the rule number exists, the steps exist in the log, and the quote
   really appears on one of those pages. If not, the bug is rejected with a reason.

## Example (from a real run)
TC2 coupon test. Judge said: rule 2 broken, step 6, quote "Total: $102.50". Code looked at the page text saved
for step 6, found "total: $102.50" (after lower-casing), so the bug was kept.
If the Judge had quoted "Total: $900", it is not on that page, so the code would reject it.

## Bug found while building
First version matched rules by their wording. The LLM copied the rule with a "- " in front, so the code said
"rule not in spec" and threw away a real bug. Fix: number the rules and ask for the number. Lesson: let the LLM
answer with **ids, not text**, whenever code needs to check the answer.

## Results (local shop, 5 Dec)
Recall 100%, precision 100%, 0 false alarms, 3 duplicates (same bug found by two test cases).
53 LLM calls, about 45k tokens, 209 s.

## Concepts
- **Separation of duties**: the one who does the work doesn't grade it (Worker vs Judge).
- **Grounding**: every claim must point to evidence that code can check.
- **LLM proposes, code verifies**: the LLM can be wrong; a cheap code check catches made-up quotes.

## Interview line (30 seconds)
"Workers test the site and flag suspicions, but a separate Judge decides. Every bug must cite step numbers and
a quote from the page, and plain code checks that the quote is really on that page. On my test shop it found
all 3 planted bugs with zero false alarms."

## Next
Duplicates: two test cases can report the same bug. Next step is the **Reporter**: merge reports that break
the same rule, keep the best evidence, rank by severity.
