#!/usr/bin/env node
"use strict";

const fs = require("node:fs");
const { isDeepStrictEqual } = require("node:util");
const sim = require("./docs/engine.js");

function verify(receipt) {
  if (!receipt || receipt.version !== sim.VERSION) throw Error("Unsupported experiment version");
  const expected = sim.run(receipt).receipt;
  if (!isDeepStrictEqual(receipt, expected)) {
    throw Error("Result differs from a fresh run of the model");
  }
  return expected;
}

if (require.main === module) {
  if (process.argv.length !== 3) {
    console.error("Usage: node verify.cjs telosfold.json");
    process.exitCode = 2;
  } else {
    try {
      const path = process.argv[2];
      if (fs.statSync(path).size > 65536) throw Error("Result files should fit within 64 KiB");
      const r = verify(JSON.parse(fs.readFileSync(path, "utf8")));
      console.log("Reproduced " + r.version + ", seed " + r.seed + ", tick " + r.frame);
      for (const [side, arm] of r.order.entries()) {
        const stats = r[arm];
        console.log((side === 0 ? "A" : "B") + " (" + arm + "): " +
          stats.affected.length + "/" + r.peers + " peers shifted; peak " + stats.max);
      }
    } catch (error) {
      console.error("Verification failed: " + error.message);
      process.exitCode = 1;
    }
  }
}

module.exports = verify;
