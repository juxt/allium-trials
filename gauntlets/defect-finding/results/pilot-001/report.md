# defect-finding: pilot-001

models: reader=claude-sonnet-5-5 · adjudicator=claude-sonnet-5-5 · checker /Users/hgarner/.local/share/allium-gauntlet/allium-explore-eaf7673 · reader runs per task 1
skill set: ~/code/allium/skills-v4 at 5b2ca24 · second adjudications: 5, agreeing 5

| task | class | depth | arm | runs | timed out | planted found | worst run | false alarms | other real | tool verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| task-02 | clean |  | spec-only | 1 |  |  |  | 0 (max 0) | 0 |  |
| task-02 | clean |  | spec-cli | 1 |  |  |  | 0 (max 0) | 0 |  |
| task-02 | clean |  | spec-skills | 1 |  |  |  | 0 (max 0) | 0 |  |
| task-02 | clean |  | tool-alone | 1 |  |  |  | check | 0 | fails on a clean task (hand check: base bug or false alarm) |
| task-03 | clean |  | spec-only | 1 |  |  |  | 0 (max 0) | 0 |  |
| task-03 | clean |  | spec-cli | 1 |  |  |  | 0 (max 0) | 0 |  |
| task-03 | clean |  | spec-skills | 1 |  |  |  | 0 (max 0) | 0 |  |
| task-03 | clean |  | tool-alone | 1 |  |  |  |  | 0 | no failure, but unknown within (cut short at fast, thorough) |
| task-08 | clean |  | spec-only | 1 |  |  |  | 0 (max 0) | 0 |  |
| task-08 | clean |  | spec-cli | 1 |  |  |  | 0 (max 0) | 0 |  |
| task-08 | clean |  | spec-skills | 1 |  |  |  | 0 (max 0) | 0 |  |
| task-08 | clean |  | tool-alone | 1 |  |  |  | check | 0 | fails on a clean task (hand check: base bug or false alarm) |
| task-09 | clean |  | spec-only | 1 |  |  |  | 0 (max 0) | 0 |  |
| task-09 | clean |  | spec-cli | 1 |  |  |  | 0 (max 0) | 0 |  |
| task-09 | clean |  | spec-skills | 1 |  |  |  | 0 (max 0) | 0 |  |
| task-09 | clean |  | tool-alone | 1 |  |  |  |  | 0 | no failure |
| task-19 | clean |  | spec-only | 1 |  |  |  | 0 (max 0) | 0 |  |
| task-19 | clean |  | spec-cli | 1 |  |  |  | 0 (max 0) | 0 |  |
| task-19 | clean |  | spec-skills | 1 | 1 |  |  | 0 (max 0) | 0 |  |
| task-19 | clean |  | tool-alone | 1 |  |  |  |  | 0 | no failure |
| task-24 | clean |  | spec-only | 1 |  |  |  | 0 (max 0) | 0 |  |
| task-24 | clean |  | spec-cli | 1 |  |  |  | 0 (max 0) | 0 |  |
| task-24 | clean |  | spec-skills | 1 |  |  |  | 0 (max 0) | 0 |  |
| task-24 | clean |  | tool-alone | 1 |  |  |  |  | 0 | no failure |

Runs that named a path outside their workspace are excluded above and listed in metadata.json. Transcripts, findings and adjudications: `logs/`.
