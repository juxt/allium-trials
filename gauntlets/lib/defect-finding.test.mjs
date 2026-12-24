// Tests for the defect-finding runner. Run: node --test gauntlets/lib/defect-finding.test.mjs
import { test } from "node:test";
import assert from "node:assert/strict";
import { mkdtempSync, writeFileSync, readFileSync, rmSync } from "fs";
import os from "os";
import path from "path";
import { recordedStamp, writeReport } from "./defect-finding.mjs";

const run001 = {
  gauntlet: "defect-finding", run_label: "run-001",
  models: { reader: "claude-sonnet-5-5", adjudicator: "claude-sonnet-5-5" },
  checker: "/checkers/allium-explore-a286d4a",
  skills: { dir: "/skills/skills-v4", commit: "72a2cad" },
  stopped: null, cells: [],
};
const today = {
  readerModel: "claude-haiku-5-5", adjudicatorModel: "claude-sonnet-5-5", checkerPath: "/checkers/allium-explore-a2d5f06",
  skillsDir: "/skills/skills-v4", skillsCommit: "dce09db",
};

function finishedRun(meta) {
  const OUT = mkdtempSync(path.join(os.tmpdir(), "df-stamp-test-"));
  if (meta) writeFileSync(path.join(OUT, "metadata.json"), JSON.stringify(meta));
  return OUT;
}

test("a report-only pass keeps the run's own skills commit, models and checker", () => {
  const OUT = finishedRun(run001);
  try {
    const stamp = recordedStamp(OUT, today);
    assert.equal(stamp.recorded, true);
    assert.equal(stamp.values.skillsCommit, "72a2cad");
    assert.equal(stamp.values.readerModel, "claude-sonnet-5-5");
    assert.equal(stamp.values.checkerPath, "/checkers/allium-explore-a286d4a");
    assert.deepEqual(stamp.differs.sort(), ["checkerPath", "readerModel", "skillsCommit"]);
    writeReport({ OUT, name: "defect-finding", runLabel: "run-001", tasks: [], arms: [], results: [], iterations: 5,
                  stopped: null, ...stamp.values });
    const meta = JSON.parse(readFileSync(path.join(OUT, "metadata.json"), "utf8"));
    assert.equal(meta.skills.commit, "72a2cad");
    assert.equal(meta.models.reader, "claude-sonnet-5-5");
    assert.equal(meta.checker, "/checkers/allium-explore-a286d4a");
    const report = readFileSync(path.join(OUT, "report.md"), "utf8");
    assert.match(report, /at 72a2cad/);
    assert.doesNotMatch(report, /dce09db/);
  } finally { rmSync(OUT, { recursive: true, force: true }); }
});

test("a re-adjudication keeps the record but names its own adjudicator", () => {
  const OUT = finishedRun(run001);
  try {
    const stamp = recordedStamp(OUT, { ...today, adjudicatorModel: "claude-opus-5-5" });
    writeReport({ OUT, name: "defect-finding", runLabel: "run-001", tasks: [], arms: [], results: [], iterations: 5,
                  stopped: null, ...stamp.values, adjudicatorModel: "claude-opus-5-5" });
    const meta = JSON.parse(readFileSync(path.join(OUT, "metadata.json"), "utf8"));
    assert.equal(meta.skills.commit, "72a2cad");
    assert.equal(meta.models.adjudicator, "claude-opus-5-5");
  } finally { rmSync(OUT, { recursive: true, force: true }); }
});

test("a run with no metadata.json yet is stamped with the live settings", () => {
  const OUT = finishedRun(null);
  try {
    const stamp = recordedStamp(OUT, today);
    assert.equal(stamp.recorded, false);
    assert.equal(stamp.values.skillsCommit, "dce09db");
  } finally { rmSync(OUT, { recursive: true, force: true }); }
});
