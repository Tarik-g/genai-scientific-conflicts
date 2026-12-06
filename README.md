# Engineering with Generative AI – Scientific Conflicts

Winter semester 2026/27 · Assignment 1: Detecting Scientific Conflicts with Prompting

A reproducible comparison of two prompting strategies (zero-shot vs. structured comparison) on **three pairs of scientific research papers**. The project is intended to be extended for Assignment 2 (RAG) and Assignment 3 (agentic analysis).

## What the repository contains

- `gold_labels/pair1.json` etc.: manually established reference conflicts, **not included in model prompts**.
- `papers/sources.json`: source landing pages and open-access full-text PDF links.
- `inputs/`: five original paper abstracts and an opening passage from Ranehill et al. (2015), which has no formal abstract in the source used.
- `prompts/`: two different prompt templates applied to identical abstracts.
- `scripts/prepare_inputs.py`: downloads and caches the six original abstracts.
- `scripts/run_experiments.py`: calls an LLM and writes six JSON outputs.
- `outputs/`: actual LLM results (generated only on a successful API call).
- `evaluation/manual_scores.csv`: draft qualitative scores for student review; `evaluation/evaluation_notes.md` gives error analysis.
- `report.pdf`: two-page assignment report draft based on actual model outputs.

## Setup (Windows PowerShell)

You need Python 3.10+ and a working internet connection for the first input retrieval.

```powershell
# Execute from the root of this repository:
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

If PowerShell blocks activation, use `.venv\Scripts\python.exe` instead of `python` in the commands below (no activation needed).

## 1. Retrieve the original paper abstracts

```powershell
python scripts/prepare_inputs.py
```

This should produce six files, such as `inputs/pair1_paper_a.txt`. Each is the **actual abstract text**, not a reference explanation or synthetic conflict. The paper texts must remain exactly the same for both prompt strategies. The script will skip downloaded inputs on later runs so experiments are comparable.

If an abstract fetch fails because of a publisher/network restriction, the script prints the original source URL: open it, copy the paper's abstract into the corresponding `inputs/pairX_paper_a.txt` or `..._b.txt`, and rerun. Do not copy the `gold_labels/` files into `inputs/`.

## 2. Verify without API calls

```powershell
python scripts/check_project.py
python -m unittest discover -s tests -v
python scripts/run_experiments.py --dry-run
```

The dry run verifies prompt construction and makes **no LLM requests**.

## 3. Run the two prompting strategies (six requests)

The original example uses the OpenAI API. The actual experiment used GroqCloud; see the reproducibility commands below. **ChatGPT Plus does not include API credits.** Never share or commit your API key.

```powershell
$env:OPENAI_API_KEY = "your-api-key"
python scripts/run_experiments.py --model gpt-4o-mini
```

The script uses JSON mode and temperature zero. Change `--model` if needed. An OpenAI-compatible API endpoint may be configured using `--base-url`, but it must support the JSON response format.

Result files:

```text
outputs/zero_shot/pair1.json
outputs/zero_shot/pair2.json
outputs/zero_shot/pair3.json
outputs/structured/pair1.json
outputs/structured/pair2.json
outputs/structured/pair3.json
outputs/run_manifest.json
```

Each prediction contains **exactly** `conflicting_claim`, `conflict_type`, and `explanation`. Categories match the assignment's table, using snake_case. The manifest records model, prompt hash, and abstract hashes; it contains no API key.

By default existing results are **not overwritten**. Supply `--force` to explicitly rerun. Keep the same model for both strategies to make the comparison meaningful.

## 4. Evaluate (next step)

Compare each of the six model outputs to the independent reference (`gold_labels/`):

1. Is the conflict type correct?
2. Is the conflicting claim correct?
3. How good is the explanation, scored manually from 1 to 5?

Record the results in `evaluation/manual_scores.csv`. Find and explain **at least one failure**, even if subtle, such as treating a measurement disagreement as a direct contradiction. Discuss what original evidence is missing from abstracts alone and how retrieving full paper text in Assignment 2 could help.


## Actual experiment (6 December 2026)

Six real outputs were generated using **GroqCloud** (`https://api.groq.com/openai/v1`), model **`openai/gpt-oss-20b`**, at temperature 0 with structured JSON Schema response format. The inputs and prompts stayed fixed across strategies. See `outputs/run_manifest.json` for source URLs and SHA-256 hashes. **The scored evaluation is judgment-based and should be checked by the student before submission.**

To reproduce with a free-tier Groq key (subject to availability, rate limits, and possible model-version changes):

```powershell
$secureKey = Read-Host "Enter Groq API key" -AsSecureString
$env:OPENAI_API_KEY = [System.Net.NetworkCredential]::new('', $secureKey).Password
python scripts/run_experiments.py --base-url https://api.groq.com/openai/v1 --model openai/gpt-oss-20b --force
```

**Note on Ranehill et al. (2015):** the PubMed entry has no available abstract, so `inputs/pair3_paper_b.txt` contains the article's introductory paragraphs, a permitted relevant excerpt. The original prompts label the passage an abstract; this mismatch is documented rather than concealed. Rerunning `prepare_inputs.py` skips all existing files; do not use `--force` unless you intend to re-fetch all inputs.

## 5. Submission requirements

- Three paper pairs with bibliographic details and three completed gold labels.
- Runnable Python code, two strategies on all three pairs, actual JSON predictions and README.
- Report of no more than **two pages** with prompts, evaluation table, at least one error analysis, and discussion of abstract-only limitations.
- Submit through OLAT by **2026-12-07 23:59** (course deadline).

**Academic transparency:** This project was developed with assistance from ChatGPT for research organization, drafting the labels, and Python coding. Independently inspect the papers, manually evaluate the model results, and disclose the specific assistance actually used in the report. Do not claim any generated outputs were obtained if the API was not run.

## Paper pairs

1. **Scaling:** Kaplan et al. (2020) vs. Hoffmann et al. (2022), methodological disagreement about compute-optimal parameter/data scaling.
2. **Emergence:** Wei et al. (2022) vs. Schaeffer et al. (2023), methodology and evaluation metric interpretation.
3. **Power posing:** Carney et al. (2010) vs. Ranehill et al. (2015), failure to replicate hormone and risk-taking effects; self-reported feelings of power replicated.

Open full-text PDFs are linked in `papers/sources.json` for future RAG assignment use.
