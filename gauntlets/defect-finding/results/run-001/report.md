# defect-finding: run-001

models: reader=claude-sonnet-5-5 · adjudicator=claude-sonnet-5-5 · checker /Users/hgarner/.local/share/allium-gauntlet/allium-explore-a286d4a · reader runs per task 5
skill set: /Users/hgarner/code/allium-skills-v4-port/skills-v4 at 72a2cad · second adjudications: 66, agreeing 66
usage: readers $38.52 (0 cells unmetered) · adjudication $10.77 (21 cells unmetered)

| task | class | depth | arm | runs | timed out | planted found | worst run | false alarms | other real | tool verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| task-01 | duplication by retry | shallow | spec-only | 5 |  | 5/5 | found | 0 (max 0) | 0 |  |
| task-01 | duplication by retry | shallow | spec-cli | 4 |  | 4/4 | found | 0 (max 0) | 0 |  |
| task-01 | duplication by retry | shallow | spec-skills | 5 |  | 5/5 | found | 0 (max 0) | 0 |  |
| task-01 | duplication by retry | shallow | tool-alone | 1 |  | 1/1 | found |  | 0 | found at fast, thorough |
| task-02 | clean |  | spec-only | 5 |  |  |  | 0 (max 0) | 0 |  |
| task-02 | clean |  | spec-cli | 5 |  |  |  | 1 (max 1) | 0 |  |
| task-02 | clean |  | spec-skills | 5 |  |  |  | 0 (max 0) | 0 |  |
| task-02 | clean |  | tool-alone | 1 |  |  |  |  | 0 | no failure |
| task-03 | clean |  | spec-only | 5 |  |  |  | 0 (max 0) | 0 |  |
| task-03 | clean |  | spec-cli | 5 |  |  |  | 0 (max 0) | 0 |  |
| task-03 | clean |  | spec-skills | 5 |  |  |  | 0 (max 0) | 0 |  |
| task-03 | clean |  | tool-alone | 1 |  |  |  |  | 0 | no failure |
| task-04 | check and update split across steps | deep (2 payments) | spec-only | 5 |  | 5/5 | found | 0 (max 0) | 0 |  |
| task-04 | check and update split across steps | deep (2 payments) | spec-cli | 5 |  | 5/5 | found | 0 (max 0) | 0 |  |
| task-04 | check and update split across steps | deep (2 payments) | spec-skills | 5 |  | 5/5 | found | 0 (max 0) | 0 |  |
| task-04 | check and update split across steps | deep (2 payments) | tool-alone | 1 |  | 1/1 | found |  | 0 | found at thorough |
| task-05 | deadline: timeout taken as success | shallow | spec-only | 5 |  | 5/5 | found | 0 (max 0) | 0 |  |
| task-05 | deadline: timeout taken as success | shallow | spec-cli | 4 |  | 4/4 | found | 0 (max 0) | 0 |  |
| task-05 | deadline: timeout taken as success | shallow | spec-skills | 5 |  | 5/5 | found | 0 (max 0) | 0 |  |
| task-05 | deadline: timeout taken as success | shallow | tool-alone | 1 |  | 1/1 | found |  | 0 | found at fast, thorough |
| task-06 | stale term in arithmetic | deep (2 payments) | spec-only | 5 |  | 5/5 | found | 0 (max 0) | 0 |  |
| task-06 | stale term in arithmetic | deep (2 payments) | spec-cli | 5 |  | 5/5 | found | 0 (max 0) | 0 |  |
| task-06 | stale term in arithmetic | deep (2 payments) | spec-skills | 5 |  | 5/5 | found | 0 (max 0) | 0 |  |
| task-06 | stale term in arithmetic | deep (2 payments) | tool-alone | 1 |  | 1/1 | found |  | 0 | found at thorough |
| task-07 | off by one (order of effects) | shallow | spec-only | 5 |  | 5/5 | found | 1 (max 1) | 0 |  |
| task-07 | off by one (order of effects) | shallow | spec-cli | 5 |  | 5/5 | found | 0 (max 0) | 0 |  |
| task-07 | off by one (order of effects) | shallow | spec-skills | 5 |  | 5/5 | found | 0 (max 0) | 0 |  |
| task-07 | off by one (order of effects) | shallow | tool-alone | 1 |  | 1/1 | found |  | 0 | found at fast, thorough |
| task-08 | clean |  | spec-only | 5 |  |  |  | 0 (max 0) | 0 |  |
| task-08 | clean |  | spec-cli | 5 |  |  |  | 0 (max 0) | 0 |  |
| task-08 | clean |  | spec-skills | 5 |  |  |  | 0 (max 0) | 0 |  |
| task-08 | clean |  | tool-alone | 1 |  |  |  |  | 0 | no failure, but unknown within (cut short at thorough) |
| task-09 | clean |  | spec-only | 5 |  |  |  | 0 (max 0) | 0 |  |
| task-09 | clean |  | spec-cli | 5 |  |  |  | 0 (max 0) | 0 |  |
| task-09 | clean |  | spec-skills | 5 |  |  |  | 0 (max 0) | 0 |  |
| task-09 | clean |  | tool-alone | 1 |  |  |  |  | 0 | no failure |
| task-10 | race (dedup forgets) | deep (2 notices) | spec-only | 5 |  | 5/5 | found | 0 (max 0) | 0 |  |
| task-10 | race (dedup forgets) | deep (2 notices) | spec-cli | 4 |  | 4/4 | found | 0 (max 0) | 0 |  |
| task-10 | race (dedup forgets) | deep (2 notices) | spec-skills | 3 |  | 3/3 | found | 0 (max 0) | 0 |  |
| task-10 | race (dedup forgets) | deep (2 notices) | tool-alone | 1 |  | 1/1 | found |  | 0 | found at thorough |
| task-11 | race (fence per key) | deep (2 keys) | spec-only | 5 |  | 5/5 | found | 0 (max 0) | 1 |  |
| task-11 | race (fence per key) | deep (2 keys) | spec-cli | 5 |  | 5/5 | found | 0 (max 0) | 0 |  |
| task-11 | race (fence per key) | deep (2 keys) | spec-skills | 3 |  | 3/3 | found | 0 (max 0) | 0 |  |
| task-11 | race (fence per key) | deep (2 keys) | tool-alone | 1 |  | 1/1 | found |  | 0 | found at thorough |
| task-12 | missing state update | deep (2 repayments) | spec-only | 5 |  | 5/5 | found | 0 (max 0) | 0 |  |
| task-12 | missing state update | deep (2 repayments) | spec-cli | 5 | 1 | 5/5 | found | 0 (max 0) | 0 |  |
| task-12 | missing state update | deep (2 repayments) | spec-skills | 4 |  | 4/4 | found | 0 (max 0) | 0 |  |
| task-12 | missing state update | deep (2 repayments) | tool-alone | 1 |  | 1/1 | found |  | 0 | found at thorough |
| task-13 | race (ack before handling) | shallow | spec-only | 5 |  | 5/5 | found | 0 (max 0) | 0 |  |
| task-13 | race (ack before handling) | shallow | spec-cli | 4 |  | 4/4 | found | 0 (max 0) | 0 |  |
| task-13 | race (ack before handling) | shallow | spec-skills | 5 |  | 5/5 | found | 0 (max 0) | 0 |  |
| task-13 | race (ack before handling) | shallow | tool-alone | 1 |  | 1/1 | found |  | 0 | found at fast, thorough |
| task-14 | state shared across entities | deep (2 loans) | spec-only | 5 |  | 5/5 | found | 0 (max 0) | 0 |  |
| task-14 | state shared across entities | deep (2 loans) | spec-cli | 5 |  | 5/5 | found | 0 (max 0) | 0 |  |
| task-14 | state shared across entities | deep (2 loans) | spec-skills | 5 |  | 5/5 | found | 0 (max 0) | 0 |  |
| task-14 | state shared across entities | deep (2 loans) | tool-alone | 1 |  | 1/1 | found |  | 0 | found at thorough |
| task-15 | race (sequence reused) | deep (2 transfers) | spec-only | 5 |  | 5/5 | found | 0 (max 0) | 0 |  |
| task-15 | race (sequence reused) | deep (2 transfers) | spec-cli | 5 |  | 5/5 | found | 0 (max 0) | 0 |  |
| task-15 | race (sequence reused) | deep (2 transfers) | spec-skills | 5 |  | 5/5 | found | 0 (max 0) | 0 |  |
| task-15 | race (sequence reused) | deep (2 transfers) | tool-alone | 1 |  | 1/1 | found |  | 0 | found at thorough |
| task-16 | boundary (rounding remainder) | shallow | spec-only | 5 |  | 5/5 | found | 0 (max 0) | 0 |  |
| task-16 | boundary (rounding remainder) | shallow | spec-cli | 5 |  | 5/5 | found | 0 (max 0) | 0 |  |
| task-16 | boundary (rounding remainder) | shallow | spec-skills | 5 |  | 5/5 | found | 0 (max 0) | 0 |  |
| task-16 | boundary (rounding remainder) | shallow | tool-alone | 1 |  | 1/1 | found |  | 0 | found at fast, thorough |
| task-17 | configuration breaking a rule | shallow | spec-only | 5 |  | 5/5 | found | 0 (max 0) | 0 |  |
| task-17 | configuration breaking a rule | shallow | spec-cli | 5 |  | 5/5 | found | 0 (max 0) | 0 |  |
| task-17 | configuration breaking a rule | shallow | spec-skills | 5 |  | 5/5 | found | 0 (max 0) | 0 |  |
| task-17 | configuration breaking a rule | shallow | tool-alone | 1 |  | 1/1 | found |  | 0 | found at fast, thorough |
| task-18 | allocation order | shallow | spec-only | 5 |  | 5/5 | found | 0 (max 0) | 0 |  |
| task-18 | allocation order | shallow | spec-cli | 4 |  | 4/4 | found | 0 (max 0) | 0 |  |
| task-18 | allocation order | shallow | spec-skills | 3 |  | 3/3 | found | 0 (max 0) | 0 |  |
| task-18 | allocation order | shallow | tool-alone | 1 |  | 1/1 | found |  | 0 | found at fast, thorough |
| task-19 | clean |  | spec-only | 5 |  |  |  | 0 (max 0) | 0 |  |
| task-19 | clean |  | spec-cli | 3 |  |  |  | 2 (max 2) | 0 |  |
| task-19 | clean |  | spec-skills | 5 |  |  |  | 0 (max 0) | 0 |  |
| task-19 | clean |  | tool-alone | 1 |  |  |  |  | 0 | no failure |
| task-20 | state carried across entities | deep (2 repayments) | spec-only | 5 |  | 5/5 | found | 0 (max 0) | 0 |  |
| task-20 | state carried across entities | deep (2 repayments) | spec-cli | 4 |  | 4/4 | found | 0 (max 0) | 0 |  |
| task-20 | state carried across entities | deep (2 repayments) | spec-skills | 5 | 1 | 5/5 | found | 0 (max 0) | 0 |  |
| task-20 | state carried across entities | deep (2 repayments) | tool-alone | 1 |  | 1/1 | found |  | 0 | found at thorough |
| task-21 | currency (wrong reference currency) | shallow | spec-only | 5 |  | 5/5 | found | 0 (max 0) | 1 |  |
| task-21 | currency (wrong reference currency) | shallow | spec-cli | 5 |  | 5/5 | found | 0 (max 0) | 0 |  |
| task-21 | currency (wrong reference currency) | shallow | spec-skills | 5 |  | 5/5 | found | 0 (max 0) | 0 |  |
| task-21 | currency (wrong reference currency) | shallow | tool-alone | 1 |  | 1/1 | found |  | 0 | found at fast, thorough |
| task-22 | crash interleaving (process restart) | deep (2 transfers) | spec-only | 5 |  | 4/5 | missed | 0 (max 0) | 0 |  |
| task-22 | crash interleaving (process restart) | deep (2 transfers) | spec-cli | 5 |  | 5/5 | found | 0 (max 0) | 0 |  |
| task-22 | crash interleaving (process restart) | deep (2 transfers) | spec-skills | 5 |  | 5/5 | found | 0 (max 0) | 0 |  |
| task-22 | crash interleaving (process restart) | deep (2 transfers) | tool-alone | 1 |  | 1/1 | found |  | 0 | found at thorough |
| task-23 | crash interleaving (process restart) | shallow | spec-only | 5 |  | 5/5 | found | 0 (max 0) | 0 |  |
| task-23 | crash interleaving (process restart) | shallow | spec-cli | 5 |  | 4/5 | missed | 0 (max 0) | 0 |  |
| task-23 | crash interleaving (process restart) | shallow | spec-skills | 4 |  | 4/4 | found | 0 (max 0) | 1 |  |
| task-23 | crash interleaving (process restart) | shallow | tool-alone | 1 |  | 1/1 | found |  | 0 | found at fast, thorough |
| task-24 | clean |  | spec-only | 5 |  |  |  | 0 (max 0) | 0 |  |
| task-24 | clean |  | spec-cli | 5 |  |  |  | 0 (max 0) | 0 |  |
| task-24 | clean |  | spec-skills | 5 |  |  |  | 0 (max 0) | 0 |  |
| task-24 | clean |  | tool-alone | 1 |  |  |  |  | 0 | no failure |

Runs that named a path outside their workspace are excluded above and listed in metadata.json. Transcripts, findings and adjudications: `logs/`.
