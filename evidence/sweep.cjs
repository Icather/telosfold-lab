/** Sweep all members in both directions and include a zero-turn control. */
"use strict";
const assert = require("node:assert/strict");
const sweep = require("../docs/sweep.js");
const { Worker, isMainThread, parentPort, workerData } = require("node:worker_threads");
const { MEMBERS } = require("../docs/engine.js");

function runShard(indices) {
  return new Promise((resolve, reject) => {
    const worker = new Worker(__filename, { workerData: indices });
    let rows;
    worker.once("message", result => { rows = result; });
    worker.once("error", reject);
    worker.once("exit", code => {
      if (code !== 0) reject(Error(`Sweep worker exited with code ${code}`));
      else resolve(rows);
    });
  });
}

async function parallelSweep(workerCount) {
  const shards = Array.from({ length: workerCount }, () => []);
  sweep.jobs.forEach((job, index) => shards[index % workerCount].push(index));
  const contributions = await Promise.all(shards.map(runShard));
  const rows = Array(sweep.jobs.length);
  contributions.forEach((contribution, shard) => {
    const indices = shards[shard];
    assert(Array.isArray(contribution) && contribution.length === indices.length,
      `Invalid sweep contribution from worker ${shard + 1}`);
    indices.forEach((index, position) => {
      const row = contribution[position];
      const job = sweep.jobs[index];
      assert(row && row.seed === job.seed && row.frame === job.frame && row.turn === job.turn &&
        Array.isArray(row.livePeerCounts) && row.livePeerCounts.length === MEMBERS,
      `Unexpected sweep row from worker ${shard + 1} for job ${index + 1}`);
      rows[index] = row;
    });
  });
  return sweep.summarize(rows);
}

async function main() {
  const options = process.argv.slice(2).filter(arg => arg === "--workers" || arg.startsWith("--workers="));
  let result;
  if (options.length) {
    const option = /^--workers=([1-9]\d*)$/.exec(options[0]);
    const count = option && Number(option[1]);
    assert(options.length === 1 && count >= 2 && count <= sweep.jobs.length,
      `Use --workers=N with N from 2 to ${sweep.jobs.length}`);
    result = await parallelSweep(count);
  } else {
    result = sweep();
  }
  if (process.argv.includes("--check")) {
    assert.deepEqual(result, require("./sweep.json"));
    console.log("Reproduced all intervention and control trials.");
  } else {
    console.log(JSON.stringify(result, null, 2));
  }
}

if (isMainThread) {
  main().catch(error => {
    console.error(error);
    process.exitCode = 1;
  });
} else if (require.main === module) {
  parentPort.postMessage(workerData.map(index => sweep.runRow(sweep.jobs[index])));
}
