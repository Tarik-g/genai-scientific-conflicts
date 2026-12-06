# Assignment 1 - Evaluation notes (review before submission)

Model: `openai/gpt-oss-20b` via Groq API. Six real outputs are saved under `outputs/` and identified in `outputs/run_manifest.json`.

## Key observations
- Both zero-shot and structured runs label **all 3 pairs** `contradictory_results`; the gold labels are `methodological_disagreement`, `methodological_disagreement`, and `replication_failure`. Consequently conflict-type accuracy is **0/3 for each strategy**.
- Both strategies generally identify the disputed scientific claim. The structured response for pair 3, however, claims that power posing **increases cortisol**, while the original study reported a **decrease**; its own explanation correctly says cortisol decreased.
- Proposed explanation quality scores: zero-shot **4, 3, 4** and structured **4, 4, 3**. Both average **3.67/5**. These are judgment-based scores; the student must review them.
- The 2015 Ranehill publication has no formal abstract in the source used. The input `inputs/pair3_paper_b.txt` contains the beginning of the article (an allowable relevant section), not a newly invented abstract.
- The gold label for pair3 was edited only to change an inaccurate source locator from 'Abstract and Results section' to 'Opening paragraphs and Results section'. Its scientific content and conflict type are unchanged.

## Concrete documented failure
Pair 3 structured `conflicting_claim`: "Power posing increases testosterone and cortisol levels and risk tolerance". The original paper reported **higher testosterone and lower cortisol**. The explanation within that same response actually says cortisol was lower. Thus the main claim is partly wrong and internally inconsistent. Both strategies also misclassify the follow-up as `contradictory_results` rather than `replication_failure`.

## Limitations
Abstracts alone do not always reveal all methods, measurement choices, baselines, sample composition, or result tables. Pair 3 uses a paper introduction because no formal abstract was available. Full-text evidence and citation-aware retrieval in Assignment 2 should make category distinctions more reliable.

## Academic transparency
Reference labels, code, evaluation suggestions and report drafting were prepared with ChatGPT assistance. Real LLM outputs came from the Groq API. Final numerical/qualitative ratings should be independently checked before submission.
