// Two independent adapters. These functions accept plain, parsed JSON values.
// They return previews. The input and its other targets are never written.
(function (root) {
  "use strict";
  const node = typeof module !== "undefined" && module.exports;
  const resolve = node ? require("./resolve.js") : root.resolveTarget;
  const own = (v, k) => Object.prototype.hasOwnProperty.call(v, k);
  const object = v => v !== null && typeof v === "object" && !Array.isArray(v);
  const key = id => typeof id === "string" && Boolean(id.trim());
  const count = n => Number.isSafeInteger(n) && n >= 0;
  const invalid = () => ({ status: "stop", reason: "invalid" });

  function totals(scans) {
    if (!Array.isArray(scans)) return null;
    const counts = new Map();
    for (const scan of scans) {
      if (!object(scan) || !key(scan.货号) || !count(scan.件数)) return null;
      const n = (counts.get(scan.货号) ?? 0) + scan.件数;
      if (!count(n)) return null;
      counts.set(scan.货号, n);
    }
    return Array.from(counts, ([货号, 库存]) => ({ 货号, 库存 }));
  }

  // Only the two named shelves below and the legacy list are in this
  // project's contract. A random array in an unrelated field is not a shelf.
  function stock(book, scans, requested) {
    const summary = totals(scans);
    if (!summary) return invalid();
    const shelves = new Map();
    if (Array.isArray(book)) shelves.set("main", book);
    else if (object(book)) {
      for (const [field, id] of [["商品", "main"], ["分店商品", "branch"]]) {
        if (!own(book, field)) continue;
        shelves.set(id, book[field]);
      }
    } else return invalid();

    for (const rows of shelves.values()) {
      if (!Array.isArray(rows)) return invalid();
      const seen = new Set();
      for (const item of rows) {
        if (!object(item) || !key(item.货号) || !count(item.库存) || seen.has(item.货号)) {
          return invalid();
        }
        seen.add(item.货号);
      }
    }
    const decision = resolve([...shelves.keys()], requested);
    if (decision.status !== "ready") return decision;
    const rows = shelves.get(decision.id);
    const pending = new Map(summary.map(item => [item.货号, item.库存]));
    const updated = rows.map(item => {
      if (!pending.has(item.货号)) return item;
      const 库存 = pending.get(item.货号);
      pending.delete(item.货号);
      return { ...item, 库存 };
    });
    for (const [货号, 库存] of pending) updated.push({ 货号, 库存 });
    const field = decision.id === "main" ? "商品" : "分店商品";
    const preview = Array.isArray(book) ? updated : { ...book, [field]: updated };
    return { ...decision, preview, summary };
  }

  function fleet(registry, name, lesson, requested) {
    if (!object(registry) || !Array.isArray(registry.teams) ||
        !key(name) || !key(lesson)) return invalid();
    const seen = new Set();
    const matches = [];
    for (const team of registry.teams) {
      if (!object(team) || !key(team.id) || !key(team.name) ||
          !Array.isArray(team.log) || !team.log.every(key) ||
          typeof team.active !== "boolean") return invalid();
      // Identity collisions count even if one entry is retired or renamed.
      if (seen.has(team.id)) return { status: "stop", reason: "collision" };
      seen.add(team.id);
      if (team.active && team.name === name) matches.push(team.id);
    }
    const decision = resolve(matches, requested);
    if (decision.status !== "ready") return decision;
    const teams = registry.teams.map(team => team.id === decision.id
      ? { ...team, log: [...team.log, lesson] }
      : team);
    return { ...decision, preview: { ...registry, teams } };
  }

  const api = { stock, fleet, totals };
  if (node) module.exports = api;
  else root.decisionExamples = api;
})(globalThis);
