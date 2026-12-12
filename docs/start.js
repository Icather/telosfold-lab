(() => {
  "use strict";
  const root = new URL("./", document.currentScript.src);
  const $ = selector => document.querySelector(selector);
  const all = selector => Array.from(document.querySelectorAll(selector));
  const zh = document.documentElement.lang.startsWith("zh");
  const t = (cn, en) => zh ? cn : en;
  const idea = $("#idea");
  const feedback = $("#feedback");
  const initial = feedback.textContent;
  const examples = {
    shelf: idea.value,
    files: t("给清单工具加上增量更新，只重算改过的文件。", "Add incremental updates to my file inventory."),
    team: t("给这个批量实验装上集群。", "Give this batch experiment swarm capabilities."),
    custom: t("按后缀筛选文件，能一次选多种后缀。", "Let me filter by several file extensions at once.")
  };
  const titles = {telosfold:"Telosfold", swarm:"Swarm", preview:"Preview", resume:"Resume",
    undo:"Undo", offline:"Offline", incremental:"Incremental", local:"Project-specific"};
  const tag = row => row.id + " " + (zh ? row.title : titles[row.key]);
  const el = (name, content, className) => {
    const item = document.createElement(name);
    if (content != null) item.textContent = content;
    if (className) item.className = className;
    return item;
  };
  function json(name) {
    return fetch(new URL("data/" + name + ".json?v=020", root)).then(response => {
      if (!response.ok) throw new Error("Cannot load " + name);
      return response.json();
    });
  }

  function matches(row, text) {
    return row.aliases.some(word => {
      const pattern = /^[\x00-\x7F]+$/.test(word) ? "\\b" + word.replace(/[.*+?^${}()|[\]\\]/g,"\\$&") + "\\b" : word;
      for (const found of text.matchAll(new RegExp(pattern, "gi"))) {
        if (!/(?:不要|不需要|无需|去掉|取消|禁用|without|no)\s*$/i.test(text.slice(0, found.index))) return true;
      }
      return false;
    });
  }

  async function copy(text, button) {
    try {
      await navigator.clipboard.writeText(text);
      if (button) {
        const label = button.textContent;
        button.textContent = t("已复制", "Copied");
        window.setTimeout(() => { button.textContent = label; }, 1800);
      } else {
        feedback.textContent = t("已复制完整原文和需求。粘贴到项目会话就可以开始。",
          "Copied the complete brief. Paste it into your project session.");
      }
    } catch {
      if (button) {
        const selection = window.getSelection();
        selection.selectAllChildren(button.previousElementSibling);
        button.textContent = t("手动复制", "Select & copy");
      } else {
        $("#manual").hidden = false;
        $("#manual").value = text;
        $("#manual").select();
        feedback.textContent = t("浏览器不允许自动复制，已选中下方内容。", "Clipboard blocked. Copy the selected text below.");
      }
    }
  }
  all("[data-command]").forEach(button => {
    button.onclick = () => copy(button.previousElementSibling.textContent, button);
  });

  function composer({protocols, license}) {
    const options = protocols.filter(item => !["telosfold", "local"].includes(item.key));
    const get = key => protocols.find(item => item.key === key);
    let chosen = [];
    const manual = $("#pick");
    const checks = options.map(item => {
      const label = el("label");
      const field = el("input");
      field.type = "checkbox";
      field.value = item.key;
      label.append(field, " " + tag(item));
      manual.append(label);
      return field;
    });
    function refresh() {
      if (manual.hidden) checks.forEach((field, i) => { field.checked = matches(options[i], idea.value); });
      const selected = checks.filter(field => field.checked).map(field => get(field.value));
      chosen = [get("telosfold"), ...(selected.length ? selected : [get("local")])];
      $("#selection").replaceChildren(...chosen.map(item => el("span", tag(item), "chip")));
      $("#save-brief").disabled = $("#copy-brief").disabled = !idea.value.trim();
      all("[data-example]").forEach(btn => {
        btn.setAttribute("aria-pressed", String(examples[btn.dataset.example] === idea.value));
      });
      $("#manual").hidden = true;
      feedback.textContent = !idea.value.trim() ? t("写下想要的功能，或选择一个示例。", "Enter an idea or pick a sample.") : initial;
    }
    function brief() {
      const request = idea.value.trim().split(/\r?\n/).map(line => "> " + line).join("\n");
      const intro = t(
        "请在当前项目里实现这句话。先了解原有入口和使用方式，再应用下面的约定。按项目已有权限推进，实际运行检查，失败就修正。请告诉我怎么用、哪些结果已经验证、还有哪些局限。保持协议原文不变，具体选择只留在本项目。",
        "Implement this request in the current project. Inspect its existing entry points, then apply the included definitions. Work within project permissions, run checks, fix failures and report usage, observed results and limits in English. The Chinese originals below define success. Keep implementation decisions local."
      );
      return ["# " + t("同契 · 本次委托", "Telosfold · Project request") + "\n\n" + request + "\n\n" + intro + "\n",
        ...chosen.map(item => item.source), license].join("\n---\n\n");
    }
    function togglePicker(enabled) {
      manual.hidden = !enabled;
      $("#edit").setAttribute("aria-expanded", String(enabled));
      $("#edit").textContent = enabled ? t("恢复自动匹配", "Auto-match") : t("手动选择", "Choose manually");
      refresh();
    }
    $("#edit").disabled = false;
    $("#edit").onclick = () => togglePicker(manual.hidden);
    manual.onchange = idea.oninput = refresh;
    all("[data-example]").forEach(btn => {
      btn.onclick = () => {
        idea.value = examples[btn.dataset.example];
        togglePicker(false);
      };
    });
    $("#copy-brief").onclick = () => copy(brief());
    $("#save-brief").onclick = () => {
      const url = URL.createObjectURL(new Blob([brief()], {type:"text/markdown;charset=utf-8"}));
      const a = el("a");
      a.href = url;
      a.download = t("同契项目约定.md", "telosfold-brief.md");
      document.body.append(a);
      a.click();
      a.remove();
      setTimeout(() => URL.revokeObjectURL(url), 5000);
      feedback.textContent = t("把下载的文件交给项目里的编程 AI。", "Attach the downloaded file to your project session.");
    };
    refresh();
  }
  json("protocols").then(composer).catch(() => {
    $("#selection").textContent = t("协议加载失败。请刷新或下载完整文件。", "Could not load protocols. Refresh or use the full file below.");
  });

  function results({shelf, inventory}) {
    function change(scope) {
      all("[data-scope]").forEach(b => b.setAttribute("aria-pressed", String(b.dataset.scope === scope)));
      $("#observations").replaceChildren(...shelf.map(result => {
        const data = result[scope];
        const ok = scope === "prepared" ? data.exit === 0 : data.exit !== 0;
        const line = el("div", null, ok ? "valid" : "mistake");
        const text = data.lesson ? t("返回甲班第 3 篇", "Returned A’s lesson") : t("拒绝读取", "Refused read");
        line.append(el("span", "v" + result.version), el("strong", text), el("span", ok ? t("正确", "Correct") : t("误判", "Error")));
        return line;
      }));
    }
    all("[data-scope]").forEach(b => { b.onclick = () => change(b.dataset.scope); });
    change("different");
    const labels = zh ? ["首次", "原样重跑", "只改一份"] : ["First run", "Unchanged", "One edit"];
    inventory.slice(0,3).forEach((row, i) => {
      const item = el("div");
      item.append(el("strong", String(row.opens)), el("span", labels[i]));
      $(".numbers").append(item);
    });
  }
  json("adaptations").then(results).catch(() => {
    $("#observations").textContent = t("请下载复验包查看记录。", "Download the replay kit for the original records.");
  });

  const movie = $("#watch");
  const video = movie.querySelector("video");
  if (typeof movie.showModal === "function") {
    function show(play) {
      if (!movie.open) movie.showModal();
      if (play) video.play().catch(() => {});
    }
    $("#watch-link").onclick = event => {
      if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      show(true);
    };
    $("#close-clip").onclick = () => movie.close();
    $("#watch-proof").onclick = () => movie.close();
    movie.onclose = () => {
      video.pause();
      if (location.hash === "#watch") history.replaceState(null, "", location.pathname);
    };
    $("#share-film").onclick = async event => {
      const button = event.currentTarget;
      const link = new URL("#watch", document.querySelector('link[rel="canonical"]').href).href;
      const label = button.textContent;
      try {
        await navigator.clipboard.writeText(link);
        button.textContent = t("已复制", "Copied");
        setTimeout(() => { button.textContent = label; }, 1600);
      } catch {
        button.textContent = link;
      }
    };
    if (location.hash === "#watch") show(false);
    window.addEventListener("hashchange", () => {
      if (location.hash === "#watch") show(false);
      else if (movie.open) movie.close();
    });
  }
})();
