# Defect-finding gauntlet G11 (planting; not run)

The next defect-finding gauntlet (allium-rnd `DECISIONS.md` G10, G11). Its prereg is still a draft
(`prereg-draft.md`), and no arm has run.

```
defect-finding-g11/
  prereg-draft.md        # the claim, arms, isolation and sourced behaviours; for the authority to ratify
  libraries/             # run-001's libraries, migrated to today's syntax (HF3), with sources for each behaviour
  tasks/task-NN/         # what a reader sees: spec.allium and task.json
  keys/                  # HIDDEN from every arm: answer key, mapping, the bases and their parts
```

Planted blind: the planter has not seen the skills and has seen no tool verdict on any G11 file. Each file is checked
only with `allium-explore --elaborate-only --libraries libraries FILE` (v4-open a2d5f06). A task's spec is a copy
of one of its base's variants, which `keys/bases/<base>/` assembles from shared parts, so the shared text is the same
in every variant.

There is no runner config yet. It comes with the ratified prereg, and the checker commit must read HF3.
