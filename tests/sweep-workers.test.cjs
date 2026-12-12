"use strict";
const assert = require("node:assert/strict");
const { spawnSync } = require("node:child_process");
const { mkdtempSync, rmSync, writeFileSync } = require("node:fs");
const { tmpdir } = require("node:os");
const { join } = require("node:path");
const test = require("node:test");
const entry = require.resolve("../evidence/sweep.cjs");

function run(nodeOptions = []) {
  const result = spawnSync(process.execPath, [...nodeOptions, entry, "--workers=2"], {
    encoding: "utf8",
  });
  assert.ifError(result.error);
  return result;
}

test("two workers produce the complete sweep in baseline order", () => {
  const result = run();
  assert.equal(result.status, 0, result.stderr);
  assert.deepEqual(JSON.parse(result.stdout), require("../evidence/sweep.json"));
});

test("a duplicate valid experiment row cannot stand in for an assigned row", () => {
  const dir = mkdtempSync(join(tmpdir(), "sweep-workers-"));
  try {
    const preload = join(dir, "duplicate-row.cjs");
    writeFileSync(preload, `
      const { isMainThread, parentPort, workerData } = require("node:worker_threads");
      if (!isMainThread && workerData[0] === 0) {
        const post = parentPort.postMessage.bind(parentPort);
        parentPort.postMessage = rows => {
          const earlier = rows[0];
          const duplicatePosition = rows.findIndex(row => row.turn === earlier.turn && row.seed !== earlier.seed);
          if (duplicatePosition === -1) throw Error("Test needs two starts with the same turn");
          rows[duplicatePosition] = earlier;
          post(rows);
        };
      }
    `);
    const result = run(["--require", preload]);
    assert.equal(result.status, 1, result.stdout);
    assert.match(result.stderr, /Unexpected sweep row from worker/);
    assert.equal(result.stdout, "");
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});
