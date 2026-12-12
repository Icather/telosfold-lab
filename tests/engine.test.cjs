"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const sim = require("../docs/engine.js");
const verify = require("../verify.cjs");
const base = { seed: 31, frame: 0, bird: 23, turn: 110 };

test("no intervention leaves both arms on the untouched flight", () => {
  const trial = sim.run({ ...base, turn: 0 });
  assert.deepEqual(trial.live, trial.tape);
  assert.deepEqual(trial.replay, trial.tape);
  assert.equal(trial.receipt.live.affected.length, 0);
});

test("the same heading change is applied to just one member", () => {
  const r = sim.run(base);
  for (let i = 0; i < sim.MEMBERS; i++) {
    if (i !== base.bird) assert.deepEqual(r.live[0][i], r.tape[0][i]);
  }
  assert.deepEqual(r.live[0], r.replay[0]);
  for (let t = 0; t < sim.HOLD; t++) {
    const delta = r.live[t][base.bird].a - r.tape[t][base.bird].a;
    assert.ok(Math.abs(delta - base.turn * Math.PI / 180) < 1e-6);
    assert.equal(r.live[t][base.bird].a, r.replay[t][base.bird].a);
  }
  assert.notDeepEqual(r.replay[sim.HOLD][base.bird], r.tape[sim.HOLD][base.bird]);
});

test("verify every recorded peer at every step and independently count the live peers", () => {
  for (const [seed, frame, bird, turn] of [[31,0,23,110], [561,93,0,-110], [4294967295,371,47,110]]) {
    const { tape, live, replay, receipt } = sim.run({ seed, frame, bird, turn });
    const changed = [];
    for (let i = 0; i < sim.MEMBERS; i++) {
      if (i === bird) continue;
      let moved = false;
      for (let t = 0; t < tape.length; t++) {
        assert.deepEqual(replay[t][i], tape[t][i]);
        const a = live[t][i], b = tape[t][i];
        if (Math.hypot(a.x-b.x, a.y-b.y) >= sim.THRESHOLD) moved = true;
      }
      if (moved) changed.push(i);
    }
    assert.deepEqual(receipt.live.affected, changed);
    assert.ok(changed.length > 0);
    assert.deepEqual(receipt.replay.affected, []);
  }
});

test("the verifier detects a changed result, invalid options and unknown schemas", () => {
  const valid = sim.run(base).receipt;
  assert.deepEqual(verify(JSON.parse(JSON.stringify(valid))), valid);
  assert.throws(() => verify({ ...valid, live: valid.replay }));
  assert.throws(() => verify({ ...valid, version: "other" }));
  for (const invalid of [{ bird: 48 }, { frame: 3601 }, { frame: -1 }, { seed: 1.5 }, { turn: Infinity }]) {
    assert.throws(() => sim.run({ ...base, ...invalid }));
  }
});

test("published sample reproduces exactly", () => {
  const file = path.join(__dirname, "../examples/telosfold.json");
  const sample = JSON.parse(fs.readFileSync(file, "utf8"));
  verify(sample);
});
