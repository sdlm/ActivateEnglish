# Sentences part: prompt variants

One row per variant, filled in after the pilot rounds (`data/gen/pilot-sentences/compare/<round>/<lang>/summary.md`). A variant that did not win stays in the repository with its row here, so that nobody tries it again without knowing how it did: `rounds` says where it took part, `scores` the means from the summaries (`meaning`, `natural`, `consistency`, `variant`, mean) against the baseline `opus-medium-50`, `why` what the judge said about it.

| variant | rounds | scores | verdict | why |
|---|---|---|---|---|
| S0 — `translate.md` alone, no `translations` in the input (`--no-dict`) | | | | |
| S1 — `translate.md` alone | | | | |
| S2 — `s2-situation.md` (plain rules, no notes file) | | | | |
| S3 — `s3-errors.md` | | | | |
| S4 — `s4-selfcheck.md` (plain rules, no notes file) | | | | |

S2 and S4 were first written as steps that put the reasoning into `notes.md` in the scratchpad. D2, D7 and D3 of the dictionary part were stopped by model safeguards (`reasoning_extraction`) for the same request, so before the first round S2 and S4 were rewritten as plain rules for the sentences themselves, with nothing written outside the draft.
