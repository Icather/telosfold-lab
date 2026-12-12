/* Canvas artwork for the real positions computed by engine.js. */
(function (root) {
  "use strict";
  const { WIDTH, HEIGHT } = root.Telosfold;
  const pi = Math.PI;

  // This cached texture is identical in both panels and independent of the trial.
  function water() {
    const canvas = document.createElement("canvas");
    canvas.width = WIDTH * 2;
    canvas.height = HEIGHT * 2;
    const c = canvas.getContext("2d");
    c.scale(2, 2);
    const base = c.createLinearGradient(0, HEIGHT, WIDTH, 0);
    base.addColorStop(0, "#0c393a");
    base.addColorStop(0.52, "#175452");
    base.addColorStop(1, "#092d32");
    c.fillStyle = base;
    c.fillRect(0, 0, WIDTH, HEIGHT);

    // Bands of current with sparse, hand-spaced contour lines.
    function current(x0, y0, angle, size, hue) {
      c.save();
      c.translate(x0, y0);
      c.rotate(angle);
      c.scale(size, size);
      for (let i = 0; i < 48; i++) {
        const y = 2.3 * i + i * i * 0.075;
        c.beginPath();
        c.moveTo(-480, y * 1.1 + 70);
        c.bezierCurveTo(-420, y - 95, -165, y * 1.45 + 40, -32, y);
        c.bezierCurveTo(125, y * 0.65 - 42, 126, y - 151, 302, y * 0.95 - 139);
        c.bezierCurveTo(383, y - 133, 468, y + 15, 660, y - 39);
        c.globalAlpha = 0.06 + 0.045 * Math.sin(0.39 * i);
        c.strokeStyle = hue;
        c.lineWidth = i % 6 === 0 ? 1.25 : 0.65;
        c.stroke();
      }
      c.restore();
    }
    current(77, 295, 0.22, 1.4, "#86cfba");
    current(405, -129, -0.12, 1.7, "#a1d2be");
    current(552, 394, -0.25, 0.95, "#ace9d3");

    let state = 43301;
    function rand() {
      state = (Math.imul(state, 1103515245) + 12345) >>> 0;
      return state / 4294967296;
    }
    const pixels = c.getImageData(0, 0, canvas.width, canvas.height);
    for (let i = 0; i < pixels.data.length; i += 4) {
      const noise = 8 * (rand() - 0.5);
      for (let k = 0; k < 3; k++) pixels.data[i + k] += noise;
    }
    c.putImageData(pixels, 0, 0);
    for (let i = 0; i < 450; i++) {
      c.globalAlpha = 0.035 + Math.pow(rand(), 4) * 0.38;
      c.fillStyle = "#f4f5ca";
      c.beginPath();
      c.arc(rand() * WIDTH, rand() * HEIGHT, 0.28 + rand() * 0.74, 0, pi * 2);
      c.fill();
    }
    return canvas;
  }

  function polygon(c, color, points) {
    c.fillStyle = color;
    c.beginPath();
    c.moveTo(points[0], points[1]);
    for (let i = 2; i < points.length; i += 2) c.lineTo(points[i], points[i + 1]);
    c.closePath();
    c.fill();
  }

  const palettes = {
    original: ["#f9f9e9", "#bbd9cb", "#ffffff", "#84b3aa"],
    selected: ["#ff8a48", "#e84517", "#ffd3a8", "#fc5827"],
    affected: ["#ffdf7b", "#eda536", "#fff2b6", "#d79536"],
  };

  function bird(c, b, id, tick, key, size) {
    const ink = palettes[key];
    const span = 8.6 + Math.sin(0.17 * tick + id * 5.6) * 1.25;
    c.save();
    c.translate(b.x, b.y);
    c.rotate(b.a);
    c.scale(size, size);
    polygon(c, ink[3], [-2,-1, -8,-3, -5,0, -8,3, -2,1]);
    polygon(c, ink[0], [4,0, -3,-1, -6,-span, -0.5,-5]);
    polygon(c, ink[1], [2,0, -4,1.5, -6,span, 0,4]);
    polygon(c, ink[2], [8,0, 0,-1.8, -5.5,0, 0,1.6]);
    polygon(c, ink[0], [8,0, -5.5,0, 0,1.6]);
    c.restore();
  }

  function ring(c, b, tick, focus) {
    c.save();
    c.translate(b.x,b.y);
    c.strokeStyle = focus ? "#fffbe6" : "#ffad71";
    c.lineWidth = 1.6;
    c.globalAlpha = 0.88;
    c.beginPath();
    c.arc(0,0,17,0,pi*2);
    c.stroke();
    c.beginPath();
    c.globalAlpha = 0.25 + 0.07 * Math.cos(tick / 7);
    c.arc(0,0,22 + Math.sin(tick / 8) * 2,0,pi*2);
    c.stroke();
    c.restore();
  }

  function wake(c, history, frame, id, marked, affected) {
    const length = marked || affected ? 26 : 15;
    const start = Math.max(0, frame - length);
    if (start === frame) return;
    const last = history[frame][id];
    const first = history[start][id];
    const fade = c.createLinearGradient(first.x, first.y, last.x, last.y);
    const color = marked ? "255,125,65" : affected ? "255,220,114" : "187,229,216";
    fade.addColorStop(0, "rgba(" + color + ",0)");
    fade.addColorStop(1, "rgba(" + color + "," + (marked ? ".92" : affected ? ".65" : ".35") + ")");
    c.lineWidth = marked ? 2.2 : affected ? 1.5 : 1;
    c.strokeStyle = fade;
    c.beginPath();
    c.moveTo(first.x,first.y);
    for (let i = start+1; i <= frame; i += 2) c.lineTo(history[i][id].x,history[i][id].y);
    c.lineTo(last.x,last.y);
    c.stroke();
  }

  let texture;
  function paint(canvas, history, frame, tick, selected, affected, hover) {
    if (!texture) texture = water();
    const c = canvas.getContext("2d", { alpha: false });
    c.setTransform(canvas.width / WIDTH, 0, 0, canvas.height / HEIGHT, 0, 0);
    c.drawImage(texture,0,0,WIDTH,HEIGHT);
    const birds = history[frame];
    for (let i = 0; i < birds.length; i++) wake(c,history,frame,i,i===selected,affected.has(i));
    birds.forEach((b,i) => {
      if (i === selected) return;
      bird(c,b,i,tick,affected.has(i) ? "affected" : "original",0.94 + (i % 4) * 0.04);
    });
    const focus = birds[selected];
    ring(c,focus,tick,hover);
    bird(c,focus,selected,tick,"selected",1.3);
  }

  root.drawFlock = paint;
})(globalThis);
