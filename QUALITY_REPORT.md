# Quality report

As of 2026-11-28. Complete query: True.

Pulled **4,288**; kept **111** trials across **49** sponsor name groups; dropped **4,177**.

Each record receives its first failing rule. Counts therefore reconcile without double-counting.

| Decision | Count |
|---|---:|
| no_open_uk_site_listed | 1,962 |
| not_cancer_treatment_population | 329 |
| not_phase_1_or_2_only | 93 |
| no_experimental_arm_with_two_named_drugs | 87 |
| not_recruiting_or_pending | 1,047 |
| kept | 111 |
| disclosed_network_in_sponsor_or_collaborator | 24 |
| old_missing_or_future_record_date | 635 |

## Ten reproducible random retained rows

Seed: 20261128. These rows do not set the ranking.

| Registry record | Sponsor | First posted | Open UK sites |
|---|---|---|---:|
| [NCT07368998](https://clinicaltrials.gov/study/NCT07368998) | Hoffmann-La Roche | 2026-01-27 | 4 |
| [NCT07070232](https://clinicaltrials.gov/study/NCT07070232) | BioNTech SE | 2025-07-17 | 12 |
| [NCT06131840](https://clinicaltrials.gov/study/NCT06131840) | Seagen, a wholly owned subsidiary of Pfizer | 2023-11-14 | 8 |
| [NCT05563220](https://clinicaltrials.gov/study/NCT05563220) | Stemline Therapeutics, Inc. | 2022-10-03 | 4 |
| [NCT07082920](https://clinicaltrials.gov/study/NCT07082920) | Janssen Research & Development, LLC | 2025-07-24 | 2 |
| [NCT07707895](https://clinicaltrials.gov/study/NCT07707895) | Boehringer Ingelheim | 2026-07-16 | 2 |
| [NCT06697184](https://clinicaltrials.gov/study/NCT06697184) | BeOne Medicines | 2024-11-20 | 2 |
| [NCT07613723](https://clinicaltrials.gov/study/NCT07613723) | Zelluna Immunotherapy AS | 2026-05-29 | 2 |
| [NCT04068597](https://clinicaltrials.gov/study/NCT04068597) | CellCentric Ltd. | 2019-08-28 | 18 |
| [NCT04752826](https://clinicaltrials.gov/study/NCT04752826) | BioInvent International AB | 2021-02-12 | 7 |

## Missing data and scope

Missing titles: 0. Missing exact first-posted dates among retained rows: 0. Unknown start dates: 0. Sponsors without a recent first posting: 44.

Missing fields stay blank or explicitly unknown; no imputation. Sponsor punctuation and case are normalised; subsidiaries are not consolidated without evidence. Trial counts must not be read as distinct assets, new programmes, buyers, or drug pairs.

The same-arm rule is a screen. Multiple drugs can represent sequence, conditioning, or alternatives within an arm. Check the protocol before outreach. No synergy, efficacy, dosing or treatment recommendation is made. Status is registry-reported. Private relationships and customer interest are unknown. Network exclusions cover only named sponsor/collaborator matches, not every drug licensor or personal connection.
