// An adapter enumerates *authorized* targets on the current snapshot.
// No name guessing, data repair, permissions, or effects in this function.
(function (root) {
  "use strict";

  function resolve(ids, requested) {
    if (!Array.isArray(ids)) return { status: "stop", reason: "invalid" };
    const available = new Set();
    for (const id of ids) {
      if (typeof id !== "string" || !id.trim()) {
        return { status: "stop", reason: "invalid" };
      }
      if (available.has(id)) return { status: "stop", reason: "collision" };
      available.add(id);
    }
    if (requested !== undefined) {
      return available.has(requested)
        ? { status: "ready", id: requested, reason: "specified" }
        : { status: "stop", reason: "missing" };
    }
    if (!ids.length) return { status: "stop", reason: "unknown" };
    if (ids.length === 1) return { status: "ready", id: ids[0], reason: "unique" };
    return { status: "choose", options: [...ids] };
  }

  if (typeof module !== "undefined" && module.exports) module.exports = resolve;
  else root.resolveTarget = resolve;
})(globalThis);
