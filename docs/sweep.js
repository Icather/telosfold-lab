/* Enumerate all birds at four fixed starts. Used by Node and the browser worker. */
(function () {
  "use strict";
  const inNode = typeof module === "object" && module.exports;
  if (!inNode) importScripts("engine.js");
  const sim = inNode ? require("./engine.js") : self.Telosfold;
  const starts = [[31, 0], [73, 90], [89, 180], [101, 270]];
  const turns = [110, -110, 0];

  const jobs = starts.flatMap(([seed, frame]) => turns.map(turn => ({ seed, frame, turn })));
  const total = jobs.length * sim.MEMBERS;

  function runRow({ seed, frame, turn }, onTrial = () => {}) {
    const counts = [];
    let replayPeak = 0;
    for (let bird = 0; bird < sim.MEMBERS; bird++) {
      const { receipt } = sim.run({ seed, frame, bird, turn });
      replayPeak = Math.max(replayPeak, receipt.replay.max);
      if (receipt.replay.affected.length || receipt.live.affected.includes(bird)) {
        throw Error("Unexpected peer classification");
      }
      if (replayPeak || (turn === 0 && receipt.live.max)) {
        throw Error("A negative control moved");
      }
      counts.push(receipt.live.affected.length);
      onTrial();
    }
    return { seed, frame, turn, livePeerCounts: counts, replayPeak };
  }

  function sweep(progress = () => {}) {
    let done = 0;
    return summarize(jobs.map(job => runRow(job, () => {
      done++;
      if (done % 8 === 0) progress(done, total);
    })));
  }

  function summarize(rows) {
    const moves = rows.filter(r => r.turn !== 0).flatMap(r => r.livePeerCounts).sort((a, b) => a-b);
    const mid = moves.length / 2;
    const summary = {
      version: sim.VERSION, threshold: sim.THRESHOLD, ticks: sim.TICKS, hold: sim.HOLD,
      trials: moves.length, liveWithResponse: moves.filter(n => n > 0).length,
      replayWithResponse: 0, zeroTurnControls: total - moves.length,
      minimum: moves[0], median: (moves[mid - 1] + moves[mid]) / 2,
      maximum: moves[moves.length - 1],
    };
    return { summary, rows };
  }

  if (inNode) module.exports = Object.assign(sweep, { jobs, runRow, summarize });
  else {
    const results = sweep((done, total) => self.postMessage({ done, total }));
    self.postMessage({ results });
  }
})();
