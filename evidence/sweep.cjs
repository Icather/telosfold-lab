/** Sweep all members in both directions and include a zero-turn control. */
"use strict";
const assert = require("node:assert/strict");
const sweep = require("../docs/sweep.js");
const { summary, rows } = sweep();
if (process.argv.includes("--check")) {
  assert.deepEqual({ summary, rows }, require("./sweep.json"));
  console.log("Reproduced all intervention and control trials.");
} else {
  console.log(JSON.stringify({ summary, rows }, null, 2));
}
