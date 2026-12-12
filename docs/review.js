/* A reader for recorded process outputs. No framework or model runs in this page. */
(() => {
  "use strict";
  const $ = s => document.querySelector(s);
  const zh = document.documentElement.lang.startsWith("zh");
  const tr = (en, cn) => zh ? cn : en;
  const names = {js:"JavaScript",graph:"LangGraph",agents:"OpenAI Agents SDK"};
  const controls = [...document.querySelectorAll("[data-stack]")];
  const desks = [...document.querySelectorAll(".desk")];
  const button = $("#inspect");
  const url = new URL(location.href);
  let stack = url.searchParams.get("stack");
  if (!Object.hasOwn(names,stack)) stack="agents";
  let open = false;
  let position = 1;
  let evidence;

  function publishURL() {
    if (!location.protocol.startsWith("http")) return;
    url.search = stack === "agents" ? "" : new URLSearchParams({stack});
    url.hash = location.hash;
    history.replaceState(null,"",url);
    const link = $("#language");
    const target = new URL(link.href);
    target.search = url.search;
    link.href = target.href;
  }
  function stamp(message) {
    return message === "approved" ? tr("Approved","通过") : tr("Revise","退回修改");
  }
  function isQueued(row, index) {
    return row.outbox.ABBA[index].includes(evidence.case.inputs.author.slug);
  }
  function redraw() {
    controls.forEach(b => b.setAttribute("aria-pressed",String(b.dataset.stack===stack)));
    const pair = evidence.rows.filter(row => row.implementation === names[stack]);
    const rows = $("#runs");
    rows.replaceChildren();
    const approved = position === 0;
    const log = pair[0].log.ABBA[position];
    const count = pair.filter(r => isQueued(r,position)).length;
    pair.forEach((row,i) => {
      const box = desks[i];
      box.classList.toggle("revealed",open);
      const label = box.querySelector(".stamp");
      label.dataset.message = row.log.ABBA[position];
      label.textContent = stamp(label.dataset.message);
      box.querySelector(".kind-of-review").textContent = open ?
        (row.decision==="current" ? tr("Current review","按本次审核") : tr("Old approval","沿用旧批准")) :
        tr("Review log","审核日志");
      const tray = box.querySelector(".tray");
      const present = isQueued(row,position);
      tray.dataset.queue = open ? (present ? (approved?"approved":"queued") : "held") : "";
      tray.textContent = open ? (present ? tr("In the queue","已进入发布队列") :
        tr("Held back","未进入发布队列")) : tr("Queue hidden","发布队列未打开");
    });
    for (let t=0;t<4;t++) {
      const line = document.createElement("tr");
      [String(t+1),stamp(pair[0].log.ABBA[t]),
        ...pair.map(r => isQueued(r,t) ? tr("Queued","入队") : tr("Held","未入队"))
      ].forEach((s,i) => {
        const cell=document.createElement(i?"td":"th");
        cell.textContent=s;
        if (!i) cell.scope="row";
        line.appendChild(cell);
      });
      rows.appendChild(line);
    }
    $("#show").textContent = !open ? tr("Open both queues","打开两个发布队列") :
      approved ? tr("Request changes","改成退回修改") : tr("Try an approval","换成审核通过");
    $("#summary").textContent = !open ?
      tr("Both logs say “revise”. Did either workflow queue the draft?", "两份日志都写着“退回修改”。还有流程把稿子放进了发布队列吗？") :
      log === "approved" ?
        tr("Both workflows queue an approved draft. This case alone cannot tell them apart.",
           "通过时，两个流程都会将稿件放进发布队列。只看这一种情况，无法分辨两者。") :
        tr(count+" of 2 workflows still queued the draft. The second logged the new review and acted on an old approval.",
           "仍有 "+count+" 个流程将稿件放进发布队列。右边记下了退回意见，执行时却沿用了旧的批准。");
    $("#which").textContent=names[stack];
    $("#source").href="https://github.com/Icather/telosfold-lab/blob/main/examples/"+
      ({js:"editor.cjs",graph:"langgraph_review.py",agents:"agents_review.py"})[stack];
    $("#cmd").textContent="python telosfold.py check examples/review.json -- "+
      ({js:"node examples/editor.cjs",graph:"python examples/langgraph_review.py",agents:"python examples/agents_review.py"})[stack];
    publishURL();
  }

  async function init() {
    try {
      const response=await fetch($("#measurements").href);
      if (!response.ok) throw Error();
      evidence=await response.json();
      redraw();
      controls.forEach(b => {
        b.disabled=false;
        b.addEventListener("click",() => {
          stack=b.dataset.stack;
          redraw();
        });
      });
      button.disabled=false;
      button.addEventListener("click",() => {
        if (open) position=1-position;
        open=true;
        redraw();
      });
    } catch {
      $("#summary").textContent=tr("Unable to load the measurements. Open the data below or reload.",
        "实验数据加载失败，请查看下面的原始记录，或重新加载。");
    }
  }
  init();
})();
