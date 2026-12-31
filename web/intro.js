// The logo intro. A barcode is scanned, its two halves cross to make an X,
// the name rises, and the camera flies through the logo into the app.
{
  const LENGTH = 4.3;   // seconds
  const WHITE = [255, 255, 255], MINT = [127, 240, 207];
  const FLAGS = [[242, 154, 31], [213, 52, 43], [15, 143, 128], [44, 98, 201]];   // the four country colours
  // Bar widths and the gaps after them. Both halves of the barcode use this list.
  const BARS = [[8, 3], [3, 3], [5, 4], [3, 2], [9, 3], [3, 4], [6, 2], [3, 3], [8, 0]];
  const TOTAL = BARS.reduce((sum, [bar, gap]) => sum + bar + gap, 0);

  const intro = document.getElementById("intro");
  const canvas = document.getElementById("intro-canvas");
  const nameBox = document.getElementById("intro-name");
  const pen = canvas.getContext("2d");
  let frame = 0, reveal = null, finish = null;   // reveal: show the page behind the logo

  for (const letter of "CrossLabel") {
    const span = document.createElement("span");
    span.textContent = letter;
    nameBox.append(span);
  }
  const letters = [...nameBox.children];

  const limit = (x) => Math.max(0, Math.min(1, x));
  const part = (t, from, to) => limit((t - from) / (to - from));   // 0 before "from", 1 after "to"
  const smooth = (x) => x * x * x * (x * (x * 6 - 15) + 10);
  const out = (x) => 1 - (1 - x) ** 4;
  const mix = (a, b, x) => a + (b - a) * x;
  const mixColour = (a, b, x) => `rgb(${a.map((v, i) => Math.round(mix(v, b[i], x))).join(" ")})`;

  function draw(t) {
    const W = innerWidth, H = innerHeight, scale = Math.min(devicePixelRatio || 1, 2);
    if (canvas.width !== Math.round(W * scale) || canvas.height !== Math.round(H * scale)) {
      canvas.width = Math.round(W * scale);
      canvas.height = Math.round(H * scale);
    }
    const unit = Math.min(H * .30, W * .42) / 100;      // the logo is about 100 units tall each way
    const cross = smooth(part(t, 1.05, 1.95));          // barcode (0) to X (1)
    const fly = part(t, 3.15, LENGTH) ** 3;             // the flight through the logo
    const zoom = 1 + fly * 30;

    pen.setTransform(scale, 0, 0, scale, 0, 0);
    pen.clearRect(0, 0, W, H);
    pen.translate(W / 2, H * .5 - unit * 28 * cross * (1 - fly));
    pen.scale(unit * zoom, unit * zoom);
    pen.translate(-3 * fly, 0);

    const scan = part(t, .35, 1.0);                     // the scanner line, top to bottom
    for (const side of [-1, 1]) {
      pen.save();
      pen.translate(side * (TOTAL / 2 + 1.5) * (1 - cross), 0);
      pen.rotate(side * cross * 38 * Math.PI / 180);
      const width = mix(1, .62, cross);                 // each ribbon gets a little narrower as it turns
      let x = -TOTAL / 2;
      BARS.forEach(([bar, gap], i) => {
        const order = side < 0 ? i : i + BARS.length;
        const grow = out(part(t, order * .018, order * .018 + .45));
        const half = mix(44, 72, cross) * grow;
        const colour = side < 0 ? WHITE : MINT;
        const base = side < 0 ? 1 : cross;
        const flag = part(t, 3.15, 3.7);
        pen.fillStyle = flag && i % 2 ? mixColour(colour, FLAGS[(i + (side > 0 ? 2 : 0)) >> 1 & 3], flag)
          : mixColour(WHITE, colour, base);
        pen.globalAlpha = mix(.45, 1, scan);
        pen.fillRect(x * width, -half, bar * width, half * 2);
        x += bar + gap;
      });
      pen.restore();
    }
    if (scan > 0 && scan < 1) {
      pen.globalAlpha = Math.sin(scan * Math.PI);
      pen.fillStyle = "#ff4a3d";
      pen.shadowColor = "#ff4a3d";
      pen.shadowBlur = 24 * scale;
      pen.fillRect(-TOTAL * 1.2, scan * 100 - 50, TOTAL * 2.4, .9);
      pen.shadowBlur = 0;
    }
    pen.globalAlpha = 1;

    letters.forEach((span, i) => {
      const up = out(part(t, 1.75 + i * .035, 2.45 + i * .035));
      span.style.transform = `translateY(${(1 - up) * 110}%)`;
    });
    nameBox.style.opacity = 1 - part(t, 3.15, 3.4);
    intro.style.opacity = 1 - part(t, 3.95, LENGTH);
  }

  function showPage() {
    if (reveal) reveal();
    reveal = null;
  }

  function stop() {
    cancelAnimationFrame(frame);
    showPage();   // also when the intro is skipped early
    intro.hidden = true;
    removeEventListener("keydown", onKey);
    const done = finish;
    finish = null;
    if (done) done();
  }
  const onKey = (event) => { if (["Escape", "Enter", " "].includes(event.key)) { event.preventDefault(); stop(); } };
  document.getElementById("intro-skip").addEventListener("click", stop);

  // app.js calls this. "beforeFlight" runs while the logo still covers the page.
  window.playIntro = (beforeFlight, afterwards) => {
    cancelAnimationFrame(frame);
    reveal = beforeFlight;
    finish = afterwards || null;
    intro.hidden = false;
    addEventListener("keydown", onKey);
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) {   // a still logo, no movement
      draw(2.9);
      showPage();
      setTimeout(() => intro.hidden || stop(), 1200);
      return;
    }
    let start = 0;
    const step = (now) => {
      start = start || now;
      const t = (now - start) / 1000;
      if (t > 2.5) showPage();
      if (t >= LENGTH) return stop();
      draw(t);
      frame = requestAnimationFrame(step);
    };
    frame = requestAnimationFrame(step);
  };
  window.drawIntroAt = draw;   // handy for checking one moment of the film
}
