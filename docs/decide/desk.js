(() => {
  "use strict";
  const zh = document.documentElement.lang.startsWith("zh");
  const t = (cn, en) => zh ? cn : en;
  const q = s => document.querySelector(s);
  const api = globalThis.decisionExamples;
  const label = {
    main: t("总店", "Main store"), branch: t("分店", "Branch"),
    "F-17": "F-17", "F-28": "F-28"
  };
  const fields = {
    stock: [t("独立清单","A list"), t("带店铺资料","A store record"),
      t("两家店共用一份表","Two stores"), t("分店已移除","Missing branch"), t("货号重复","Duplicate ID")],
    fleet: [t("只有一支海风队","One team"), t("同名旧队已解散","Retired team"),
      t("两支队伍同名","Two active teams"), t("指定车队已解散","Missing team"), t("身份登记冲突","Conflicting IDs")]
  };
  let task = "stock", index = 1, selected;

  function element(tag, text, cls) {
    const item = document.createElement(tag);
    if (cls) item.className = cls;
    if (text !== undefined) item.textContent = text;
    return item;
  }

  function reset(scenario = 1) {
    index = scenario;
    selected = index === 3 ? (task === "stock" ? "branch" : "F-28") : undefined;
    q("details").open = false;
    paint();
  }
  function change(which) {
    task = which;
    q("#count").value = 0;
    q("#move").checked = false;
    q("#options").replaceChildren(...fields[task].map((name, i) => {
      const b = element("button", name);
      b.dataset.case = i;
      b.addEventListener("click", () => reset(i));
      return b;
    }));
    reset();
  }
  function inventory(count) {
    const rows = [
      { 货号: "007", 库存: 8, 备注: t("试用装","Sample") },
      { 货号: "7", 库存: 3 }
    ];
    const book = index === 0 ? rows : { 店名: t("桥边文具","Paper & Ink"), 商品: rows };
    if (index === 2) book.分店商品 = [{ 货号: "007", 库存: 5 }, { 货号: "7", 库存: 1 }];
    if (index === 4) rows.push({ 货号: "007", 库存: 1 });
    const scans = [{货号:"007",件数:count},{货号:"N2",件数:2}];
    const result = api.stock(book, scans, selected);
    const sets = [];
    const get = (v, k) => Array.isArray(v) ? v : v[k];
    for (const [key, field] of [["main","商品"],["branch","分店商品"]]) {
      if (key === "branch" && !book.分店商品) continue;
      const old = get(book, field);
      const next = get(result.preview ?? book, field);
      const lines = next.map((r,i) => {
        const before = old[i]?.库存;
        return [r.货号, r.备注 || (r.货号 === "N2" ? t("新货号","New") : ""),
          before ?? "—", r.库存, before !== r.库存];
      });
      sets.push({id:key, title:label[key], lines});
    }
    return { result, sets, source:{book,scans} };
  }

  function logbook() {
    const name = t("海风","Breeze");
    const note = t("南门有台阶","Steps at south gate");
    const a = {id:"F-17", name, active:true, members:["01","02"], log:[t("北门通畅","North clear")]};
    const b = {id:index===4?"F-17":"F-28", name, active:index===2||index===4,
      members:["03","04"], log:[t("西门封闭","West closed")]};
    if (q("#move").checked) [a.members,b.members] = [b.members,a.members];
    const registry = {teams:index===0?[a]:[a,b]};
    const result = api.fleet(registry, name, note, selected);
    const sets = (result.preview ?? registry).teams.map(team => ({
      id:team.id, title:team.name+" · "+team.id, team
    }));
    return {result,sets,source:{registry,name,note}};
  }

  function showSet(set, result) {
    const active = result.id === set.id;
    const box = element("section", undefined, "sheet"+(active?" active":""));
    const title = element("div",undefined,"sheet-head");
    const tag = active ? t("预览","Preview")
      : set.team?.active === false ? t("已解散","Retired") : t("原样","Unchanged");
    title.append(element("b",set.title),element("span",tag));
    box.append(title);
    if (set.team) {
      box.append(element("div", t("成员　","Members　")+set.team.members.join(" / "),"members"));
      set.team.log.forEach((entry,i) => {
        const added = active && i === set.team.log.length-1;
        box.append(element("p", (added?"＋ ":"· ")+entry, added?"added":"entry"));
      });
    } else {
      const table = element("table");
      table.setAttribute("aria-label",set.title);
      const head = table.createTHead().insertRow();
      for (const h of [t("货号","SKU"), t("原库存","Before"), t("预览","After")]) {
        head.append(element("th",h));
      }
      const body = table.createTBody();
      for (const [code,note,old,now,changed] of set.lines) {
        const row = body.insertRow();
        const name = element("th",code);
        name.scope = "row";
        if (note) name.append(element("small",note));
        row.append(name,element("td",old),element("td",now,changed?"delta":""));
      }
      box.append(table);
    }
    return box;
  }

  function explain(stock, r) {
    const badCount = stock && !q("#count").validity.valid;
    if (r.status === "choose") return [
      t("等你指定","Your choice"), t("两个可用目标","Two possible targets"),
      stock ? t("这次盘的是哪家店？","Which store did you count?") : t("你指哪一支海风车队？","Which Breeze team did you mean?"),
      stock ? t("两家都有 007。两份库存都保留原样，你可以分别看两种结果。","Both stores carry 007. Both stay untouched until you choose.")
        : t("两支队伍同名，身份不同。换成员也不能替你决定归属。","Two different teams share the name. A change of members cannot decide for you.")];
    if (r.status === "stop") {
      const gone = r.reason === "missing";
      return [t("暂停","Stopped"),t("未改动","Unchanged"),
        badCount ? t("件数超出范围","Invalid count") : gone ? t("指定对象已经不在了","Your target is unavailable")
          : stock ? t("同一货号有两份记录","One SKU appears twice") : t("同一编号登记了两次","One ID appears twice"),
        badCount ? t("请输入 0 到 999 之间的整数。","Enter a whole number from 0 to 999.")
          : gone ? t("仍有其他对象可用。程序不会自行改到别处。","Another target is available. The program cannot switch to it on its own.")
            : t("需要先核实原始登记。挑其中一条继续，可能覆盖正确的记录。","Check the register first. Picking a row could overwrite the valid record.")];
    }
    return [t("可以继续","Ready"),r.reason === "specified"?t("你已指定","Your selection"):t("唯一可用目标","One eligible target"),
      (stock?t("更新","Update "):t("记入","Add to "))+label[r.id]+(stock?t("的库存",""):t(" 的记录","")),
      stock ? (index === 0 ? t("实际文件是一张清单，项目约定它属于总店。","The file is a list. This project assigns plain lists to the main store.")
          : index === 1 ? t("项目约定商品清单在店铺资料内。运行时可读出格式，店名和备注保留。","The project defines a list inside a store record. Its name and notes stay intact.")
            : t("只更新你选的店，另一家保持原状。","Only the selected store changes."))
        : r.reason === "specified" ? t("只按你指定的队伍编号记录，成员变动不影响归属。","Your chosen ID keeps the entry when members change.")
          : t("按项目登记，只有一支符合名称的队伍仍在役。","The register shows only one active team with this name.")];
  }

  function paint() {
    const stock = task === "stock";
    document.querySelectorAll("[data-task]").forEach(b=>b.setAttribute("aria-pressed",String(b.dataset.task===task)));
    document.querySelectorAll("[data-case]").forEach(b=>b.setAttribute("aria-pressed",String(+b.dataset.case===index)));
    q("#quantity").hidden = !stock;
    q("#moveBox").hidden = stock || index!==2;
    q("#qtyLabel").textContent = t("007 实盘件数","Count for 007");
    const dest = selected ? " · "+label[selected] : "";
    q("#request").textContent = (stock ? t("“把盘点结果填回这张表。”","“Update this stock sheet.”")
      : t("“让海风车队记住南门有台阶。”","“Have Breeze remember the steps at the south gate.”")) + dest;
    const v = q("#count").validity.valid ? q("#count").valueAsNumber : null;
    const { result,sets,source } = stock ? inventory(v) : logbook();
    const labels = explain(stock,result);
    ["#badge","#why","#answer","#basis"].forEach((k,i)=>q(k).textContent=labels[i]);
    q(".readout").dataset.status = result.status;
    const choices = q("#choices");
    choices.replaceChildren();
    if (result.status === "choose") {
      for (const id of result.options) {
        const b = element("button",label[id]);
        b.dataset.target = id;
        b.addEventListener("click", () => {
          selected=id;
          paint();
          q("#again")?.focus({preventScroll:true});
        });
        choices.append(b);
      }
    } else if (selected && index === 2 && result.status === "ready") {
      const b = element("button",t("重新选择","Change selection"));
      b.id = "again";
      b.onclick = () => {
        selected=undefined;
        paint();
        q("[data-target]")?.focus({preventScroll:true});
      };
      choices.append(b);
    }
    q("#papers").replaceChildren(...sets.map(s=>showSet(s,result)));
    q("#retained").textContent = stock
      ? t("本次还盘到新品 N2 两件。货号 7 和 007 分开核对。","The count also includes two new N2 units. Codes 7 and 007 stay distinct.")
      : t("记录归车队所有。成员名单只供识别，队伍编号决定归属。","Fleet IDs own these entries. Members are shown for context.");
    q("#raw").textContent = JSON.stringify({input:source,selected:selected??null,result},null,2);
  }

  document.querySelectorAll("[data-task]").forEach(b=>b.onclick=()=>change(b.dataset.task));
  q("#reset").onclick=()=>change(task);
  q("#count").oninput=paint;
  q("#less").onclick=()=>{q("#count").stepDown(); paint();};
  q("#more").onclick=()=>{q("#count").stepUp(); paint();};
  q("#move").onchange=paint;
  q(".lab").hidden = false;
  change("stock");
})();
