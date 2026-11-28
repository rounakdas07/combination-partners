# Verification

28 November 2026.

## Data and logic

- Complete API query: 4,288 records across five pages. Reported count and fetched count agree.
- Final screen: 111 retained trials, 4,177 excluded records, 49 sponsor name groups; five groups have a qualifying first registration within 180 days.
- Every decision reconciles in the audit. All retained records reproduce from the retained selected source fields.
- 18 Python checks passed, including separate monotherapies, placebo, antifungal and DDI false positives, missing/estimated dates, closed sites, network exclusions, audit reconciliation, sponsor grouping, recent-registration semantics and spreadsheet-formula handling.
- `node --check app.js` passed.
- Three current outreach variants are 250, 281 and 272 characters, including spaces, punctuation and the complete intended demo URL. The URL must be checked after deployment before sending.

## Browser checks

- Desktop rendering inspected in Chrome.
- Initial recent view shows five teams and five matching trials.
- Searching `porustobart` returns the correct one-team, one-trial result.
- Shortlist and research note survive reload. Temporary QA notes and shortlist selections were removed afterwards.
- Copy research brief includes the trial source, published contact route, limitations and entered note.
- Filtered CSV download completes successfully.
- Empty search gives an explicit no-results state and disables export.
- Selecting another programme within a sponsor changes the displayed trial, source, dates and arms.
- Mobile layout checked in a 390-pixel iframe (375-pixel content viewport after scrollbar); document scroll width equalled viewport width, with no horizontal overflow. Selecting a priority team brings its detail into view.
- Dates preserve actual versus estimated status. No application-origin JavaScript error was observed; browser-extension metadata errors were unrelated to the app.

The public GitHub Pages deployment has not been tested because public publication awaits explicit approval. The source repository is private. No founder or sponsor has been contacted.
