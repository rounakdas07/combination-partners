# Big Picture Bio — Combination Partner Brief

A practical partner-research brief prepared independently by Rounak Das for Big Picture Bio. Built from a complete public ClinicalTrials.gov query, with a deterministic screen, original-source links and a reviewable audit.

**[Open the live demo](https://rounakdas07.github.io/combination-partners/)** · [Source repository](https://github.com/rounakdas07/combination-partners)

For offline use, open `Big_Picture_Bio_Combination_Partner_Brief.html` in a browser. The application is a single self-contained file: all data, styles and JavaScript are embedded. No installation, account, API key, paid service or runtime network request is needed. The supporting file links work when the repository is served as a static directory. The identical `index.html` entry point is included for static hosting.

## The decision this helps with

Which sponsor teams should Big Picture Bio review for combination-therapy partnership conversations? The app ranks recent trial registrations and dose/sequence signals, displays experimental-arm evidence, and surfaces an actionable contact route for the first three teams. These are prospecting signals, not buyers, referrals or endorsements.

Use search to find a cancer, drug, sponsor or registry ID. Choose a team, inspect the actual arm and UK-site evidence, save a shortlist, add a private note and copy or download the research brief. Export the currently visible trials, including your notes, as an Excel-compatible CSV. Notes and shortlist stay in this browser.

## Data and reproducibility

- `data/brief.json`: derived trial records, sponsor groups, counts and contact routes.
- `data/cleaned-trials.csv`: all retained trials with original sources.
- `data/screening-audit.csv`: one first-failure decision per downloaded record.
- `data/retrieval.json`: exact query, page counts, retrieval timestamps and SHA-256 hashes.
- `data/retained-source-records.json.gz`: gzip-compressed selected source fields for every retained trial, not a full protocol archive.
- `QUALITY_REPORT.md`: reconciled counts, missing data and 10 fixed-seed random retained rows.
- `RESEARCH.md`: company evidence, three candidate questions, overlap check and unresolved gates.

Python 3.10+ and Node 18+ for checks; standard libraries only.

```sh
python scripts/fetch.py
python scripts/enrich_contacts.py
python scripts/screen.py
python scripts/build.py
python -m unittest discover -s tests -v
node --check app.js
```

Raw query pages are cached in `.cache/` and excluded from Git. The current screen's as-of date is explicit in `scripts/screen.py`; update it deliberately before refreshing, along with date copy in `template.html`. Network data changes over time. The retained selected source records reproduce the current kept rows, while the complete drop audit and page hashes document the wider query.

## Interpretation

UK means a listed UK trial site, not a UK company. Same-arm drug entries may represent alternatives, sequencing or conditioning; inspect the protocol before contacting the sponsor. The data do not establish synergy, efficacy, safe doses, asset ownership, purchasing intent or a need for this particular service. Registry updates are not necessarily new programmes. Estimated dates retain their labels. Corporate subsidiaries are not automatically merged. Known-network exclusions are partial and never establish that a firm is unknown to the founder.

The original brief includes strict qualification and novelty gates. **Not all can be certified:** remote hiring is unverified; broad alternatives such as Trialtrove already exist; private customer relationships are unknown. This project delivers a usable, inspectable custom research screen without claiming those unknowns are solved.

## Publication

Source is in the separate public repository [rounakdas07/combination-partners](https://github.com/rounakdas07/combination-partners). The [GitHub Pages demo](https://rounakdas07.github.io/combination-partners/) is served from `main` at the repository root. Nothing has been emailed or messaged to a founder or sponsor.

Original application code: MIT. ClinicalTrials.gov and company-source content retain their original terms. Independent work; no affiliation or endorsement by Big Picture Bio.
