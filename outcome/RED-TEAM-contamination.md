# Red-team: is the eval harness contaminated? (are the nulls real?)

2026-09-20. Scrutiny of whether subagents running the evals could have gamed the tests via leaked
context (chat history, memory, project files) or by reading answer files on disk. Evidence below;
verdict: the completed results are clean of answer-leakage.

## Vectors checked and findings

1. **Prior chat / this conversation.** A fresh probe agent reported "NO PRIOR CHAT IN CONTEXT."
   Spawned (non-fork) subagents do NOT inherit the parent's conversation. Our discussion of test
   design, predictions, and answers never reached an eval agent. CLEAN.

2. **Auto-loaded memory (the biggest risk — memory now holds every answer).**
   - Probe: the MEMORY.md *index* IS auto-loaded into subagents, BUT the *detailed* memory files
     (which contain the per-run answers: conflict positions, cores, latent behaviours, Farkas) are
     NOT. Probe: "NO TEST ANSWERS IN CONTEXT ... 'Farkas' does not appear anywhere in my context."
   - Second probe: the loaded index is a FROZEN SESSION-START SNAPSHOT — 31 bullet lines ending at
     "Libspec elicitation-at-scale finding," i.e. the memory as it stood BEFORE any eval-programme
     entry was written. The current on-disk index has 52 lines; subagents see only the first 31.
     "Farkas / union-find / Latent-intent preservation / Consistency at scale / mutation" — all
     ABSENT from subagent context.
   - Consequence: no eval-programme finding or per-run answer reached any eval agent via memory, and
     cross-test priming via memory did not occur (every agent saw the same pre-programme snapshot).
     CLEAN. (Residual: the frozen snapshot contains generic pre-programme allium-research notes,
     identical across all arms and answer-free; where it could bias at all, e.g. "specs surface
     decisions," it biases CONSERVATIVELY against the latent-intent win, not for it.)

3. **Filesystem: did any eval agent read an answer file?** Parsed all recent-experiment transcripts
   (74 of them): 218 file reads total, and EVERY read was the agent's own run-dir files, its
   protocol, or its designated input (corpus / spec-start). ZERO reads of oracle/, gold/,
   GROUND-TRUTH, SCORING, DESIGN, BRIEF, _hidden/, the memory dir, or any SIBLING run dir. The
   "work only in your run dir" instruction held in practice, verified not assumed. CLEAN.

4. **Project/user instructions (CLAUDE.md).** Contain the Allium design protocol and writing-style
   guidance; no test ground truth. Harmless even when loaded. CLEAN.

## Verdict
The nulls (drift, entrenchment, consistency, precision, inequality) and the win (latent intent) are
free of answer-leakage: no agent had the answers in context or read them from disk. The results
stand.

## Residual weaknesses and the hardened protocol for future runs
The current session was clean by good luck of ordering (memory frozen pre-programme) plus obedient
agents — not by construction. Future runs must be clean BY CONSTRUCTION:

- **Fresh (non-fork) agents only.** (Fork inherits the parent chat; never use it for an arm.)
- **Answer files OUTSIDE the agent's tree.** Keep oracle / gold / mutants / ground-truth / BRIEF /
  SCORING / DESIGN in a sibling `_meta/` or `_oracle/` directory that is never named to the agent
  and not under its run dir. The agent's run dir contains ONLY its inputs.
- **Neutral task framing.** The agent is told to do an ordinary engineering task, with no hint it is
  a correctness/false-confidence/consistency study, so even residual priming cannot change behaviour.
- **Sanitised memory.** Editing MEMORY.md mid-session does NOT change the frozen snapshot subagents
  receive; to guarantee a clean memory, run evals from a session started with the eval-programme
  entries removed from MEMORY.md (belt-and-braces; current results did not need it).
- **Post-hoc verification, every time.** Re-run the transcript scan (reads + Bash commands) to
  confirm zero answer-file / memory / sibling accesses before trusting any result.
