# Bazaar Link

[Launch the live browser demo](https://haseeb0033.github.io/bazaar-link/) • Original matcher runs in-browser via Pyodide-compatible NumPy/SciPy/scikit-learn (different versions from desktop pins). Browser cap: 100 rows per input. Try the editable synthetic lists and export JSON; all suggestions are advisory, no automatic inventory writes. First load downloads the pinned browser runtime and numerical packages from CDN. Use sanitized inputs only.

**Review supplier listings before importing duplicate products.** A local NLP tool for shops reconciling a SKU catalog with a second product list that lacks shared IDs. It handles common English and Roman Urdu grocery terms, compares physical packs and flags uncertain matches for a person. No inventory writes or network calls.

A [public workbook import report](https://github.com/happyvertical/smrt/issues/6495) describes six duplicated products when codes appeared on only one sheet. This independent prototype explores that workflow. No issue data was used for training or testing.

## Preview

![Illustrative CLI review queue showing two suggestions and three deferred synthetic rows](assets/review-queue-preview.svg)

This visualization is drawn from the checked-in synthetic [demo.json](demo.json). It is not a screenshot of a graphical dashboard: Bazaar Link is a command-line tool.

## Installation

Prerequisites: Git, Python 3.12, and Internet access for installing the pinned NumPy, SciPy and scikit-learn dependencies. No API key or hosted service is required.

```sh
git clone https://github.com/haseeb0033/bazaar-link.git
cd bazaar-link
python -m venv .venv
```

Activate the environment with `source .venv/bin/activate` on macOS/Linux or `.venv\Scripts\Activate.ps1` in Windows PowerShell. Then:

```sh
python -m pip install -r requirements.txt
```

## Run the five-row example

From the project folder:

```sh
python link.py catalog.csv incoming.csv
python -m unittest -v
python evaluate.py
```

To retain the reviewer queue without changing the input files, run `python link.py catalog.csv incoming.csv > review.json` in a terminal.

## Expected output

| Incoming | Outcome | Reason |
|---|---|---|
| Cheeni Mehran 1000gm | Verify S10 | Sugar, 1 kg |
| Neela doodh 2x500ml | Verify M20 | Two containers, separate from a 1 L bottle |
| Hill Gold chawal 5kg | Manual | R10 and R11 tie |
| Mehran sugar | Manual | Missing size |
| Neela milk 250ml | Manual | No compatible pack |

One sample JSON row from the checked-in output is:

```json
{"row":"A","candidates":[["S10",1.0]],"reason":"verify suggestion","suggestion":"S10"}
```

See [actual CLI output](demo.json). For integration, pass two UTF-8 CSV paths with exact header `id,title` and unique, nonblank IDs. The first file supplies SKU IDs. The second uses temporary row IDs. Standard output is a JSON array in input order. A null suggestion means manual review. Candidate scores measure similarity, not probability. Preserve IDs as strings. Neither file is changed.

## How matching works

1. Normalize Unicode and case, extract one pack expression and map selected Roman Urdu spellings. Preserve container count and standardize grams and millilitres using decimal arithmetic.
2. Fit two TF-IDF vocabularies to the reference list. Blend character boundary n-grams (65%) with word overlap (35%). Disallow mismatched packs.
3. Defer scores at or below 0.80 and best-versus-runner-up gaps below 0.12. Solve maximum-weight one-to-one assignment with a private abstention option per row. Suppress second choices and close competition for one SKU even after assignment. This favors caution and can leave feasible matches unused.
4. Review every proposed link. A missing match does not justify creating a new SKU automatically.

## Reproducible stress check

All names, products and examples are synthetic. Four fictional brand families supply 52 development rows. Six other families supply 78 test rows, including 54 intended matches and 24 unmatched records. Templates overlap by design. Each method uses the same pack restriction. The baseline retrieves the nearest raw title by character TF-IDF independently. The full pipeline adds normalization, word features and assignment safeguards.

Choose each threshold on development rows by maximizing correct suggestions minus four times incorrect suggestions, preferring higher thresholds on ties. This illustrative penalty assumes false merges cost more than manual review. The margin is fixed. See [measured counts](results.jsonl).

| Test method | Cutoff | Correct suggestions | Wrong suggestions | Deferred |
|---|---:|---:|---:|---:|
| Character retrieval | 0.90 | 6 | 2 | 70 |
| Bazaar Link | 0.80 | 49 | 0 | 29 |

The full pipeline recovered 49 of 54 intended matches. The test uses the same vocabulary and perturbations as development. It cannot estimate real-store precision or isolate the contribution of each stage. Automated tests cover the demo, collisions, units, invalid records and assignment behavior.

## Boundaries and next steps

Use unique product lists, not transaction lines with repeated SKUs. Dense similarity and assignment limit batches to 2,000 rows per file. Latin-script product names only. After NFKC normalization, titles containing non-ASCII letters or combining marks are withheld on either side. The matcher checks UHT, lactose-free and low-fat markers symmetrically. This bounded substring check can over-defer and does not understand every modifier. Numeric model codes, promotional bundles and unsupported units also require separate review. Unseen words can disappear during vectorization, including meaningful product modifiers. Treat every output as advisory.

A practical next step would be a consented pilot comparing reviewer time and false merges against a shop's current process. Custom glossary setup and import adapters could be offered as services after validation. No adoption or sales are claimed.

Original AI-assisted implementation and synthetic fixtures prepared with OpenAI Codex. MIT license covers project files. Dependencies retain their own licenses.

### Qualifier regression checks

On the same 78 synthetic rows the earlier pipeline gave 43 correct, 0 wrong and 35 deferred. The guarded version gave 49, 0 and 29. Excluding incompatible lactose-free candidates removed competition for plain milk. The baseline stayed at 6, 2 and 70. Separately, isolated UHT and Urdu low-fat mismatches previously linked in both directions. Both now defer, as do lactose-free mismatches. Equivalent Roman Urdu and English milk names with 1 L and 1000 ml still link in both directions. These checks do not establish field precision.
