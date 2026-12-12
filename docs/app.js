(function () {
  "use strict";
  const sim = window.Telosfold;
  const $ = (sel) => document.querySelector(sel);
  const zh = document.documentElement.lang.startsWith("zh");
  const tr = (en, cn) => zh ? cn : en;
  const reduced = matchMedia("(prefers-reduced-motion: reduce)");
  const panels = Array.from(document.querySelectorAll(".panel"), panel => ({
    canvas: panel.querySelector("canvas"), label: panel.querySelector(".kind"),
    counter: panel.querySelector(".counter"),
  }));
  const hint = $("#hint"), play = $("#play"), action = $("#action"), seek = $("#seek");
  const welcome = hint.textContent, startLabel = action.textContent;
  const shareText = $("#shareText"), shareLabel = shareText.textContent;
  const query = new URLSearchParams(location.search);
  let seed = 31, frame = 0, selected = 23, turn = 110;
  let recent, trial = null, tick = 0, playing, downloadURL, pausedByPointer = false;
  let elapsed = 0, lastTime = 0, request = null, shown = false;
  const rate = 30;
  let previewBird = null;

  function loadQuery() {
    if (!query.has("s") && !query.has("run")) return;
    const keys = ["s","t","b","a"];
    const values = keys.map(k => query.get(k));
    try {
      if (query.get("v") !== "1" || values.some(v => !/^-?\d+$/.test(v))) throw Error();
      const [s,t,b,a] = values.map(Number);
      sim.validate({seed:s,frame:t,bird:b,turn:a});
      if (Math.abs(a) !== 110) throw Error();
      seed=s; frame=t; selected=b; turn=a;
      return true;
    } catch {
      hint.textContent=tr("This link is incomplete. A fresh pair is ready.","链接参数不完整，已载入新的一组。");
      query.delete("run");
    }
  }

  function storeLanguageLink() {
    const link = $("#language");
    const next = new URL(link.href);
    next.search = location.search;
    next.hash = location.hash;
    link.href = next.href;
  }

  function setPlaying(on) {
    playing=on;
    const text = playing ? tr("Pause","暂停") : tr("Play","播放");
    play.title=text;
    play.setAttribute("aria-label",text);
    play.firstElementChild.className = playing ? "pause-icon" : "resume-icon";
    if (on) {
      lastTime=0;
      schedule();
    }
  }

  function paint() {
    for (const [slot,p] of panels.entries()) {
      if (!trial && slot === 1) {
        const c = p.canvas.getContext("2d");
        c.resetTransform();
        c.drawImage(panels[0].canvas,0,0);
        continue;
      }
      const who = trial && trial.receipt.order[slot];
      const path = trial ? trial[who] : recent;
      const trace = trial && trial.traces[who][tick];
      const idx = trial ? tick : recent.length - 1;
      window.drawFlock(p.canvas,path,idx,frame+tick,previewBird ?? selected,
        new Set(trace ? trace.affected : []),previewBird !== null);
      if (trial) {
        const n=trace.affected.length;
        p.counter.textContent=tr(n+" / 47 shifted",n+" / 47 发生偏移");
      }
    }
    if (trial) {
      seek.value=String(tick);
      $("#tick").textContent=tick+" / "+sim.TICKS;
    }
  }

  function step() {
    if (trial) {
      tick = Math.min(tick+1,sim.TICKS);
      if (tick === sim.TICKS) {
        setPlaying(false);
        reveal();
      }
    } else {
      if (frame === sim.MAX_START) {
        frame=0;
        recent=[sim.initial(seed)];
      }
      recent.push(sim.advance(recent[recent.length-1],frame));
      if (recent.length > 28) recent.shift();
      frame++;
    }
  }

  function schedule() {
    if (request === null && playing && !pausedByPointer && !document.hidden) {
      request = requestAnimationFrame(animate);
    }
  }

  function animate(now) {
    request=null;
    if (!playing || pausedByPointer || document.hidden) return;
    if (lastTime) elapsed+=Math.min(100,now-lastTime);
    lastTime=now;
    let changed=false;
    while (elapsed >= 1000/rate && playing) {
      elapsed-=1000/rate;
      step();
      changed=true;
    }
    if (changed) paint();
    schedule();
  }

  function reveal() {
    if (shown) return;
    shown=true;
    panels.forEach((p,i) => {
      p.label.textContent=trial.receipt.order[i]==="live" ? tr("Live","实时") : tr("Replay","回放");
    });
    const live = trial.receipt.order[0]==="live" ? "A" : "B";
    const n=trial.receipt.live.affected.length;
    const conclusion = n ? tr(
      live+" was live. Over 120 ticks, "+n+" of 47 peers shifted. The replay had zero.",
      live+" 组实时响应。120 步内，47 只同伴中有 "+n+" 只发生偏移。回放组为 0。"
    ) : tr("Neither flock crossed the threshold. Try a different bird.",
      "两组的同伴都没有达到偏移门槛。可以换一只鸟再试。");
    hint.textContent=conclusion;
    action.textContent=tr("Watch again","再看一次");
    $("#turn .turn-icon").textContent="↻";
    $("#download").hidden=false;
    $("#card").hidden=false;
    panels.forEach(p => {p.canvas.style.cursor="crosshair";});
  }

  function trialURL() {
    const url=new URL(location.href);
    url.hash="";
    url.search=new URLSearchParams({v:1,s:seed,t:frame,b:trial ? trial.receipt.bird : selected,a:turn,run:trial?1:0});
    return url;
  }

  function begin(index) {
    selected=index;
    previewBird=null;
    pausedByPointer=false;
    tick=0;
    shown=false;
    trial=sim.run({ seed,frame,bird:selected,turn });
    if (location.protocol.startsWith("http")) history.replaceState(null,"",trialURL());
    storeLanguageLink();
    if (downloadURL) URL.revokeObjectURL(downloadURL);
    const receipt = new Blob([JSON.stringify(trial.receipt,null,2)+"\n"], {type:"application/json"});
    downloadURL=URL.createObjectURL(receipt);
    $("#download").href=downloadURL;
    $("#download").hidden=true;
    $("#card").hidden=true;
    $(".link-fallback").hidden=true;
    $(".scrub").hidden=false;
    panels.forEach(p => {p.label.textContent=""; p.canvas.style.cursor="default";});
    hint.textContent=tr(
      "Gold marks a peer that strayed at least 3 units from its untouched path.",
      "金色表示这只同伴与原路径的距离曾达到 3 个模拟单位。"
    );
    action.textContent=tr("Show result","查看结果");
    $("#turn .turn-icon").textContent="→";
    paint();
    if (reduced.matches) finish();
    else setPlaying(true);
  }

  function finish() {
    tick=sim.TICKS;
    setPlaying(false);
    reveal();
    paint();
  }

  function reset() {
    seed = crypto.getRandomValues(new Uint32Array(1))[0];
    frame=0; tick=0; selected=seed%sim.MEMBERS;
    trial=null; shown=false; pausedByPointer=false; previewBird=null; elapsed=0;
    recent=[sim.initial(seed)];
    panels.forEach(p => {
      p.label.textContent=""; p.counter.textContent=""; p.canvas.style.cursor="";
    });
    $(".scrub").hidden=true;
    $("#card").hidden=true;
    $("#download").hidden=true;
    $(".link-fallback").hidden=true;
    hint.textContent=welcome;
    action.textContent=startLabel;
    $("#turn .turn-icon").textContent="↱";
    if (location.protocol.startsWith("http")) history.replaceState(null,"",location.pathname);
    storeLanguageLink();
    paint();
    setPlaying(!reduced.matches);
  }

  function choose(canvas, e) {
    const box=canvas.getBoundingClientRect();
    const x=(e.clientX-box.left)*sim.WIDTH/box.width;
    const y=(e.clientY-box.top)*sim.HEIGHT/box.height;
    let nearest=0, distance=Infinity;
    const arm = panels[0].canvas===canvas ? 0 : 1;
    const points = trial ? trial[trial.receipt.order[arm]][tick] : recent[recent.length-1];
    points.forEach((p,i) => {
      const diff=(p.x-x)**2+(p.y-y)**2;
      if (diff<distance) {distance=diff; nearest=i;}
    });
    return nearest;
  }

  function togglePlayback() {
    if (tick===sim.TICKS) tick=0;
    setPlaying(!playing);
    paint();
  }

  panels.forEach(({canvas}) => {
    canvas.width=sim.WIDTH*2;
    canvas.height=sim.HEIGHT*2;
    canvas.addEventListener("pointermove",e => {
      if ((trial && !shown) || e.pointerType!=="mouse") return;
      const bird=choose(canvas,e);
      if (bird!==previewBird) {previewBird=bird; paint();}
    });
    canvas.addEventListener("pointerdown",() => {if (!trial) pausedByPointer=true;});
    function clearHover() {
      pausedByPointer=false;
      if (previewBird!==null) {previewBird=null;paint();}
      lastTime=0;
      schedule();
    }
    canvas.addEventListener("pointerleave",clearHover);
    canvas.addEventListener("pointercancel",clearHover);
    canvas.addEventListener("pointerup",() => {pausedByPointer=false; schedule();});
    canvas.addEventListener("click",e => {
      if (!trial || shown) begin(choose(canvas,e));
    });
    canvas.addEventListener("keydown",e => {
      if (trial && !shown) return;
      if (e.key==="Enter" || e.key===" ") {
        e.preventDefault();begin(previewBird ?? selected);
      } else if (["ArrowLeft","ArrowRight","ArrowUp","ArrowDown"].includes(e.key)) {
        e.preventDefault();
        const delta = e.key==="ArrowLeft" || e.key==="ArrowUp" ? -1 : 1;
        previewBird=((previewBird ?? selected)+delta+sim.MEMBERS)%sim.MEMBERS;
        hint.textContent=tr("Bird ID "+previewBird+" selected. Press Enter to turn it.",
          "已选编号 "+previewBird+" 的鸟。按回车让它转向。");
        paint();
      }
    });
  });

  $("#turn").addEventListener("click",() => {
    if (!trial) begin(previewBird ?? selected);
    else if (!shown) finish();
    else {tick=0; paint(); setPlaying(true);}
  });
  $("#reset").addEventListener("click",reset);
  play.addEventListener("click",togglePlayback);
  seek.addEventListener("input",() => {
    tick=Number(seek.value);setPlaying(false);
    if (tick===sim.TICKS) reveal();
    paint();
  });
  document.addEventListener("visibilitychange",() => {lastTime=0;schedule();});
  document.addEventListener("keydown",e => {
    if (e.code==="Space" && e.target===document.body) {e.preventDefault();togglePlayback();}
  });
  window.addEventListener("hashchange",storeLanguageLink);

  function feedback(where, message, original) {
    clearTimeout(where.timer);
    where.textContent=message;
    where.timer=setTimeout(() => {where.textContent=original;},2300);
  }
  async function copy(text, label, original) {
    try {
      await navigator.clipboard.writeText(text);
      feedback(label,tr("Copied","已复制"),original);
      return true;
    } catch {return false;}
  }
  $("#share").addEventListener("click",async () => {
    const url=trialURL();
    if (!await copy(url.href,shareText,shareLabel)) {
      const holder=$(".link-fallback");
      holder.hidden=false;
      const input=holder.querySelector("input");
      input.value=url.href;input.select();
    }
  });
  $("#copyCommand").addEventListener("click",async e => {
    const command=$(".code code");
    if (!await copy(command.textContent,e.currentTarget,tr("Copy","复制"))) {
      const range=document.createRange();
      range.selectNodeContents(command);
      const sel=window.getSelection();
      sel.removeAllRanges();sel.addRange(range);
    }
  });
  $("#copyProtocol").addEventListener("click",async () => {
    const label=$("#copyNote");
    const prompt=tr("Load the Swarm Protocol for this project and work toward a verifiable outcome.",
      "为本项目加载《集群协议》，按原文推进到可验证的结论。");
    try {
      const file=await fetch($("a.outlined[download]").href);
      if (!file.ok) throw Error();
      const text=prompt+"\n\n"+await file.text();
      if (!await copy(text,label,"")) {
        const area=$("#manual");
        area.hidden=false;area.value=text;area.select();
        label.textContent=tr("Copy the selected text.","请复制选中的内容。");
      }
    } catch {
      label.textContent=tr("Download the file and attach it with this instruction. ","请下载协议并附上这句话。")+prompt;
    }
  });

  $("#card").addEventListener("click", async e => {
    const button=e.currentTarget;
    const current=trial;
    const original=button.textContent;
    button.disabled=true;
    try {
      const link=document.createElement("a");
      link.href=URL.createObjectURL(await resultCard(current,zh));
      link.download="telosfold-"+current.receipt.seed+"-"+current.receipt.frame+"-"+current.receipt.bird+".png";
      document.body.appendChild(link);
      link.click();
      link.remove();
      setTimeout(() => URL.revokeObjectURL(link.href),30000);
    } catch {
      feedback(button,tr("Image unavailable. Try JSON.","无法保存图片，请尝试 JSON。"),original);
    } finally {button.disabled=false;}
  });

  let worker=null, dataURL;
  const batch=$("#batch-run"), progress=$("#batch-progress"), status=$("#batch-status");
  const data=$("#batch-data"), batchLabel=batch.textContent;
  function stopBatch(message) {
    if (worker) worker.terminate();
    worker=null;
    progress.hidden=true;
    batch.textContent=batchLabel;
    status.textContent=message;
  }
  function batchError() {
    stopBatch(tr("Could not run here. In the repository, try node evidence/sweep.cjs --check",
      "这里暂时无法计算。可在仓库运行 node evidence/sweep.cjs --check"));
  }
  batch.addEventListener("click",() => {
    if (worker) {
      stopBatch(tr("Stopped. No partial results saved.","已停止，未保存未完成的结果。"));
      return;
    }
    if (dataURL) URL.revokeObjectURL(dataURL);
    data.hidden=true;
    batch.textContent=tr("Stop","停止");
    progress.value=0;
    status.hidden=progress.hidden=false;
    status.textContent=tr("Running locally…","正在本机计算…");
    try {
      worker=new Worker(batch.dataset.script);
      worker.onerror=batchError;
      worker.onmessage=({data:{done,total,results}}) => {
        if (!results) {
          progress.max=total;
          progress.value=done;
          status.textContent=done+" / "+total;
          return;
        }
        const s=results.summary;
        dataURL=URL.createObjectURL(new Blob([JSON.stringify(results,null,2)+"\n"],{type:"application/json"}));
        data.href=dataURL;
        data.hidden=false;
        stopBatch(tr(
          "Live response in "+s.liveWithResponse+" of "+s.trials+" turns (median "+s.median+" peers). Replay responses: "+s.replayWithResponse+". Zero-turn checks passed: "+s.zeroTurnControls+".",
          s.trials+" 次转向中，实时组有 "+s.liveWithResponse+" 次出现同伴偏移，中位数为 "+s.median+" 只。回放组响应 "+s.replayWithResponse+" 次。"+s.zeroTurnControls+" 次零转向对照均通过。"
        ));
      };
    } catch {batchError();}
  });

  const shared=loadQuery();
  storeLanguageLink();
  recent=[sim.frameAt(seed,frame)];
  if (query.get("run")==="1") begin(selected);
  else {paint();setPlaying(!reduced.matches && !shared);}
})();
