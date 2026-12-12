/* The browser experiment and the terminal verifier run the same equations. */
(function (root) {
  "use strict";

  const WIDTH = 620;
  const HEIGHT = 364;
  const MEMBERS = 48;
  const TICKS = 120;
  const HOLD = 15;
  const THRESHOLD = 3;
  const MAX_START = 3600;
  const VERSION = "flock-1";
  const TAU = Math.PI * 2;

  function randomSequence(seed) {
    let state = seed >>> 0;
    return () => {
      state = (Math.imul(1664525, state) + 1013904223) >>> 0;
      return state / 4294967296;
    };
  }

  // Quantize state at the tick boundary so links replay across JS engines.
  const fixed = (n) => Math.round(n * 1000000) / 1000000;

  function initial(seed) {
    const rand = randomSequence(seed);
    const offset = rand() * TAU;
    const flock = [];
    for (let id = 0; id < MEMBERS; id++) {
      const band = Math.floor(id / 16) - 1;
      const a = offset + (id % 16) * 0.315 + band * 0.16 + rand() * 0.15;
      const x = WIDTH / 2 + (199 + band * 39 + 28 * rand()) * Math.cos(a);
      const y = HEIGHT / 2 + (87 + band * 29 + 12 * rand()) * Math.sin(a);
      const angle = Math.atan2(0.55 * Math.cos(a), -Math.sin(a)) + (rand() - 0.5) * 0.85;
      flock.push({ x: fixed(x), y: fixed(y), a: fixed(angle) });
    }
    return flock;
  }

  // Steer from one shared snapshot. The curved current keeps members on screen.
  // Alignment, spacing and attraction are local; the current is common to both arms.
  function advance(birds, tick) {
    const headings = birds.map(b => [Math.cos(b.a), Math.sin(b.a)]);
    const windX = 0.095 * Math.sin(tick * 0.009);
    const windY = 0.085 * Math.cos(tick * 0.011);
    return birds.map((b, i) => {
      let vx = 0, vy = 0, forceX = 0, forceY = 0, weight = 0;
      for (let j = 0; j < birds.length; j++) {
        if (i === j) continue;
        const dx = birds[j].x - b.x, dy = birds[j].y - b.y;
        const squared = dx * dx + dy * dy;
        if (squared > 92 * 92 || squared === 0) continue;
        const distance = Math.sqrt(squared);
        const w = 1 - distance / 92;
        weight += w;
        vx += w * headings[j][0];
        vy += w * headings[j][1];
        const spacing = distance < 38 ? -1.9 * (38 - distance) / 38 : 0.055 * w;
        forceX += dx / distance * spacing;
        forceY += dy / distance * spacing;
      }
      const u = (b.x - WIDTH / 2) / 204, v = (b.y - HEIGHT / 2) / 97;
      const radius = Math.sqrt(u * u + v * v);
      const pull = (1 - radius) * 2.1;
      const edgeX = Math.max(0, 92 - b.x) - Math.max(0, b.x - WIDTH + 92);
      const edgeY = Math.max(0, 83 - b.y) - Math.max(0, b.y - HEIGHT + 83);
      const currentX = -v + u * pull + edgeX * 0.060 + windX;
      const currentY = 0.55 * u + v * pull + edgeY * 0.072 + windY;
      const mix = weight > 0 ? 0.32 / weight : 0;
      const nextX = headings[i][0] + mix * vx + 0.14 * forceX + 0.076 * currentX;
      const nextY = headings[i][1] + mix * vy + 0.14 * forceY + 0.076 * currentY;
      const a = Math.atan2(nextY, nextX);
      const speed = 1.5 + 0.15 * Math.cos(i * 5 + tick * 0.021);
      return {
        x: fixed(b.x + speed * Math.cos(a)),
        y: fixed(b.y + speed * Math.sin(a)),
        a: fixed(a),
      };
    });
  }

  function frameAt(seed, frame) {
    let birds = initial(seed);
    for (let tick = 0; tick < frame; tick++) birds = advance(birds, tick);
    return birds;
  }

  function validate({ seed, frame, bird, turn }) {
    if (!Number.isInteger(seed) || seed < 0 || seed > 0xffffffff) throw Error("Invalid seed");
    if (!Number.isInteger(frame) || frame < 0 || frame > MAX_START) throw Error("Invalid frame");
    if (!Number.isInteger(bird) || bird < 0 || bird >= MEMBERS) throw Error("Invalid member");
    if (!Number.isInteger(turn) || Math.abs(turn) > 180) throw Error("Invalid turn");
  }

  function maxShift(positions, reference, exclude, peaks) {
    for (let i = 0; i < positions.length; i++) {
      if (i === exclude) continue;
      const dx = positions[i].x - reference[i].x, dy = positions[i].y - reference[i].y;
      peaks[i] = Math.max(peaks[i], Math.sqrt(dx * dx + dy * dy));
    }
  }

  function run(settings) {
    validate(settings);
    const { seed, frame, bird, turn } = settings;
    // The tape is completed before either intervention is applied.
    const tape = [frameAt(seed, frame)];
    for (let t = 0; t < TICKS; t++) tape.push(advance(tape[t], frame + t));
    function intervene(birds, t) {
      if (t >= HOLD || turn === 0) return;
      birds[bird] = { ...birds[bird], a: fixed(tape[t][bird].a + turn * Math.PI / 180) };
    }
    const step0 = tape[0].slice();
    intervene(step0, 0);
    const live = [step0], replay = [step0];
    for (let t = 0; t < TICKS; t++) {
      live.push(advance(live[t], frame + t));
      // One member still moves. All its peers take their next positions from the tape.
      const recorded = tape[t + 1].slice();
      recorded[bird] = advance(replay[t], frame + t)[bird];
      intervene(live[t + 1], t + 1);
      intervene(recorded, t + 1);
      replay.push(recorded);
    }

    function measure(arm) {
      const peaks = Array(MEMBERS).fill(0);
      return arm.map((positions, t) => {
        maxShift(positions, tape[t], bird, peaks);
        const affected = [];
        peaks.forEach((value, i) => { if (value >= THRESHOLD) affected.push(i); });
        return { affected, max: Math.round(Math.max(...peaks) * 1000) / 1000 };
      });
    }
    const traces = { live: measure(live), replay: measure(replay) };
    const first = ((Math.imul(seed ^ frame, 2654435761) >>> 15) & 1) ? "live" : "replay";
    const order = [first, first === "live" ? "replay" : "live"];
    const receipt = {
      version: VERSION, seed, frame, bird, turn,
      peers: MEMBERS - 1, ticks: TICKS, hold: HOLD, threshold: THRESHOLD, order,
      live: traces.live[TICKS], replay: traces.replay[TICKS],
    };
    return { receipt, live, replay, tape, traces };
  }

  const api = { WIDTH, HEIGHT, MEMBERS, TICKS, HOLD, THRESHOLD, MAX_START, VERSION,
    initial, advance, frameAt, run, validate };
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.Telosfold = api;
})(globalThis);
