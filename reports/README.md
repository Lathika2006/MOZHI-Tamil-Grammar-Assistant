# Reports and saved results

| Path | Content |
|---|---|
| `phase6/` | Error classification: data, models, test results, limitations |
| `phase7/` | Rule retrieval: configuration, results, limitations |
| `phase8/results/` | Language model conditions before the grammar rules were added |
| `phase8/reports-*/` | Held-out evaluation of the hybrid system and its ablations |
| `prototype_v8_2/` | Post-hoc comparison with the rules alone; individual test sentences are left out |
| `phase9/` | Response format and integration check with the real models |
| `phase10/` | End-to-end and recovery checks of the application, screenshots |

`phase10/gpu_e2e_*.json` has `"passed": false` because the manual interruption step was not verified in that run. Its 10 sentences passed. The interruption was tested separately in `phase10/gpu_recovery_*.json`, which passed all 10 checks.

The evaluation page of the dashboard reads the files in this folder.

Rule texts that are withheld in the public knowledge base are also withheld in the files of `phase9/` and `phase10/`.
