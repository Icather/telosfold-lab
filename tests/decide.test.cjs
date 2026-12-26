"use strict";
const { test } = require("node:test");
const assert = require("node:assert/strict");
const resolve = require("../docs/decide/resolve.js");
const { stock, fleet, totals } = require("../docs/decide/projects.js");

const items = [
  { 货号: "01", 库存: 9, note: "local" },
  { 货号: "1", 库存: 2, extra: [1, { label: "x" }] },
  { 货号: "B", 库存: 3 }
];
const scans = [
  { 货号: "01", 件数: 0 },
  { 货号: "Z", 件数: 3 },
  { 货号: "A", 件数: 1 },
  { 货号: "Z", 件数: 4 }
];
const updated = [
  { 货号: "01", 库存: 0, note: "local" }, items[1], items[2],
  { 货号: "Z", 库存: 7 }, { 货号: "A", 库存: 1 }
];
const beta = [{ 货号: "B", 库存: 3, memo: "keep" }];
const north = { id: "F1", name: "Bay", active: true, members: ["Robin"], log: ["first"] };
const south = { id: "F2", name: "Bay", active: true, members: ["Dora"], log: ["next"] };

function freeze(value) {
  if (value && typeof value === "object") {
    Object.values(value).forEach(freeze);
    Object.freeze(value);
  }
  return value;
}
function noChange(result, status, reason) {
  assert.equal(result.status, status);
  if (reason) assert.equal(result.reason, reason);
  for (const field of ["preview", "summary", "id"]) assert.ok(!(field in result));
}

test("the resolver never substitutes another id for an explicit one", () => {
  assert.deepEqual(resolve(["north"]), {status:"ready",id:"north",reason:"unique"});
  for (const ids of [["north", "south"], ["south", "north"]]) {
    assert.deepEqual(resolve(ids), {status:"choose",options:ids});
    for (const id of ids) assert.deepEqual(resolve(ids,id), {status:"ready",id,reason:"specified"});
    noChange(resolve(ids, "elsewhere"), "stop", "missing");
  }
  for (const stale of ["south", "", null, 0, "__proto__"]) {
    noChange(resolve(["north"],stale),"stop","missing");
  }
  noChange(resolve([]), "stop", "unknown");
  noChange(resolve(["A","A"],"A"), "stop", "collision");
  for (const bad of [null,42,[""],[" "],["A",5]]) noChange(resolve(bad), "stop", "invalid");
});

test("the same totals preserve old order, metadata, zeroes and string identity", () => {
  const list = freeze(items), data = freeze(scans);
  assert.deepEqual(stock(list, data).preview, updated);
  const wrapped = freeze({ label:"keep", 商品:list, history:beta });
  const r = stock(wrapped, data);
  assert.deepEqual(r.preview, { ...wrapped, 商品: updated });
  assert.deepEqual(r.summary, [{货号:"01",库存:0},{货号:"Z",库存:7},{货号:"A",库存:1}]);
  assert.deepEqual(stock([],data).preview,r.summary);
  assert.deepEqual(stock({分店商品:[]},data).preview,{分店商品:r.summary});
  assert.deepEqual(stock(list,[]).preview,items);
  assert.deepEqual(stock(list,[{货号:"__proto__",件数:1}]).preview.at(-1),{货号:"__proto__",库存:1});
});

test("two stores require a destination even when their contents look alike", () => {
  for (const pair of [{商品:items,分店商品:beta},{分店商品:beta,商品:items}]) {
    const source = freeze({...pair, note:"unrelated"});
    noChange(stock(source, scans), "choose");
    assert.deepEqual(stock(source, scans, "main").preview, {...source, 商品: updated});
    assert.deepEqual(stock(source, scans, "branch").preview, {...source, 分店商品:[
      ...beta, {货号:"01",库存:0}, {货号:"Z",库存:7}, {货号:"A",库存:1}
    ]});
  }
  noChange(stock({商品:[],分店商品:[]},scans),"choose");
  noChange(stock(items,scans,"branch"),"stop","missing");
  noChange(stock({历史:items}, scans), "stop", "unknown");
});

test("malformed data is never a question of preference", () => {
  for (const book of [false, null, [{货号:1,库存:0}], [{货号:"X",库存:-1}],
                      [items[0],items[0]], {商品:[],分店商品:null}, {商品:{}}]) {
    noChange(stock(book,scans,"main"),"stop","invalid");
  }
  for (const bad of [[{货号:"A",件数:true}], [{货号:"A",件数:1.5}],
                     [{货号:"A",件数:Number.MAX_SAFE_INTEGER}, {货号:"A",件数:1}]]) {
    assert.equal(totals(bad),null);
    noChange(stock(items,bad),"stop","invalid");
  }
});

test("membership does not choose between two stable identities", () => {
  for (const seq of [[north,south],[south,north]]) {
    const source = freeze({ tag:1, teams:seq });
    noChange(fleet(source,"Bay","learned"),"choose");
    for (const id of ["F1","F2"]) {
      const selected = fleet(source,"Bay","learned",id);
      assert.equal(selected.id,id);
      assert.deepEqual(selected.preview, { tag:1, teams:seq.map(t=> t.id===id ? {...t,log:[...t.log,"learned"]} : t) });
    }
  }
  const moved = freeze({ teams:[{...north,members:[]},{...south, members:["Robin","Dora"]}] });
  assert.equal(fleet(moved,"Bay","learned","F1").id,"F1");
  const retired = freeze({teams:[north,{...south,active:false}]});
  assert.equal(fleet(retired,"Bay","new").id,"F1");
  noChange(fleet(retired,"Bay","new","F2"),"stop","missing");
  noChange(fleet(retired,"Sky","new","F1"),"stop","missing");
  noChange(fleet({teams:[north,{...south,id:"F1",active:false}]},"Bay","new"),"stop","collision");
  noChange(fleet({teams:[{...north, log:null}]},"Bay","new","F1"),"stop","invalid");
});
