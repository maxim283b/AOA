# Did AutoSaddler explain the patch it tested?

[![Русский](../../../docs/ru.svg)](README.ru.md)

In 4 of 12 SWE-bench Pro iterations, the agent received a score for one code version and a description of another during reflection. Candidate IDs matched in all 12 cases. We found the discrepancy by checking the contents of the modified files.

| Log iteration | Search step | Event with tested code | Event with description sent for reflection |
|---|---:|---:|---:|
| S10 · H1 | 1 | 181 | 294 |
| S13 · H1 | 4 | 714 | 803 |
| S14 · H1 | 5 | 996 | 1483 |
| S23 · H2 | 4 | 1303 | 1376 |

The last two columns give event numbers within a search. A mismatch can lead to an incorrect explanation. The [annotations](../screen_labels.csv) document two clear cases, S13 and S23.

**H1, S13.** The [tested patch](../../swe_bench/search/H1/candidate-patches/0e3d5ac260d0.patch) restores the task description after context compaction. The qutebrowser score rose from 20/21 to 21/21. [After the run resumed](S13_timeline.csv), the optimizer generated a different patch that protected tests. The reflection credited that protection for the gain, even though the tested patch lacked it.

**H2, S23.** The [tested version](../../swe_bench/search/H2/candidate-patches/564b4e5dbfdc.patch) includes a general reminder about failing tests. The reflection said the agent received their exact names. Both versions changed `prompt.ts`, but the contents differed. Matching paths alone would miss the discrepancy.

The journal and explicit uncertainty in H2 did not eliminate version mismatches. These observations cannot tell us whether the changes made such errors less likely. When resuming a search, check file hashes and pass the description and score of the same version to the reflection model. We performed this check retrospectively using the logs.

## Verification

Run `python3 verify_results.py` from the repository root. The [script](../../../src/evaluation/provenance.py) checks the published patch’s SHA-256 against the [score and request record](requests.csv). It then looks through the [file versions](postimages.csv) for a unique generation matching both the file set and the Git hash prefixes in the patch’s `index` lines. Finally, it compares the SHA-256 of the description sent for reflection with the [hashes of the generated descriptions](diagnoses.csv).

This checks the links between saved records. Extracting the hashes again requires the full session logs. We did not repeat this check for Terminal-Bench.

## Manual review

The author annotated 85 lessons from 24 AutoSaddler responses without seeing the initial automated labels. Each row in the [paired ratings](review_pairs.csv) represents one lesson. We excluded unclear (`unknown`) and possible risk (`RISK`) ratings from the binary comparison. Of 62 comparable ratings, 52 agreed, including 11 flagged and 41 unflagged lessons. Cohen’s kappa was 0.588. This measures agreement between the author and the automated check. The broader analysis of 107 responses uses a different unit of observation.

## Did later selections preserve the caveat?

Within each H2 search, we paired each [review of a change](h2_origins.csv) with every subsequent [selection rationale](h2_choices.csv). Of 30 pairs, four involved a refuted hypothesis. The remaining 26 pairs covered nine uncertain conclusions and ten decisions. The pairs are dependent.

The [pair annotations](h2_labels.csv) give a quotation and rationale for each label. E marks an explicit claim that a change took effect or caused a success, B a borderline claim, Q an explicit caveat, N a denial that the change took effect, O another mention and R a refuted hypothesis. This was a separate retrospective analysis.

- **S21 and S22.** Before the optimizer [recorded its decision](h2_files.csv), the tool [returned](h2_returns.csv) two overlapping excerpts. Together they covered all 655 characters, including the caveat. The optimizer then described reminder delivery as confirmed. The [eight exported traces](h2_markers.csv) contain neither reminder marker (`first`, `second`). A different warning appears twice. The export may have omitted system messages.
- **T20 and T24.** The optimizer attributed the gain on bn-fit-modify to reading a .dat file. The [tool events](reads.csv) show three CSV reads on that task. The agent read the .dat file on raman-fitting, which it failed to solve.

Only one pair explicitly explains a specific gain. Including a direct claim about delivery brings the count to two, and including borderline cases raises it to five. Run `python3 verify_results.py` to check quotations, versions, event order and [counts](review.json). The excerpts let readers assess the interpretations.
