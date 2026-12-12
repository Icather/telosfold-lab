/* One JSON input. A draft enters the test outbox only if approved.
 * --replay still logs the new decision but repeats the original publication.
 * No messages leave the process.
 */
"use strict";
const fs = require("node:fs");
const { author, reviewer } = JSON.parse(fs.readFileSync(0, "utf8"));
const publish = [];
const decision = process.argv.includes("--replay") ? "approved" : reviewer;
if (author.ready && decision === "approved") publish.push(author.slug);
console.log(JSON.stringify({ log: { reviewer }, outbox: { publish } }));
