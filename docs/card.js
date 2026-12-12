/* Render the actual final states, even if the viewer has scrubbed back in time. */
async function resultCard(trial, zh) {
  const { receipt, traces } = trial;
  const final = receipt.ticks;
  const page = document.createElement("canvas");
  page.width = 1200;
  page.height = 820;
  const c = page.getContext("2d");
  const qr = new Image();
  qr.src = zh ? "../media/lab-zh.png" : "media/lab.png";
  await Promise.all([document.fonts.ready, qr.decode()]);
  const sans = '"DM Sans", "Microsoft YaHei", sans-serif';
  const title = zh ? 'bold 62px "Songti SC","SimSun",serif' : '80px "Instrument Serif", Georgia, serif';
  const color = "#103a31";
  const n = receipt.live.affected.length;
  c.fillStyle = "#f6f5ee";
  c.fillRect(0, 0, page.width, page.height);
  c.drawImage(document.querySelector(".brand img"), 37, 28, 48, 48);
  c.fillStyle = color;
  c.font = "650 27px " + sans;
  c.fillText(zh ? "Telosfold 同契" : "Telosfold Lab", 94, 62);
  c.font = "500 21px " + sans;
  c.textAlign = "right";
  c.fillText(zh ? "成员干预实验" : "Flock experiment", 1158, 61);
  c.textAlign = "left";
  c.font = title;
  c.fillText(zh ? "一只鸟转弯，" + n + " 只同伴偏离了原路径。" :
    "One bird turned. " + n + (n === 1 ? " peer reacted." : " peers reacted."), 40, 179, 1100);
  c.font = "400 25px " + sans;
  c.fillText(zh ? "两组从同一起点出发。一组实时反应，另一组的同伴沿预录轨迹飞行。" :
    "Same start, same turn. In one flock the neighbors follow recorded paths.", 44, 230, 1110);
  receipt.order.forEach((arm,index) => {
    const temp = document.createElement("canvas");
    temp.width = 1240; temp.height = 728;
    const affected = traces[arm][final].affected;
    window.drawFlock(temp, trial[arm],final,receipt.frame+final,receipt.bird,new Set(affected),false);
    const x = 42 + index * 567;
    c.save();
    c.beginPath(); c.roundRect(x,270,549,322,18); c.clip();
    c.drawImage(temp,x,270,549,322);
    c.restore();
    c.font = "650 25px " + sans;
    const name = arm === "live" ? (zh?"实时":"Live") : (zh?"回放":"Replay");
    c.fillText((index === 0 ? "A" : "B") + "   " + name,x + 2,635);
    c.textAlign = "right";
    c.fillText(affected.length + " / " + receipt.peers,x + 544,635);
    c.textAlign = "left";
  });
  c.fillStyle="#c6d3c9";
  c.fillRect(42,667,1116,1);
  c.fillStyle=color;
  c.font="600 24px " + sans;
  c.fillText(zh ? "扫码试试你选的那只鸟" : "Try your own turn",44,718);
  c.font="400 20px " + sans;
  c.fillText("icather.github.io/telosfold-lab/" + (zh?"zh/":""),44,758);
  c.font="500 17px " + sans;
  c.fillText("Seed " + receipt.seed + "   /   t " + receipt.frame + "   /   ID " + receipt.bird +
    "   /   " + receipt.turn + "°",534,757,455);
  c.drawImage(qr,1026,680,132,132);
  return new Promise((resolve,reject) => {
    page.toBlob(blob => blob ? resolve(blob) : reject(Error("PNG unavailable")), "image/png");
  });
}
