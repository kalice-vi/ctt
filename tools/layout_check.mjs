import geometry from '../tree-geometry.js';
import m from '../tree-model.js';

const l = geometry.layout(m);
console.log('layout nodes', l.nodes.length, 'edges', l.edges.length);

const boxes = l.nodes.filter(n => n.w && n.h);
const overlaps = [];
for (let i = 0; i < boxes.length; i++) {
  for (let j = i + 1; j < boxes.length; j++) {
    const a = boxes[i], b = boxes[j];
    const ox = Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x);
    const oy = Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y);
    if (ox > -8 && oy > -8) overlaps.push(`${a.id} ~ ${b.id}  dx=${ox.toFixed(0)} dy=${oy.toFixed(0)}`);
  }
}
console.log('overlapping card pairs (8px clearance):', overlaps.length);
console.log(overlaps.slice(0, 20).join('\n'));

const by = new Map(l.nodes.map(n => [n.id, n]));
for (const id of ['wcontract', 'delivery', 'review', 'pages', 'check', 'join', 'lite-close', 'close-decision', 'done']) {
  const n = by.get(id);
  console.log(id.padEnd(15), n ? `x=${n.x} y=${n.y} w=${n.w} h=${n.h}` : 'MISSING');
}

// how far do routed segments pass through unrelated cards?
let crossings = 0;
const details = [];
for (const e of l.edges) {
  const from = by.get(e.from), to = by.get(e.to);
  if (!from || !to) continue;
  const route = geometry.route(from, to, l.nodes);
  for (const n of boxes) {
    if (n.id === e.from || n.id === e.to) continue;
    for (let k = 1; k < route.length; k++) {
      const p = route[k - 1], q = route[k];
      if (!p || !q) continue;
      const x1 = Math.min(p.x, q.x), x2 = Math.max(p.x, q.x);
      const y1 = Math.min(p.y, q.y), y2 = Math.max(p.y, q.y);
      if (x2 > n.x && x1 < n.x + n.w && y2 > n.y && y1 < n.y + n.h) {
        crossings++;
        details.push(`${e.from}>${e.to} crosses ${n.id}`);
        break;
      }
    }
  }
}
console.log('segments crossing an unrelated card:', crossings);
console.log([...new Set(details)].slice(0, 15).join('\n'));
