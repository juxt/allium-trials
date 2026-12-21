# Defect-finding gauntlet

Does the Allium checker find planted design bugs that a careful reader of the spec misses? Readers review one
behavioural specification each and report runs that break a stated guarantee; the arms differ only in what they
have besides the spec (nothing, the command line, the skills with the checker live), and a tool-alone arm runs the
checker by script. Two families of system so far: distributed protocol and arithmetic and state.

```
defect-finding/
  gauntlet.config.json   # arms, tasks, runs per cell
  prereg.md              # question, arms, measures and predictions, committed before any run
  libraries/             # the libraries the protocol tasks import (network, store, time, log)
  tasks/task-NN/
    spec.allium          # the only file a reader sees (with libraries/ where imported)
    task.json            # which libraries and scopes the spec uses
  keys/                  # HIDDEN from every arm: answer key, mapping, the six base specs
```

A run copies `tasks/task-NN/spec.allium` (and `libraries/` when `task.json` lists any) into an empty directory
outside this repository and starts a fresh agent there. Nothing under `keys/` may be copied, and transcripts are
scanned afterwards for reads outside the run directory. The runner for this gauntlet is not written yet.
