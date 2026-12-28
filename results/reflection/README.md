# Which reflection errors recur across systems?

[![Русский](../../docs/ru.svg)](README.ru.md)

We compared how ACE, GEPA, Reflexion and AutoSaddler describe an agent’s actions and explain the results. We found two types of errors in all four methods.

- **Factual contradiction** (`R_FACT`). A claim conflicts with the task description, logs, code or a calculation. For example, Reflexion described a drop from 1,000 to 500 steps as a 2.5-fold reduction.
- **Insufficient evidence** (`C_GROUNDING`). The model confidently attributes an outcome to one plausible cause when the evidence allows several. For example, H2 credited a reminder for a success even though the warning about editing tests also changed.

## What we counted

The retrospective review covered 83 responses from the first series of ACE, GEPA and Reflexion runs and 24 from AutoSaddler searches. We reviewed the Reflector output for ACE, the proposed instruction for GEPA and the next attempt’s plan for Reflexion. Each AutoSaddler response covered eight tasks and counted once, even if it contained multiple lessons.

| Method | Responses | Factual contradiction | Insufficient evidence | Either or both |
|---|---:|---:|---:|---:|
| ACE | 39 | 2 | 5 | 7 |
| GEPA | 24 | 1 | 4 | 5 |
| Reflexion | 20 | 3 | 5 | 8 |
| AutoSaddler H1 | 12 | 4 | 1 | 4 |
| AutoSaddler H2 | 12 | 2 | 1 | 3 |
| **Total** | **107** | **12** | **16** | **27** |

Response `S13` had both errors and counts once in the last column. Two ambiguous cases (`L_AMBIGUOUS`) did not increase the count. An unflagged response may still contain errors.

Responses differ in length and purpose. ACE also shares memory across tasks. These counts show which errors we observed in each method. They cannot establish a reliability ranking, and the responses are not independent. All systems used GLM-5.3 for reflection, so we cannot separate the effects of the model and the algorithm.

## Errors on the same tasks

In the first series, ACE, GEPA and Reflexion all failed on the first attempt and produced a reflection on 14 tasks. We compared the 42 responses. On two tasks, we flagged all three methods.

| Task | ACE | GEPA | Reflexion |
|---|---|---|---|
| `tb3`, document retrieval | Blamed the query format without testing its effect in isolation | Ranked a document fourth in an example when the verifier required fifth place | Blamed a model setting without a controlled comparison |
| `tb6`, spectrum analysis | Chose one interpretation of the scale from the peak positions despite other possibilities | Treated an approximate ratio of two peaks as proof of calibration | Obtained about 1,274 instead of 12,732 using its own formula |

On both tasks, two methods gave explanations with insufficient evidence and the third made a factual error. No two methods made factual errors on the same task across these 14 tasks.

We found another source of errors in AutoSaddler. In [two responses across H1 and H2](autosaddler/), the model explained an outcome using changes from a different code version.

## How we defined recurrence

The review of 107 responses covered factual contradictions and insufficient evidence. Both appeared in all four systems. For AutoSaddler, the author also [manually reviewed 85 lessons](autosaddler/README.md#manual-review) from 24 responses.

For a [separate check called F](protocol_f.csv), we set a narrower criterion in advance for ACE, GEPA and Reflexion. At least two methods each had to exhibit the same error subtype on at least two distinct tasks. The wording and task identities could differ.

Of 72 planned cycles, 65 finished. We collected 41 responses, 40 with verifiable claims. ACE miscounted passing checks (F1). Reflexion attributed a text edit to the agent that it never made (F2). We found no contradictions about completion or timeout (F3). No subtype met the recurrence threshold.

## Verification

Run `python3 verify_results.py` from the AOA root. The [script](../../src/evaluation/reflection.py) checks annotations against the response inventory and recomputes the [summary](summary.json). The `matched_failures` field lists the 14 shared tasks. An empty list means neither error was flagged in that response.

- The [annotations](screen_labels.csv) include claims, reasons for each label and event references. Use the [response inventory](screen_inventory.csv) and [control examples](screen_controls.csv) to check the counts. The repository excludes full logs and model requests.
- The [task list](../../src/reflection/launch/tasks.json) uses zero-based numbering. In `tb3g` the suffix identifies the method (`g` for GEPA, `a` for ACE, `r` for Reflexion). In `S13` the letter identifies SWE, the first digit indicates H1 and the second indicates iteration 3, or step 4. Terminal uses `T`.
- Both series include [scores by attempt](cycles.csv) and [run scripts](../../src/reflection/).
