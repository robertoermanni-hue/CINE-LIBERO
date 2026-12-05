// Calcola fascio e inclinazione del proiettore dalla posizione reale delle lettere.
// opts: {lens:[x,y], scale, first: frazioni sulla prima lettera, last: frazioni sull'ultima, edgeX}
function beam(opts) {
  const w = document.getElementById('word');
  const n = w.getNumberOfChars();
  const c = w.getExtentOfChar(0), o = w.getExtentOfChar(n - 1);
  const [lx, ly] = opts.lens;
  // bordo superiore: tangente alla parte alta dell'ultima lettera (la "O")
  const up = [o.x + o.width * opts.last[0], o.y + o.height * opts.last[1]];
  // bordo inferiore: passa a metà della prima lettera (la "C")
  const lo = [c.x + c.width * opts.first[0], c.y + c.height * opts.first[1]];
  const W = opts.W, H = opts.H, s = opts.spread || 1.6;
  const ext = (p) => { const dx = p[0] - lx, dy = p[1] - ly; const k = Math.max((W - lx) / Math.max(dx, .01), 0) ; const kk = Math.min(k, (H - ly) / Math.max(dy, .01)); return [lx + dx * kk * 1.0, ly + dy * kk * 1.0]; };
  const a = ext(up), b = ext(lo);
  const half = opts.mouth / 2; // apertura all'obiettivo
  // asse ottico = bisettrice dei due bordi del cono (non la direzione verso il centro della scritta)
  const aUp = Math.atan2(up[1] - ly, up[0] - lx), aLo = Math.atan2(lo[1] - ly, lo[0] - lx);
  const ang = opts.oldAxis ? Math.atan2(((up[1] + lo[1]) / 2) - ly, ((up[0] + lo[0]) / 2) - lx) : (aUp + aLo) / 2;
  const nx = -Math.sin(ang) * half, ny = Math.cos(ang) * half;
  const pts = [[lx - nx, ly - ny], a, ...(a[0] >= W - .5 && b[1] >= H - .5 ? [[W, H]] : []), b, [lx + nx, ly + ny]];
  document.getElementById('beamPath').setAttribute('d', 'M' + pts.map(p => p.join(' ')).join(' L') + ' Z');
  const deg = ang * 180 / Math.PI;
  // il proiettore ha l'obiettivo in (35,16.5) nel suo disegno: lo ruoto attorno all'obiettivo
  document.getElementById('projWrap').setAttribute('transform',
    `translate(${lx} ${ly}) rotate(${deg}) scale(${opts.scale}) translate(-35 -16.5)`);
}
