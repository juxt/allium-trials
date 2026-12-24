# defect-finding: run-001-reruns

models: reader=claude-sonnet-5-5 · adjudicator=claude-sonnet-5-5 · checker /Users/hgarner/.local/share/allium-gauntlet/allium-explore-a286d4a · reader runs per task 5
skill set: /Users/hgarner/code/allium-skills-v4-port/skills-v4 at 72a2cad · second adjudications: 4, agreeing 4
usage: readers $2.41 (0 cells unmetered) · adjudication $0.60 (0 cells unmetered)

| task | class | depth | arm | runs | timed out | planted found | worst run | false alarms | other real | tool verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| task-01 | duplication by retry | shallow | spec-cli | 1 |  | 1/1 | found | 0 (max 0) | 0 |  |
| task-05 | deadline: timeout taken as success | shallow | spec-cli | 1 |  | 1/1 | found | 0 (max 0) | 0 |  |
| task-10 | race (dedup forgets) | deep (2 notices) | spec-cli | 1 |  | 1/1 | found | 0 (max 0) | 0 |  |
| task-10 | race (dedup forgets) | deep (2 notices) | spec-skills | 2 |  | 2/2 | found | 0 (max 0) | 0 |  |
| task-11 | race (fence per key) | deep (2 keys) | spec-skills | 2 |  | 2/2 | found | 0 (max 0) | 0 |  |
| task-12 | missing state update | deep (2 repayments) | spec-skills | 1 |  | 1/1 | found | 1 (max 1) | 0 |  |
| task-13 | race (ack before handling) | shallow | spec-cli | 1 |  | 1/1 | found | 0 (max 0) | 0 |  |
| task-18 | allocation order | shallow | spec-cli | 1 |  | 1/1 | found | 0 (max 0) | 0 |  |
| task-18 | allocation order | shallow | spec-skills | 2 |  | 2/2 | found | 0 (max 0) | 0 |  |
| task-19 | clean |  | spec-cli | 2 |  |  |  | 0 (max 0) | 0 |  |
| task-20 | state carried across entities | deep (2 repayments) | spec-cli | 1 |  | 1/1 | found | 0 (max 0) | 0 |  |
| task-23 | crash interleaving (process restart) | shallow | spec-skills | 1 |  | 1/1 | found | 1 (max 1) | 0 |  |

Runs that named a path outside their workspace are excluded above and listed in metadata.json. Transcripts, findings and adjudications: `logs/`.
