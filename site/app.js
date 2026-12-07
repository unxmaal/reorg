const DAYS = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"];

document.getElementById("tagline").textContent =
  `It's ${DAYS[new Date().getDay()]}, so let's REORG!`;

const SVG = "http://www.w3.org/2000/svg";
const FILLS = ["#5ea398", "#e5996a", "#f3b630", "#3d8fd1", "#e8719f"];
const CELL_W = 196, CELL_H = 100, BOX_W = 124, BOX_H = 52, PAD = 16;

function el(name, attrs = {}, parent) {
  const node = document.createElementNS(SVG, name);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
  if (parent) parent.appendChild(node);
  return node;
}

function centre(n) {
  return { x: PAD + n.x * CELL_W + BOX_W / 2, y: PAD + n.y * CELL_H + BOX_H / 2 };
}

function clip(from, to) {
  const dx = to.x - from.x, dy = to.y - from.y;
  const t = Math.min(
    dx ? (BOX_W / 2 + 4) / Math.abs(dx) : Infinity,
    dy ? (BOX_H / 2 + 4) / Math.abs(dy) : Infinity,
  );
  return { x: from.x + dx * t, y: from.y + dy * t };
}

function wrap(text, max = 16) {
  const lines = [];
  let line = "";
  for (const word of text.split(" ")) {
    if (line && (line + " " + word).length > max) { lines.push(line); line = word; }
    else line = line ? line + " " + word : word;
  }
  if (line) lines.push(line);
  return lines;
}

function diagram(d) {
  const cols = Math.max(...d.nodes.map(n => n.x)) + 1;
  const rows = Math.max(...d.nodes.map(n => n.y)) + 1;
  const w = PAD * 2 + (cols - 1) * CELL_W + BOX_W;
  const h = PAD * 2 + (rows - 1) * CELL_H + BOX_H;
  const svg = el("svg", { class: "diagram", viewBox: `0 0 ${w} ${h}`, role: "img", "aria-label": d.caption });
  const id = "arrow" + Math.random().toString(36).slice(2, 8);
  const marker = el("marker", { id, viewBox: "0 0 10 10", refX: 9, refY: 5, markerWidth: 7, markerHeight: 7, orient: "auto-start-reverse" }, el("defs", {}, svg));
  el("path", { d: "M0 0 L10 5 L0 10 z", fill: "#22303d" }, marker);

  const byId = Object.fromEntries(d.nodes.map(n => [n.id, n]));
  for (const e of d.edges) {
    const a = centre(byId[e.from]), b = centre(byId[e.to]);
    const p = clip(a, b), q = clip(b, a);
    const attrs = { class: "edge", x1: p.x, y1: p.y, x2: q.x, y2: q.y, "marker-end": `url(#${id})` };
    if (e.both) attrs["marker-start"] = `url(#${id})`;
    el("line", attrs, svg);
    if (e.label) {
      el("text", { class: "edge-label", x: (p.x + q.x) / 2, y: (p.y + q.y) / 2 - 4, "text-anchor": "middle" }, svg).textContent = e.label;
    }
  }
  d.nodes.forEach((n, i) => {
    const g = el("g", { class: `node kind-${n.kind || "part"}` }, svg);
    const x = PAD + n.x * CELL_W, y = PAD + n.y * CELL_H;
    el("rect", { x, y, width: BOX_W, height: BOX_H, rx: 8, fill: FILLS[i % FILLS.length] }, g);
    const lines = wrap(n.label);
    lines.forEach((line, j) => {
      el("text", { x: x + BOX_W / 2, y: y + BOX_H / 2 + (j - (lines.length - 1) / 2) * 16 + 5, "text-anchor": "middle" }, g).textContent = line;
    });
  });
  return svg;
}

function figure(cls, title, d) {
  const f = document.createElement("figure");
  f.className = cls;
  const h = document.createElement("h4");
  h.textContent = title;
  const cap = document.createElement("figcaption");
  cap.textContent = d.caption;
  f.append(h, diagram(d), cap);
  return f;
}

function card(p) {
  const art = document.createElement("article");
  art.className = "project";
  const head = document.createElement("div");
  head.className = "project-head";
  const h3 = document.createElement("h3");
  const a = document.createElement("a");
  a.href = p.url;
  a.textContent = p.name;
  h3.append(a);
  const date = document.createElement("span");
  date.className = "date";
  date.textContent = p.date;
  const stamp = document.createElement("div");
  stamp.className = `stamp ${p.verdict}`;
  stamp.setAttribute("aria-label", `verdict: ${p.verdict}`);
  for (const ch of p.verdict.toUpperCase()) {
    const s = document.createElement("span");
    s.textContent = ch;
    stamp.append(s);
  }
  head.append(h3, date, stamp);
  const headline = document.createElement("p");
  headline.className = "headline";
  headline.textContent = p.headline;
  const pair = document.createElement("div");
  pair.className = "pair";
  pair.append(figure("before", "Shape today", p.before), figure("after", "Shape the designers chose", p.after));
  art.append(head, headline, pair);
  if (p.changes && p.changes.length) {
    const ul = document.createElement("ul");
    ul.className = "changes";
    for (const c of p.changes) {
      const li = document.createElement("li");
      li.textContent = c.text + " ";
      const cost = document.createElement("span");
      cost.className = "cost";
      cost.textContent = `(${c.cost})`;
      li.append(cost);
      ul.append(li);
    }
    art.append(ul);
  }
  return art;
}

fetch("projects.json")
  .then(r => r.json())
  .then(projects => {
    const box = document.getElementById("projects");
    box.replaceChildren(...projects.map(card));
  })
  .catch(() => {
    document.getElementById("projects").textContent = "The register is out to lunch. Try again shortly.";
  });
