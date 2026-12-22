# defect-finding: pilot-001-task08-repaired

models: reader=claude-sonnet-5-5 · adjudicator=claude-sonnet-5-5 · checker /Users/hgarner/.local/share/allium-gauntlet/allium-explore-eaf7673 · reader runs per task 5
skill set: ~/code/allium/skills-v4 · second adjudications: 0, agreeing 0

| task | class | depth | arm | runs | planted found | worst run | false alarms | other real | tool verdict |
|---|---|---|---|---|---|---|---|---|---|
| task-08 | clean |  | tool-alone | 1 |  |  | check | 0 | fails on a clean task (hand check: base bug or false alarm) |

Runs that named a path outside their workspace are excluded above and listed in metadata.json. Transcripts, findings and adjudications: `logs/`.
