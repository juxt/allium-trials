# defect-finding: fees-check-7d9d85f

models: reader=claude-sonnet-5-5 · adjudicator=claude-sonnet-5-5 · checker /Users/hgarner/.local/share/allium-gauntlet/allium-explore-7d9d85f · reader runs per task 5
skill set: /Users/hgarner/code/allium-skills-v4-port/skills-v4 · second adjudications: 0, agreeing 0
usage: readers $0.00 (0 cells unmetered) · adjudication $0.00 (0 cells unmetered)

| task | class | depth | arm | runs | timed out | planted found | worst run | false alarms | other real | tool verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| task-03 | clean |  | tool-alone | 1 |  |  |  |  | 0 | no failure, but unknown within (cut short at fast, thorough) |
| task-04 | check and update split across steps | deep (2 payments) | tool-alone | 1 |  | 1/1 | found |  | 0 | found at thorough |

Runs that named a path outside their workspace are excluded above and listed in metadata.json. Transcripts, findings and adjudications: `logs/`.
