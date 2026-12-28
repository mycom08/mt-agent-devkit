# ST-000429 Test Scenarios: Story Total Duration

Story total telemetry row (`story_total`) and the run-level duration.

Method: run `stage_transition.py` and `telemetry.py` as command line programs in a
throwaway strict-mode project, with synthetic Claude transcripts that fix the stage
times. Then run the devkit gates.

| ID | AC | Scenario | Expected |
|---|---|---|---|
| T1 | 1 | Finished story: refinement, implementation, review, closure, total | Total starts at the first implementation start and ends at the closure end; waits counted, refinement excluded |
| T2 | 1 | Same story, later hotfix in a second run, new closure and total | Total keeps the original start and ends at the new closure end |
| T3 | 2 | Late closure of a `done` story | End and duration unavailable, start kept |
| T4 | 2 | No implementation stage | Start and duration unavailable, end kept |
| T5 | 2 | Closure ended `interrupted` | End and duration unavailable, start kept |
| T6 | 2 | Total ended when no closure stage exists | `end` blocked, no row and no retro record |
| T7 | 3 | Unit tests for the finished and unavailable cases | Pass |
| T8 | 4 | `aggregate` over the T1 run | Run duration equals the sum of the non-total rows; total row stays in the breakdown |
| T9 | 4 | Regression: the base branch scripts on the T1 input | Total duration is 0, which reproduces the defect |
| T10 | 5 | Devkit mirrors, workflow text and target templates | Scripts delegate to the templates; the added rule text is identical |
| T11 | 6 | `changes.json`, `CHANGELOG.md`, deployment bundle | Current snapshot entry records each shipped file; bundle check passes |
| T12 | all | Template, harness and shell regression gates | All exit 0 |
